"""What an app tells the kit about itself: one ProductConfig, built once at start-up.

Nothing in the kit asks which app it runs in. Every difference between the apps is a value or a hook here.
"""
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Optional, Tuple

ENVIRONMENTS = ('test', 'development', 'staging', 'production')
LAYOUTS = ('paper', 'console', 'cinema', 'matchday')
# the languages the kit speaks; English is the base every text falls back to
LANGUAGES = ('en', 'ro', 'fr', 'de', 'es', 'tr')

_NAME = re.compile(r'[a-z][a-z0-9_]{1,31}')
_COLUMN = re.compile(r'[a-z_][a-z0-9_]{0,63}')
_HEADER = re.compile(r'[A-Za-z0-9-]{1,64}')
_KEY = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}')
_VARIABLE = re.compile(r'[a-z][a-z0-9_]{0,39}')
_IMAGE_PATH = re.compile(r'/[A-Za-z0-9_.-]{1,40}(?:/[A-Za-z0-9_.-]{1,40}){0,4}')


class ConfigError(ValueError):
    """A configuration problem. The message is written here and never contains a configured value."""


@dataclass(frozen=True)
class Brand:
    """How the app's emails and small pages look and sign off."""
    name: str
    wordmark: str
    tagline: str
    contact_email: str
    layout: str = 'paper'
    background: str = '#f4f1ea'
    surface: str = '#ffffff'
    ink: str = '#1d1d1f'
    muted: str = '#5f5f66'
    line: str = '#dcd8cf'
    accent: str = '#23733b'
    button_ink: str = '#ffffff'
    radius: int = 16
    eyebrow: str = ''
    footer: str = ''
    sender_name: str = ''
    # copy overrides for kit and product templates: key -> (subject, body) for English, or
    # key -> {locale: (subject, body)} for several languages
    templates: Mapping[str, Any] = field(default_factory=dict)
    # 0.4.0, all optional (an app without them renders as with 0.3.0):
    # footer and tagline may also be {locale: text} (missing languages use English)
    # icons: template key -> image path on the app's public origin, drawn next to the heading
    icons: Mapping[str, str] = field(default_factory=dict)
    # looks: template key -> {locale: MailLook}; such an email is drawn as heading, line, fact rows, button, note
    looks: Mapping[str, Any] = field(default_factory=dict)
    # mark_icon: image path drawn before the wordmark; top_line: a line in the accent colour over the card
    mark_icon: str = ''
    top_line: bool = False
    # panel: background of the fact rows (default: surface); faint: the footer under the card (default: muted)
    panel: str = ''
    faint: str = ''
    # friendly_values: dates and device platforms in words ('Saturday 12 December', 'Android'), not '2026-12-12'
    friendly_values: bool = False
    # short_subject: '[DEV] ' instead of '[DEVELOPMENT] ', and no 'Name — ' when the subject already names the app
    short_subject: bool = False
    # time_zone of the times in emails (IANA name), when friendly_values is on
    time_zone: str = 'UTC'
    # a button on the welcome email: its address (any https address the app chooses) and label per locale
    welcome_url: str = ''
    welcome_label: Mapping[str, str] = field(default_factory=dict)
    unsubscribe_done: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Gata: nu mai primești aceste mailuri.', 'en': 'Done: you will not get these emails any more.'})
    unsubscribe_invalid: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Linkul nu e valid.', 'en': 'This link is not valid.'})
    unsubscribe_confirm: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Nu mai vrei aceste mailuri?', 'en': 'Stop these emails?'})
    unsubscribe_button: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Oprește-le', 'en': 'Stop them'})

    def palette(self, language='en'):
        """The plain values the email layout reads (no copy overrides), footer and tagline in one language."""
        names = ('name', 'wordmark', 'tagline', 'contact_email', 'layout', 'background', 'surface', 'ink', 'muted',
                 'line', 'accent', 'button_ink', 'radius', 'eyebrow', 'footer')
        values = {name: getattr(self, name) for name in names}
        values['footer'], values['tagline'] = self.text('footer', language), self.text('tagline', language)
        return values

    def text(self, name, language='en'):
        """footer or tagline in one language (a plain string is the same in every language)"""
        value = getattr(self, name)
        if isinstance(value, Mapping):
            return value.get(language) or value.get('en', '')
        return value

    def look(self, key, language='en'):
        """The MailLook of one email in one language (English when that language has none), or None."""
        found = self.looks.get(key)
        if not found:
            return None
        return found.get(language) or found.get('en')


@dataclass(frozen=True)
class Fact:
    """One row of an account email (Brand.looks): an icon, a name with an optional small line, and on the right an
    accent value or a chip. Texts may use the template's {{variables}}; icon may use {provider} (google, apple,
    email) and must be a path on the app's public origin. tone: accent, good, bad or blue."""
    icon: str
    name: str
    small: str = ''
    value: str = ''
    chip: str = ''
    tone: str = 'accent'
    step: str = ''
    # 0.4.1: the row is drawn only when this variable has a value (e.g. a size an older sender does not send)
    when: str = ''


@dataclass(frozen=True)
class MailLook:
    """How one account email looks in one language. The template's body gives the heading (its first paragraph)
    and the line under it (the rest); this adds what the Admin does not edit."""
    label: str = ''                 # the header label (default: the template's)
    facts: Tuple[Fact, ...] = ()
    facts_head: str = ''            # a small head over the rows
    countdown: Tuple[str, str, str] = ()   # account-deletion: (first day label, last day label, line under the days)
    note: str = ''                  # replaces the closing note; {{contact}} is the contact address as a link
    note_lead: str = ''             # bold words opening the note ('Not you?')
    note_tone: str = 'muted'        # muted or bad (a red bar)
    bold: Tuple[str, ...] = ()      # variables drawn bold in the line under the heading


@dataclass(frozen=True)
class ActionLink:
    """A button in a product email whose link must stay on the app's own public origin."""
    label: str
    path_pattern: str  # regular expression for the path, e.g. r'/join/[A-Za-z0-9]{4,32}'
    # the label in other languages: locale -> label (missing languages use label)
    labels: Mapping[str, str] = field(default_factory=dict)
    # the address also as text under the button, to copy when the button does not work
    show_url: bool = True


@dataclass(frozen=True)
class MailTemplate:
    """One email kind: default copy plus what the Admin template editor needs to know about it."""
    subject: str
    body: str
    label: str
    note: str
    event: str
    variables: Tuple[str, ...] = ()
    multiline: Tuple[str, ...] = ()
    # multiline variables drawn as rows in the HTML (email_layout): one per line, '# HEAD' for a section head,
    # 'left | /image | chip | right | /image' for a pair (images: paths on the app's public origin, '-' for none),
    # anything else a plain line; the text part gets 'left – right · chip'. Each must also be in multiline.
    rows: Tuple[str, ...] = ()
    fallbacks: Mapping[str, str] = field(default_factory=dict)
    preview: Mapping[str, str] = field(default_factory=dict)
    action: Optional[ActionLink] = None
    unsubscribe: bool = False
    automatic: bool = True
    # the same email in other languages: locale -> (subject, body); missing languages are sent in English
    translations: Mapping[str, Tuple[str, str]] = field(default_factory=dict)
    # 0.4.1: the status label and the closing note in other languages: locale -> text (missing: label / note)
    labels: Mapping[str, str] = field(default_factory=dict)
    notes: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class NotificationKind:
    """One kind of notification: what settings call it, what the phone shows, and its defaults.

    texts is either {'en': (title, body), 'ro': (...), ...} (any of LANGUAGES, English required) with {field}
    placeholders filled from the payload, or a function texts(lang, payload) -> (title, body). Leave it None when the
    caller always sends the text. A language without its own text gets the English one.
    """
    label: Mapping[str, str]
    texts: Any = None
    fields: Tuple[str, ...] = ()
    push_default: bool = True
    email_default: bool = False
    email_template: Optional[str] = None
    email_label: str = ''
    scoped: bool = False


@dataclass(frozen=True)
class Hooks:
    """Places where an app adds its own behaviour. Every hook is optional."""
    # (identity, connection, user_id) -> dict of extra access-token claims
    extra_claims: Optional[Callable] = None
    # (identity, connection, user_id) -> dict of extra fields on the user object
    extra_user_fields: Optional[Callable] = None
    # (identity, connection, user_id, provider, claims, verified_email_or_None) -> None
    after_social_sign_in: Optional[Callable] = None
    # (blueprint, identity, query) -> None; adds routes to the Admin contract
    admin_extend: Optional[Callable] = None
    # (identity, connection, user_id) -> None; deletes the app's own rows before the identity rows go
    delete_user_data: Optional[Callable] = None
    # (identity, notifications) -> Flask app; replaces the default app factory
    app_factory: Optional[Callable] = None


def _test_push():
    from .identity.locales import TEST_PUSH
    return TEST_PUSH


@dataclass(frozen=True)
class ProductConfig:
    """Everything that differs from one app to the next."""
    name: str
    brand: Brand
    issuer_pattern: str = '{product}-auth-{environment}'
    audience_pattern: str = '{product}-app-{environment}'
    user_key: str = 'id'
    identities_have_id: bool = True
    client_ip_header: str = 'CF-Connecting-IP'
    admin_prefix: str = '/api/admin/v1/{product}'
    # None: any audiences; 'single': exactly one Web client id in development; anything else: that exact id
    google_dev_audience: Optional[str] = None
    database_pattern: str = '{prefix}{product}_db'
    default_display_name: str = ''
    mail_templates: Mapping[str, MailTemplate] = field(default_factory=dict)
    invite_template: Optional[str] = None
    notification_kinds: Mapping[str, NotificationKind] = field(default_factory=dict)
    # the app has the notification tables: logout, device revoke and purge clear them
    uses_notifications: bool = True
    push_platforms: Tuple[str, ...] = ('ios', 'android')
    notifications_keep: int = 200
    test_push_texts: Mapping[str, Tuple[str, str]] = field(default_factory=lambda: dict(_test_push()))
    # the languages a person may choose (account locale, device locale); a subset of LANGUAGES with English
    languages: Tuple[str, ...] = LANGUAGES
    hooks: Hooks = field(default_factory=Hooks)

    def issuer(self, environment):
        return self.issuer_pattern.format(product=self.name, environment=environment)

    def audience(self, environment):
        return self.audience_pattern.format(product=self.name, environment=environment)

    def admin_url_prefix(self):
        return self.admin_prefix.format(product=self.name)

    def database_name(self, environment):
        prefixes = {'development': 'dev_', 'staging': 'staging_', 'production': '', 'test': 'test_'}
        return self.database_pattern.format(prefix=prefixes[environment], product=self.name)

    def display_name(self):
        return self.default_display_name or self.brand.name

    def language(self, value, default='en'):
        """value when it is one of the app's languages, else default."""
        return value if isinstance(value, str) and value in self.languages else default

    def validate(self):
        """Refuse a config the kit cannot run safely with. Raises ConfigError."""
        if not isinstance(self.name, str) or not _NAME.fullmatch(self.name):
            raise ConfigError('Invalid product name')
        if not _COLUMN.fullmatch(self.user_key):
            raise ConfigError('Invalid user key column')
        if not _HEADER.fullmatch(self.client_ip_header):
            raise ConfigError('Invalid client address header name')
        for pattern in (self.issuer_pattern, self.audience_pattern):
            if '{product}' not in pattern or '{environment}' not in pattern:
                raise ConfigError('Issuer and audience must name the product and the environment')
        if self.issuer('test') == self.audience('test'):
            raise ConfigError('Issuer and audience must differ')
        if not self.admin_url_prefix().startswith('/'):
            raise ConfigError('Admin prefix must start with /')
        if '{product}' not in self.database_pattern or '{prefix}' not in self.database_pattern:
            raise ConfigError('Database pattern must name the prefix and the product')
        if self.google_dev_audience is not None and (not isinstance(self.google_dev_audience, str)
                                                     or not self.google_dev_audience.strip()):
            raise ConfigError('Invalid Google development audience rule')
        brand = self.brand
        if not brand.name or not brand.wordmark or '@' not in brand.contact_email:
            raise ConfigError('Brand needs a name, a wordmark and a contact address')
        if brand.layout not in LAYOUTS:
            raise ConfigError('Unknown brand layout')
        self._validate_look()
        if not self.push_platforms or not set(self.push_platforms) <= {'ios', 'android', 'web'}:
            raise ConfigError('Invalid push platforms')
        if not 1 <= self.notifications_keep <= 10000:
            raise ConfigError('Invalid notification list size')
        if 'en' not in self.test_push_texts:
            raise ConfigError('Test push needs an English text')
        if (not isinstance(self.languages, tuple) or 'en' not in self.languages
                or not set(self.languages) <= set(LANGUAGES) or len(set(self.languages)) != len(self.languages)):
            raise ConfigError('Languages must be a tuple of kit languages with English')
        self._validate_templates()
        self._validate_kinds()

    def _validate_look(self):
        brand = self.brand
        for name in ('footer', 'tagline'):
            value = getattr(brand, name)
            if isinstance(value, Mapping):
                if 'en' not in value or not set(value) <= set(LANGUAGES):
                    raise ConfigError('Footer and tagline per language need English')
            elif not isinstance(value, str):
                raise ConfigError('Footer and tagline are text')
        paths = list(brand.icons.values()) + ([brand.mark_icon] if brand.mark_icon else [])
        for key, looks in brand.looks.items():
            if not isinstance(looks, Mapping) or 'en' not in looks or not set(looks) <= set(LANGUAGES):
                raise ConfigError('Mail looks are per language, with English')
            for look in looks.values():
                if not isinstance(look, MailLook) or look.note_tone not in ('muted', 'bad'):
                    raise ConfigError('Invalid mail look')
                if look.countdown and len(look.countdown) != 3:
                    raise ConfigError('A countdown is (first label, last label, line)')
                for fact in look.facts:
                    if not isinstance(fact, Fact) or fact.tone not in ('accent', 'good', 'bad', 'blue'):
                        raise ConfigError('Invalid mail fact')
                    paths.append(fact.icon.replace('{provider}', 'google'))
        for path in paths:
            if not isinstance(path, str) or not _IMAGE_PATH.fullmatch(path) or '..' in path:
                raise ConfigError('Mail images are paths on the app\'s public origin')
        if brand.welcome_url and not re.fullmatch(r'https://[^\s<>"]{1,400}', brand.welcome_url):
            raise ConfigError('The welcome button needs an https address')
        if brand.welcome_url and 'en' not in brand.welcome_label:
            raise ConfigError('The welcome button needs an English label')
        if brand.friendly_values:
            try:
                from zoneinfo import ZoneInfo
                ZoneInfo(brand.time_zone)
            except Exception:
                raise ConfigError('Unknown time zone') from None

    def _validate_templates(self):
        for key, template in self.mail_templates.items():
            if not _KEY.fullmatch(key) or not isinstance(template, MailTemplate):
                raise ConfigError('Invalid product mail template')
            for name in template.variables + template.multiline:
                if not _VARIABLE.fullmatch(name) or name in ('token', 'password', 'action_url', 'recipient'):
                    raise ConfigError('Invalid template variable')
            if not set(template.multiline) <= set(template.variables):
                raise ConfigError('Multiline variables must be declared variables')
            if not set(template.rows) <= set(template.multiline):
                raise ConfigError('Row variables must be multiline variables')
            if template.action is not None and (not isinstance(template.action.labels, Mapping)
                                                or not set(template.action.labels) <= set(self.languages)):
                raise ConfigError('Button labels are per app language')
            for texts in (template.labels, template.notes):
                if not isinstance(texts, Mapping) or not set(texts) <= set(LANGUAGES) or \
                        any(not isinstance(text, str) or not text.strip() for text in texts.values()):
                    raise ConfigError('Template labels and notes are texts per kit language')
            translations = template.translations
            if not isinstance(translations, Mapping) or not set(translations) <= set(LANGUAGES) - {'en'} \
                    or any(not isinstance(pair, tuple) or len(pair) != 2 for pair in translations.values()):
                raise ConfigError('Template translations are (subject, body) pairs of other kit languages')
            if template.action is not None:
                try:
                    re.compile(template.action.path_pattern)
                except re.error:
                    raise ConfigError('Invalid action link pattern') from None
                if not template.action.path_pattern.startswith('/'):
                    raise ConfigError('Action link pattern must start with /')
        if self.invite_template is not None:
            template = self.mail_templates.get(self.invite_template)
            if template is None or template.action is None:
                raise ConfigError('The invite template must be a product template with an action link')

    def _validate_kinds(self):
        for key, kind in self.notification_kinds.items():
            if not _KEY.fullmatch(key) or not isinstance(kind, NotificationKind):
                raise ConfigError('Invalid notification kind')
            if not isinstance(kind.label, Mapping) or 'en' not in kind.label or not set(kind.label) <= set(LANGUAGES):
                raise ConfigError('Notification kinds need an English label')
            if kind.texts is not None and not callable(kind.texts):
                if not isinstance(kind.texts, Mapping) or 'en' not in kind.texts or not set(kind.texts) <= set(LANGUAGES):
                    raise ConfigError('Notification texts need English')
                if any(len(pair) != 2 for pair in kind.texts.values()):
                    raise ConfigError('Notification texts are (title, body) pairs')
            if kind.email_template is not None:
                template = self.mail_templates.get(kind.email_template)
                if template is None or not template.unsubscribe:
                    raise ConfigError('A notification email template must be a product template with unsubscribe')
