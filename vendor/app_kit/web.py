"""What every kit blueprint shares: size limit, private caching headers and JSON error answers."""
from flask import jsonify, request
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import RequestEntityTooLarge

from .identity.errors import AuthError

MAX_BODY = 1024 * 1024


def harden(bp, unavailable='service_unavailable'):
    """Install the shared guards on a blueprint."""

    @bp.before_request
    def body_limit():
        if request.content_length and request.content_length > MAX_BODY:
            return jsonify(error='request_too_large'), 413
        return None

    @bp.after_request
    def private(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    @bp.errorhandler(AuthError)
    def auth_error(error):
        return jsonify(error=error.code), error.status

    @bp.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return jsonify(error='request_too_large'), 413

    @bp.errorhandler(IntegrityError)
    def conflict(_error):
        return jsonify(error='request_conflict_retry'), 409

    @bp.errorhandler(SQLAlchemyError)
    def database_error(_error):
        # SQLAlchemy errors can carry bound personal data: never return or log them
        return jsonify(error=unavailable), 503


def json_body():
    """The request's JSON object, or a 400."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AuthError('invalid_request')
    return data


def bearer():
    header = request.headers.get('Authorization', '')
    return header[7:] if header.startswith('Bearer ') else ''
