"""The phone's side of notifications, mounted at /api/notifications. Each route signs the person in by their app
token, except /internal/notify, which only the app backend calls with its own service key."""
from flask import Blueprint, jsonify, request

from ..identity.errors import AuthError
from ..identity.http_api import service_key_ok
from ..web import bearer, harden, json_body


def blueprint(identity, service):
    bp = Blueprint('notifications', __name__)
    harden(bp, 'notifications_unavailable')

    def uid():
        return identity.authenticate(bearer())['id']

    def lang(user):
        # ?lang= when the app speaks it, else the account's language, else English
        return service.language(user, request.args.get('lang'))

    def scope():
        return request.args.get('scope', '')

    @bp.get('')
    def listing():
        user = uid()
        return jsonify(service.listing(user, lang=lang(user)))

    @bp.post('/read')
    def read_all():
        return jsonify(service.mark_read(uid()))

    @bp.post('/<notification_id>/read')
    def read_one(notification_id):
        return jsonify(service.mark_read(uid(), notification_id))

    @bp.post('/<notification_id>/remove')
    def remove(notification_id):
        return jsonify(service.hide(uid(), notification_id))

    @bp.post('/clear')
    def clear():
        return jsonify(service.hide(uid()))

    @bp.get('/settings')
    def settings():
        user = uid()
        return jsonify(service.overview(user, scope(), lang(user)))

    @bp.put('/settings')
    def save_settings():
        user = uid()
        return jsonify(service.save_settings(user, json_body(), scope(), lang(user)))

    @bp.post('/devices')
    def register():
        user, claims = identity.session_claims(bearer())
        return jsonify(service.register(user['id'], json_body(), sid=claims['sid']))

    @bp.post('/devices/forget')
    def forget():
        user = uid()
        return jsonify(service.forget(user, json_body()))

    @bp.post('/devices/test')
    def test():
        return jsonify(service.test_push(uid()))

    @bp.post('/internal/notify')
    def internal_notify():
        if not service_key_ok(identity.config.get('notify_token_file')):
            return jsonify(error='unauthorized'), 401
        d = json_body()
        if not isinstance(d.get('user_id'), str):
            raise AuthError('invalid_request')
        return jsonify(service.notify(d['user_id'], d.get('kind'), d.get('payload'), d.get('dedupe'), d.get('scope', ''),
                                      d.get('title'), d.get('subject'), d.get('body'),
                                      raw_dedupe=d.get('raw_dedupe') is True))

    return bp
