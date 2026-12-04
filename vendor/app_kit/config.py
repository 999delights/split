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
    unsubscribe_done: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Gata: nu mai primești aceste mailuri.', 'en': 'Done: you will not get these emails any more.'})
    unsubscribe_invalid: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Linkul nu e valid.', 'en': 'This link is not valid.'})
    unsubscribe_confirm: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Nu mai vrei aceste mailuri?', 'en': 'Stop these emails?'})
    unsubscribe_button: Mapping[str, str] = field(default_factory=lambda: {
        'ro': 'Oprește-le', 'en': 'Stop them'})

    def palette(self):
        """The plain values the email layout reads (no copy overrides)."""
        names = ('name', 'wordmark', 'tagline', 'contact_email', 'layout', 'background', 'surface', 'ink', 'muted',
                 'line', 'accent', 'button_ink', 'radius', 'eyebrow', 'footer')
        return {name: getattr(self, name) for name in names}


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
