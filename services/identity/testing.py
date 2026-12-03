"""The SQLite test database of Split's unit tests: Split's own migrations (infra/db/migrations, the schema DEV runs)
translated to SQLite, and the Split Identity on it. Only for tests: the MySQL behaviour is checked by
services/identity/test_mysql.py on a real MySQL 8."""
import re
from pathlib import Path

from sqlalchemy import create_engine, text

from vendor.app_kit.crypto import KeyRing
from vendor.app_kit.identity import Identity

from .product import PRODUCT

MIGRATIONS = Path(__file__).resolve().parents[2] / 'infra' / 'db' / 'migrations'
PASSWORD = 'a strong password!'
DEVICE = dict(id='a1b2c3d4-1111-4222-8333-123456789abc', platform='ios', name='iPhone', model='iPhone16,1',
              app_version='1.0.0+1')


def sqlite_statements(directory=MIGRATIONS):
    """Every migration in SQLite's dialect: one ADD COLUMN per ALTER (constraints and keys dropped), no engine
    options, no named keys; a RENAME as it is."""
    for path in sorted(directory.glob('[0-9][0-9][0-9]_*.sql')):
        sql = '\n'.join(line for line in path.read_text(encoding='utf-8').splitlines() if not line.startswith('--'))
        for statement in sql.split(';'):
            s = statement.strip()
            if not s:
                continue
            if s.startswith('ALTER TABLE') and ' RENAME TO ' in s:
                yield s
                continue
            if s.startswith('ALTER TABLE'):
                table = s.split()[2]
                for part in re.split(r',\s*(?=ADD\s)', s[len('ALTER TABLE ' + table):].strip()):
                    if part.strip().startswith('ADD COLUMN'):
                        yield f'ALTER TABLE {table} {part.strip()}'
                continue
            s = re.sub(r'\)\s*ENGINE=.*$', ')', s, flags=re.S)
            s = s.replace('BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY', 'INTEGER PRIMARY KEY AUTOINCREMENT')
            s = s.replace(' ON UPDATE CURRENT_TIMESTAMP', '').replace(' COLLATE utf8mb4_bin', '')
            s = s.replace('TIMESTAMP(6)', 'TIMESTAMP').replace('CURRENT_TIMESTAMP(6)', 'CURRENT_TIMESTAMP')
            s = re.sub(r'UNIQUE KEY \w+\(', 'UNIQUE(', s)
            s = re.sub(r',\s*(?:INDEX|KEY) \w+\([^)]*\)', '', s)
            yield s


def settings(**overrides):
    return dict(dict(environment='test', secret='t' * 64, email_key=KeyRing.generate('k1'), public_url='http://localhost',
                     mail_enabled=True, smtp_from='Split Paper <test@example.com>', message_domain='example.com',
                     mail_allowlist=['user@example.com', 'social@example.com']), **overrides)


def social_verifier(provider, token, nonce):
    return {'sub': token, 'email': 'social@example.com', 'email_verified': True}


class TestIdentity(Identity):
    """Stub verifiers return claims without 'iat' (real provider tokens always carry it): a fresh one is added, so
    re-authentication proofs work in the tests."""

    @property
    def verifier(self):
        return self._verifier

    @verifier.setter
    def verifier(self, function):
        def fresh(provider, token, nonce):
            claims = dict(function(provider, token, nonce))
            claims.setdefault('iat', int(self.clock()))
            return claims
        self._verifier = fresh


class IdentityFixture:
    """The Split Identity on a fresh in-memory database, with the helpers the tests use."""

    def setUp(self, **config):
        self.engine = create_engine('sqlite://')
        self.config = settings(**config)
        with self.engine.begin() as c:
            for statement in sqlite_statements():
                c.execute(text(statement))
        self.identity = TestIdentity(self.engine, PRODUCT, self.config, verifier=social_verifier)

    def tearDown(self):
        self.engine.dispose()

    def row(self, sql, **params):
        with self.engine.connect() as c:
            return c.execute(text(sql), params).mappings().first()

    def register(self, email='user@example.com'):
        return self.identity.register(email, PASSWORD, 'Test', '127.0.0.1')

    def action(self, template='email-verification'):
        row = self.row('SELECT * FROM auth_email_outbox WHERE template=:t ORDER BY created_at DESC, id DESC', t=template)
        return self.identity.read_payload(row)['token']

    def verified(self, device='test'):
        self.register()
        self.identity.consume(self.action(), 'verify')
        return self.identity.login('user@example.com', PASSWORD, device, '127.0.0.1')
