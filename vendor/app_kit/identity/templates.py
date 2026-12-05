"""Versioned email templates: the same code renders Admin previews and the real messages.

Kit templates (account emails) are defined here with neutral English copy and in every kit language (locales.py);
the app's Brand may replace their copy and the app adds its own templates (invites, product mails) through
ProductConfig.mail_templates (other languages in MailTemplate.translations). Admin edits are stored per (template,
language) as revisions in auth_email_templates / auth_template_revisions. English is the base: a language without
copy of its own is sent in English.
"""
import re
from datetime import date, datetime, timedelta, timezone
from html import escape
from urllib.parse import parse_qs, urlsplit

from ..config import ConfigError, MailTemplate
from . import locales
from .email_layout import render_html, render_look_html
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
        variables=('device_name', 'device_platform', 'signed_in_at'),
        fallbacks={'device_name': 'a new device', 'device_platform': 'unknown', 'signed_in_at': 'just now'},
        preview={'device_name': 'Pixel 9', 'device_platform': 'android', 'signed_in_at': '2026-12-05T06:12:00Z'}),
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
        'Account deletion requested (7 days to cancel)', variables=('purge_date', 'purge_day', 'purge_day_long'),
        fallbacks={'purge_date': 'in 7 days', 'purge_day': 'in 7 days', 'purge_day_long': 'in 7 days'}, preview={'purge_date': '2026-12-07'}),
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
    for key, looks in product.brand.looks.items():
        if _template(product, key) is None:
            raise ConfigError('Mail look for an unknown template')
        allowed = set(_variables(product, key)) | {'contact'}
        for look in looks.values():
            texts = [look.label, look.facts_head, look.note, look.note_lead] + list(look.countdown[2:])
            texts += [getattr(fact, name) for fact in look.facts for name in ('name', 'small', 'value', 'chip', 'step')]
            if any(set(PLACEHOLDER.findall(text)) - allowed for text in texts):
                raise ConfigError('Mail look uses an unknown variable')
            if any(fact.when and fact.when not in allowed for fact in look.facts):
                raise ConfigError('Mail look uses an unknown variable')
    for key in product.brand.icons:
        if _template(product, key) is None:
            raise ConfigError('Mail icon for an unknown template')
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
    elif key not in CORE:
        # a product template's own label and note in this language (MailTemplate.labels / notes, 0.4.1)
        label, note = found.labels.get(language, label), found.notes.get(language, note)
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


ISO_DAY = re.compile(r'(\d{4})-(\d{2})-(\d{2})')
ISO_TIME = re.compile(r'(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::\d{2})?Z?')


def _day(value):
    """A date from 'YYYY-MM-DD', or None."""
    found = ISO_DAY.fullmatch(str(value or ''))
    try:
        return date(*map(int, found.groups())) if found else None
    except ValueError:
        return None


def long_date(day, language):
    """'Saturday 12 December', 'sâmbătă, 12 decembrie', …"""
    return locales.DATE_LONG[language].format(weekday=locales.WEEKDAYS[language][day.weekday()], day=day.day,
                                              month=locales.MONTHS[language][day.month - 1])


def short_date(day, language):
    """'12 Dec', '12 dec.', …"""
    return locales.DATE_SHORT[language].format(day=day.day, month=locales.SHORT_MONTHS[language][day.month - 1])


def day_month(day, language):
    """'12 December', '12 decembrie', …"""
    return locales.DAY_MONTH[language].format(day=day.day, month=locales.MONTHS[language][day.month - 1])


def _moment(value, language, zone):
    """'5 Dec · 06:12 UTC' from an ISO UTC time, in the brand's time zone; None when it is not one."""
    found = ISO_TIME.fullmatch(str(value or ''))
    if not found:
        return None
    try:
        moment = datetime(*map(int, found.groups()), tzinfo=timezone.utc)
    except ValueError:
        return None
    if zone != 'UTC':
        from zoneinfo import ZoneInfo
        moment = moment.astimezone(ZoneInfo(zone))
    return f"{short_date(moment.date(), language)} · {moment:%H:%M} {moment.tzname() if zone != 'UTC' else 'UTC'}"


def _friendly(brand, key, substitutions, language):
    """0.4.0 values: purge_day from purge_date (the same text unless friendly_values), and with friendly_values the
    dates, the sign-in time and the device platform in words."""
    if key != 'account-deletion' and key != 'new-device':
        return
    day = _day(substitutions.get('purge_date'))
    friendly_day = brand.friendly_values and day
    if 'purge_day' in substitutions:
        substitutions['purge_day'] = short_date(day, language) if friendly_day else substitutions['purge_date']
    if 'purge_day_long' in substitutions:
        substitutions['purge_day_long'] = day_month(day, language) if friendly_day else substitutions['purge_date']
    if not brand.friendly_values:
        return
    if day:
        substitutions['purge_date'] = long_date(day, language)
    if 'signed_in_at' in substitutions:
        substitutions['signed_in_at'] = _moment(substitutions['signed_in_at'], language, brand.time_zone) or \
            substitutions['signed_in_at']
    if 'device_platform' in substitutions:
        platform = substitutions['device_platform']
        substitutions['device_platform'] = locales.PLATFORMS.get(platform.lower(), platform)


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
    raw_purge = substitutions.get('purge_date')
    _friendly(brand, key, substitutions, language)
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
    show_url = found.action is None or found.action.show_url
    if key == 'welcome' and brand.welcome_url and not link:
        # Brand.welcome_url: the app's own button on the welcome email (no copy-the-link line)
        link, show_url = brand.welcome_url, False
        button = brand.welcome_label.get(language) or brand.welcome_label['en']
    preheader = ' '.join(body.split('\n\n')[1:]).replace('\n', ' ')[:160] or subject
    year = datetime.fromtimestamp(identity.now(), timezone.utc).year
    # a product email someone can turn off is a notification, not an account email
    kind_line = words['notification'] if found.unsubscribe else words['account_email']
    reason = (words['notification_reason'] if found.unsubscribe else words['reason']).format(app=brand.name)
    hero = _image(brand.icons.get(key, ''), origin)
    look = brand.look(key, language)
    extra = ''
    if look:
        markup, extra, note = _render_look(brand, key, look, value['body'], substitutions, interpolate, context,
                                           raw_purge, origin, dict(
            lang=language, title=subject, preheader=preheader, label=look.label or label, hero=hero,
            action_url=link, action_label=button, show_action_url=show_url, environment=environment, year=year,
            kind_line=kind_line, reason=reason, mark_url=_image(brand.mark_icon, origin)))
        note = note or ''
    else:
        markup = render_html(brand, title=subject, body=html_body, preheader=preheader, label=label, action_url=link,
                             action_label=button, security_note=note, environment=environment, year=year,
                             lang=language, kind_line=kind_line, reason=reason, blocks=blocks,
                             show_action_url=show_url, hero=hero or None)
    # with a look the body already opens with the heading: the subject is not repeated over it (0.4.1)
    text = brand.name + ' — ' + brand.text('tagline', language) + '\n\n' + ('' if look else subject + '\n\n') + body + extra
    if link:
        text += '\n\n' + button + ':\n' + link
    closing = (words['notification_reason'] if found.unsubscribe else words['never_password']).format(app=brand.name)
    text += ('\n\n' + note + '\n\n' + brand.text('footer', language) + '\n' + brand.name + ' · ' + kind_line + ' · '
             + str(year) + '\n' + words['contact'] + ': ' + brand.contact_email + '\n' + closing)
    if brand.short_subject:
        # '[DEV] ' and no 'Name — ' when the subject already names the app
        prefix = '' if environment == 'production' else '[' + {'development': 'DEV'}.get(
            environment, environment.upper()) + '] '
        full = subject if brand.name.lower() in subject.lower() else brand.name + ' · ' + subject
        return dict(subject=prefix + full, text=text, html=markup, locale=language)
    return dict(subject=prefix + brand.name + ' — ' + subject, text=text, html=markup, locale=language)


def _image(path, origin):
    """An image path of the Brand as an absolute address on the app's public origin ('' when there is none)."""
    return origin + path if path and IMAGE_PATH.fullmatch(path) and '..' not in path else ''


def _render_look(brand, key, look, raw_body, substitutions, interpolate, context, raw_purge, origin, frame):
    """(html, text lines after the body, closing note) of an email drawn with a MailLook: the body's first paragraph
    is the heading, the rest the line under it."""
    parts = [part for part in raw_body.split('\n\n') if part.strip()]
    heading = interpolate(parts[0]).strip() if parts else frame['title']
    ink = escape(brand.ink, quote=True)

    def rich(text):
        # escaped text; the look's bold variables drawn bold
        out, at = [], 0
        for m in PLACEHOLDER.finditer(text):
            out.append(escape(text[at:m.start()]))
            name = m[1]
            if name in substitutions:
                piece = escape(substitutions[name])
                out.append(f'<b style="color:{ink};">{piece}</b>' if name in look.bold else piece)
            else:
                out.append(escape(m[0]))
            at = m.end()
        out.append(escape(text[at:]))
        return ''.join(out).replace('\n', '<br>')
    sub_html = '<br>'.join(rich(part.strip()) for part in parts[1:])
    provider = context.get('provider') if context.get('provider') in PROVIDER_LABELS else (
        'google' if context.get('preview') else 'email')
    facts, lines = [], []
    for fact in look.facts:
        if fact.when and not str(substitutions.get(fact.when) or '').strip():
            continue
        item = dict(icon=_image(fact.icon.replace('{provider}', provider), origin), step=fact.step,
                    name=interpolate(fact.name), small=interpolate(fact.small), value=interpolate(fact.value),
                    chip=interpolate(fact.chip), tone=fact.tone)
        facts.append(item)
        lines.append((item['step'] + '. ' if item['step'] else '') + item['name']
                     + (' (' + item['small'] + ')' if item['small'] else '') + ': ' + (item['value'] or item['chip']))
    countdown = None
    day = _day(raw_purge)
    if look.countdown and day:
        days = [str((day - timedelta(days=7 - i)).day) for i in range(8)]
        countdown = (days, look.countdown[0], look.countdown[1], interpolate(look.countdown[2]))
    note_html, note = '', None
    if look.note:
        # {{unsubscribe_url}} (0.4.1): a short link in the note ('Stop these emails'); the text part keeps the address
        unsubscribe = substitutions.get('unsubscribe_url', '')
        text = interpolate(look.note.replace('{{unsubscribe_url}}', '\x00'))
        mail = escape(brand.contact_email, quote=True)
        link = (f'<a href="mailto:{mail}" style="color:{escape(brand.accent, quote=True)};text-decoration:underline;">'
                f'{mail}</a>')
        note_html = escape(text).replace('{{contact}}', link)
        if re.fullmatch(r'https?://[^\s<>"]{1,400}', unsubscribe):
            stop = (f'<a href="{escape(unsubscribe, quote=True)}" style="color:inherit;text-decoration:underline;">'
                    f'{escape(locales.words(frame["lang"])["stop_link"])}</a>')
        else:
            stop = escape(unsubscribe)
        note_html = note_html.replace('\x00', stop)
        text = text.replace('\x00', unsubscribe)
        if look.note_lead:
            note_html = f'<b style="color:{ink};">{escape(interpolate(look.note_lead))}</b> ' + note_html
        note = ((interpolate(look.note_lead) + ' ') if look.note_lead else '') + text.replace('{{contact}}',
                                                                                             brand.contact_email)
    html = render_look_html(brand, heading=heading, sub_html=sub_html, facts=facts, facts_head=interpolate(
        look.facts_head), countdown=countdown, note_html=note_html, note_tone=look.note_tone, **frame)
    extra = ''
    if countdown:
        extra += '\n\n' + countdown[3]
    if lines:
        extra += '\n\n' + ((interpolate(look.facts_head) + '\n') if look.facts_head else '') + '\n'.join(lines)
    return html, extra, note
