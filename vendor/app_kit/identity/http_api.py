"""The /api/auth blueprint. Mount it in the app; no app data is exposed here."""
import secrets
from html import escape
from pathlib import Path

from flask import Blueprint, jsonify, make_response, request

from ..web import bearer, harden, json_body
from .client_ip import client_ip
from .errors import AuthError


def read_key_file(path):
    """A service key from its file, or '' when unset or unreadable."""
    try:
        return Path(path).read_text().strip() if path else ''
    except OSError:
        return ''


def service_key_ok(path):
    """The request carries the app backend's service key (compared as bytes, any header text is safe)."""
    expected = read_key_file(path)
    supplied = bearer()
    return len(expected) >= 32 and bool(supplied) and secrets.compare_digest(expected.encode(), supplied.encode())


def unsubscribe_page(brand, state):
    """The small unsubscribe page in the app's colours, Romanian then English. state: 'confirm' (a button that
    POSTs to the same signed link), 'done' or 'invalid'."""
    texts = {'confirm': brand.unsubscribe_confirm, 'done': brand.unsubscribe_done,
             'invalid': brand.unsubscribe_invalid}[state]
    name = escape(brand.name)
    form = ''
    if state == 'confirm':
        label = ' / '.join(brand.unsubscribe_button[lang] for lang in ('ro', 'en') if lang in brand.unsubscribe_button)
        form = '<form method="post"><button style="padding:12px 20px;font-size:16px">' + escape(label) + '</button></form>'
    html = ('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
            f'<title>{name}</title><body style="background:{escape(brand.background)};color:{escape(brand.ink)};'
            f'font-family:system-ui;padding:32px"><h1 style="color:{escape(brand.accent)}">{name}</h1>'
            + ''.join(f'<p>{escape(texts[lang])}</p>' for lang in ('ro', 'en') if lang in texts) + form + '</body>')
    response = make_response(html)
    response.headers['Content-Type'] = 'text/html; charset=utf-8'
    return response


def blueprint(identity, notifications=None):
    """Routes for sign-in, sessions, devices, linking and account deletion. With `notifications`, also the
    one-click unsubscribe link of product emails."""
    bp = Blueprint('identity', __name__)
    harden(bp, 'authentication_unavailable')

    def ip():
        return client_ip(identity.product.client_ip_header)

    def session():
        return identity.session_claims(bearer())

    def user():
        return session()[0]

    def proof(d):
        """Re-authentication for changes to sign-in methods: {"current_password": ...} or
        {"proof": {"provider": "google"|"apple", "id_token": ..., "nonce": ...}}."""
        if not isinstance(d, dict):
            return None
        if isinstance(d.get('proof'), dict):
            return d['proof']
        if d.get('current_password') is not None:
            return {'password': d['current_password']}
        return None

    @bp.post('/register')
    def register():
        d = json_body()
        return jsonify(identity.register(d.get('email'), d.get('password'), d.get('name'), ip()))

    @bp.post('/login')
    def login():
        d = json_body()
        return jsonify(identity.login(d.get('email'), d.get('password'), d.get('device'), ip()))

    @bp.post('/resend-verification')
    def resend():
        return jsonify(identity.request_email(json_body().get('email'), 'verify', ip()))

    @bp.post('/forgot-password')
    def forgot():
        return jsonify(identity.request_email(json_body().get('email'), 'reset', ip()))

    @bp.post('/verify-email')
    def verify():
        return jsonify(identity.consume(json_body().get('token'), 'verify'))

    @bp.post('/reset-password')
    def reset():
        d = json_body()
        return jsonify(identity.consume(d.get('token'), 'reset', d.get('password'), d.get('device')))

    @bp.post('/password/change')
    def change_password():
        u, d = user(), json_body()
        return jsonify(identity.change_password(u['id'], d.get('current_password'), d.get('new_password'),
                                                d.get('device'), ip()))

    @bp.post('/challenge')
    def challenge():
        return jsonify(identity.challenge(ip()))

    @bp.post('/google')
    def google():
        d = json_body()
        return jsonify(identity.social('google', d.get('id_token'), None, d.get('device'), ip()))

    @bp.post('/apple')
    def apple():
        d = json_body()
        return jsonify(identity.social('apple', d.get('id_token'), d.get('nonce'), d.get('device'), ip()))

    @bp.post('/link/google')
    def link_google():
        u, d = user(), json_body()
        return jsonify(identity.social('google', d.get('id_token'), None, None, ip(), link_user=u['id'], proof=proof(d)))

    @bp.post('/link/apple')
    def link_apple():
        u, d = user(), json_body()
        return jsonify(identity.social('apple', d.get('id_token'), d.get('nonce'), None, ip(), link_user=u['id'],
                                       proof=proof(d)))

    @bp.post('/link/email')
    def link_email():
        u, d = user(), json_body()
        return jsonify(identity.link_email(u['id'], d.get('email'), d.get('password'), ip(), proof=proof(d)))

    @bp.post('/methods')
    def methods():
        uid = user()['id']
        return jsonify(identity.methods(uid))

    @bp.post('/methods/<provider>/unlink')
    def unlink(provider):
        uid = user()['id']
        return jsonify(identity.unlink_method(uid, provider, ip(), proof=proof(request.get_json(silent=True))))

    @bp.post('/refresh')
    def refresh():
        d = json_body()
        token = d.get('refresh_token')
        if not isinstance(token, str) or len(token) > 256:
            raise AuthError('invalid_session', 401)
        return jsonify(identity.refresh(token, d.get('device')))

    @bp.get('/me')
    def me():
        # the user object with its language, plus account_deletion while a deletion is pending (the app's banner)
        uid = user()['id']
        return jsonify(identity.me(uid))

    @bp.put('/me/locale')
    def set_locale():
        # {"locale": "ro"} (one of the app's languages) or {"locale": null} to follow the phone again
        u, d = user(), json_body()
        if 'locale' not in d:
            raise AuthError('invalid_locale')
        return jsonify(identity.set_locale(u['id'], d['locale']))

    @bp.get('/devices')
    def devices():
        u, claims = session()
        return jsonify(identity.devices(u['id'], claims['sid']))

    @bp.post('/devices/<device_id>/revoke')
    def revoke_device(device_id):
        uid = user()['id']
        return jsonify(identity.revoke_device(uid, device_id))

    @bp.post('/logout')
    def logout():
        u, d = user(), json_body()
        token, every = d.get('refresh_token', ''), d.get('all_devices', False)
        if not isinstance(token, str) or not isinstance(every, bool):
            raise AuthError('invalid_request')
        identity.logout(u['id'], token, every)
        return jsonify(ok=True)

    @bp.post('/account/delete')
    def delete_account():
        u, d = user(), json_body()
        # the same re-authentication as the method changes ({"current_password"} or {"proof"}), or the older
        # {"password"} / {"provider", "id_token", "nonce"}
        if 'proof' in d or 'current_password' in d:
            return jsonify(identity.request_deletion(u['id'], ip(), proof=proof(d) or {}))
        return jsonify(identity.request_deletion(u['id'], ip(), password=d.get('password'), provider=d.get('provider'),
                                                 id_token=d.get('id_token'), nonce=d.get('nonce')))

    @bp.post('/account/delete/cancel')
    def cancel_deletion():
        # from the emailed link (token) or by the signed-in owner during the grace period
        d = request.get_json(silent=True)
        if isinstance(d, dict) and 'token' in d:
            return jsonify(identity.consume(d.get('token'), 'cancel-deletion'))
        uid = user()['id']
        return jsonify(identity.cancel_deletion(uid))

    if identity.product.invite_template:
        @bp.post('/internal/invite')
        def invite():
            # only the app backend, with its service key, after checking the inviter may invite
            if not service_key_ok(identity.config.get('notify_token_file')):
                return jsonify(error='unauthorized'), 401
            d = json_body()
            if not isinstance(d.get('user_id'), str):
                raise AuthError('invalid_request')
            sender_ip = d.get('ip') if isinstance(d.get('ip'), str) else ip()
            return jsonify(identity.invite(d['user_id'], d.get('email'), d.get('variables') or {}, d.get('invite_url'),
                                           sender_ip))

    if notifications is not None:
        @bp.route('/unsubscribe', methods=['GET', 'POST'])
        def unsubscribe():
            # signed per user, kind and scope, no sign-in. GET only asks (mail scanners open links); POST does it,
            # which is also the RFC 8058 one-click request mail clients send (List-Unsubscribe-Post)
            args = [request.args.get('u'), request.args.get('k'), request.args.get('s'), request.args.get('c', '')]
            brand = identity.product.brand
            if request.method == 'GET':
                return unsubscribe_page(brand, 'confirm' if notifications.unsubscribe_valid(*args) else 'invalid')
            try:
                notifications.unsubscribe(*args)
            except AuthError:
                return unsubscribe_page(brand, 'invalid')
            return unsubscribe_page(brand, 'done')

    @bp.get('/action')
    def action_page():
        nonce = secrets.token_urlsafe(24)
        page = Path(__file__).with_name('action.html').read_text(encoding='utf-8').replace('{{nonce}}', nonce)
        response = make_response(page)
        response.headers['Content-Security-Policy'] = (
            "default-src 'none'; script-src 'nonce-" + nonce + "'; connect-src 'self'; form-action 'none'; "
            "base-uri 'none'; frame-ancestors 'none'")
        return response

    return bp
