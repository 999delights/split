"""Per-app identity: accounts, passwords, Google/Apple sign-in, sessions, devices, account emails, deletion.

One instance per app process, with the app's own database. There is no shared identity database and no Firebase.
"""
import hashlib
import json
import re
import secrets
import time
import uuid
from datetime import datetime, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import text

from .. import log
from ..config import ConfigError
from ..crypto import DecryptError
from .errors import AuthError
from .settings import validate_settings

PH = PasswordHasher()
DUMMY_HASH = PH.hash(secrets.token_urlsafe(32))
PROVIDERS = {'google': 'https://accounts.google.com', 'apple': 'https://appleid.apple.com'}
JWKS = {'google': 'https://www.googleapis.com/oauth2/v3/certs', 'apple': 'https://appleid.apple.com/auth/keys'}
JWT_HEADER = {'alg': 'HS256', 'typ': 'JWT'}
ACCESS_SECONDS = 600
REFRESH_SECONDS = 30 * 86400
DELETION_GRACE = 7 * 86400
FRESH_PROVIDER_TOKEN = 600
INVITE_TEXT = 80
# purpose -> (template, lifetime in seconds)
ACTIONS = {
    'verify': ('email-verification', 86400),
    'reset': ('password-reset', 3600),
    'cancel-deletion': ('account-deletion', DELETION_GRACE),
}
PLATFORMS = ('ios', 'android', 'web', 'macos', 'windows', 'linux')
RESERVED_CLAIMS = {'sub', 'sid', 'typ', 'iss', 'aud', 'iat', 'exp', 'nbf', 'jti'}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def stamp(seconds):
    """A naive UTC datetime for DATETIME columns."""
    return datetime.fromtimestamp(seconds, timezone.utc).replace(tzinfo=None)


def payload_aad(template, recipient):
    """What an encrypted outbox payload is bound to."""
    return (str(template) + '\n' + str(recipient)).encode()


class Identity:
    """The identity service of one app. `product` is its ProductConfig, `config` the runtime settings dict."""

    def __init__(self, engine, product, config, verifier=None, clock=time.time):
        product.validate()
        self.keyring = validate_settings(product, config)
        self.engine, self.product, self.config, self.clock = engine, product, config, clock
        self.name = product.name
        self.hooks = product.hooks
        self.user_key = product.user_key
        self.secret = config['secret']
        self.issuer = product.issuer(config['environment'])
        self.audience = product.audience(config['environment'])
        self.verifier = verifier or self.verify_provider
        self.jwks = {p: jwt.PyJWKClient(url, timeout=8) for p, url in JWKS.items()}
        # other parts (notifications) add their own clean-up here
        self.device_revoked_hooks = []
        self.purge_hooks = []
        from . import templates
        templates.check_catalog(product)

    # ---- small database helpers -------------------------------------------------------------------------------

    def now(self):
        return int(self.clock())

    def execute(self, c, sql, **params):
        return c.execute(text(sql), params)

    def one(self, c, sql, **params):
        return self.execute(c, sql, **params).mappings().first()

    def for_update(self, c):
        return ' FOR UPDATE' if c.dialect.name == 'mysql' else ''

    def user(self, c, uid):
        """The public user object (id, email, display_name, status, locale, plus the app's extra fields)."""
        row = self.one(c, f'SELECT {self.user_key} AS id,email,display_name,status,locale FROM app_users '
                          f'WHERE {self.user_key}=:uid', uid=uid)
        if row is None:
            return None
        row = dict(row)
        if self.hooks.extra_user_fields:
            row.update(self.hooks.extra_user_fields(self, c, uid) or {})
        return row

    def locale_for(self, c, uid):
        """The language to write to a person in: the account's choice, else the phone that registered for push
        last, else English."""
        row = self.one(c, f'SELECT locale FROM app_users WHERE {self.user_key}=:u', u=uid)
        if row and row['locale'] in self.product.languages:
            return row['locale']
        if self.product.uses_notifications:
            device = self.one(c, 'SELECT locale FROM notification_devices WHERE user_id=:u ORDER BY updated_at DESC '
                                 'LIMIT 1', u=uid)
            if device:
                return self.product.language(device['locale'])
        return 'en'

    def set_locale(self, uid, value):
        """The account's language (one of ProductConfig.languages), or None to follow the phone again. It wins over
        the language a phone registered with for push, for push and email alike."""
        if value is not None and (not isinstance(value, str) or value not in self.product.languages):
            raise AuthError('invalid_locale')
        with self.engine.begin() as c:
            self.lock_user(c, uid)
            self.execute(c, f'UPDATE app_users SET locale=:l WHERE {self.user_key}=:u', l=value, u=uid)
            self.event(c, uid, 'locale_changed')
            return dict(ok=True, user=self.user(c, uid))

    def deletion(self, requested):
        """What the app shows while a deletion is pending (None when there is none)."""
        if requested is None:
            return None
        purge = int(requested) + DELETION_GRACE
        return {'requested_at': int(requested), 'purge_at': purge,
                'purge_date': datetime.fromtimestamp(purge, timezone.utc).strftime('%Y-%m-%d'),
                'cancel': 'POST /account/delete/cancel'}

    def me(self, uid):
        """/me: the user object with its language and any pending deletion (requested_at, purge_at)."""
        with self.engine.connect() as c:
            user = self.user(c, uid)
            requested = self.deletion_requested_at(c, uid)
        pending = self.deletion(requested)
        user = dict(user, deletion_requested_at=pending['requested_at'] if pending else None,
                    deletion_purge_at=pending['purge_at'] if pending else None)
        return dict(user=user, account_deletion=pending)

    def deletion_requested_at(self, c, uid):
        row = self.one(c, f'SELECT deletion_requested_at FROM app_users WHERE {self.user_key}=:u', u=uid)
        return row['deletion_requested_at'] if row else None

    def lock_user(self, c, uid):
        return self.one(c, f'SELECT {self.user_key} AS id FROM app_users WHERE {self.user_key}=:uid'
                        + self.for_update(c), uid=uid)

    def contact(self, c, uid):
        """The verified address account emails go to (the account's own address first), or None."""
        user = self.one(c, f'SELECT email FROM app_users WHERE {self.user_key}=:u', u=uid)
        row = self.one(c, '''SELECT email FROM auth_email_addresses WHERE user_id=:u AND verified_at IS NOT NULL
            ORDER BY CASE WHEN email=:e THEN 0 ELSE 1 END, verified_at, email LIMIT 1''',
                       u=uid, e=(user['email'] if user else None) or '')
        return row['email'] if row else None

    # ---- rate limits ------------------------------------------------------------------------------------------

    def rate(self, c, purpose, key, limit, seconds=900):
        """Count one attempt in a MySQL bucket; False once the limit is passed. The first breach is logged."""
        bucket = digest(self.name + purpose + key + str(self.now() // seconds))
        sql = ('INSERT INTO auth_rate_buckets(bucket,attempts,expires_at) VALUES(:b,1,:e) '
               + ('ON DUPLICATE KEY UPDATE attempts=attempts+1' if c.dialect.name == 'mysql'
                  else 'ON CONFLICT(bucket) DO UPDATE SET attempts=attempts+1'))
        self.execute(c, sql, b=bucket, e=self.now() + seconds * 2)
        attempts = self.one(c, 'SELECT attempts FROM auth_rate_buckets WHERE bucket=:b', b=bucket)['attempts']
        if attempts == limit + 1:
            log.line(f'[SECURITY_RATE_LIMIT] product={self.name} route={purpose} subject={digest(key)[:12]}')
        return attempts <= limit

    def throttle(self, route, ip, email=''):
        """Per route and address, and per route and email when there is one. Its own transaction, so a failed
        attempt that rolls back still counts."""
        with self.engine.begin() as c:
            allowed = self.rate(c, route + ':ip', ip or '-', 30)
            if email:
                allowed = self.rate(c, route + ':email', email, 5) and allowed
        if not allowed:
            raise AuthError('too_many_attempts', 429)

    # ---- input checks -----------------------------------------------------------------------------------------

    @staticmethod
    def email(value):
        if not isinstance(value, str) or len(value) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value.strip()):
            raise AuthError('invalid_email')
        return value.strip().lower()

    @staticmethod
    def password(value):
        if not isinstance(value, str) or not 12 <= len(value) <= 128:
            raise AuthError('password_length_12_128')
        return value

    # ---- account emails ---------------------------------------------------------------------------------------

    def encrypt_payload(self, template, recipient, payload):
        return self.keyring.encrypt(json.dumps(payload).encode(), payload_aad(template, recipient))

    def read_payload(self, row):
        """The decrypted payload of an outbox row (dict)."""
        try:
            return json.loads(self.keyring.decrypt(row['payload_encrypted'], payload_aad(row['template'], row['recipient'])))
        except DecryptError:
            raise AuthError('payload_unreadable') from None

    def enqueue(self, c, uid, email, template, payload, key):
        """Queue one account email in the encrypted outbox. Refuses when this service cannot send mail."""
        if not self.config.get('mail_enabled'):
            raise AuthError('email_delivery_not_configured', 503)
        self.execute(c, '''INSERT INTO auth_email_outbox(id,user_id,recipient,template,payload_encrypted,dedupe_key,
            status,attempts,next_attempt_at,created_at) VALUES(:id,:u,:r,:t,:p,:d,'pending',0,:n,:n)''',
                     id=str(uuid.uuid4()), u=uid, r=email, t=template,
                     p=self.encrypt_payload(template, email, payload), d=key, n=self.now())

    def queued(self, c, key):
        return self.one(c, 'SELECT id FROM auth_email_outbox WHERE dedupe_key=:d', d=key) is not None

    def notice(self, c, uid, template, payload, key):
        """A security notice to the verified contact; skipped quietly without mail or without a verified address."""
        if not self.config.get('mail_enabled'):
            return False
        contact = self.contact(c, uid)
        if not contact or self.queued(c, key):
            return False
        self.enqueue(c, uid, contact, template, payload, key)
        return True

    def notify_identity_linked(self, c, uid, provider, identity_key):
        """Once per new identity, to a verified contact only; same transaction as the link."""
        contact = self.contact(c, uid)
        if not contact:
            return
        key = 'identity-linked:' + uid + ':' + provider + ':' + digest(identity_key)
        if not self.queued(c, key):
            self.enqueue(c, uid, contact, 'identity-linked', {'provider': provider}, key)

    def action(self, c, uid, email, purpose, extra=None):
        """A single-use emailed link. Older links of the same purpose stop working; only the hash is stored."""
        template, lifetime = ACTIONS[purpose]
        self.execute(c, 'UPDATE auth_actions SET consumed_at=:n WHERE user_id=:u AND purpose=:p AND consumed_at IS NULL',
                     n=self.now(), u=uid, p=purpose)
        token = secrets.token_urlsafe(32)
        self.execute(c, 'INSERT INTO auth_actions(token_hash,user_id,email,purpose,expires_at) VALUES(:h,:u,:e,:p,:x)',
                     h=digest(token), u=uid, e=email, p=purpose, x=self.now() + lifetime)
        self.enqueue(c, uid, email, template, {'token': token, 'purpose': purpose, **(extra or {})},
                     'action:' + digest(token))

    def action_current(self, c, token, purpose):
        """True while an emailed link still works (not used, not superseded, not expired)."""
        row = self.one(c, 'SELECT purpose,consumed_at,expires_at FROM auth_actions WHERE token_hash=:h', h=digest(token))
        return bool(row and row['purpose'] == purpose and row['consumed_at'] is None and row['expires_at'] > self.now())

    def invite(self, uid, email, variables, invite_url, ip):
        """Someone invites an address (the app backend checked they may, and calls the internal route with its
        service key). Sent on their behalf, only with a link to the app's own page; short plain text only (no
        links); at most 20 invites a day per inviter, 3 a day per address, one per inviter, address and link."""
        key_name = self.product.invite_template
        if not key_name:
            raise AuthError('invites_not_enabled', 404)
        from . import templates
        email = self.email(email)
        template = self.product.mail_templates[key_name]
        # the inviter's name always comes from the account, never from the request
        if not isinstance(variables, dict) or set(variables) - (set(template.variables) - {'inviter_name'}):
            raise AuthError('invalid_request')
        for value in variables.values():
            if not isinstance(value, str) or len(value) > INVITE_TEXT or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
                raise AuthError('invalid_request')
            if re.search(r'://|www\.|@|[<>]', value, re.IGNORECASE):
                raise AuthError('invalid_request')
        templates.product_action_url(self, template, invite_url)
        with self.engine.begin() as c:
            allowed = self.rate(c, 'invite', uid, 20, 86400)
            allowed = self.rate(c, 'invite-to', email, 3, 86400) and allowed
            allowed = self.rate(c, 'invite-ip', ip or '-', 60, 86400) and allowed
        if not allowed:
            raise AuthError('too_many_attempts', 429)
        key = digest('invite' + uid + email + invite_url)
        with self.engine.begin() as c:
            if self.queued(c, key):
                return dict(ok=True, queued=False)
            inviter = self.user(c, uid)
            if not inviter or inviter['status'] != 'active':
                raise AuthError('account_unavailable', 403)
            payload = dict(variables, action_url=invite_url, inviter_name=inviter['display_name'])
            self.enqueue(c, uid, email, key_name, payload, key)
        return dict(ok=True, queued=True)

    # ---- users ------------------------------------------------------------------------------------------------

    def create_user(self, c, email, name):
        uid = str(uuid.uuid4())
        self.execute(c, f"INSERT INTO app_users({self.user_key},email,display_name,status) VALUES(:uid,:email,:name,'active')",
                     uid=uid, email=email, name=str(name or self.product.display_name())[:120])
        return uid

    def event(self, c, uid, kind, provider=None):
        self.execute(c, 'INSERT INTO auth_security_events(user_id,event_type,provider,created_at) VALUES(:u,:k,:p,:t)',
                     u=uid, k=kind, p=provider, t=self.now())

    def revoke_sessions(self, c, uid):
        self.execute(c, 'UPDATE auth_sessions SET revoked_at=:n WHERE user_id=:u AND revoked_at IS NULL', n=self.now(), u=uid)

    # ---- email and password -----------------------------------------------------------------------------------

    def register(self, email, password, name, ip):
        email = self.email(email)
        self.throttle('register', ip, email)
        password_hash = PH.hash(self.password(password))
        with self.engine.begin() as c:
            address = self.one(c, 'SELECT user_id,verified_at FROM auth_email_addresses WHERE email=:e', e=email)
            if address and address['verified_at'] is None and not self._live_verify_link(c, address['user_id'], email):
                # an old claim nobody confirmed in time never blocks a new registration
                self.lock_user(c, address['user_id'])
                self._drop_unverified(c, address['user_id'], email)
                address = None
            if not address and not self._legacy_owners(c, email):
                uid = self.create_user(c, email, name)
                self.execute(c, "INSERT INTO auth_email_addresses(user_id,email,verification_source) VALUES(:u,:e,'email')",
                             u=uid, e=email)
                self.execute(c, 'INSERT INTO auth_passwords(user_id,password_hash,changed_at) VALUES(:u,:h,:n)',
                             u=uid, h=password_hash, n=self.now())
                self.action(c, uid, email, 'verify')
                self.event(c, uid, 'registered', 'email')
        # the same answer whether or not the address was already in use
        return {'message': 'If registration is available, check your email to continue.'}

    def request_email(self, email, purpose, ip):
        email = self.email(email)
        self.throttle(purpose, ip, email)
        with self.engine.begin() as c:
            row = self.one(c, '''SELECT e.*,p.user_id AS password_user FROM auth_email_addresses e
                JOIN auth_passwords p ON p.user_id=e.user_id WHERE e.email=:e''', e=email)
            if row and ((purpose == 'verify' and row['verified_at'] is None)
                        or (purpose == 'reset' and row['verified_at'] is not None)):
                self.lock_user(c, row['user_id'])
                self.action(c, row['user_id'], email, purpose)
        return {'message': 'If eligible, you will receive an email.'}

    def consume(self, token, purpose, password=None, device=None):
        """Use an emailed link. A reset revokes every session and answers with a fresh one."""
        if purpose not in ACTIONS or not isinstance(token, str) or not 20 <= len(token) <= 200:
            raise AuthError('invalid_or_expired_link')
        new_hash = PH.hash(self.password(password)) if purpose == 'reset' else None
        with self.engine.begin() as c:
            row = self.one(c, 'SELECT * FROM auth_actions WHERE token_hash=:h' + self.for_update(c), h=digest(token))
            if not row or row['purpose'] != purpose or row['consumed_at'] is not None or row['expires_at'] <= self.now():
                raise AuthError('invalid_or_expired_link')
            uid = row['user_id']
            self.lock_user(c, uid)
            user = self.user(c, uid)
            if not user or user['status'] != 'active':
                raise AuthError('account_unavailable', 403)
            self.execute(c, 'UPDATE auth_actions SET consumed_at=:n,pending_password_hash=NULL WHERE token_hash=:h',
                         n=self.now(), h=digest(token))
            if purpose == 'verify':
                self._verified(c, uid, row)
                self.event(c, uid, 'email_verified', 'email')
                return {'ok': True}
            if purpose == 'cancel-deletion':
                self._cancel_deletion(c, uid)
                return {'ok': True}
            self.execute(c, 'UPDATE auth_passwords SET password_hash=:h,changed_at=:n WHERE user_id=:u',
                         h=new_hash, n=self.now(), u=uid)
            self.revoke_sessions(c, uid)
            self.enqueue(c, uid, row['email'], 'password-changed', {}, 'password:' + digest(token))
            self.event(c, uid, 'password_changed', 'email')
            if device is None:
                # the web action page: no session nobody would use
                return {'ok': True}
            return {'ok': True, **self.issue(c, uid, device, 'email')}

    def _verified(self, c, uid, row):
        email = row['email']
        if row.get('pending_password_hash'):
            # email sign-in added to an account: the address is stored only now that its owner confirmed it
            if self.one(c, 'SELECT user_id FROM auth_passwords WHERE user_id=:u', u=uid):
                raise AuthError('password_already_exists', 409)
            owner = self._address_free_for(c, uid, email)
            if owner and owner['user_id'] != uid:
                self.lock_user(c, owner['user_id'])
                self._drop_unverified(c, owner['user_id'], email)
                owner = None
            if owner:
                self.execute(c, 'UPDATE auth_email_addresses SET verified_at=:n,confirmed_at=:n WHERE user_id=:u AND email=:e',
                             n=self.now(), u=uid, e=email)
            else:
                self.execute(c, "INSERT INTO auth_email_addresses(user_id,email,verified_at,confirmed_at,verification_source) "
                                "VALUES(:u,:e,:n,:n,'email')", u=uid, e=email, n=self.now())
            self.execute(c, 'INSERT INTO auth_passwords(user_id,password_hash,changed_at) VALUES(:u,:h,:n)',
                         u=uid, h=row['pending_password_hash'], n=self.now())
            self.event(c, uid, 'provider_linked', 'email')
            self.notify_identity_linked(c, uid, 'email', uid)
            return
        changed = self.execute(c, 'UPDATE auth_email_addresses SET verified_at=:n,confirmed_at=:n WHERE user_id=:u AND email=:e',
                               n=self.now(), u=uid, e=email).rowcount
        if not changed:
            raise AuthError('invalid_or_expired_link')
        if not self.queued(c, 'welcome:' + uid):
            self.enqueue(c, uid, email, 'welcome', {}, 'welcome:' + uid)

    def check_password(self, c, uid, password):
        """Verify the current password with the same timing whether or not one exists; rehash outdated hashes."""
        row = self.one(c, 'SELECT password_hash FROM auth_passwords WHERE user_id=:u', u=uid)
        if not isinstance(password, str) or len(password) > 128:
            password = ''
        try:
            PH.verify(row['password_hash'] if row else DUMMY_HASH, password)
        except (VerificationError, InvalidHashError):
            return False
        if not row:
            return False
        self._rehash(c, uid, row['password_hash'], password)
        return True

    def _rehash(self, c, uid, current, password):
        if PH.check_needs_rehash(current):
            self.execute(c, 'UPDATE auth_passwords SET password_hash=:h WHERE user_id=:u', h=PH.hash(password), u=uid)

    def login(self, email, password, device, ip):
        email = self.email(email)
        self.throttle('login', ip, email)
        if not isinstance(password, str) or len(password) > 128:
            raise AuthError('invalid_credentials', 401)
        with self.engine.begin() as c:
            row = self.one(c, '''SELECT p.*,e.verified_at FROM auth_passwords p
              JOIN auth_email_addresses e ON e.user_id=p.user_id WHERE e.email=:e''', e=email)
            try:
                PH.verify(row['password_hash'] if row else DUMMY_HASH, password)
            except (VerificationError, InvalidHashError):
                raise AuthError('invalid_credentials', 401) from None
            if not row:
                raise AuthError('invalid_credentials', 401)
            if row['verified_at'] is None:
                raise AuthError('email_not_verified', 403)
            self.lock_user(c, row['user_id'])
            self._rehash(c, row['user_id'], row['password_hash'], password)
            return self.issue(c, row['user_id'], device, 'email')

    def change_password(self, uid, current, new, device, ip):
        """Change a known password: every session ends, the caller gets a fresh one."""
        self.throttle('password-change', ip, uid)
        new_hash = PH.hash(self.password(new))
        with self.engine.begin() as c:
            self.lock_user(c, uid)
            if not self.one(c, 'SELECT user_id FROM auth_passwords WHERE user_id=:u', u=uid):
                raise AuthError('no_password', 409)
            if not self.check_password(c, uid, current):
                raise AuthError('invalid_credentials', 401)
            self.execute(c, 'UPDATE auth_passwords SET password_hash=:h,changed_at=:n WHERE user_id=:u',
                         h=new_hash, n=self.now(), u=uid)
            self.revoke_sessions(c, uid)
            self.notice(c, uid, 'password-changed', {}, 'password:' + uid + ':' + secrets.token_hex(8))
            self.event(c, uid, 'password_changed', 'email')
            return self.issue(c, uid, device, 'email')

    # ---- sessions ---------------------------------------------------------------------------------------------

    def issue(self, c, uid, device, provider, family=None, device_id=None):
        """A 10-minute access token and a rotating refresh token. family=None means a real sign-in."""
        user = self.user(c, uid)
        if not user or user['status'] != 'active':
            raise AuthError('account_unavailable', 403)
        label = device
        if family is None:
            logged_at = stamp(self.now())
            self.execute(c, f'UPDATE app_users SET last_login_at=:t,last_login_provider=:p WHERE {self.user_key}=:u',
                         t=logged_at, p=provider, u=uid)
            if provider in PROVIDERS:
                self.execute(c, 'UPDATE auth_identities SET last_login_at=:t WHERE user_id=:u AND provider=:p',
                             t=logged_at, u=uid, p=provider)
            device_id, label = self.record_device(c, uid, device, alert=True)
        token = secrets.token_urlsafe(48)
        sid = str(uuid.uuid4())
        self.execute(c, '''INSERT INTO auth_sessions(id,user_id,token_hash,family_id,device_label,provider,expires_at,
            created_at,device_id) VALUES(:id,:u,:h,:f,:d,:p,:x,:n,:di)''', id=sid, u=uid, h=digest(token),
                     f=family or sid, d=str(label or 'Mobile')[:120], p=provider, x=self.now() + REFRESH_SECONDS,
                     n=self.now(), di=device_id)
        claims = {'sub': uid, 'sid': sid, 'typ': 'access', 'iss': self.issuer, 'aud': self.audience,
                  'iat': self.now(), 'exp': self.now() + ACCESS_SECONDS}
        if self.hooks.extra_claims:
            extra = self.hooks.extra_claims(self, c, uid) or {}
            if set(extra) & RESERVED_CLAIMS:
                raise ConfigError('extra_claims may not replace standard claims')
            claims.update(extra)
        self.event(c, uid, 'session_issued', provider)
        result = {'access_token': jwt.encode(claims, self.secret, algorithm='HS256', headers={'typ': 'JWT'}),
                  'refresh_token': token, 'expires_in': ACCESS_SECONDS, 'user': user, 'provider': provider}
        requested = self.deletion_requested_at(c, uid)
        if requested:
            # signing in during the grace period: the app offers to cancel the deletion
            result['account_deletion'] = self.deletion(requested)
        return result

    def refresh(self, token, device=None):
        replay = False
        with self.engine.begin() as c:
            # lock the user first so two refreshes at once cannot both create a descendant
            row = self.one(c, 'SELECT user_id FROM auth_sessions WHERE token_hash=:h', h=digest(token))
            if not row:
                raise AuthError('invalid_session', 401)
            self.lock_user(c, row['user_id'])
            row = self.one(c, 'SELECT * FROM auth_sessions WHERE token_hash=:h' + self.for_update(c), h=digest(token))
            if row['consumed_at'] is not None:
                self.execute(c, 'UPDATE auth_sessions SET revoked_at=:n WHERE family_id=:f', n=self.now(), f=row['family_id'])
                replay = True
            elif row['revoked_at'] is not None or row['expires_at'] <= self.now():
                raise AuthError('invalid_session', 401)
            else:
                device_id = row['device_id']
                if device_id:
                    # a session bound to a device refreshes only from that device; a token without it is refused
                    # before anything is written
                    if self.device_id_for(row['user_id'], device) != device_id:
                        raise AuthError('device_mismatch', 401)
                elif device is not None:
                    device_id, _ = self.record_device(c, row['user_id'], device)
                self.execute(c, 'UPDATE auth_sessions SET consumed_at=:n WHERE id=:s', n=self.now(), s=row['id'])
                if device_id:
                    self.execute(c, 'UPDATE user_devices SET last_seen_at=:t WHERE id=:d AND user_id=:u',
                                 t=stamp(self.now()), d=device_id, u=row['user_id'])
                result = self.issue(c, row['user_id'], row['device_label'], row['provider'], row['family_id'], device_id)
        if replay:
            raise AuthError('session_reuse_detected', 401)
        return result

    def session_claims(self, token):
        """Check an access token: exact header, signature, issuer, audience, expiry, then the live session."""
        try:
            if not isinstance(token, str) or jwt.get_unverified_header(token) != JWT_HEADER:
                raise AuthError('invalid_session', 401)
            claims = jwt.decode(token, self.secret, algorithms=['HS256'], issuer=self.issuer, audience=self.audience,
                                options={'require': ['sub', 'sid', 'exp', 'iat', 'iss', 'aud', 'typ']})
        except jwt.PyJWTError:
            raise AuthError('invalid_session', 401) from None
        if claims['typ'] != 'access':
            raise AuthError('invalid_session', 401)
        with self.engine.connect() as c:
            row = self.one(c, 'SELECT revoked_at,expires_at FROM auth_sessions WHERE id=:s AND user_id=:u',
                           s=claims['sid'], u=claims['sub'])
            user = self.user(c, claims['sub'])
            if not row or row['revoked_at'] is not None or row['expires_at'] <= self.now() or not user \
                    or user['status'] != 'active':
                raise AuthError('invalid_session', 401)
        return user, claims

    def authenticate(self, token):
        return self.session_claims(token)[0]

    def logout(self, uid, token, all_devices=False):
        """End one session family (or all); the phone's push token for it goes too."""
        with self.engine.begin() as c:
            if all_devices:
                self.execute(c, 'UPDATE auth_sessions SET revoked_at=:n WHERE user_id=:u', n=self.now(), u=uid)
                self.forget_push(c, uid)
                return
            row = self.one(c, 'SELECT family_id,device_id FROM auth_sessions WHERE user_id=:u AND token_hash=:h',
                           u=uid, h=digest(token))
            if row:
                self.execute(c, 'UPDATE auth_sessions SET revoked_at=:n WHERE family_id=:f', n=self.now(), f=row['family_id'])
                self.forget_push(c, uid, families=[row['family_id']], device_id=row['device_id'])

    def forget_push(self, c, uid, families=None, device_id=None):
        """Delete push tokens that belong to ended sessions. families=None: every token of the person. Tokens
        registered before 0.1.1 (no session, no device) cannot be placed, so they go at every logout or revoke;
        the app registers its token again at its next start."""
        if not self.product.uses_notifications:
            return
        if families is None and device_id is None:
            self.execute(c, 'DELETE FROM notification_devices WHERE user_id=:u', u=uid)
            return
        self.execute(c, 'DELETE FROM notification_devices WHERE user_id=:u AND session_family IS NULL AND device_id IS NULL',
                     u=uid)
        if device_id:
            self.execute(c, 'DELETE FROM notification_devices WHERE user_id=:u AND device_id=:d', u=uid, d=device_id)
        for family in families or []:
            self.execute(c, 'DELETE FROM notification_devices WHERE user_id=:u AND session_family=:f', u=uid, f=family)

    # ---- Google and Apple -------------------------------------------------------------------------------------

    def challenge(self, ip):
        self.throttle('challenge', ip)
        nonce = secrets.token_urlsafe(32)
        with self.engine.begin() as c:
            self.execute(c, 'INSERT INTO auth_challenges(nonce_hash,expires_at) VALUES(:h,:e)', h=digest(nonce), e=self.now() + 300)
        return {'nonce': nonce, 'expires_in': 300}

    def verify_provider(self, provider, token, nonce):
        if provider not in PROVIDERS:
            raise AuthError('unknown_provider')
        clients = self.config.get(provider + '_client_ids', [])
        if not clients:
            raise AuthError(provider + '_not_configured', 503)
        try:
            key = self.jwks[provider].get_signing_key_from_jwt(token)
            claims = jwt.decode(token, key.key, algorithms=['RS256'], audience=clients, issuer=PROVIDERS[provider],
                                options={'require': ['sub', 'iss', 'aud', 'iat', 'exp']})
            if provider == 'apple' and (not nonce or claims.get('nonce') != digest(nonce)):
                raise AuthError('invalid_provider_token', 401)
            return claims
        except AuthError:
            raise
        except Exception:
            raise AuthError('invalid_provider_token', 401) from None

    def provider_claims(self, provider, token, nonce):
        """Verified claims plus the provider-verified email (or None). Google needs a verified email."""
        if provider not in PROVIDERS or not isinstance(token, str) or len(token) > 16384:
            raise AuthError('invalid_provider_token', 401)
        claims = self.verifier(provider, token, nonce)
        subject = claims.get('sub')
        if not isinstance(subject, str) or not 1 <= len(subject) <= 255:
            raise AuthError('invalid_provider_token', 401)
        verified = claims.get('email_verified') is True or claims.get('email_verified') == 'true'
        if provider == 'google' and not verified:
            raise AuthError('invalid_provider_token', 401)
        email = self.email(claims['email']) if claims.get('email') and verified else None
        return claims, subject, verified, email

    def use_nonce(self, c, nonce):
        changed = self.execute(c, 'UPDATE auth_challenges SET consumed_at=:n WHERE nonce_hash=:h AND consumed_at IS NULL '
                                  'AND expires_at>:n', n=self.now(), h=digest(nonce or '')).rowcount
        if changed != 1:
            raise AuthError('invalid_nonce', 401)

    def _unproven(self, c, uid):
        """An account nobody ever proved: no verified address and no Google/Apple identity."""
        return (self.one(c, 'SELECT user_id FROM auth_email_addresses WHERE user_id=:u AND verified_at IS NOT NULL', u=uid) is None
                and self.one(c, 'SELECT user_id FROM auth_identities WHERE user_id=:u', u=uid) is None)

    def _claim_unproven(self, c, uid):
        """The provider-verified owner of the address takes the account; the password set by whoever registered it
        goes, with its pending links and sessions."""
        self.execute(c, 'DELETE FROM auth_passwords WHERE user_id=:u', u=uid)
        self.execute(c, 'UPDATE auth_actions SET consumed_at=:n,pending_password_hash=NULL WHERE user_id=:u '
                        'AND consumed_at IS NULL', n=self.now(), u=uid)
        self.revoke_sessions(c, uid)
        self.event(c, uid, 'unverified_password_removed', 'email')

    def _live_verify_link(self, c, uid, email):
        return self.one(c, "SELECT token_hash FROM auth_actions WHERE user_id=:u AND email=:e AND purpose='verify' "
                           "AND consumed_at IS NULL AND expires_at>:n", u=uid, e=email, n=self.now()) is not None

    def _drop_unverified(self, c, uid, email):
        """Release an address someone claimed but never confirmed: the row and its pending links go; an account
        nobody ever proved also loses its password and that address on the account."""
        self.execute(c, 'DELETE FROM auth_email_addresses WHERE user_id=:u AND email=:e AND verified_at IS NULL', u=uid, e=email)
        self.execute(c, 'UPDATE auth_actions SET consumed_at=:n,pending_password_hash=NULL WHERE user_id=:u AND email=:e '
                        'AND consumed_at IS NULL', n=self.now(), u=uid, e=email)
        if self._unproven(c, uid):
            self.execute(c, 'DELETE FROM auth_passwords WHERE user_id=:u', u=uid)
            self.revoke_sessions(c, uid)
        self.execute(c, f'UPDATE app_users SET email=NULL WHERE {self.user_key}=:u AND LOWER(email)=:e', u=uid, e=email)
        self.event(c, uid, 'unverified_address_released', 'email')

    def expire_unverified_addresses(self):
        """For the app's worker (purge_deleted_accounts calls it): addresses whose confirmation link is used up or
        expired are released, so nobody can hold someone else's address; accounts left with no way in are erased."""
        with self.engine.connect() as c:
            stale = [dict(r) for r in self.execute(
                c, "SELECT a.user_id,a.email FROM auth_email_addresses a WHERE a.verified_at IS NULL AND NOT EXISTS ("
                   "SELECT 1 FROM auth_actions x WHERE x.user_id=a.user_id AND x.email=a.email AND x.purpose='verify' "
                   "AND x.consumed_at IS NULL AND x.expires_at>:n)", n=self.now()).mappings()]
        erased = 0
        for row in stale:
            with self.engine.begin() as c:
                self.lock_user(c, row['user_id'])
                if self._live_verify_link(c, row['user_id'], row['email']):
                    continue
                self._drop_unverified(c, row['user_id'], row['email'])
                left = self.one(c, 'SELECT COUNT(*) AS n FROM auth_email_addresses WHERE user_id=:u', u=row['user_id'])['n']
                if not left and self._unproven(c, row['user_id']) and \
                        not self.one(c, 'SELECT user_id FROM auth_passwords WHERE user_id=:u', u=row['user_id']):
                    self._erase(c, row['user_id'])
                    erased += 1
        return dict(released=len(stale), erased=erased)

    # ---- re-authentication ------------------------------------------------------------------------------------

    def verify_proof(self, proof):
        """Check a re-authentication proof before the transaction: {'password': ...} or
        {'provider': 'google'|'apple', 'id_token': ..., 'nonce': ...} with a token issued in the last 10 minutes."""
        if not isinstance(proof, dict):
            raise AuthError('reauthentication_required')
        if proof.get('password') is not None:
            return ('password', proof['password'])
        provider = proof.get('provider')
        if provider not in PROVIDERS:
            raise AuthError('reauthentication_required')
        claims, subject, _verified, _email = self.provider_claims(provider, proof.get('id_token'), proof.get('nonce'))
        issued = claims.get('iat')
        if not isinstance(issued, (int, float)) or not -60 <= self.now() - issued <= FRESH_PROVIDER_TOKEN:
            raise AuthError('reauthentication_required', 401)
        return ('provider', provider, subject, proof.get('nonce'))

    def check_proof(self, c, uid, checked):
        """Inside the transaction: the proof belongs to this account."""
        if checked[0] == 'password':
            if not self.check_password(c, uid, checked[1]):
                raise AuthError('invalid_credentials', 401)
            return
        _kind, provider, subject, nonce = checked
        if provider == 'apple':
            self.use_nonce(c, nonce)
        if not self.one(c, 'SELECT user_id FROM auth_identities WHERE user_id=:u AND provider=:p AND subject=:s',
                        u=uid, p=provider, s=subject):
            raise AuthError('reauthentication_required', 401)

    # ---- Google and Apple sign-in / link ----------------------------------------------------------------------

    def social(self, provider, token, nonce, device, ip, link_user=None, proof=None):
        """Sign in (or register, or link with link_user) with Google or Apple. Linking needs a re-authentication
        proof of the account. Never links by matching an email, except that a provider-verified owner takes over an
        account whose address nobody ever confirmed."""
        self.throttle('social', ip)
        checked = self.verify_proof(proof) if link_user else None
        claims, subject, verified, email = self.provider_claims(provider, token, nonce)
        with self.engine.begin() as c:
            if link_user:
                self.lock_user(c, link_user)
                self.check_proof(c, link_user, checked)
            if provider == 'apple':
                self.use_nonce(c, nonce)
            row = self.one(c, 'SELECT user_id FROM auth_identities WHERE provider=:p AND subject=:s', p=provider, s=subject)
            new_identity = row is None
            if row and link_user and row['user_id'] != link_user:
                raise AuthError('identity_already_linked', 409)
            if row:
                uid = row['user_id']
                self.lock_user(c, uid)
                if email:
                    address = self.one(c, 'SELECT user_id,verified_at FROM auth_email_addresses WHERE email=:e', e=email)
                    if address and address['user_id'] != uid:
                        if address['verified_at'] is not None:
                            raise AuthError('identity_already_linked', 409)
                        self._drop_unverified(c, address['user_id'], email)
                        address = None
                    if not address:
                        self.execute(c, 'INSERT INTO auth_email_addresses(user_id,email,verified_at,verification_source) '
                                        'VALUES(:u,:e,:n,:p)', u=uid, e=email, n=self.now(), p=provider)
            else:
                uid = self._new_identity_owner(c, provider, claims, email, link_user)
                columns, values = ('id,', ':id,') if self.product.identities_have_id else ('', '')
                self.execute(c, f'INSERT INTO auth_identities({columns}provider,subject,user_id,email,created_at) '
                                f'VALUES({values}:p,:s,:u,:e,:t)', id=str(uuid.uuid4()), p=provider, s=subject, u=uid,
                             e=email, t=stamp(self.now()))
                if email and not self.one(c, 'SELECT user_id FROM auth_email_addresses WHERE email=:e', e=email):
                    self.execute(c, 'INSERT INTO auth_email_addresses(user_id,email,verified_at,verification_source) '
                                    'VALUES(:u,:e,:n,:p)', u=uid, e=email, n=self.now(), p=provider)
                    if not link_user:
                        self.enqueue(c, uid, email, 'welcome', {}, 'welcome:' + uid)
            if email:
                self.execute(c, 'UPDATE auth_email_addresses SET verification_source=CASE WHEN verified_at IS NULL THEN :p '
                                'ELSE verification_source END,verified_at=COALESCE(verified_at,:n) WHERE user_id=:u AND email=:e',
                             p=provider, n=self.now(), u=uid, e=email)
            self.execute(c, 'UPDATE auth_identities SET email=COALESCE(:e,email),email_verified=CASE WHEN :e IS NULL '
                            'THEN email_verified ELSE :v END WHERE user_id=:u AND provider=:p AND subject=:s',
                         e=email, v=verified, u=uid, p=provider, s=subject)
            if self.hooks.after_social_sign_in:
                self.hooks.after_social_sign_in(self, c, uid, provider, claims, email)
            if link_user:
                if new_identity:
                    self.event(c, uid, 'provider_linked', provider)
                    self.notify_identity_linked(c, uid, provider, subject)
                return {'ok': True}
            return self.issue(c, uid, device, provider)

    def _legacy_owners(self, c, email):
        return [r['id'] for r in self.execute(c, f'SELECT {self.user_key} AS id FROM app_users WHERE LOWER(email)=:e',
                                              e=email).mappings()] if email else []

    def _new_identity_owner(self, c, provider, claims, email, link_user):
        """Which account a not-yet-known Google/Apple identity belongs to."""
        owner = self.one(c, 'SELECT user_id,verified_at FROM auth_email_addresses WHERE email=:e', e=email) if email else None
        if owner and owner['verified_at'] is None and owner['user_id'] != link_user:
            if not link_user and set(self._legacy_owners(c, email)) <= {owner['user_id']} \
                    and self._unproven(c, owner['user_id']):
                self.lock_user(c, owner['user_id'])
                self._claim_unproven(c, owner['user_id'])
                if not self.queued(c, 'welcome:' + owner['user_id']):
                    self.enqueue(c, owner['user_id'], email, 'welcome', {}, 'welcome:' + owner['user_id'])
                return owner['user_id']
            # an unconfirmed claim of a proven account never blocks the provider-verified owner
            self.lock_user(c, owner['user_id'])
            self._drop_unverified(c, owner['user_id'], email)
            owner = None
        legacy = self._legacy_owners(c, email)
        if link_user:
            linked = self.user(c, link_user)
            if not linked or linked['status'] != 'active':
                raise AuthError('account_unavailable', 403)
            if (owner and owner['user_id'] != link_user) or (legacy and linked['email'] != email):
                raise AuthError('identity_already_linked', 409)
            return link_user
        if legacy or owner:
            raise AuthError('sign_in_to_existing_account_to_link', 409)
        uid = self.create_user(c, email, claims.get('name'))
        self.event(c, uid, 'registered', provider)
        return uid

    # ---- devices ----------------------------------------------------------------------------------------------

    @staticmethod
    def _installation(device):
        try:
            return str(uuid.UUID(device.get('id', '')))
        except (ValueError, TypeError, AttributeError):
            raise AuthError('invalid_device') from None

    def device_id_for(self, uid, device):
        """The stored id a device description maps to (None for a missing or legacy text device)."""
        if not isinstance(device, dict):
            return None
        return str(uuid.uuid5(uuid.NAMESPACE_URL, uid + ':' + self._installation(device)))

    def record_device(self, c, uid, device, alert=False):
        """Store the phone/computer a session runs on. Returns (device_id, name). With alert, a device that is new
        for an account that already had one gets a sign-in alert email."""
        if not isinstance(device, dict):
            return None, str(device or 'Legacy mobile')[:120]
        installation = self._installation(device)
        platform = device.get('platform')
        if platform not in PLATFORMS:
            raise AuthError('invalid_device')

        def field(key, limit):
            value = device.get(key, '')
            if not isinstance(value, str) or len(value) > limit:
                raise AuthError('invalid_device')
            return value

        name = field('name', 120) or platform
        model, version = field('model', 120), field('app_version', 40)
        did = self.device_id_for(uid, device)
        params = dict(d=did, u=uid, i=installation, p=platform, n=name, m=model, v=version, t=stamp(self.now()))
        if self.one(c, 'SELECT id FROM user_devices WHERE id=:d', d=did):
            self.execute(c, 'UPDATE user_devices SET platform=:p,name=:n,model=:m,app_version=:v,last_seen_at=:t,'
                            'revoked_at=NULL WHERE id=:d AND user_id=:u', **params)
        else:
            known = self.one(c, 'SELECT COUNT(*) AS n FROM user_devices WHERE user_id=:u', u=uid)['n']
            self.execute(c, 'INSERT INTO user_devices(id,user_id,installation_id,platform,name,model,app_version,last_seen_at) '
                            'VALUES(:d,:u,:i,:p,:n,:m,:v,:t)', **params)
            if alert and known:
                # signed_in_at: ISO UTC; the email shows it in words when the Brand has friendly_values
                moment = datetime.fromtimestamp(self.now(), timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
                self.notice(c, uid, 'new-device', {'device_name': name, 'device_platform': platform,
                                                   'signed_in_at': moment}, 'new-device:' + did)
        return did, name

    def devices(self, uid, current_sid=None):
        """The account's devices with a live session, newest first; `current` marks the asking one."""
        with self.engine.connect() as c:
            current = self.one(c, 'SELECT device_id FROM auth_sessions WHERE id=:s AND user_id=:u', s=current_sid or '', u=uid)
            rows = self.execute(c, 'SELECT id,platform,name,model,app_version,created_at,last_seen_at FROM user_devices '
                                   'WHERE user_id=:u AND revoked_at IS NULL ORDER BY last_seen_at DESC, id', u=uid).mappings().all()
            result = []
            for row in rows:
                live = self.one(c, 'SELECT COUNT(*) AS n FROM auth_sessions WHERE user_id=:u AND device_id=:d AND '
                                   'revoked_at IS NULL AND consumed_at IS NULL AND expires_at>:n',
                                u=uid, d=row['id'], n=self.now())['n']
                result.append(dict(id=row['id'], platform=row['platform'], name=row['name'], model=row['model'],
                                   app_version=row['app_version'], last_seen_at=_iso(row['last_seen_at']),
                                   signed_in=bool(live), current=bool(current and current['device_id'] == row['id'])))
            legacy = self.one(c, 'SELECT COUNT(*) AS n FROM auth_sessions WHERE user_id=:u AND device_id IS NULL AND '
                                 'revoked_at IS NULL AND consumed_at IS NULL AND expires_at>:n', u=uid, n=self.now())['n']
        return dict(devices=result, other_sessions=int(legacy))

    def revoke_device(self, uid, device_id):
        """Sign one device out: its sessions end and its push tokens go."""
        if not isinstance(device_id, str) or len(device_id) > 36:
            raise AuthError('device_not_found', 404)
        with self.engine.begin() as c:
            self.lock_user(c, uid)
            if not self.one(c, 'SELECT id FROM user_devices WHERE id=:d AND user_id=:u', d=device_id, u=uid):
                raise AuthError('device_not_found', 404)
            families = [r['family_id'] for r in self.execute(
                c, 'SELECT DISTINCT family_id FROM auth_sessions WHERE user_id=:u AND device_id=:d', u=uid, d=device_id).mappings()]
            self.execute(c, 'UPDATE user_devices SET revoked_at=:t WHERE id=:d AND user_id=:u',
                         t=stamp(self.now()), d=device_id, u=uid)
            self.execute(c, 'UPDATE auth_sessions SET revoked_at=:n WHERE user_id=:u AND device_id=:d AND revoked_at IS NULL',
                         n=self.now(), u=uid, d=device_id)
            self.forget_push(c, uid, families=families, device_id=device_id)
            for hook in self.device_revoked_hooks:
                hook(c, uid, device_id)
            self.event(c, uid, 'device_revoked')
        return dict(ok=True)

    # ---- linking and unlinking --------------------------------------------------------------------------------

    def link_email(self, uid, email, password, ip, proof=None):
        """Add email + password to a signed-in account. Needs a re-authentication proof. Nothing about the address
        is stored on the account until the link in the email is used (it waits in auth_actions only)."""
        email = self.email(email)
        self.throttle('link-email', ip, email)
        checked = self.verify_proof(proof)
        hashed = PH.hash(self.password(password))
        with self.engine.begin() as c:
            self.lock_user(c, uid)
            self.check_proof(c, uid, checked)
            if self.one(c, 'SELECT user_id FROM auth_passwords WHERE user_id=:u', u=uid):
                raise AuthError('password_already_exists', 409)
            self._address_free_for(c, uid, email)
            self.action(c, uid, email, 'verify')
            self.execute(c, "UPDATE auth_actions SET pending_password_hash=:h WHERE user_id=:u AND purpose='verify' "
                            "AND consumed_at IS NULL", h=hashed, u=uid)
        return {'message': 'Check your email to connect email sign-in.'}

    def _address_free_for(self, c, uid, email):
        """Refuse an address another account has confirmed (or holds as its legacy account email). Another account's
        unconfirmed claim does not count."""
        owner = self.one(c, 'SELECT user_id,verified_at FROM auth_email_addresses WHERE email=:e', e=email)
        if owner and owner['user_id'] != uid and owner['verified_at'] is not None:
            raise AuthError('identity_already_linked', 409)
        pending = owner['user_id'] if owner and owner['verified_at'] is None else None
        if any(other not in (uid, pending) for other in self._legacy_owners(c, email)):
            raise AuthError('identity_already_linked', 409)
        return owner

    def methods(self, uid):
        with self.engine.connect() as c:
            providers = [r['provider'] for r in self.execute(
                c, "SELECT DISTINCT provider FROM auth_identities WHERE user_id=:u AND provider IN ('google','apple') "
                   "ORDER BY provider", u=uid).mappings()]
            emails = [dict(email=r['email'], verified=r['verified_at'] is not None) for r in self.execute(
                c, 'SELECT email,verified_at FROM auth_email_addresses WHERE user_id=:u', u=uid).mappings()]
            password = self.one(c, 'SELECT changed_at FROM auth_passwords WHERE user_id=:u', u=uid)
            details = [self._method_detail(c, uid, method, password)
                       for method in providers + (['password'] if password else [])]
        return dict(providers=providers, emails=emails, password_enabled=bool(password), methods=details)

    def _method_detail(self, c, uid, method, password):
        """When a sign-in method was added and last used to sign in (ISO-8601 UTC or None)."""
        provider = 'email' if method == 'password' else method
        if method == 'password':
            address = self.one(c, 'SELECT MIN(COALESCE(confirmed_at,verified_at)) AS t FROM auth_email_addresses '
                                  'WHERE user_id=:u AND verified_at IS NOT NULL', u=uid)
            added = address['t'] if address and address['t'] is not None else password['changed_at']
        else:
            row = self.one(c, 'SELECT MIN(created_at) AS t FROM auth_identities WHERE user_id=:u AND provider=:p',
                           u=uid, p=method)
            added = row['t'] if row else None
        # the first row of a session family is the sign-in; the rest are refreshes
        used = self.one(c, 'SELECT MAX(created_at) AS t FROM auth_sessions WHERE user_id=:u AND provider=:p '
                           'AND id=family_id', u=uid, p=provider)
        return dict(method=method, added_at=_iso(added), last_used_at=_iso(used['t'] if used else None))

    def unlink_method(self, uid, provider, ip, proof=None):
        """Remove Google, Apple or the password; never the last way in. Needs a re-authentication proof; a security
        notice follows."""
        if provider not in ('google', 'apple', 'password'):
            raise AuthError('unknown_provider')
        self.throttle('unlink', ip, uid)
        checked = self.verify_proof(proof)
        with self.engine.begin() as c:
            self.lock_user(c, uid)
            self.check_proof(c, uid, checked)
            linked = {r['provider'] for r in self.execute(
                c, "SELECT provider FROM auth_identities WHERE user_id=:u AND provider IN ('google','apple')", u=uid).mappings()}
            has_password = self.one(c, 'SELECT user_id FROM auth_passwords WHERE user_id=:u', u=uid) is not None
            present = has_password if provider == 'password' else provider in linked
            if not present:
                raise AuthError('method_not_linked', 404)
            if len(linked) + int(has_password) <= 1:
                raise AuthError('last_sign_in_method', 409)
            if provider == 'password':
                self.execute(c, 'DELETE FROM auth_passwords WHERE user_id=:u', u=uid)
            else:
                self.execute(c, 'DELETE FROM auth_identities WHERE user_id=:u AND provider=:p', u=uid, p=provider)
            label = 'email' if provider == 'password' else provider
            self.event(c, uid, 'provider_unlinked', label)
            self.notice(c, uid, 'method-removed', {'provider': label},
                        'method-removed:' + uid + ':' + provider + ':' + str(self.now()))
        return self.methods(uid)

    # ---- account deletion -------------------------------------------------------------------------------------

    def request_deletion(self, uid, ip, password=None, provider=None, id_token=None, nonce=None, proof=None):
        """Ask to delete the account: needs the current password or a fresh Google/Apple token of this account
        (as separate arguments, or as the same proof the sign-in method changes take). Every session ends, push
        stops; a confirmation with a cancel link goes out; the purge runs after 7 days."""
        self.throttle('account-delete', ip, uid)
        if proof is not None:
            provider = proof.get('provider') if isinstance(proof, dict) else None
        elif password is not None:
            proof = {'password': password}
        else:
            proof = {'provider': provider, 'id_token': id_token, 'nonce': nonce}
        checked = self.verify_proof(proof)
        with self.engine.begin() as c:
            self.lock_user(c, uid)
            self.check_proof(c, uid, checked)
            requested = self.deletion_requested_at(c, uid)
            if requested is None:
                requested = self.now()
                self.execute(c, f'UPDATE app_users SET deletion_requested_at=:n WHERE {self.user_key}=:u', n=requested, u=uid)
                self.event(c, uid, 'deletion_requested', provider or 'email')
                contact = self.contact(c, uid)
                if contact and self.config.get('mail_enabled'):
                    purge = datetime.fromtimestamp(requested + DELETION_GRACE, timezone.utc).strftime('%Y-%m-%d')
                    self.action(c, uid, contact, 'cancel-deletion', {'purge_date': purge})
            self.revoke_sessions(c, uid)
            self.forget_push(c, uid)
        return dict(ok=True, requested_at=int(requested), purge_at=int(requested) + DELETION_GRACE)

    def _cancel_deletion(self, c, uid):
        if self.deletion_requested_at(c, uid) is None:
            return False
        self.execute(c, f'UPDATE app_users SET deletion_requested_at=NULL WHERE {self.user_key}=:u', u=uid)
        self.execute(c, "UPDATE auth_actions SET consumed_at=:n WHERE user_id=:u AND purpose='cancel-deletion' "
                        "AND consumed_at IS NULL", n=self.now(), u=uid)
        self.event(c, uid, 'deletion_cancelled')
        return True

    def cancel_deletion(self, uid):
        """The signed-in owner keeps the account."""
        with self.engine.begin() as c:
            self.lock_user(c, uid)
            return dict(ok=True, cancelled=self._cancel_deletion(c, uid))

    def _erase(self, c, uid):
        """Delete every row of one account: the app's own rows first (hook), then notifications, then identity."""
        if self.hooks.delete_user_data:
            self.hooks.delete_user_data(self, c, uid)
        for hook in self.purge_hooks:
            hook(c, uid)
        tables = ('notifications', 'notification_settings', 'notification_devices') if self.product.uses_notifications else ()
        tables += ('auth_sessions', 'user_devices', 'auth_identities', 'auth_email_outbox', 'auth_actions',
                   'auth_passwords', 'auth_email_addresses', 'auth_security_events')
        for table in tables:
            self.execute(c, f'DELETE FROM {table} WHERE user_id=:u', u=uid)
        self.execute(c, f'DELETE FROM app_users WHERE {self.user_key}=:u', u=uid)

    def purge_deleted_accounts(self, limit=100):
        """For the app's worker (e.g. hourly): delete accounts whose 7-day grace has passed, then release stale
        unconfirmed addresses. An account that fails is logged and marked (purge_failed event); the others still
        go. Returns how many accounts were purged."""
        cutoff = self.now() - DELETION_GRACE
        with self.engine.connect() as c:
            due = [r['id'] for r in self.execute(
                c, f'SELECT {self.user_key} AS id FROM app_users WHERE deletion_requested_at IS NOT NULL AND '
                   f'deletion_requested_at<=:t ORDER BY deletion_requested_at LIMIT :l', t=cutoff, l=limit).mappings()]
        purged = 0
        for uid in due:
            try:
                with self.engine.begin() as c:
                    self.lock_user(c, uid)
                    requested = self.deletion_requested_at(c, uid)
                    if requested is None or requested > cutoff:
                        continue
                    self._erase(c, uid)
            except Exception as error:
                log.line(f'[PURGE_FAILED] product={self.name} user={digest(uid)[:12]} error={type(error).__name__}')
                try:
                    with self.engine.begin() as c:
                        self.event(c, uid, 'purge_failed')
                except Exception:
                    pass
                continue
            purged += 1
            log.line(f'[ACCOUNT_PURGED] product={self.name} user={digest(uid)[:12]}')
        try:
            self.expire_unverified_addresses()
        except Exception as error:
            log.line(f'[PURGE_FAILED] product={self.name} step=unverified error={type(error).__name__}')
        return purged


def _iso(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        value = datetime.fromtimestamp(value, timezone.utc)
    elif isinstance(value, str):
        value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')
