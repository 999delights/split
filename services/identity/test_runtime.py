"""Split's wiring of app_kit: the product, its env files, its app, its purge and the runtime's command line.

The accounts, sessions, emails and Admin contract themselves are app_kit's, tested in the kit (including Split's
Google configuration, tests/test_provider.py there)."""
import os
import tempfile
import threading
import unittest
from email.utils import parseaddr
from pathlib import Path
from unittest import mock

from cryptography.fernet import Fernet
from sqlalchemy import text

from vendor.app_kit.config import ConfigError
from vendor.app_kit.identity.mail import deliver_one

from . import runtime, testing
from .product import PRODUCT

EXAMPLE = Path(__file__).with_name('split.identity.env.example')
SMTP = {'SMTP_HOST': 'smtp.example.test', 'SMTP_PORT': '465', 'SMTP_SECURITY': 'ssl', 'SMTP_USER': 'user',
        'SMTP_PASSWORD': 'not-a-real-password'}
GOOGLE_WEB = '1234-abc.apps.googleusercontent.com'


class EnvFileTests(unittest.TestCase):
    """The kit reads Split's env files as they are (the keys of split.identity.env.example)."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        self.secret, self.email_key = root / 'auth.key', root / 'email.key'
        self.secret.write_text('s' * 64)
        self.email_key.write_text(Fernet.generate_key().decode())   # the key DEV has today: a bare Fernet key
        self.env, self.database = root / 'split.identity.env', root / 'split.database.env'
        self.database.write_text('APP_DB_ENGINE=mysql\nAPP_DB_HOST=127.0.0.1\nAPP_DB_PORT=3306\n'
                                 'APP_DB_NAME=dev_split_db\nAPP_DB_USER=u\nAPP_DB_PASSWORD=p\n')

    def tearDown(self):
        self.folder.cleanup()

    def write_env(self, **values):
        lines = []
        for line in EXAMPLE.read_text(encoding='utf-8').splitlines():
            key = line.split('=', 1)[0]
            if line.startswith('#') or '=' not in line:
                continue
            lines.append(key + '=' + values.get(key, line.split('=', 1)[1]))
        self.env.write_text('\n'.join(lines) + '\n')

    def good(self, **values):
        self.write_env(**dict(dict(AUTH_PUBLIC_URL='https://split.example.test/api/auth', AUTH_SECRET_FILE=str(self.secret),
                                   AUTH_EMAIL_KEY_FILE=str(self.email_key), GOOGLE_CLIENT_IDS=GOOGLE_WEB), **values))

    def test_every_key_of_the_example_is_one_the_kit_reads(self):
        known = {'APP_ENV', 'AUTH_PUBLIC_URL', 'AUTH_SECRET_FILE', 'AUTH_EMAIL_KEY_FILE', 'GOOGLE_CLIENT_IDS',
                 'APPLE_CLIENT_IDS', 'MAIL_ENABLED', 'SMTP_FROM', 'SMTP_REPLY_TO', 'SMTP_MESSAGE_DOMAIN', 'MAIL_ALLOWLIST',
                 'AUTH_ADMIN_READ_TOKEN_FILE', 'AUTH_ADMIN_WRITE_TOKEN_FILE', 'AUTH_NOTIFY_TOKEN_FILE',
                 'FIREBASE_SERVICE_ACCOUNT_FILE'}
        keys = {line.split('=', 1)[0] for line in EXAMPLE.read_text(encoding='utf-8').splitlines()
                if line and not line.startswith('#') and '=' in line}
        self.assertLessEqual(keys, known)

    def test_the_split_env_files_load_unchanged(self):
        self.good()
        with mock.patch.dict(os.environ, SMTP):
            identity = runtime.load_identity(self.env, self.database)
        try:
            self.assertEqual((identity.issuer, identity.audience), ('split-auth-development', 'split-app-development'))
            self.assertEqual(identity.config['google_client_ids'], [GOOGLE_WEB])
            self.assertEqual(identity.config['apple_client_ids'], ['com.dddcreate.split.dev'])
            self.assertEqual(identity.config['smtp_security'], 'ssl')
            self.assertEqual(identity.config['mail_allowlist'], ['999delights@gmail.com'])
            self.assertEqual(identity.config['smtp_reply_to'], 'split@dddcreate.com')
            self.assertIsNone(identity.config['notify_token_file'])
        finally:
            identity.engine.dispose()

    def test_development_needs_exactly_one_google_web_audience(self):
        for value in ('', GOOGLE_WEB + ',' + GOOGLE_WEB.replace('1234', '5678'), 'ios-client-id'):
            self.good(GOOGLE_CLIENT_IDS=value)
            with mock.patch.dict(os.environ, SMTP), self.assertRaises(ConfigError):
                runtime.load_identity(self.env, self.database)

    def test_another_database_or_missing_smtp_is_refused(self):
        self.good()
        self.database.write_text(self.database.read_text().replace('dev_split_db', 'dev_bliss_db'))
        with mock.patch.dict(os.environ, SMTP), self.assertRaises(ConfigError):
            runtime.load_identity(self.env, self.database)
        self.database.write_text(self.database.read_text().replace('dev_bliss_db', 'dev_split_db'))
        with mock.patch.dict(os.environ, {k: v for k, v in SMTP.items() if k != 'SMTP_PASSWORD'}, clear=True), \
                self.assertRaises(ConfigError):
            runtime.load_identity(self.env, self.database)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.fixture = testing.IdentityFixture(); self.fixture.setUp()
        self.identity = self.fixture.identity

    def tearDown(self):
        self.fixture.tearDown()

    def test_the_product(self):
        self.assertEqual(PRODUCT.name, 'split')
        self.assertEqual(PRODUCT.admin_url_prefix(), '/api/admin/v1/split')
        self.assertEqual(PRODUCT.languages, ('en', 'ro', 'fr', 'de', 'es', 'tr'))
        self.assertFalse(PRODUCT.uses_notifications)
        self.assertEqual(PRODUCT.google_dev_audience, 'single')

    def test_account_emails_come_from_split_paper_in_split_words(self):
        self.identity.config.update(smtp_from='contact@example.com', smtp_reply_to='split@example.com')
        self.fixture.register()
        sent = []
        self.assertTrue(deliver_one(self.identity, sent.append))
        self.assertEqual(parseaddr(sent[0]['From']), ('Split Paper', 'contact@example.com'))
        self.assertEqual(parseaddr(sent[0]['Reply-To'])[1], 'split@example.com')
        self.assertTrue(str(sent[0]['Subject']).endswith('Confirm your email for Split Paper'), sent[0]['Subject'])

    def test_the_purge_worker_waits_first_then_runs_every_hour_and_survives_a_failure(self):
        waits, runs, stop = [], [], threading.Event()
        calls = iter([RuntimeError('database gone'), 2])

        def purge():
            runs.append(1)
            outcome = next(calls)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        def sleep(seconds):
            waits.append(seconds)
            if len(waits) == 3:
                stop.set()
                raise SystemExit   # ends the daemon thread in the test
        with mock.patch.object(self.identity, 'purge_deleted_accounts', side_effect=purge):
            thread = runtime.start_purge_worker(self.identity, sleep=sleep)
            self.assertTrue(stop.wait(5))
            thread.join(5)
        self.assertEqual(waits, [runtime.PURGE_FIRST, runtime.PURGE_EVERY, runtime.PURGE_EVERY])
        self.assertEqual(len(runs), 2)

    def test_the_command_line_still_takes_product_split(self):
        with mock.patch.object(runtime.kit, 'main') as kit_main:
            runtime.main(['--product', 'split', '--env-file', 'a', '--database-file', 'b', '--port', '1', '--check'])
            product, argv = kit_main.call_args[0]
            self.assertEqual(argv, ['--env-file', 'a', '--database-file', 'b', '--port', '1', '--check'])
            self.assertEqual(product.name, 'split')
            self.assertIs(product.hooks.app_factory, runtime.app_factory)
            self.assertIs(product.hooks.delete_user_data, PRODUCT.hooks.delete_user_data)
            with self.assertRaises(SystemExit):
                runtime.main(['--product', 'bliss', '--check'])

    def test_the_app_factory_starts_the_purge_and_serves_split(self):
        with mock.patch.object(runtime, 'start_purge_worker') as purge:
            app = runtime.app_factory(self.identity, None)
            purge.assert_called_once_with(self.identity)
        rules = {rule.rule for rule in app.url_map.iter_rules()}
        for rule in ('/api/auth/login', '/api/auth/refresh', '/api/auth/me', '/api/auth/account/delete',
                     '/api/admin/v1/split/users', '/api/v1/<path:path>', '/health'):
            self.assertIn(rule, rules)
        self.assertFalse(any(r.startswith('/api/notifications') or r == '/api/auth/unsubscribe' for r in rules))


class PurgeTests(unittest.TestCase):
    """A due account goes with Split's rows; groups shared with another account stay with that account."""

    def setUp(self):
        from services.backend.mysql_app import create_app
        self.fixture = testing.IdentityFixture(); self.fixture.setUp()
        self.identity = self.fixture.identity
        self.client = create_app(self.identity).test_client()
        session = self.fixture.verified()
        self.uid = session['user']['id']
        self.mine = {'Authorization': 'Bearer ' + session['access_token']}
        other = self.identity.social('google', 'other', None, 'test', '127.0.0.1')
        self.other_uid = other['user']['id']
        self.theirs = {'Authorization': 'Bearer ' + other['access_token']}

    def tearDown(self):
        self.fixture.tearDown()

    def post(self, path, data, headers):
        response = self.client.post('/api/v1/' + path, json=data, headers=headers)
        self.assertEqual(response.status_code, 200, response.json)
        return response.json

    def count(self, table, **where):
        sql = 'SELECT COUNT(*) FROM ' + table + (' WHERE ' + ' AND '.join(f'{k}=:{k}' for k in where) if where else '')
        with self.identity.engine.connect() as c:
            return c.execute(text(sql), where).scalar()

    def test_a_due_account_goes_with_its_own_groups_and_leaves_shared_ones(self):
        def named(state, name):   # groups created in the same second come back in either order
            return next(g for g in state['groups'] if g['name'] == name)
        alone = named(self.post('groups', {'name': 'Mine'}, self.mine), 'Mine')
        me = alone['my_member_id']
        self.post('groups/' + alone['id'] + '/expenses', {'name': 'Lunch', 'amount': 100, 'payer': me, 'shares': {me: 100}}, self.mine)
        shared = named(self.post('groups', {'name': 'Shared'}, self.mine), 'Shared')
        with self.identity.engine.begin() as c:
            c.execute(text("INSERT INTO split_group_users(group_id,user_id,role) VALUES(:g,:u,'editor')"),
                      {'g': shared['id'], 'u': self.other_uid})
            c.execute(text("INSERT INTO split_imports(source_hash,user_id,counts_json) VALUES(:h,:u,'{}')"),
                      {'h': 'a' * 64, 'u': self.uid})
        self.post('groups/' + shared['id'] + '/members', {'name': 'Friend'}, self.theirs)
        # the deletion request, then its 7 days pass
        self.identity.request_deletion(self.uid, '127.0.0.1', password=testing.PASSWORD)
        with self.identity.engine.begin() as c:
            c.execute(text('UPDATE app_users SET deletion_requested_at=1 WHERE id=:u'), {'u': self.uid})
        self.assertEqual(runtime.purge_once(self.identity), 1)
        self.assertEqual(self.count('app_users', id=self.uid), 0)
        for table in ('split_profiles',):
            self.assertEqual(self.count(table, id=self.uid), 0)
        for table in ('split_group_users', 'split_imports', 'auth_sessions', 'auth_passwords'):
            self.assertEqual(self.count(table, user_id=self.uid), 0, table)
        for table in ('split_expenses', 'split_members', 'split_group_users'):
            self.assertEqual(self.count(table, group_id=alone['id']), 0, table)
        self.assertEqual(self.count('split_groups', id=alone['id']), 0)
        self.assertEqual(self.count('split_shares'), 0)
        # the shared group stays with the other account, members included
        self.assertEqual(self.count('split_groups', id=shared['id']), 1)
        self.assertEqual(self.count('split_members', group_id=shared['id']), 2)
        state = self.client.get('/api/v1/state', headers=self.theirs).json
        self.assertEqual([g['id'] for g in state['groups']], [shared['id']])


if __name__ == '__main__':
    unittest.main()
