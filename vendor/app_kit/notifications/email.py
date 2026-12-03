"""The generic notification email: a notification in the account emails' look, with a one-click unsubscribe."""
import re

from ..identity.email_layout import render_html
from ..identity.locales import words


def notification_email(identity, payload, year, language='en'):
    """Subject, text and HTML for one notification in one language. The kind's label is the status line, the title
    the heading, the body the text, and a closing line says where it is turned off."""
    brand = identity.product.brand
    kinds = identity.product.notification_kinds
    language = identity.product.language(language)
    say = words(language)
    kind = kinds.get(payload.get('kind'))
    title = payload.get('title') or brand.name
    subject = (payload.get('subject') or '').strip()
    heading = f'{title}: {subject}' if subject else title
    body = f"{payload.get('body', '')}\n\n" + say['open_app'].format(app=brand.name)
    environment = identity.config['environment']
    prefix = '' if environment == 'production' else '[' + environment.upper() + '] '
    note = say['notification_note'].format(app=brand.name)
    link = str(payload.get('unsubscribe_url') or '')
    if re.fullmatch(r'https?://[^\s<>"]{1,400}', link):
        note += say['one_click'].format(link=link)
    label = (kind.email_label if kind and kind.email_label else str(payload.get('kind', 'notification')).upper())
    html = render_html(brand, title=heading, body=body, preheader=str(payload.get('body', ''))[:160], label=label,
                       action_url=None, action_label=None, security_note=note, environment=environment, year=year,
                       kind_line=say['notification'], reason=say['notification_reason'].format(app=brand.name),
                       lang=language)
    text = f"{brand.name} — {heading}\n\n{body}\n\n{note}\n"
    return dict(subject=f'{prefix}{brand.name} — {heading}', text=text, html=html)
