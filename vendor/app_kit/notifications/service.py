"""Notifications: an in-app list, push to the person's phones and (for the kinds they choose) email.

Settings live in one table, notification_settings(user_id, kind, scope, push_on, email_on). scope '' is the
person's default for a kind; a non-empty scope (a group id, a character id, ...) overrides it for one object. A
kind's defaults come from its NotificationKind.

The app backend calls notify() for each event; the kit stores it once (dedupe key), pushes it when push is on and
queues an email when email is on. Every push is logged as one line (kind, 8-character token-hash prefix, result,
Firebase HTTP code on refusal), never the token or the text. Tokens a phone no longer has are deleted.
"""
import hashlib
import hmac
import json
import re
import uuid
from urllib.parse import urlencode

from .. import log
from ..identity.errors import AuthError
from .push import PushResult

SCOPE = re.compile(r'[A-Za-z0-9_.:-]{0,64}')


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _plain(value, limit):
    """Text without control characters except line breaks."""
    return re.sub(r'[\x00-\x09\x0b-\x1f\x7f]', ' ', str(value)).strip()[:limit]


class _Fill(dict):
    """format_map helper: a missing payload field renders as an empty string."""

    def __missing__(self, key):
        return ''


class Notifications:
    def __init__(self, identity, sender=None):
        """sender(token, title, body, data) -> PushResult or 'ok'/'gone'/'failed'; an object with .send works too."""
        self.i = identity
        self.kinds = identity.product.notification_kinds
        self.sender = getattr(sender, 'send', sender)

    # ---- kinds, scopes and texts -------------------------------------------------------------------------------

    def _check(self, kind, scope=''):
        if kind not in self.kinds:
            raise AuthError('invalid_kind')
        if not isinstance(scope, str) or not SCOPE.fullmatch(scope) or (scope and not self.kinds[kind].scoped):
            raise AuthError('invalid_scope')
        return self.kinds[kind]

    def clean(self, kind, payload):
        """Only the kind's declared fields (and subject), as bounded plain text."""
        allowed = set(self.kinds[kind].fields) | {'subject'}
        if not isinstance(payload, dict):
            return {}
        return {key: _plain(value, 2000) for key, value in payload.items() if key in allowed and value is not None}

    def language(self, uid, asked=None):
        """The language for one person: the one asked for (when the app speaks it), else the account's own, else
        English."""
        if asked in self.i.product.languages:
            return asked
        with self.i.engine.connect() as c:
            row = self.i.one(c, f'SELECT locale FROM app_users WHERE {self.i.user_key}=:u', u=uid)
        return self.i.product.language(row['locale'] if row else None)

    def texts(self, kind, payload, lang):
        """(title, body) of a kind in a language (English when the kind has no text in that language)."""
        found = self.kinds[kind]
        lang = self.i.product.language(lang)
        if callable(found.texts):
            title, body = found.texts(lang, payload)
        else:
            pair = found.texts.get(lang) or found.texts['en']
            title, body = (part.format_map(_Fill(payload)) for part in pair)
        return str(title)[:120], str(body)[:500]

    # ---- settings ---------------------------------------------------------------------------------------------

    def _rows(self, c, uid):
        rows = self.i.execute(c, 'SELECT kind,scope,push_on,email_on FROM notification_settings WHERE user_id=:u',
                              u=uid).mappings().all()
        return {(r['kind'], r['scope']): (bool(r['push_on']), bool(r['email_on'])) for r in rows}

    def _effective(self, rows, kind, scope=''):
        """((push, email), inherited): the object's own choice, else the default choice, else the kind's default."""
        if (kind, scope) in rows:
            return rows[(kind, scope)], False
        if scope and (kind, '') in rows:
            return rows[(kind, '')], True
        found = self.kinds[kind]
        return (found.push_default, found.email_default), True

    def settings(self, uid, scope='', lang='en'):
        if not isinstance(scope, str) or not SCOPE.fullmatch(scope):
            raise AuthError('invalid_scope')
        with self.i.engine.connect() as c:
            rows = self._rows(c, uid)
        result = []
        for kind, found in self.kinds.items():
            if scope and not found.scoped:
                continue
            (push, email), inherited = self._effective(rows, kind, scope)
            result.append(dict(kind=kind, name=found.label.get(lang) or found.label['en'], push=push, email=email,
                               inherited=inherited))
        return result

    def overview(self, uid, scope='', lang='en'):
        """What a settings screen shows: the choices, where emails go, and what this server can send."""
        settings = self.settings(uid, scope, lang)
        with self.i.engine.connect() as c:
            contact = self.i.contact(c, uid)
        return dict(scope=scope, settings=settings, email_to=contact,
                    email_available=bool(self.i.config.get('mail_enabled')), push_available=self.sender is not None)

    def save_settings(self, uid, data, scope='', lang='en'):
        """{kind: bool} sets push; {kind: {'push': bool, 'email': bool}} either or both; {kind: None} removes a
        per-object choice (scope only), so the default applies again."""
        def valid(value):
            if value is None:
                return bool(scope)
            return isinstance(value, bool) or (isinstance(value, dict) and value and not set(value) - {'push', 'email'}
                                               and all(isinstance(v, bool) for v in value.values()))
        if not isinstance(data, dict) or not data or set(data) - set(self.kinds) or not all(valid(v) for v in data.values()):
            raise AuthError('invalid_settings')
        for kind in data:
            self._check(kind, scope)
        with self.i.engine.begin() as c:
            rows = self._rows(c, uid)
            for kind, value in data.items():
                self.i.execute(c, 'DELETE FROM notification_settings WHERE user_id=:u AND kind=:k AND scope=:s',
                               u=uid, k=kind, s=scope)
                if value is None:
                    continue
                (push, email), _ = self._effective(rows, kind, scope)
                change = {'push': value} if isinstance(value, bool) else value
                self._insert(c, uid, kind, scope, change.get('push', push), change.get('email', email))
        return self.overview(uid, scope, lang)

    def _insert(self, c, uid, kind, scope, push, email):
        self.i.execute(c, 'INSERT INTO notification_settings(user_id,kind,scope,push_on,email_on,updated_at) '
                          'VALUES(:u,:k,:s,:p,:e,:t)', u=uid, k=kind, s=scope, p=int(push), e=int(email), t=self.i.now())

    def set_email(self, uid, kind, scope, enabled):
        self._check(kind, scope)
        with self.i.engine.begin() as c:
            rows = self._rows(c, uid)
            (push, _email), _ = self._effective(rows, kind, scope)
            self.i.execute(c, 'DELETE FROM notification_settings WHERE user_id=:u AND kind=:k AND scope=:s',
                           u=uid, k=kind, s=scope)
            self._insert(c, uid, kind, scope, push, enabled)
        return dict(ok=True)

    # ---- one-click unsubscribe --------------------------------------------------------------------------------

    def unsubscribe_signature(self, uid, kind, scope=''):
        # the same message as the first copies for scope '' so links already sent keep working
        message = 'unsubscribe:' + uid + ':' + kind + (':' + scope if scope else '')
        return hmac.new(self.i.secret.encode(), message.encode(), 'sha256').hexdigest()[:32]

    def unsubscribe_url(self, uid, kind, scope=''):
        params = dict(u=uid, k=kind, s=self.unsubscribe_signature(uid, kind, scope))
        if scope:
            params['c'] = scope
        return self.i.config['public_url'].rstrip('/') + '/unsubscribe?' + urlencode(params)

    def unsubscribe_valid(self, uid, kind, signature, scope=''):
        """True when the signed link is genuine (compared as bytes: any text in the link is safe)."""
        return (all(isinstance(v, str) for v in (uid, kind, signature, scope)) and kind in self.kinds
                and bool(SCOPE.fullmatch(scope)) and not (scope and not self.kinds[kind].scoped)
                and hmac.compare_digest(self.unsubscribe_signature(uid, kind, scope).encode(), signature.encode()))

    def unsubscribe(self, uid, kind, signature, scope=''):
        if not self.unsubscribe_valid(uid, kind, signature, scope):
            raise AuthError('invalid_link')
        return self.set_email(uid, kind, scope, False)

    # ---- phones -----------------------------------------------------------------------------------------------

    def register(self, uid, data, sid=None):
        """A phone's push token belongs to whoever signed in on that phone last. It is tied to the session that
        registered it (sid) and that session's device, so logout, device revoke and deletion remove it."""
        token, platform, locale = data.get('token'), data.get('platform'), data.get('locale', 'en')
        if not isinstance(token, str) or not 20 <= len(token) <= 4096 or platform not in self.i.product.push_platforms:
            raise AuthError('invalid_device')
        device_id = None
        if data.get('installation_id') is not None:
            try:
                device_id = str(uuid.uuid5(uuid.NAMESPACE_URL, uid + ':' + str(uuid.UUID(str(data['installation_id'])))))
            except ValueError:
                raise AuthError('invalid_device') from None
        with self.i.engine.begin() as c:
            family = None
            if sid:
                session = self.i.one(c, 'SELECT family_id,device_id FROM auth_sessions WHERE id=:s AND user_id=:u',
                                     s=sid, u=uid)
                if session:
                    family = session['family_id']
                    device_id = session['device_id'] or device_id
            self.i.execute(c, 'DELETE FROM notification_devices WHERE token_hash=:h', h=token_hash(token))
            self.i.execute(c, 'INSERT INTO notification_devices(token_hash,user_id,platform,locale,token,device_id,'
                              'session_family,created_at,updated_at) VALUES(:h,:u,:p,:l,:t,:d,:f,:n,:n)',
                           h=token_hash(token), u=uid, p=platform, l=self.i.product.language(locale), t=token,
                           d=device_id, f=family, n=self.i.now())
        return dict(status='ok')

    def forget(self, uid, data):
        token = data.get('token')
        if not isinstance(token, str):
            raise AuthError('invalid_device')
        with self.i.engine.begin() as c:
            self.i.execute(c, 'DELETE FROM notification_devices WHERE token_hash=:h AND user_id=:u', h=token_hash(token), u=uid)
        return dict(status='ok')

    # ---- the in-app list --------------------------------------------------------------------------------------

    def listing(self, uid, limit=50, lang='en'):
        with self.i.engine.connect() as c:
            rows = self.i.execute(c, 'SELECT id,kind,scope,title,subject,body,payload_json,created_at,read_at FROM '
                                     'notifications WHERE user_id=:u AND hidden_at IS NULL ORDER BY created_at DESC, id DESC '
                                     'LIMIT :l', u=uid, l=limit).mappings().all()
            unread = self.i.one(c, 'SELECT COUNT(*) AS n FROM notifications WHERE user_id=:u AND read_at IS NULL '
                                   'AND hidden_at IS NULL', u=uid)['n']
        items = []
        for r in rows:
            title, body = r['title'], r['body']
            if r['payload_json'] and r['kind'] in self.kinds and self.kinds[r['kind']].texts:
                title, body = self.texts(r['kind'], json.loads(r['payload_json']), lang)
            items.append(dict(id=r['id'], kind=r['kind'], scope=r['scope'] or '', title=title, subject=r['subject'] or '',
                              body=body, created_at=int(r['created_at']), read=r['read_at'] is not None))
        return dict(unread=int(unread), items=items)

    def mark_read(self, uid, notification_id=None):
        """One notification, or all of them, read."""
        with self.i.engine.begin() as c:
            sql = 'UPDATE notifications SET read_at=:n WHERE user_id=:u AND read_at IS NULL'
            if notification_id is None:
                self.i.execute(c, sql, n=self.i.now(), u=uid)
            else:
                self.i.execute(c, sql + ' AND id=:id', n=self.i.now(), u=uid, id=str(notification_id)[:36])
        return dict(status='ok')

    def read_all(self, uid):
        return self.mark_read(uid)

    def hide(self, uid, notification_id=None):
        """Take one notification (or all) off the list. Kept hidden, so the same event never comes back."""
        with self.i.engine.begin() as c:
            sql = 'UPDATE notifications SET hidden_at=:n WHERE user_id=:u AND hidden_at IS NULL'
            if notification_id is None:
                self.i.execute(c, sql, n=self.i.now(), u=uid)
            else:
                self.i.execute(c, sql + ' AND id=:id', n=self.i.now(), u=uid, id=str(notification_id)[:36])
        return dict(status='ok')

    # ---- sending ----------------------------------------------------------------------------------------------

    def notify(self, uid, kind, payload=None, dedupe=None, scope='', title=None, subject=None, body=None,
               raw_dedupe=False):
        """Store one event for a person, then push and/or email it as they chose. title/body given = the caller's
        own text (not translated); otherwise the kind's texts render the payload.

        The stored dedupe key is "kind:scope:dedupe" (hashed beyond 190 characters). raw_dedupe=True stores the
        caller's key unchanged (at most 190 characters; unique per person across kinds), which is what lists
        written before the kit hold (an app's own computer events): see ADOPTION.md. While an account deletion is pending
        the event is listed but neither pushed nor emailed."""
        found = self._check(kind, scope)
        if not isinstance(uid, str) or not isinstance(dedupe, str) or not 1 <= len(dedupe) <= 190:
            raise AuthError('invalid_request')
        payload = self.clean(kind, payload or {})
        custom = title is not None or body is not None
        if custom:
            if not all(isinstance(v, str) and v.strip() for v in (title, body)):
                raise AuthError('invalid_request')
            title, body = _plain(title, 120), _plain(body, 500)
            subject = _plain(subject, 160) if isinstance(subject, str) else ''
        elif found.texts is None:
            raise AuthError('invalid_request')
        else:
            title, body = self.texts(kind, payload, 'en')
            subject = payload.get('subject', '')[:160]
        if raw_dedupe:
            if len(dedupe) > 190:
                raise AuthError('invalid_request')
            key = dedupe
        else:
            key = kind + ':' + scope + ':' + dedupe
            if len(key) > 190:
                key = kind + ':' + hashlib.sha256((scope + ':' + dedupe).encode()).hexdigest()
        with self.i.engine.begin() as c:
            user = self.i.user(c, uid)
            if not user or user['status'] != 'active':
                return dict(ok=True, stored=False, reason='no_user')
            if self.i.one(c, 'SELECT id FROM notifications WHERE user_id=:u AND dedupe_key=:k', u=uid, k=key):
                return dict(ok=True, stored=False, reason='duplicate')
            nid = str(uuid.uuid4())
            self.i.execute(c, 'INSERT INTO notifications(id,user_id,kind,scope,title,subject,body,payload_json,dedupe_key,'
                              'created_at) VALUES(:id,:u,:k,:s,:t,:sub,:b,:p,:d,:n)', id=nid, u=uid, k=kind, s=scope,
                           t=title, sub=subject or None, b=body, p=None if custom else json.dumps(payload), d=key,
                           n=self.i.now())
            self._trim(c, uid)
            (push, email), _ = self._effective(self._rows(c, uid), kind, scope)
            if self.i.deletion_requested_at(c, uid) is not None:
                push = email = False
            emailed = bool(email) and self._email(c, uid, kind, scope, nid, payload, title, subject, body, custom)
        pushed = 0
        if push and self.sender:
            text = (title, f'{subject}: {body}' if subject else body) if custom else None
            pushed = self._push(uid, kind, scope, payload, text)
        return dict(ok=True, stored=True, id=nid, pushed=pushed, emailed=emailed)

    def _trim(self, c, uid):
        old = self.i.execute(c, 'SELECT id FROM notifications WHERE user_id=:u ORDER BY created_at DESC, id DESC '
                                'LIMIT 1000 OFFSET :keep', u=uid, keep=self.i.product.notifications_keep).mappings().all()
        for row in old:
            self.i.execute(c, 'DELETE FROM notifications WHERE id=:id', id=row['id'])

    def _email(self, c, uid, kind, scope, nid, payload, title, subject, body, custom=False):
        """Queue the email of one notification to the verified contact; False when mail is off or no address. The
        kind's own texts are written in the person's language."""
        if not self.i.config.get('mail_enabled'):
            return False
        contact = self.i.contact(c, uid)
        if not contact:
            return False
        found = self.kinds[kind]
        unsubscribe = self.unsubscribe_url(uid, kind, scope)
        if found.email_template:
            names = self.i.product.mail_templates[found.email_template].variables
            mail = {name: payload[name] for name in names if name in payload}
            mail['unsubscribe_url'] = unsubscribe
            if self.i.product.mail_templates[found.email_template].action is not None and payload.get('action_url'):
                # the button (the template's ActionLink checks it when the email is made)
                mail['action_url'] = payload['action_url']
            template = found.email_template
        else:
            if not custom:
                title, body = self.texts(kind, payload, self.i.locale_for(c, uid))
            mail = dict(kind=kind, title=title, subject=subject, body=body, unsubscribe_url=unsubscribe)
            template = 'notification'
        self.i.enqueue(c, uid, contact, template, mail, 'notification:' + nid)
        return True

    def _devices(self, uid):
        """The person's phones with the language to push in: the account's own when it has one, else the phone's."""
        with self.i.engine.connect() as c:
            rows = self.i.execute(c, 'SELECT token_hash,token,locale FROM notification_devices WHERE user_id=:u',
                                  u=uid).mappings().all()
            account = self.i.one(c, f'SELECT locale FROM app_users WHERE {self.i.user_key}=:u', u=uid)
        chosen = account['locale'] if account and account['locale'] in self.i.product.languages else None
        return [dict(row, locale=chosen or self.i.product.language(row['locale'])) for row in rows]

    def _send(self, kind, device, title, body, data):
        try:
            result = self.sender(device['token'], title, body, data)
        except Exception:
            result = PushResult('failed', None)   # never a reason to lose the event: the list has it
        if not isinstance(result, PushResult):
            result = PushResult(str(result), None)
        line = f"[PUSH] {kind} phone={device['token_hash'][:8]} result={result.status}"
        if result.status != 'ok' and result.http:
            line += f' http={result.http}'
        log.line(line)
        return result.status

    def _forget_gone(self, gone):
        if gone:
            with self.i.engine.begin() as c:
                for value in gone:
                    self.i.execute(c, 'DELETE FROM notification_devices WHERE token_hash=:h', h=value)

    def _push(self, uid, kind, scope, payload, text=None):
        delivered, gone = 0, []
        data = {'kind': kind, **({'scope': scope} if scope else {})}
        for device in self._devices(uid):
            title, body = text or self.texts(kind, payload, device['locale'])
            status = self._send(kind, device, title, body, data)
            delivered += status == 'ok'
            if status == 'gone':
                gone.append(device['token_hash'])
        self._forget_gone(gone)
        return delivered

    def test_push(self, uid):
        """'Send a test to my phone': at most 5 an hour per person."""
        with self.i.engine.begin() as c:
            allowed = self.i.rate(c, 'push-test', uid, 5, 3600)
        if not allowed:
            raise AuthError('too_many_attempts', 429)
        if not self.sender:
            raise AuthError('push_not_configured', 503)
        devices = self._devices(uid)
        if not devices:
            raise AuthError('no_push_devices', 409)
        delivered, gone = 0, []
        texts = self.i.product.test_push_texts
        for device in devices:
            title, body = texts.get(device['locale']) or texts['en']
            app = self.i.product.brand.name
            status = self._send('test', device, title.format(app=app), body.format(app=app), {'kind': 'test'})
            delivered += status == 'ok'
            if status == 'gone':
                gone.append(device['token_hash'])
        self._forget_gone(gone)
        return dict(sent=delivered > 0, phones=len(devices), delivered=delivered)
