"""Leased SMTP outbox worker. Never logs a recipient, a payload, a password or an action token.

The outbox stores only the encrypted payload (for emailed links: the token, never the link). The link is built
when the message is sent, and a link that no longer works (used, superseded or expired) is not sent at all.
"""
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr, parseaddr
from urllib.parse import quote

from . import templates
from .errors import AuthError


def _contents(identity, row, payload):
    # the account's language (English when it has none the app speaks)
    with identity.engine.connect() as c:
        language = identity.locale_for(c, row['user_id'])
    if row['template'] == 'notification':
        from ..notifications.email import notification_email
        year = datetime.fromtimestamp(identity.now(), timezone.utc).year
        return notification_email(identity, payload, year, language)
    action_url = None
    if row['template'] in templates.MANAGED_ACTIONS:
        # the fragment keeps the bearer token out of proxy logs and Referer headers
        action_url = (identity.config['public_url'].rstrip('/') + '/action#purpose=' + payload['purpose']
                      + '&token=' + quote(payload['token'], safe=''))
    elif templates.template(identity, row['template']).action is not None:
        action_url = payload.get('action_url')
    with identity.engine.connect() as c:
        account = identity.user(c, row['user_id'])
    found = templates.template(identity, row['template'])
    context = {name: payload.get(name) for name in found.variables}
    context.update(display_name=account['display_name'] if account else None, provider=payload.get('provider'),
                   unsubscribe_url=payload.get('unsubscribe_url'))
    return templates.render(identity, row['template'], action_url=action_url, context=context, language=language)


def message(identity, row, payload=None):
    """The EmailMessage for one outbox row."""
    payload = identity.read_payload(row) if payload is None else payload
    brand = identity.product.brand
    rendered = _contents(identity, row, payload)
    sender_name = brand.sender_name or brand.name
    msg = EmailMessage()
    msg['Subject'] = rendered['subject']
    msg['From'] = formataddr((sender_name, parseaddr(identity.config['smtp_from'])[1]))
    reply_to = parseaddr(identity.config.get('smtp_reply_to') or brand.contact_email)[1]
    msg['Reply-To'] = formataddr((sender_name, reply_to))
    msg['To'] = row['recipient']
    msg['Message-ID'] = '<' + row['id'] + '@' + identity.config['message_domain'] + '>'
    link = payload.get('unsubscribe_url')
    if isinstance(link, str) and link.startswith(('https://', 'http://')):
        # RFC 8058: mail clients POST to the link for one-click unsubscribe
        msg['List-Unsubscribe'] = '<' + link + '>'
        msg['List-Unsubscribe-Post'] = 'List-Unsubscribe=One-Click'
    msg.set_content(rendered['text'])
    msg.add_alternative(rendered['html'], subtype='html')
    return msg


def _send_smtp(cfg, msg):
    security = cfg.get('smtp_security', 'starttls')
    if security not in ('starttls', 'ssl'):
        raise AuthError('invalid_smtp_security')
    factory = smtplib.SMTP_SSL if security == 'ssl' else smtplib.SMTP
    kwargs = {'context': ssl.create_default_context()} if security == 'ssl' else {}
    with factory(cfg['smtp_host'], int(cfg.get('smtp_port', 587)), timeout=20, **kwargs) as smtp:
        if security == 'starttls':
            smtp.starttls(context=ssl.create_default_context())
        smtp.login(cfg['smtp_user'], cfg['smtp_password'])
        smtp.send_message(msg, from_addr=parseaddr(cfg['smtp_from'])[1])


def _finish(identity, row_id, status, error=None):
    """Close a row for good: the encrypted payload is wiped either way."""
    with identity.engine.begin() as c:
        identity.execute(c, "UPDATE auth_email_outbox SET status=:s,sent_at=:n,lease_until=NULL,payload_encrypted='',"
                            "error_code=:e WHERE id=:i", s=status, n=identity.now() if status == 'sent' else None,
                         e=error, i=row_id)


def deliver_one(identity, sender=None):
    """Lease and send one due message. Returns True when a row was handled (sent, skipped or retried)."""
    if not identity.config.get('mail_enabled'):
        return False
    now = identity.now()
    with identity.engine.begin() as c:
        suffix = ' FOR UPDATE SKIP LOCKED' if c.dialect.name == 'mysql' else ''
        row = identity.one(c, "SELECT * FROM auth_email_outbox WHERE ((status='pending' AND next_attempt_at<=:n) OR "
                              "(status='sending' AND lease_until<:n)) ORDER BY created_at LIMIT 1" + suffix, n=now)
        if not row:
            return False
        row = dict(row)
        identity.execute(c, "UPDATE auth_email_outbox SET status='sending',lease_until=:l,attempts=attempts+1 WHERE id=:i",
                         l=now + 120, i=row['id'])
    try:
        allowed = identity.config.get('mail_allowlist', [])
        if identity.config['environment'] != 'production' and row['recipient'].lower() not in allowed:
            raise AuthError('recipient_not_allowed')
        payload = identity.read_payload(row)
        if row['template'] in templates.MANAGED_ACTIONS:
            with identity.engine.connect() as c:
                current = identity.action_current(c, payload.get('token', ''), payload.get('purpose'))
            if not current:
                _finish(identity, row['id'], 'skipped', 'action_superseded')
                return True
        msg = message(identity, row, payload)
        if sender:
            sender(msg)
        else:
            _send_smtp(identity.config, msg)
        _finish(identity, row['id'], 'sent')
    except Exception as error:
        code = error.code if isinstance(error, AuthError) else 'delivery_failed'
        attempts = row['attempts'] + 1
        final = attempts >= 5 or code in ('recipient_not_allowed', 'payload_unreadable')
        if final:
            # given up for good: nothing encrypted stays behind
            _finish(identity, row['id'], 'failed', code)
            return True
        with identity.engine.begin() as c:
            identity.execute(c, "UPDATE auth_email_outbox SET status='pending',next_attempt_at=:n,lease_until=NULL,"
                                "error_code=:e WHERE id=:i",
                             n=identity.now() + min(3600, 60 * 2 ** attempts), e=code, i=row['id'])
    return True
