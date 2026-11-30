"""The app's part of the Admin contract (v1), behind a read key and a write key. No credential crosses it.

Mount at ProductConfig.admin_url_prefix(). The app adds its own read-only routes with the admin_extend hook.
"""
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, jsonify, request

from ..web import MAX_BODY, harden
from . import templates
from .errors import AuthError


def iso(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        value = datetime.fromtimestamp(value, timezone.utc)
    elif isinstance(value, str):
        value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')


def dates(row):
    return {k: iso(v) if k.endswith('_at') else v for k, v in dict(row).items()}


def blueprint(identity):
    bp = Blueprint('account_admin_' + identity.name, __name__)
    harden(bp, 'admin_data_unavailable')
    key = identity.user_key

    def token(scope):
        # optional keys: a missing Admin setup never breaks sign-in for the app's users
        path = identity.config.get('admin_' + scope + '_token_file')
        if path:
            try:
                return Path(path).read_text().strip()
            except OSError:
                return ''
        return os.environ.get(identity.name.upper() + '_ADMIN_' + scope.upper() + '_TOKEN', '')

    @bp.before_request
    def authorize():
        # only reads take the read key; every other method (previews and admin_extend routes too) needs the write key
        scope = 'read' if request.method in ('GET', 'HEAD') else 'write'
        supplied = request.headers.get('Authorization', '')
        expected = token(scope)
        if not supplied.startswith('Bearer ') or len(expected) < 32 \
                or not secrets.compare_digest(expected.encode(), supplied[7:].encode()):
            return jsonify(error='unauthorized'), 401
        if request.content_length and request.content_length > MAX_BODY:
            return jsonify(error='request_too_large'), 413
        return None

    def query(c, sql, **params):
        return [dict(x) for x in identity.execute(c, sql, **params).mappings()]

    def pagination():
        try:
            limit, offset = int(request.args.get('limit', 50)), int(request.args.get('offset', 0))
        except ValueError:
            raise AuthError('invalid_pagination') from None
        if not 1 <= limit <= 100 or offset < 0:
            raise AuthError('invalid_pagination')
        return limit, offset

    columns = (f'{key} AS id,display_name,email,status,created_at,last_login_at,last_login_provider,'
               'deletion_requested_at')

    def account(c, uid):
        rows = query(c, f'SELECT {columns} FROM app_users WHERE {key}=:u', u=uid)
        if not rows:
            raise AuthError('user_not_found', 404)
        return rows[0]

    def summary(c, row):
        uid = row['id']
        row = dates(row)
        row['login_methods'] = [r['provider'] for r in query(
            c, "SELECT DISTINCT provider FROM auth_identities WHERE user_id=:u AND provider IN ('google','apple') "
               "ORDER BY provider", u=uid)]
        row['has_password'] = bool(identity.one(c, 'SELECT user_id FROM auth_passwords WHERE user_id=:u', u=uid))
        if row['has_password']:
            row['login_methods'].append('email')
        email = identity.one(c, 'SELECT verified_at,confirmed_at,verification_source FROM auth_email_addresses '
                                'WHERE user_id=:u AND email=:e', u=uid, e=row['email'])
        row['email_verified'] = bool(email and email['verified_at'] is not None)
        row['email_confirmed_at'] = iso(email['confirmed_at']) if email else None
        row['verification_source'] = email['verification_source'] if email else None
        last = identity.one(c, 'SELECT provider FROM auth_sessions WHERE user_id=:u AND id=family_id '
                               'ORDER BY created_at DESC,id DESC LIMIT 1', u=uid)
        # the first row of a family is the sign-in; its descendants are only refreshes
        row['last_login_provider'] = row.get('last_login_provider') or (last['provider'] if last else None)
        row['active_sessions'] = identity.one(
            c, 'SELECT COUNT(DISTINCT family_id) n FROM auth_sessions WHERE user_id=:u AND revoked_at IS NULL '
               'AND consumed_at IS NULL AND expires_at>:n', u=uid, n=identity.now())['n'] if row['status'] == 'active' else 0
        return row

    def session_page(c, uid, limit, offset, status):
        families = query(c, 'SELECT family_id,MIN(created_at) AS created_at,MAX(created_at) AS last_refresh_at '
                            'FROM auth_sessions WHERE user_id=:u GROUP BY family_id ORDER BY MAX(created_at) DESC,'
                            'family_id LIMIT :l OFFSET :o', u=uid, l=limit, o=offset)
        result = []
        for family in families:
            latest = identity.one(c, 'SELECT id,device_id,device_label,provider,expires_at,consumed_at,revoked_at '
                                     'FROM auth_sessions WHERE user_id=:u AND family_id=:f ORDER BY (consumed_at IS NULL) '
                                     'DESC,created_at DESC,id DESC LIMIT 1', u=uid, f=family['family_id'])
            if latest['revoked_at'] is not None:
                state = 'revoked'
            elif latest['expires_at'] <= identity.now():
                state = 'expired'
            elif latest['consumed_at'] is not None:
                state = 'rotated'
            else:
                state = 'account_disabled' if status != 'active' else 'active'
            result.append(dates({**family, **latest, 'status': state}))
        total = identity.one(c, 'SELECT COUNT(DISTINCT family_id) n FROM auth_sessions WHERE user_id=:u', u=uid)['n']
        return dict(sessions=result, total=total, limit=limit, offset=offset)

    @bp.get('/contract')
    def contract():
        return jsonify(version=1, product=identity.name, environment=identity.config['environment'],
                       timestamps='ISO-8601 UTC', sessions_grouped_by='family_id', session_active_is_not_presence=True,
                       providers_configured={p: bool(identity.config.get(p + '_client_ids')) for p in ('google', 'apple')},
                       provider_configuration_is_not_end_to_end_verification=True,
                       email=dict(enabled=bool(identity.config.get('mail_enabled')),
                                  delivery_evidence='SMTP acceptance, not inbox delivery', templates_editable=True),
                       legacy_devices='Old sessions without device_id retain labels; never inferred as physical devices')

    @bp.get('/users')
    def users():
        limit, offset = pagination()
        search = request.args.get('q', '')
        if len(search) > 160:
            raise AuthError('invalid_search')
        where = ' WHERE display_name LIKE :q OR email LIKE :q' if search else ''
        with identity.engine.connect() as c:
            rows = query(c, f'SELECT {columns} FROM app_users' + where + f' ORDER BY created_at,{key} LIMIT :l OFFSET :o',
                         q='%' + search + '%', l=limit, o=offset)
            total = identity.one(c, 'SELECT COUNT(*) n FROM app_users' + where, q='%' + search + '%')['n']
            return jsonify(users=[summary(c, r) for r in rows], total=total, limit=limit, offset=offset)

    @bp.get('/users/<uid>')
    def detail(uid):
        with identity.engine.connect() as c:
            result = summary(c, account(c, uid))
            result['identities'] = [dates(r) for r in query(
                c, 'SELECT provider,email,email_verified,created_at,last_login_at FROM auth_identities WHERE user_id=:u', u=uid)]
            for item in result['identities']:
                if item['email_verified'] is not None:
                    item['email_verified'] = bool(item['email_verified'])
            result['email_addresses'] = [dates(r) for r in query(
                c, 'SELECT email,verified_at,confirmed_at,verification_source FROM auth_email_addresses WHERE user_id=:u', u=uid)]
            result['devices'] = [dates(r) for r in query(
                c, 'SELECT id,platform,name,model,app_version,created_at,last_seen_at,revoked_at FROM user_devices '
                   'WHERE user_id=:u ORDER BY last_seen_at DESC', u=uid)]
            page = session_page(c, uid, 50, 0, result['status'])
            result['sessions'], result['sessions_total'] = page['sessions'], page['total']
            return jsonify(user=result)

    @bp.get('/users/<uid>/sessions')
    def sessions(uid):
        limit, offset = pagination()
        with identity.engine.connect() as c:
            user = account(c, uid)
            return jsonify(session_page(c, uid, limit, offset, user['status']))

    @bp.get('/users/<uid>/events')
    def events(uid):
        limit, offset = pagination()
        with identity.engine.connect() as c:
            account(c, uid)
            rows = query(c, 'SELECT id,event_type,provider,created_at FROM auth_security_events WHERE user_id=:u '
                            'ORDER BY created_at DESC,id DESC LIMIT :l OFFSET :o', u=uid, l=limit, o=offset)
            total = identity.one(c, 'SELECT COUNT(*) n FROM auth_security_events WHERE user_id=:u', u=uid)['n']
            return jsonify(events=[dates(r) for r in rows], total=total, limit=limit, offset=offset)

    @bp.get('/email-outbox')
    def outbox():
        limit, offset = pagination()
        uid = request.args.get('user_id')
        where = ' WHERE user_id=:u' if uid else ''
        with identity.engine.connect() as c:
            rows = query(c, 'SELECT id,user_id,recipient,template,status,attempts,next_attempt_at,created_at,sent_at,'
                            'error_code FROM auth_email_outbox' + where + ' ORDER BY created_at DESC,id DESC '
                            'LIMIT :l OFFSET :o', u=uid, l=limit, o=offset)
            total = identity.one(c, 'SELECT COUNT(*) n FROM auth_email_outbox' + where, u=uid)['n']
            return jsonify(messages=[dates(r) for r in rows], total=total, limit=limit, offset=offset)

    def language():
        # ?locale=ro (English when missing); every template is kept per language, English is the base
        return templates.locale(identity, request.args.get('locale'))

    @bp.get('/email-templates')
    def template_list():
        chosen = language()
        with identity.engine.connect() as c:
            return jsonify(templates=[dates(templates.get(identity, k, c, chosen)) for k in templates.keys(identity)],
                           locale=chosen, locales=list(identity.product.languages))

    @bp.get('/email-templates/<key_name>/revisions')
    def template_history(key_name):
        templates.template(identity, key_name)
        chosen = language()
        limit, offset = pagination()
        with identity.engine.connect() as c:
            rows = query(c, 'SELECT revision,subject,body,updated_at,actor FROM auth_template_revisions WHERE '
                            'template_key=:k AND locale=:lc ORDER BY revision DESC LIMIT :l OFFSET :o', k=key_name,
                         lc=chosen, l=limit, o=offset)
            total = identity.one(c, 'SELECT COUNT(*) n FROM auth_template_revisions WHERE template_key=:k AND locale=:lc',
                                 k=key_name, lc=chosen)['n']
            return jsonify(revisions=[dates(r) for r in rows], total=total, limit=limit, offset=offset, locale=chosen)

    @bp.patch('/email-templates/<key_name>')
    def template_update(key_name):
        data = request.get_json(silent=True)
        if isinstance(data, dict) and 'locale' not in data and request.args.get('locale'):
            data = dict(data, locale=language())
        return jsonify(template=dates(templates.save(identity, key_name, data)))

    @bp.post('/email-templates/<key_name>/preview')
    def template_preview(key_name):
        found = templates.template(identity, key_name)
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or set(data) - {'subject', 'body', 'context', 'locale'}:
            raise AuthError('invalid_template')
        chosen = templates.locale(identity, data.get('locale', request.args.get('locale')))
        context = templates.preview_context(identity, key_name, data.get('context', {}))
        value = {k: v for k, v in data.items() if k not in ('context', 'locale')}
        action = templates.PREVIEW_URL if key_name in templates.MANAGED_ACTIONS or found.action else None
        return jsonify(preview=templates.render(identity, key_name, value or None, action, context=context,
                                                language=chosen), sends_email=False)

    if identity.hooks.admin_extend:
        identity.hooks.admin_extend(bp, identity, query)
    return bp
