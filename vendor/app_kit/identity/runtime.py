"""Standalone loopback service: read the env files, check everything, then serve /api/auth (and friends).

An app's run script is two lines:

    from app_kit.identity.runtime import main
    main(PRODUCT)          # PRODUCT is the app's ProductConfig
"""
import argparse
import json
import os
import threading
import time
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask, jsonify
from sqlalchemy import URL, create_engine

from ..config import ConfigError
from ..web import MAX_BODY
from .core import Identity
from .mail import deliver_one

SMTP_ALIASES = {'tls': 'starttls', 'starttls': 'starttls', 'ssl': 'ssl', 'smtps': 'ssl', 'implicit_tls': 'ssl'}


def smtp_security(value):
    """Accepted spellings of the two verified-TLS modes; anything else stops the start."""
    security = SMTP_ALIASES.get(str(value or 'starttls').strip().lower())
    if security is None:
        raise ConfigError('SMTP must use verified TLS')
    return security


def _list(value, lower=False):
    items = [x.strip() for x in str(value or '').split(',') if x.strip()]
    return [x.lower() for x in items] if lower else items


def load_settings(product, env_file, database_file, environ=None):
    """The settings dict and the database values. Raises ConfigError with messages that hold no values."""
    environ = os.environ if environ is None else environ
    values = dotenv_values(env_file)
    db = dotenv_values(database_file)
    environment = values.get('APP_ENV', 'development')
    if environment not in ('development', 'staging', 'production') \
            or db.get('APP_DB_NAME') != product.database_name(environment):
        raise ConfigError('Product/environment/database mismatch')

    def required(key):
        value = values.get(key)
        if not value:
            raise ConfigError('Missing configuration: ' + key)
        return value

    def smtp_required(key):
        value = environ.get(key)
        if not value:
            raise ConfigError('Missing SMTP environment variable: ' + key)
        return value

    security = smtp_security(environ.get('SMTP_SECURITY', 'starttls'))
    try:
        port = int(environ.get('SMTP_PORT', '587'))
    except ValueError:
        raise ConfigError('Invalid SMTP port') from None
    if not 1 <= port <= 65535:
        raise ConfigError('Invalid SMTP port')
    try:
        secret = Path(required('AUTH_SECRET_FILE')).read_text().strip()
        email_key = Path(required('AUTH_EMAIL_KEY_FILE')).read_text().strip()
    except OSError:
        raise ConfigError('Key file unreadable') from None
    settings = {
        'environment': environment, 'secret': secret, 'email_key': email_key,
        'admin_read_token_file': values.get('AUTH_ADMIN_READ_TOKEN_FILE'),
        'admin_write_token_file': values.get('AUTH_ADMIN_WRITE_TOKEN_FILE'),
        # the app backend's service key for notifications; unset = no internal notify route
        'notify_token_file': values.get('AUTH_NOTIFY_TOKEN_FILE'),
        'firebase_service_account_file': values.get('FIREBASE_SERVICE_ACCOUNT_FILE'),
        'public_url': required('AUTH_PUBLIC_URL'),
        'google_client_ids': _list(values.get('GOOGLE_CLIENT_IDS')),
        'apple_client_ids': _list(values.get('APPLE_CLIENT_IDS')),
        'mail_enabled': values.get('MAIL_ENABLED') == 'true', 'smtp_from': required('SMTP_FROM'),
        'smtp_reply_to': Identity.email(values['SMTP_REPLY_TO']) if values.get('SMTP_REPLY_TO') else None,
        'message_domain': required('SMTP_MESSAGE_DOMAIN'), 'smtp_host': smtp_required('SMTP_HOST'),
        'smtp_port': str(port), 'smtp_security': security, 'smtp_user': smtp_required('SMTP_USER'),
        'smtp_password': smtp_required('SMTP_PASSWORD'),
        'mail_allowlist': _list(values.get('MAIL_ALLOWLIST'), lower=True),
    }
    if environment != 'production' and not settings['mail_allowlist']:
        raise ConfigError('MAIL_ALLOWLIST required outside production')
    return settings, db


def engine_for(db):
    return create_engine(URL.create('mysql+pymysql', username=db['APP_DB_USER'], password=db['APP_DB_PASSWORD'],
                                    host=db['APP_DB_HOST'], port=int(db['APP_DB_PORT']), database=db['APP_DB_NAME']),
                         pool_pre_ping=True, isolation_level='READ COMMITTED',
                         connect_args={'connect_timeout': 10, 'read_timeout': 15, 'write_timeout': 15})


def load_identity(product, env_file, database_file, environ=None):
    settings, db = load_settings(product, env_file, database_file, environ)
    return Identity(engine_for(db), product, settings)


def create_app(identity, notifications=None):
    """The default app: /api/auth, the Admin contract, /api/notifications (when given) and /health."""
    from .admin_api import blueprint as admin_blueprint
    from .http_api import blueprint as auth_blueprint
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = MAX_BODY

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(error='request_too_large'), 413

    app.register_blueprint(auth_blueprint(identity, notifications), url_prefix='/api/auth')
    app.register_blueprint(admin_blueprint(identity), url_prefix=identity.product.admin_url_prefix())
    if notifications is not None:
        from ..notifications.http_api import blueprint as notifications_blueprint
        app.register_blueprint(notifications_blueprint(identity, notifications), url_prefix='/api/notifications')

    @app.get('/health')
    def health():
        return {'status': 'ok', 'product': identity.name, 'component': 'identity'}

    return app


def start_mail_worker(identity):
    def worker():
        while True:
            try:
                worked = deliver_one(identity)
            except Exception:
                worked = False
            time.sleep(.5 if worked else 5)
    threading.Thread(target=worker, daemon=True, name='app-kit-mail').start()


def main(product, argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--env-file', required=True)
    parser.add_argument('--database-file', required=True)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    try:
        identity = load_identity(product, args.env_file, args.database_file)
    except ConfigError as error:
        parser.exit(1, 'Identity configuration refused: ' + str(error) + '\n')
    if args.check:
        with identity.engine.connect() as c:
            identity.one(c, 'SELECT COUNT(*) AS n FROM auth_sessions')
        print(json.dumps({'product': identity.name, 'configuration': 'ready', 'database': 'reachable'}))
        return
    from ..notifications import Fcm, Notifications
    notifications = Notifications(identity, sender=Fcm.from_file(identity.config.get('firebase_service_account_file')))
    factory = product.hooks.app_factory or create_app
    app = factory(identity, notifications)
    start_mail_worker(identity)
    from waitress import serve
    serve(app, host='127.0.0.1', port=args.port, threads=8)
