"""Split's move to app_kit on a real MySQL 8: the live schema (migrations 001-004) with rows as the copies before
app_kit wrote them, then the new migrations (005-006), then the kit and Split's own app on that data.

Runs only against a disposable server: MYSQL_TEST_DATABASE must end in _migration_test. It works in its own database
split_upgrade_migration_test (created here, dropped at the end), so the CI database that infra/db/test_mysql.py
migrated stays as it is.

    MYSQL_TEST_DATABASE=app_migration_test MYSQL_TEST_PORT=... MYSQL_TEST_USER=root MYSQL_TEST_PASSWORD=... \\
        python -m services.identity.test_mysql
"""
import hashlib
import importlib.util
import json
import os
import secrets
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import jwt
import pymysql
from argon2 import PasswordHasher
from cryptography.fernet import Fernet
from sqlalchemy import URL, create_engine, text

from services.backend.mysql_app import create_app
from vendor.app_kit.identity.errors import AuthError
from vendor.app_kit.identity.mail import deliver_one

from . import runtime
from .product import PRODUCT
from .testing import TestIdentity

ROOT = Path(__file__).resolve().parents[2]
DATABASE = 'split_upgrade_migration_test'
PASSWORD = 'an old strong password'
NOW = int(time.time())
SECRET = 'test-only-signing-key-' * 4
ADMIN_TOKEN = 'admin-read-' * 4


def load_db_runner():
    spec = importlib.util.spec_from_file_location('split_db', ROOT / 'infra' / 'db' / 'db.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def device_id(uid, installation):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, uid + ':' + installation))


def server(**extra):
    return dict(host=os.getenv('MYSQL_TEST_HOST', '127.0.0.1'), port=int(os.getenv('MYSQL_TEST_PORT', '3306')),
                user=os.environ['MYSQL_TEST_USER'], password=os.environ['MYSQL_TEST_PASSWORD'], charset='utf8mb4',
                autocommit=True, cursorclass=pymysql.cursors.DictCursor, **extra)


class Data:
    """The rows a live Split database holds today, written as the pre-kit code wrote them."""

    def __init__(self, email_key):
        self.a, self.b = str(uuid.uuid4()), str(uuid.uuid4())
        self.installation = 'a1b2c3d4-1111-4222-8333-123456789abc'
        self.device = dict(id=self.installation, platform='ios', name='iPhone', model='iPhone16,1', app_version='1.0.0+1')
        self.a_device = device_id(self.a, self.installation)
        self.refresh_bound, self.refresh_legacy, self.refresh_google = (secrets.token_urlsafe(48) for _ in range(3))
        self.bound_sid = str(uuid.uuid4())
        self.fernet = Fernet(email_key.encode())
        self.group, self.shared = secrets.token_hex(12), secrets.token_hex(12)
        self.ma, self.mb, self.mshared_a, self.mshared_b = (secrets.token_hex(12) for _ in range(4))
        self.expense = secrets.token_hex(12)

    def write(self, c):
        def run(sql, *args):
            c.execute(sql, args)
        password_hash = PasswordHasher().hash(PASSWORD)
        # A: email + password (verified), an iPhone, a device-bound session and an older session without a device
        run("INSERT INTO app_users(id,display_name,email,status,last_login_at,last_login_provider) "
            "VALUES(%s,'Ana','ana@example.test','active',NOW(),'email')", self.a)
        run("INSERT INTO auth_email_addresses(user_id,email,verified_at,confirmed_at,verification_source) "
            "VALUES(%s,'ana@example.test',%s,%s,'email')", self.a, NOW - 9000, NOW - 9000)
        run('INSERT INTO auth_passwords(user_id,password_hash,changed_at) VALUES(%s,%s,%s)', self.a, password_hash, NOW - 9000)
        run("INSERT INTO user_devices(id,user_id,installation_id,platform,name,model,app_version,last_seen_at) "
            "VALUES(%s,%s,%s,'ios','iPhone','iPhone16,1','1.0.0+1',NOW())", self.a_device, self.a, self.installation)
        for sid, token, device in ((self.bound_sid, self.refresh_bound, self.a_device),
                                   (str(uuid.uuid4()), self.refresh_legacy, None)):
            run("INSERT INTO auth_sessions(id,user_id,token_hash,family_id,device_label,provider,expires_at,created_at,"
                "device_id) VALUES(%s,%s,%s,%s,'iPhone','email',%s,%s,%s)", sid, self.a, sha(token), sid,
                NOW + 20 * 86400, NOW - 3600, device)
        # B: Google only, one session from the time sessions had a text device label
        run("INSERT INTO app_users(id,display_name,email,status) VALUES(%s,'Bogdan','bogdan@example.test','active')", self.b)
        run("INSERT INTO auth_identities(id,user_id,provider,subject,email,email_verified,created_at) "
            "VALUES(%s,%s,'google','google-sub-b','bogdan@example.test',1,NOW())", str(uuid.uuid4()), self.b)
        run("INSERT INTO auth_email_addresses(user_id,email,verified_at,verification_source) "
            "VALUES(%s,'bogdan@example.test',%s,'google')", self.b, NOW - 9000)
        sid = str(uuid.uuid4())
        run("INSERT INTO auth_sessions(id,user_id,token_hash,family_id,device_label,provider,expires_at,created_at) "
            "VALUES(%s,%s,%s,%s,'Pixel','google',%s,%s)", sid, self.b, sha(self.refresh_google), sid, NOW + 20 * 86400, NOW)
        # Split's own rows: A's group (alone), a group A and B share, an expense, an import, both profiles
        for uid, name in ((self.a, 'Ana'), (self.b, 'Bogdan')):
            run('INSERT INTO split_profiles(id,nickname) VALUES(%s,%s)', uid, name)
        run("INSERT INTO split_groups(id,name,icon,currency) VALUES(%s,'Trip',3,'EUR')", self.group)
        run("INSERT INTO split_groups(id,name,icon,currency) VALUES(%s,'Flat',5,'RON')", self.shared)
        run("INSERT INTO split_members(id,group_id,name) VALUES(%s,%s,'Ana'),(%s,%s,'Friend')",
            self.ma, self.group, self.mb, self.group)
        run("INSERT INTO split_members(id,group_id,name) VALUES(%s,%s,'Ana'),(%s,%s,'Bogdan')",
            self.mshared_a, self.shared, self.mshared_b, self.shared)
        run("INSERT INTO split_group_users(group_id,user_id,role,member_id) VALUES(%s,%s,'owner',%s)", self.group, self.a, self.ma)
        run("INSERT INTO split_group_users(group_id,user_id,role,member_id) VALUES(%s,%s,'owner',%s)", self.shared, self.a, self.mshared_a)
        run("INSERT INTO split_group_users(group_id,user_id,role,member_id) VALUES(%s,%s,'editor',%s)", self.shared, self.b, self.mshared_b)
        run("INSERT INTO split_expenses(id,group_id,name,amount,payer,created) VALUES(%s,%s,'Dinner',1000,%s,'2026-11-01')",
            self.expense, self.group, self.ma)
        run('INSERT INTO split_shares(expense_id,member_id,amount) VALUES(%s,%s,500),(%s,%s,500)',
            self.expense, self.ma, self.expense, self.mb)
        run("INSERT INTO split_group_legacy_metadata(group_id,color,profile_pic,date_json) VALUES(%s,'#fff','p1','{}')", self.group)
        run("INSERT INTO split_imports(source_hash,user_id,counts_json) VALUES(%s,%s,'{}')", 'c' * 64, self.a)
        # an Admin edit of the welcome email (two revisions), in the template tables of 004 (no language)
        run("INSERT INTO auth_email_templates(template_key,subject,body,revision,updated_at) "
            "VALUES('welcome','Welcome, {{display_name}}','Edited in Admin.',2,%s)", NOW - 7000)
        for revision, subject in ((1, 'Hello {{display_name}}'), (2, 'Welcome, {{display_name}}')):
            run("INSERT INTO auth_template_revisions(template_key,revision,subject,body,updated_at,actor) "
                "VALUES('welcome',%s,%s,'Edited in Admin.',%s,'andrei')", revision, subject, NOW - 8000 + revision)
        # a welcome email still waiting in the outbox, encrypted with the old Fernet key as the copies did
        payload = self.fernet.encrypt(json.dumps({}).encode()).decode()
        run("INSERT INTO auth_email_outbox(id,user_id,recipient,template,payload_encrypted,dedupe_key,status,attempts,"
            "next_attempt_at,created_at) VALUES(%s,%s,'bogdan@example.test','welcome',%s,%s,'pending',0,%s,%s)",
            str(uuid.uuid4()), self.b, payload, 'welcome:' + self.b, NOW - 60, NOW - 60)

    def old_access_token(self):
        """An access token as the copies issued it (PyJWT's default header), still in a phone for up to 10 minutes."""
        claims = {'sub': self.a, 'sid': self.bound_sid, 'typ': 'access', 'iss': 'split-auth-test', 'aud': 'split-app-test',
                  'iat': NOW, 'exp': NOW + 600}
        return jwt.encode(claims, SECRET, algorithm='HS256')


def columns(c, table):
    c.execute('SELECT column_name AS name, data_type AS type FROM information_schema.columns '
              'WHERE table_schema=DATABASE() AND table_name=%s', (table,))
    return {row['name']: row['type'] for row in c.fetchall()}


def primary_key(c, table):
    c.execute("SELECT column_name AS name FROM information_schema.key_column_usage WHERE table_schema=DATABASE() "
              "AND table_name=%s AND constraint_name='PRIMARY' ORDER BY ordinal_position", (table,))
    return [row['name'] for row in c.fetchall()]


def migrate(connection, data):
    db = load_db_runner()
    files = db.migrations()
    before = [f for f in files if int(f[0].split('_')[0]) <= 4]
    after = [f[0] for f in files if int(f[0].split('_')[0]) > 4]
    assert after[:2] == ['005_app_kit_account_deletion', '006_app_kit_locales'], after
    db.execute(connection, 'db:migrate', before)
    with connection.cursor() as c:
        data.write(c)
    applied = db.execute(connection, 'db:migrate', files)
    assert applied['pending'] == [] and set(after) <= set(applied['applied']), applied
    assert db.execute(connection, 'db:migrate', files) == applied   # a second run changes nothing
    db.execute(connection, 'db:validate', files)
    with connection.cursor() as c:
        users = columns(c, 'app_users')
        assert users['deletion_requested_at'] == 'bigint' and 'locale' in users, users
        c.execute('SELECT DISTINCT deletion_requested_at AS d, locale FROM app_users')
        assert c.fetchall() == [{'d': None, 'locale': None}]
        assert primary_key(c, 'auth_email_templates') == ['template_key', 'locale'], primary_key(c, 'auth_email_templates')
        c.execute('SELECT template_key,locale,subject,revision FROM auth_email_templates')
        assert c.fetchall() == [{'template_key': 'welcome', 'locale': 'en', 'subject': 'Welcome, {{display_name}}',
                                 'revision': 2}]
        c.execute('SELECT locale,revision,actor FROM auth_template_revisions ORDER BY revision')
        assert [(r['locale'], r['revision'], r['actor']) for r in c.fetchall()] == [('en', 1, 'andrei'), ('en', 2, 'andrei')]
        # Split's rows are untouched; no notification tables (Split has none)
        for table, n in (('split_groups', 2), ('split_members', 4), ('split_group_users', 3), ('split_shares', 2),
                         ('auth_sessions', 3), ('app_users', 2)):
            c.execute(f'SELECT COUNT(*) AS n FROM {table}')
            assert c.fetchone()['n'] == n, table
        c.execute("SELECT COUNT(*) AS n FROM information_schema.tables WHERE table_schema=DATABASE() "
                  "AND table_name LIKE 'notification%%'")
        assert c.fetchone()['n'] == 0
    print('Migrations: 001-004 with live-shaped rows, then 005-006; repeat run, validation and schema checks passed.')


def exercise(identity, data):
    client = create_app(identity).test_client()
    # an access token the copies issued keeps working until it expires
    old = {'Authorization': 'Bearer ' + data.old_access_token()}
    state = client.get('/api/v1/state', headers=old)
    assert state.status_code == 200, state.json
    assert sorted(g['name'] for g in state.json['groups']) == ['Flat', 'Trip'], state.json
    trip = next(g for g in state.json['groups'] if g['id'] == data.group)
    assert trip['my_member_id'] == data.ma and trip['balances'] == {data.ma: 500, data.mb: -500}, trip
    # phones stay signed in: the device-bound session refreshes from its phone, the older one takes the phone, Google
    bound = client.post('/api/auth/refresh', json={'refresh_token': data.refresh_bound, 'device': data.device})
    assert bound.status_code == 200 and bound.json['user']['id'] == data.a, bound.json
    assert {'access_token', 'refresh_token', 'expires_in', 'user', 'provider'} <= set(bound.json), bound.json
    legacy = client.post('/api/auth/refresh', json={'refresh_token': data.refresh_legacy, 'device': data.device})
    assert legacy.status_code == 200, legacy.json
    with identity.engine.connect() as c:
        assert identity.one(c, 'SELECT device_id FROM auth_sessions WHERE token_hash=:h',
                            h=sha(legacy.json['refresh_token']))['device_id'] == data.a_device
    google = client.post('/api/auth/refresh', json={'refresh_token': data.refresh_google,
                                                    'device': dict(data.device, id=str(uuid.uuid4()))})
    assert google.status_code == 200 and google.json['user']['id'] == data.b, google.json
    # a refresh used twice at once: one wins, the family is revoked (rotation unchanged)
    def refresh():
        try:
            return identity.refresh(bound.json['refresh_token'], data.device)
        except AuthError as error:
            return error.code
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: refresh(), range(2)))
    assert sum(isinstance(r, dict) for r in results) == 1 and 'session_reuse_detected' in results, results
    # the old password still signs in; the new session reaches the expense API
    login = client.post('/api/auth/login', json={'email': 'ana@example.test', 'password': PASSWORD, 'device': data.device})
    assert login.status_code == 200, login.json
    bearer = {'Authorization': 'Bearer ' + login.json['access_token']}
    me = client.get('/api/auth/me', headers=bearer).json
    assert me['user']['id'] == data.a and me['user']['locale'] is None and me['account_deletion'] is None, me
    assert client.put('/api/auth/me/locale', json={'locale': 'ro'}, headers=bearer).status_code == 200
    created = client.post('/api/v1/groups/' + data.group + '/expenses', headers=bearer,
                          json={'name': 'Taxi', 'amount': 200, 'payer': data.mb, 'shares': {data.ma: 100, data.mb: 100}})
    assert created.status_code == 200, created.json
    # the welcome email queued with the old Fernet key still opens and goes out, with the Admin's English edit
    sent = []
    assert deliver_one(identity, sent.append)
    assert sent and sent[0]['To'] == 'bogdan@example.test' and str(sent[0]['Subject']).endswith('Welcome, Bogdan'), \
        [str(m['Subject']) for m in sent]
    # Admin contract at the same path
    os.environ['SPLIT_ADMIN_READ_TOKEN'] = ADMIN_TOKEN
    try:
        admin = {'Authorization': 'Bearer ' + ADMIN_TOKEN}
        detail = client.get('/api/admin/v1/split/users/' + data.a, headers=admin)
        assert detail.status_code == 200 and detail.json['user']['id'] == data.a, detail.json
        english = client.get('/api/admin/v1/split/email-templates?locale=en', headers=admin).json
        welcome = next(t for t in english['templates'] if t['key'] == 'welcome')
        assert welcome['subject'] == 'Welcome, {{display_name}}' and welcome['source'] == 'database', welcome
    finally:
        del os.environ['SPLIT_ADMIN_READ_TOKEN']
    # A asks for deletion; after the 7 days the purge removes A and A's own group; the shared group stays with B
    deletion = client.post('/api/auth/account/delete', json={'current_password': PASSWORD}, headers=bearer)
    assert deletion.status_code == 200, deletion.json
    assert client.get('/api/v1/state', headers=bearer).status_code == 401
    with identity.engine.begin() as c:
        identity.execute(c, 'UPDATE app_users SET deletion_requested_at=:t WHERE id=:u', t=NOW - 8 * 86400, u=data.a)
    assert runtime.purge_once(identity) == 1
    with identity.engine.connect() as c:
        def count(sql, **params):
            return identity.one(c, 'SELECT COUNT(*) AS n FROM ' + sql, **params)['n']
        assert count('app_users WHERE id=:u', u=data.a) == 0
        assert count('split_groups WHERE id=:g', g=data.group) == 0
        assert count('split_members WHERE group_id=:g', g=data.group) == 0
        assert count('split_group_legacy_metadata') == 0 and count('split_imports') == 0
        assert count('split_groups WHERE id=:g', g=data.shared) == 1
        assert count('split_members WHERE group_id=:g', g=data.shared) == 2
        assert count('split_group_users WHERE group_id=:g', g=data.shared) == 1
        assert count('split_profiles') == 1
    flat = client.get('/api/v1/state', headers={'Authorization': 'Bearer ' + google.json['access_token']}).json
    assert [g['id'] for g in flat['groups']] == [data.shared], flat
    print('Split on app_kit passed on MySQL: old tokens and sessions, password, expenses, old outbox key, Admin, '
          'deletion and purge with Split rows.')


def main():
    if not os.environ['MYSQL_TEST_DATABASE'].endswith('_migration_test'):
        raise RuntimeError('Disposable database required')
    admin = pymysql.connect(**server())
    with admin.cursor() as c:
        c.execute(f'DROP DATABASE IF EXISTS {DATABASE}')
        c.execute(f'CREATE DATABASE {DATABASE} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
    email_key = Fernet.generate_key().decode()   # a bare Fernet key, as DEV has: the kit reads it as ring id k0
    data = Data(email_key)
    try:
        connection = pymysql.connect(database=DATABASE, **server())
        try:
            migrate(connection, data)
        finally:
            connection.close()
        engine = create_engine(URL.create('mysql+pymysql', username=os.environ['MYSQL_TEST_USER'],
                                          password=os.environ['MYSQL_TEST_PASSWORD'],
                                          host=os.getenv('MYSQL_TEST_HOST', '127.0.0.1'),
                                          port=int(os.getenv('MYSQL_TEST_PORT', '3306')), database=DATABASE),
                               isolation_level='READ COMMITTED')
        settings = dict(environment='test', secret=SECRET, email_key=email_key, public_url='http://localhost',
                        mail_enabled=True, smtp_from='Split Paper <test@example.test>', message_domain='example.test',
                        mail_allowlist=['ana@example.test', 'bogdan@example.test'])
        identity = TestIdentity(engine, PRODUCT, settings)
        try:
            exercise(identity, data)
        finally:
            engine.dispose()
    finally:
        with admin.cursor() as c:
            c.execute(f'DROP DATABASE IF EXISTS {DATABASE}')
        admin.close()


if __name__ == '__main__':
    main()
