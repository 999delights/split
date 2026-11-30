"""Checks on the runtime settings (secrets, URLs, mail) done before the service accepts a single request.

They run in every environment, test included: a service with a bad configuration does not start.
"""
from urllib.parse import urlparse

from ..config import ENVIRONMENTS, ConfigError
from ..crypto import KeyRing

GOOGLE_WEB_SUFFIX = '.apps.googleusercontent.com'


def _id_list(value, name):
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise ConfigError('Invalid ' + name + ' client id list')
    return list(value)


def validate_settings(product, settings):
    """Raise ConfigError when the settings cannot run safely. Returns the parsed key ring."""
    if not isinstance(settings, dict):
        raise ConfigError('Settings must be a mapping')
    environment = settings.get('environment')
    if environment not in ENVIRONMENTS:
        raise ConfigError('Unknown environment')
    secret = settings.get('secret')
    if not isinstance(secret, str) or len(secret) < 32:
        raise ConfigError('Identity signing key must have at least 32 characters')
    ring = KeyRing(settings.get('email_key'))
    url = urlparse(str(settings.get('public_url') or ''))
    if not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ConfigError('Invalid identity public URL')
    if url.scheme != 'https' and not (environment == 'test' and url.hostname == 'localhost'):
        raise ConfigError('Identity public URL must use HTTPS')
    google = _id_list(settings.get('google_client_ids'), 'Google')
    _id_list(settings.get('apple_client_ids'), 'Apple')
    rule = product.google_dev_audience
    if environment == 'development' and rule is not None:
        if rule == 'single':
            if len(google) != 1 or not google[0].endswith(GOOGLE_WEB_SUFFIX):
                raise ConfigError('Development needs exactly one Google Web audience')
        elif google != [rule]:
            raise ConfigError('Development needs its single configured Google Web audience')
    if settings.get('mail_enabled'):
        if not settings.get('smtp_from') or not settings.get('message_domain'):
            raise ConfigError('Mail needs a sender and a message domain')
        if environment != 'production' and not settings.get('mail_allowlist'):
            raise ConfigError('MAIL_ALLOWLIST required outside production')
    security = settings.get('smtp_security', 'starttls')
    if security not in ('ssl', 'starttls'):
        raise ConfigError('SMTP must use verified TLS')
    for name in ('admin_read_token_file', 'admin_write_token_file', 'notify_token_file'):
        if settings.get(name) is not None and not isinstance(settings.get(name), str):
            raise ConfigError('Invalid key file setting')
    return ring
