"""Versioned email templates: the same code renders Admin previews and the real messages.

Kit templates (account emails) are defined here with neutral English copy and in every kit language (locales.py);
the app's Brand may replace their copy and the app adds its own templates (invites, product mails) through
ProductConfig.mail_templates (other languages in MailTemplate.translations). Admin edits are stored per (template,
language) as revisions in auth_email_templates / auth_template_revisions. English is the base: a language without
copy of its own is sent in English.
"""
import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit

from ..config import ConfigError, MailTemplate
from . import locales
from .email_layout import render_html
from .errors import AuthError

PREVIEW_URL = 'https://preview.invalid/confirmation'
BASE_VARIABLES = ('app_name', 'display_name')
PROVIDER_LABELS = {'google': 'Google', 'apple': 'Apple', 'email': 'Email and password'}
# template -> (button label, action purpose); the link is built by the kit at send time
MANAGED_ACTIONS = {
    'email-verification': ('Confirm email address', 'verify'),
    'password-reset': ('Choose a new password', 'reset'),
    'account-deletion': ('Keep my account', 'cancel-deletion'),
}

CORE = {
    'welcome': MailTemplate(
        'Welcome to {{app_name}}',
        'Hi {{display_name}},\n\nYour {{app_name}} account is ready.\n\nOpen the app to get started.',
        'WELCOME ABOARD', 'Keep your sign-in details private. You can review connected sign-in methods in the app.',
        'Initial social registration or initial email registration confirmation (once per account)'),
    'email-verification': MailTemplate(
        'Confirm your email for {{app_name}}',
        'Hi {{display_name}},\n\nConfirm this address to enable email sign-in for {{app_name}}.',
        'VERIFY YOUR EMAIL', 'This confirmation link expires in 24 hours and can be used once. If you did not request '
                             'it, you can ignore this email.',
        'Email registration, resend or explicit email-password linking'),
    'password-reset': MailTemplate(
        'Reset your {{app_name}} password',
        'Hi {{display_name}},\n\nYou asked to reset your {{app_name}} password. Choose a new one with the secure link below.',
        'RESET YOUR PASSWORD', 'This reset link expires in one hour and can be used once. If you did not request it, '
                               'your password has not changed; ignore this email.',
        'Eligible forgot-password request'),
    'password-changed': MailTemplate(
        'Your {{app_name}} password was changed',
        'Hi {{display_name}},\n\nYour {{app_name}} password has been updated and your other sign-in sessions have '
        'been signed out.',
        'PASSWORD UPDATED', 'If you did not make this change, request a password reset from the app and contact support.',
        'Successful password reset or change'),
    'identity-linked': MailTemplate(
        '{{provider}} added to your {{app_name}} sign-in',
        'Hi {{display_name}},\n\n{{provider}} is now linked to your {{app_name}} account.',
        'SIGN-IN METHOD CONNECTED', 'If you did not add this method, open the app directly and contact support. '
                                    'Never share your sign-in credentials.',
        'Successful new Google/Apple link or confirmed email-password link; once per identity, to a verified contact',
        variables=('provider',)),
    'security-alert': MailTemplate(
        'Check your {{app_name}} account access',
        'Hi {{display_name}},\n\nThere is an account security update to review in {{app_name}}. Open the app and '
        'check your sign-in methods and devices.',
        'ACCOUNT SECURITY', 'Open the app directly to review your account. Contact support if you do not recognize a change.',
        'Reserved; no automatic trigger currently enabled', automatic=False),
    'new-device': MailTemplate(
        'New sign-in to {{app_name}}',
        'Hi {{display_name}},\n\nYour {{app_name}} account was just signed in on a new device: {{device_name}} '
        '({{device_platform}}).\n\nIf this was you, there is nothing to do.',
        'NEW DEVICE', 'If this was not you, open the app, sign that device out under Devices and change your password.',
        'A sign-in from a device the account has not used before (not on the very first device)',
        variables=('device_name', 'device_platform'),
        fallbacks={'device_name': 'a new device', 'device_platform': 'unknown'},
        preview={'device_name': 'Pixel 9', 'device_platform': 'android'}),
    'method-removed': MailTemplate(
        '{{provider}} removed from your {{app_name}} sign-in',
        'Hi {{display_name}},\n\n{{provider}} can no longer be used to sign in to your {{app_name}} account.',
        'SIGN-IN METHOD REMOVED', 'If you did not remove it, open the app, check your devices and contact support.',
        'A sign-in method was removed from the account', variables=('provider',)),
    'account-deletion': MailTemplate(
        'Your {{app_name}} account will be deleted',
        'Hi {{display_name}},\n\nYou asked to delete your {{app_name}} account. It will be deleted for good on '
        '{{purge_date}}. Until then you can keep it with the button below or by signing in again.',
        'ACCOUNT DELETION', 'If you did not ask for this, use the button now and change your password.',
        'Account deletion requested (7 days to cancel)', variables=('purge_date',),
        fallbacks={'purge_date': 'in 7 days'}, preview={'purge_date': '2026-12-07'}),
}
CORE_KEYS = tuple(CORE)
PLACEHOLDER = re.compile(r'\{\{([a-z0-9_]+)\}\}')


def _brand_copy(product, key):
    """The Brand's copy overrides of one template as {locale: (subject, body)}."""
    value = product.brand.templates.get(key)
    if value is None:
        return {}
    if isinstance(value, tuple):
        return {'en': value}
    return dict(value)


def check_catalog(product):
    """Refuse product templates that clash with kit templates or use unknown placeholders (in any language)."""
    clash = set(product.mail_templates) & set(CORE)
    if clash:
        raise ConfigError('Product template names clash with kit templates')
    for key, value in product.brand.templates.items():
        if key not in CORE and key not in product.mail_templates:
            raise ConfigError('Brand copy for an unknown template')
        copies = {'en': value} if isinstance(value, tuple) else value
        if not hasattr(copies, 'items') or any(locale not in product.languages or not isinstance(pair, tuple)
                                               or len(pair) != 2 for locale, pair in copies.items()):
            raise ConfigError('Brand copy is (subject, body) per app language')
    for key in list(CORE) + list(product.mail_templates):
        if _template(product, key) is None:
            raise ConfigError('Missing template')
        allowed = set(_variables(product, key))
        for language in product.languages:
            for text in _copy(product, key, language) or ():
                if set(PLACEHOLDER.findall(text)) - allowed:
                    raise ConfigError('Template copy uses an unknown variable')


def _template(product, key):
    return CORE.get(key) or product.mail_templates.get(key)


def _copy(product, key, language='en'):
    """(subject, body) of a template in one language from code (Brand override, kit translation or the product's
    translations); None when that language has no copy of its own."""
    found = _template(product, key)
    brand = _brand_copy(product, key)
    if language in brand:
        return brand[language]
    if language == 'en':
        return found.subject, found.body
    if key in CORE:
        entry = locales.CORE_TEXTS.get(key, {}).get(language)
        return entry[:2] if entry else None
    return found.translations.get(language)


def _frame(product, key, language):
    """(status label, closing note, button label) of a template in one language."""
    found = _template(product, key)
    label, note = found.label, found.note
    if key in CORE and language in locales.CORE_TEXTS.get(key, {}):
        label, note = locales.CORE_TEXTS[key][language][2:]
    if key in MANAGED_ACTIONS:
        button = locales.BUTTONS[key].get(language) or locales.BUTTONS[key]['en']
    else:
        button = (found.action.labels.get(language) or found.action.label) if found.action else None
    return label, note, button


def _fallbacks(product, key, language):
    return {**_template(product, key).fallbacks, **locales.FALLBACKS.get(key, {}).get(language, {})}


def _variables(product, key):
    found = _template(product, key)
    return list(BASE_VARIABLES) + list(found.variables) + (['unsubscribe_url'] if found.unsubscribe else [])


def keys(identity):
    return list(CORE) + list(identity.product.mail_templates)


def template(identity, key):
    found = _template(identity.product, key)
    if found is None:
        raise AuthError('template_not_found', 404)
    return found


def variables(identity, key):
    template(identity, key)
    return _variables(identity.product, key)


def locale(identity, value):
    """A language the Admin asked for (missing = English); refused when the app does not speak it."""
    if value is None or value == '':
        return 'en'
    if not isinstance(value, str) or value not in identity.product.languages:
        raise AuthError('invalid_locale')
    return value


def validate(identity, key, value):
    template(identity, key)
    if not isinstance(value, dict) or set(value) - {'subject', 'body', 'expected_revision', 'actor', 'locale'}:
        raise AuthError('invalid_template')
    locale(identity, value.get('locale'))
    for name, limit in (('subject', 200), ('body', 12000)):
        text = value.get(name)
        if not isinstance(text, str) or not text.strip() or len(text) > limit or '\x00' in text:
            raise AuthError('invalid_template')
        if name == 'subject' and ('\r' in text or '\n' in text):
            raise AuthError('invalid_template')
        remaining = text
        for variable in variables(identity, key):
            remaining = remaining.replace('{{' + variable + '}}', '')
        if '{{' in remaining or '}}' in remaining:
            raise AuthError('unknown_template_variable')
    return value


def preview_context(identity, key, value):
    """Only public, bounded personalization fields for an Admin preview; never recipient, URL or token."""
    found = template(identity, key)
    allowed = {'display_name', 'provider'} | set(found.variables)
    if not isinstance(value, dict) or set(value) - allowed:
        raise AuthError('invalid_preview_context')
    if 'display_name' in value:
        name = value['display_name']
        if not isinstance(name, str) or not name.strip() or len(name) > 120 or any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
            raise AuthError('invalid_preview_context')
    if 'provider' in value and (not isinstance(value['provider'], str) or value['provider'] not in PROVIDER_LABELS):
        raise AuthError('invalid_preview_context')
    for name in set(value) - {'display_name', 'provider'}:
        item = value[name]
        newline_ok = name in found.multiline
        if not isinstance(item, str) or len(item) > 2000 or any(
                (ord(ch) < 32 and not (newline_ok and ch == '\n')) or ord(ch) == 127 for ch in item):
            raise AuthError('invalid_preview_context')
    return {'display_name': 'Alex', 'provider': 'google', **found.preview, 'preview': True, **value}


def _row(identity, c, key, language):
    return identity.one(c, 'SELECT subject,body,revision,updated_at FROM auth_email_templates WHERE template_key=:k '
                           'AND locale=:l', k=key, l=language)


def _effective(identity, c, key, language):
    """What is sent in one language: (subject, body, revision, updated_at, source, sent_in). A language with neither
    an Admin edit nor code copy is sent in English (source english_fallback, revision 0 for that language)."""
    row = _row(identity, c, key, language)
    if row:
        return row['subject'], row['body'], row['revision'], row['updated_at'], 'database', language
    copy = _copy(identity.product, key, language)
    if copy:
        return copy[0], copy[1], 0, None, 'code_default', language
    english = _row(identity, c, key, 'en')
    subject, body = (english['subject'], english['body']) if english else _copy(identity.product, key, 'en')
    return subject, body, 0, None, 'english_fallback', 'en'


def get(identity, key, c=None, language='en'):
    found = template(identity, key)
    if c is None:
        with identity.engine.connect() as connection:
            return get(identity, key, connection, language)
    subject, body, revision, updated_at, source, sent_in = _effective(identity, c, key, language)
    return dict(key=key, locale=language, subject=subject, body=body, revision=revision, updated_at=updated_at,
                source=source, sent_in=sent_in, variables=variables(identity, key),
                action_link_managed=key in MANAGED_ACTIONS, trigger=found.event, automatically_triggered=found.automatic)


def save(identity, key, value):
    validate(identity, key, value)
    language = locale(identity, value.get('locale'))
    revision, actor = value.get('expected_revision'), value.get('actor')
    if type(revision) is not int or revision < 0:
        raise AuthError('expected_revision_required')
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 120 or any(ord(x) < 32 for x in actor):
        raise AuthError('admin_actor_required')
    with identity.engine.begin() as c:
        params = dict(k=key, l=language, s=value['subject'], b=value['body'], r=revision, t=identity.now(), a=actor)
        if revision == 0:
            if _row(identity, c, key, language):
                raise AuthError('template_revision_conflict', 409)
            identity.execute(c, 'INSERT INTO auth_email_templates(template_key,locale,subject,body,revision,updated_at) '
                                'VALUES(:k,:l,:s,:b,1,:t)', **params)
        else:
            changed = identity.execute(c, 'UPDATE auth_email_templates SET subject=:s,body=:b,revision=revision+1,'
                                          'updated_at=:t WHERE template_key=:k AND locale=:l AND revision=:r',
                                       **params).rowcount
            if changed != 1:
                raise AuthError('template_revision_conflict', 409)
        identity.execute(c, 'INSERT INTO auth_template_revisions(template_key,locale,revision,subject,body,updated_at,'
                            'actor) VALUES(:k,:l,:r+1,:s,:b,:t,:a)', **params)
        return get(identity, key, c, language)


def product_action_url(identity, found, url):
    """A product email's button link: only the app's own public origin, path matching the template's pattern."""
    if url == PREVIEW_URL:
        return url
    public = urlsplit(identity.config['public_url'])
    if not isinstance(url, str) or not re.fullmatch(re.escape(public.scheme + '://' + public.netloc)
                                                    + found.action.path_pattern, url):
        raise AuthError('invalid_action_link')
    return url


def check_action_url(identity, key, url):
    """Check a button link; returns it unchanged or raises."""
    if not url:
        return None
    found = template(identity, key)
    if key not in MANAGED_ACTIONS and found.action is None:
        raise AuthError('invalid_action_link')
    if not isinstance(url, str):
        raise AuthError('invalid_action_link')
    if found.action is not None:
        return product_action_url(identity, found, url)
    if url == PREVIEW_URL:
        return url
    parsed = urlsplit(url)
    base = identity.config['public_url'].rstrip('/') + '/action'
    parts = parse_qs(parsed.fragment)
    token = parts.get('token', [])
    if (url.split('#', 1)[0] != base or parsed.query or parts.get('purpose') != [MANAGED_ACTIONS[key][1]]
            or set(parts) != {'purpose', 'token'} or len(token) != 1
            or not re.fullmatch(r'[A-Za-z0-9_-]{20,200}', token[0])):
        raise AuthError('invalid_action_link')
    return url


def _plain(value, fallback, limit=120):
    return ' '.join(re.sub(r'[\x00-\x1f\x7f]', ' ', str(value or '')).split())[:limit] or fallback


IMAGE_PATH = re.compile(r'/[A-Za-z0-9_.-]{1,40}(?:/[A-Za-z0-9_.-]{1,40}){0,4}')


def _row_of(line, origin):
    """One line of a row variable (MailTemplate.rows): a section head, a pair or a plain line. Images only as paths
    on the app's own public origin."""
    if line.startswith('# '):
        return dict(type='head', text=line[2:].strip())
    fields = [f.strip() for f in line.split(' | ')]
    if len(fields) == 5 and fields[0] and fields[3]:
        def image(path):
            return origin + path if IMAGE_PATH.fullmatch(path) and '..' not in path else ''
        return dict(type='pair', left=fields[0], left_image=image(fields[1]), chip=fields[2], right=fields[3],
                    right_image=image(fields[4]))
    return dict(type='line', text=line)


def _rows_text(rows):
    """The rows in the text part: heads with a blank line before them, pairs as 'left – right · chip'."""
    out = []
    for row in rows:
        if row['type'] == 'head':
            out.extend(([''] if out else []) + [row['text']])
        elif row['type'] == 'pair':
            out.append(f"{row['left']} – {row['right']}" + (f" · {row['chip']}" if row['chip'] else ''))
        else:
            out.append(row['text'])
    return '\n'.join(out)


def provider_label(provider, language='en', preview=False):
    """How a sign-in method is named in an email."""
    if provider in ('google', 'apple'):
        return PROVIDER_LABELS[provider]
    words = locales.words(language)
    if provider == 'email':
        return words['email_password']
    return 'Google' if preview else words['a_method']


def render(identity, key, value=None, action_url=None, context=None, language='en'):
    """Subject, text and HTML of one email in one language (English when that language has no copy). User data is
    plain text, interpolated once, escaped in HTML."""
    found = template(identity, key)
    brand = identity.product.brand
    language = identity.product.language(language)
    if value is not None:
        value = validate(identity, key, value)
    else:
        with identity.engine.connect() as c:
            subject, body, _revision, _updated, _source, language = _effective(identity, c, key, language)
        value = dict(subject=subject, body=body)
    words = locales.words(language)
    context = context or {}
    name = _plain(context.get('display_name'), words['someone'])
    provider = provider_label(context.get('provider'), language, bool(context.get('preview')))
    substitutions = {'app_name': brand.name, 'display_name': name, 'provider': provider}
    fallbacks = _fallbacks(identity.product, key, language)
    origin = '{0.scheme}://{0.netloc}'.format(urlsplit(identity.config['public_url']))
    drawn = {}  # row variable -> its rows, drawn in the HTML in place of its marker paragraph
    for variable in found.variables:
        if variable == 'provider':
            continue
        fallback = fallbacks.get(variable, '—')
        if variable in found.multiline:
            lines = [_plain(line, '') for line in str(context.get(variable) or '').split('\n')[:12]]
            lines = [line for line in lines if line]
            if variable in found.rows and lines:
                drawn[variable] = [_row_of(line, origin) for line in lines]
                substitutions[variable] = _rows_text(drawn[variable])
            else:
                substitutions[variable] = '\n'.join(lines) or fallback
        else:
            substitutions[variable] = _plain(context.get(variable), fallback)
    if found.unsubscribe:
        link = str(context.get('unsubscribe_url') or '')
        substitutions['unsubscribe_url'] = link if re.fullmatch(r'https?://[^\s<>"]{1,400}', link) \
            else words['app_settings'].format(app=brand.name)
    pattern = re.compile(r'\{\{(' + '|'.join(re.escape(v) for v in substitutions) + r')\}\}')

    def interpolate(text):
        # one pass: user data containing placeholder syntax is never evaluated again
        return pattern.sub(lambda m: substitutions[m[1]], text)

    subject, body = interpolate(value['subject']), interpolate(value['body'])
    # the HTML body: each row variable that stands as a paragraph of its own becomes a marker for its rows
    markers = {variable: '\x00' + variable for variable in drawn}
    paragraphs = []
    for part in value['body'].split('\n\n'):
        alone = PLACEHOLDER.fullmatch(part.strip())
        paragraphs.append(markers[alone[1]] if alone and alone[1] in markers else interpolate(part))
    html_body = '\n\n'.join(paragraphs)
    blocks = {markers[v]: rows for v, rows in drawn.items()}
    link = check_action_url(identity, key, action_url)
    environment = identity.config['environment']
    prefix = '' if environment == 'production' else '[' + environment.upper() + '] '
    label, note, button = _frame(identity.product, key, language)
    preheader = ' '.join(body.split('\n\n')[1:]).replace('\n', ' ')[:160] or subject
    year = datetime.fromtimestamp(identity.now(), timezone.utc).year
    # a product email someone can turn off is a notification, not an account email
    kind_line = words['notification'] if found.unsubscribe else words['account_email']
    markup = render_html(brand, title=subject, body=html_body, preheader=preheader, label=label, action_url=link,
                         action_label=button, security_note=note, environment=environment, year=year, lang=language,
                         kind_line=kind_line,
                         reason=(words['notification_reason'] if found.unsubscribe else words['reason']).format(app=brand.name),
                         blocks=blocks, show_action_url=found.action is None or found.action.show_url)
    text = brand.name + ' — ' + brand.tagline + '\n\n' + subject + '\n\n' + body
    if link:
        text += '\n\n' + button + ':\n' + link
    closing = (words['notification_reason'] if found.unsubscribe else words['never_password']).format(app=brand.name)
    text += ('\n\n' + note + '\n\n' + brand.footer + '\n' + brand.name + ' · ' + kind_line + ' · '
             + str(year) + '\n' + words['contact'] + ': ' + brand.contact_email + '\n' + closing)
    return dict(subject=prefix + brand.name + ' — ' + subject, text=text, html=markup, locale=language)
