"""Prepare the identity env file and fresh keys for an app's development environment.

Never deploys, migrates, connects or prints a secret, and never overwrites an existing file.
"""
import argparse
import json
import os
import secrets
from pathlib import Path
from urllib.parse import urlparse

from dotenv import dotenv_values

from ..config import ConfigError
from ..crypto import KeyRing
from .core import Identity
from .runtime import load_identity

# messages written here; anything else is reported by its type only (library errors can contain values)
SAFE_ERRORS = {
    'Public URL must be HTTPS and end in /api/auth',
    'Explicit Google and Apple client IDs are required',
    'Expected development database configuration',
    'Identity configuration or keys already exist; no files changed',
    'Create restricted runtime config and secrets directories first',
    'SMTP must use verified TLS', 'Invalid SMTP port',
    'Product/environment/database mismatch',
    'MAIL_ALLOWLIST required outside production',
    'Development needs exactly one Google Web audience',
    'Development needs its single configured Google Web audience',
}


def quote(value):
    value = str(value)
    if any(c in value for c in ('\r', '\n', '\x00')):
        raise ConfigError('Multiline configuration values are not supported')
    return "'" + value.replace('\\', '\\\\').replace("'", "\\'") + "'"


def exclusive(path, value):
    """Create a new file readable by its owner only; fail if it exists."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        stream.write(value)


def provision(product, config_root, secrets_root, public_url, google_ids, apple_ids, sender, recipient, reply_to=None):
    name = product.name
    url = urlparse(public_url)
    if url.scheme != 'https' or not url.hostname or url.username or url.password or url.query or url.fragment \
            or url.path.rstrip('/') != '/api/auth':
        raise ConfigError('Public URL must be HTTPS and end in /api/auth')
    if not google_ids or not apple_ids or any(not x.strip() for x in google_ids + apple_ids):
        raise ConfigError('Explicit Google and Apple client IDs are required')
    sender, recipient = Identity.email(sender), Identity.email(recipient)
    reply_to = Identity.email(reply_to) if reply_to else sender
    config_root, secrets_root = Path(config_root), Path(secrets_root)
    database = config_root / (name + '.database.env')
    if dotenv_values(database).get('APP_DB_NAME') != product.database_name('development'):
        raise ConfigError('Expected development database configuration')
    paths = [config_root / (name + '.identity.env'), secrets_root / (name + '-auth-development.key'),
             secrets_root / (name + '-email-development.key')]
    if any(p.exists() for p in paths):
        raise ConfigError('Identity configuration or keys already exist; no files changed')
    if not config_root.is_dir() or not secrets_root.is_dir():
        raise ConfigError('Create restricted runtime config and secrets directories first')
    values = dict(APP_ENV='development', AUTH_PUBLIC_URL=public_url.rstrip('/'), AUTH_SECRET_FILE=str(paths[1]),
                  AUTH_EMAIL_KEY_FILE=str(paths[2]), GOOGLE_CLIENT_IDS=','.join(x.strip() for x in google_ids),
                  APPLE_CLIENT_IDS=','.join(x.strip() for x in apple_ids), MAIL_ENABLED='true', SMTP_FROM=sender,
                  SMTP_REPLY_TO=reply_to, SMTP_MESSAGE_DOMAIN=sender.split('@')[1], MAIL_ALLOWLIST=recipient)
    content = ''.join(k + '=' + quote(v) + '\n' for k, v in values.items())
    created = []
    try:
        for path, value in ((paths[1], secrets.token_urlsafe(48)), (paths[2], KeyRing.generate('k1')), (paths[0], content)):
            exclusive(path, value)
            created.append(path)
        # validate with the runtime's own parser: no SQL and no SMTP happen here
        identity = load_identity(product, paths[0], database)
        identity.engine.dispose()
    except Exception:
        for path in reversed(created):
            path.unlink()
        raise
    return {'product': name, 'configuration': 'prepared', 'activated': False}


def main(product, argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--config-root', required=True)
    parser.add_argument('--secrets-root', required=True)
    parser.add_argument('--public-url', required=True)
    parser.add_argument('--google-id', action='append', required=True)
    parser.add_argument('--apple-id', action='append', required=True)
    parser.add_argument('--sender', required=True)
    parser.add_argument('--recipient', required=True)
    parser.add_argument('--reply-to')
    args = parser.parse_args(argv)
    try:
        print(json.dumps(provision(product, args.config_root, args.secrets_root, args.public_url, args.google_id,
                                   args.apple_id, args.sender, args.recipient, args.reply_to)))
    except Exception as error:
        reason = str(error) if isinstance(error, ValueError) and str(error) in SAFE_ERRORS else type(error).__name__
        parser.exit(1, 'Identity preparation failed: ' + reason + '. Values suppressed.\n')
