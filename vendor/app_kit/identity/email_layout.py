"""Table-based email HTML with inline fallbacks; no scripts, and no remote resources except the app's own images
in rows (on its public origin).

The look comes from the app's Brand (app_kit.config.Brand); four layouts share one structure:
- a header line: the wordmark (in the layout's style) and the email's label;
- the heading, split in two when it reads 'Name: what' ('LaLiga' over '4 matches to pick by Saturday');
- the text, where a line 'Words: https://…' becomes a short link 'Words' (the address stays in the text part);
- rows (templates.render): section heads and 'left | image | chip | right | image' pairs, one per line;
- a full-width button, then one quiet footer.
Colours are also given as gradient images: Gmail on a phone in dark mode inverts plain colours (a dark email turned
light), never images."""
import re
from html import escape

URL = re.compile(r'https?://[^\s<>"]{1,400}')
# 'Stop these reminders for this group: https://…' → the words are the link
LABELLED = re.compile(r'(?P<words>[^.!?:\n]{1,80}):\s*(?P<url>https?://[^\s<>"]{1,400})\s*$')


def _esc(value):
    return escape(str(value), quote=True)


def _paint(color):
    """background in a way Gmail's dark mode keeps (an image is never inverted)"""
    return f'background-color:{color};background-image:linear-gradient({color},{color});'


def _short(url):
    """what a bare address shows: its host and a hint of the rest"""
    host = re.sub(r'^https?://', '', url).split('/', 1)
    return host[0] + ('/…' if len(host) > 1 and host[1] else '')


def _line(text, link_color):
    """one line of text as HTML: escaped, its addresses as short links"""
    found = LABELLED.search(text)
    style = f'color:{link_color};text-decoration:underline;'
    if found and found['words'].strip():
        before, words = text[:found.start()], found['words']
        lead = words[:len(words) - len(words.lstrip())]
        return (_line(before, link_color) + _esc(lead) + f'<a href="{_esc(found["url"])}" style="{style}">'
                + _esc(words.strip()) + '</a>')
    out, at = [], 0
    for m in URL.finditer(text):
        out.append(_esc(text[at:m.start()]))
        out.append(f'<a href="{_esc(m[0])}" style="{style}word-break:break-all;">{_esc(_short(m[0]))}</a>')
        at = m.end()
    out.append(_esc(text[at:]))
    return ''.join(out)


def _rows(rows, p):
    """the rows of a list: section heads and pairs (an image may be missing)"""
    out, previous = [], None
    name = f'font-size:14px;line-height:18px;font-weight:bold;color:{p["ink"]};'

    def image(src, align):
        if not src:
            return f'<td width="32" style="font-size:0;line-height:0;">&nbsp;</td>'
        return (f'<td width="32" valign="middle" align="{align}"><img src="{_esc(src)}" width="28" height="28" alt="" '
                'style="display:block;width:28px;height:28px;border:0;outline:none;text-decoration:none;"></td>')
    for row in rows:
        if row['type'] == 'head':
            top = '6' if previous is None else '20'
            out.append(f'<tr><td style="padding:{top}px 0 2px;font-size:11px;line-height:16px;font-weight:bold;'
                       f'letter-spacing:2px;color:{p["muted"]};">{_esc(row["text"])}</td></tr>')
        elif row['type'] == 'pair':
            line = f'border-top:1px solid {p["line"]};' if previous == 'pair' else ''
            out.append(
                f'<tr><td style="padding:11px 0;{line}"><table role="presentation" width="100%" cellpadding="0" '
                'cellspacing="0" style="table-layout:fixed;"><tr>'
                + image(row['left_image'], 'left')
                + f'<td valign="middle" style="{name}word-break:break-word;">{_esc(row["left"])}</td>'
                f'<td width="58" align="center" valign="middle"><span style="display:inline-block;padding:4px 6px;'
                f'border-radius:8px;{_paint(p["line"])}font-size:14px;line-height:18px;font-weight:bold;'
                f'color:{p["accent"]};white-space:nowrap;">{_esc(row["chip"])}</span></td>'
                f'<td valign="middle" align="right" style="{name}word-break:break-word;">{_esc(row["right"])}</td>'
                + image(row['right_image'], 'right') + '</tr></table></td></tr>')
        else:
            out.append(f'<tr><td style="padding:8px 0;font-size:15px;line-height:22px;color:{p["ink"]};">'
                       f'{_line(row["text"], p["ink"])}</td></tr>')
        previous = row['type']
    return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 18px;">'
            + ''.join(out) + '</table>')


def render_html(brand, *, title, body, preheader, label, action_url, action_label,
                security_note, environment, year,
                kind_line='Account email', reason=None, lang='en', blocks=None, show_action_url=True):
    """One email as HTML in one language (lang: the html lang and the kit's fixed words). kind_line and reason
    change the small footer (e.g. for notification emails). blocks: {paragraph text: rows} for paragraphs that are
    drawn as rows (templates.render puts a marker paragraph in the body). show_action_url: the button's address
    also as text under it (the account emails' links, to copy when a button does not work)."""
    from .locales import words
    b = brand.palette()
    p = {key: _esc(value) for key, value in b.items()}
    blocks = blocks or {}
    pieces = [part for part in body.split('\n\n') if part.strip()]
    # a closing line that is only a link ('Stop these reminders for this group: https://…') goes to the footer
    closing = ''
    if pieces and '\n' not in pieces[-1].strip() and LABELLED.fullmatch(pieces[-1].strip()) and \
            not LABELLED.fullmatch(pieces[-1].strip())['words'].strip().endswith(('.', '!', '?')):
        closing = _line(pieces.pop().strip(), p['muted'])
    parts, after_rows, button_at = [], False, None
    for part in pieces:
        if part.strip() in blocks:
            parts.append(_rows(blocks[part.strip()], p))
            after_rows, button_at = True, len(parts)
        elif after_rows:
            # what follows a list of rows is a quiet line under the button
            parts.append(f'<p style="margin:0 0 12px;font-size:13px;line-height:20px;text-align:center;color:{p["muted"]};'
                         'word-break:break-word;">' + '<br>'.join(_line(line, p['muted']) for line in part.split('\n'))
                         + '</p>')
        else:
            parts.append('<p style="margin:0 0 18px;font-size:16px;line-height:25px;word-break:break-word;'
                         'overflow-wrap:anywhere;">' + '<br>'.join(_line(line, p['ink']) for line in part.split('\n'))
                         + '</p>')
    paragraphs = ''.join(parts)
    mark_style = 'font-family:Arial,Helvetica,sans-serif;font-weight:900;font-size:22px;line-height:28px;'
    mark_style += {'console': 'letter-spacing:4px;', 'cinema': 'font-family:Arial Black,Arial,Helvetica,sans-serif;'
                   'letter-spacing:-1px;', 'matchday': 'letter-spacing:3px;font-style:italic;'}.get(
        b['layout'], 'letter-spacing:-0.5px;')
    accent_label = p['accent'] if b['layout'] != 'paper' else '#23733b'
    radius = '4' if b['layout'] == 'console' else '12'
    # the heading: 'LaLiga: 4 matches to pick by Saturday' → 'LaLiga' over the rest
    head, _, sub = str(title).partition(': ')
    if not sub or len(head) > 40:
        head, sub = str(title), ''
    heading = (f'<h1 class="heading" style="margin:0;font-size:28px;line-height:34px;letter-spacing:-0.5px;'
               f'font-weight:700;word-break:break-word;overflow-wrap:anywhere;color:{p["ink"]};">{_esc(head)}</h1>')
    if sub:
        heading += (f'<p style="margin:6px 0 0;font-size:16px;line-height:23px;color:{p["muted"]};'
                    f'word-break:break-word;">{_esc(sub)}</p>')
    action = ''
    if action_url:
        action = ('<tr><td class="pad" style="padding:4px 28px ' + ('14' if button_at is not None else '20') + 'px;"><table role="presentation" width="100%" '
                  'cellpadding="0" cellspacing="0"><tr><td align="center" bgcolor="' + p['accent'] + '" '
                  'style="border-radius:' + radius + 'px;' + _paint(p['accent']) + '">'
                  '<a href="' + _esc(action_url) + '" style="display:block;padding:15px 20px;'
                  'border-radius:' + radius + 'px;font-family:Arial,Helvetica,sans-serif;'
                  'font-size:16px;line-height:22px;font-weight:bold;text-decoration:none;color:' + p['button_ink']
                  + ';">' + _esc(action_label) + '</a></td></tr></table>')
        if show_action_url:
            action += ('<p style="margin:16px 0 6px;font-size:12px;line-height:19px;color:' + p['muted'] + ';">'
                       + _esc(words(lang)['copy_link']) + '</p>'
                       '<p style="margin:0;font-size:12px;line-height:19px;word-break:break-all;overflow-wrap:anywhere;'
                       'word-wrap:break-word;"><a href="' + _esc(action_url) + '" style="color:' + p['muted'] + ';'
                       'text-decoration:underline;word-break:break-all;overflow-wrap:anywhere;word-wrap:break-word;">'
                       + _esc(action_url) + '</a></p>')
        action += '</td></tr>'
    env = '' if environment == 'production' else _esc({'development': 'DEV'}.get(environment, environment.upper())) + ' · '
    note = _line(str(security_note), p['muted']) + (' ' + closing if closing else '')
    if button_at is not None and action:
        # rows, the button under them, then the quiet lines
        top, rest = ''.join(parts[:button_at]), ''.join(parts[button_at:])
        body_rows = (f'<tr><td class="pad" style="padding:0 28px 2px;color:{p["ink"]};">{top}</td></tr>{action}'
                     + (f'<tr><td class="pad" style="padding:0 28px 10px;color:{p["ink"]};">{rest}</td></tr>' if rest else ''))
    else:
        body_rows = f'<tr><td class="pad" style="padding:0 28px 2px;color:{p["ink"]};">{paragraphs}</td></tr>{action}'
    return f'''<!doctype html>
<html lang="{_esc(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="x-apple-disable-message-reformatting"><meta name="format-detection" content="telephone=no,date=no,address=no,email=no">
<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">
<title>{_esc(title)}</title><style>
body,table,td,a {{-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;}}
table,td {{mso-table-lspace:0pt;mso-table-rspace:0pt;}}
body {{margin:0!important;padding:0!important;}}
a[x-apple-data-detectors] {{color:inherit!important;text-decoration:none!important;}}
@media screen and (max-width:620px) {{.outer {{padding:16px 8px!important;}}.pad {{padding-left:20px!important;padding-right:20px!important;}}}}
</style></head>
<body bgcolor="{p['background']}" style="{_paint(b['background'])}margin:0;padding:0;font-family:Arial,Helvetica,sans-serif;color:{p['ink']};">
<div style="display:none;font-size:1px;line-height:1px;color:{p['background']};max-height:0;max-width:0;opacity:0;overflow:hidden;mso-hide:all;">{_esc(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{p['background']}" style="{_paint(b['background'])}"><tr><td class="outer" align="center" style="padding:32px 16px;">
<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0"><tr><td><![endif]-->
<table class="frame" role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{p['surface']}" style="width:100%;max-width:600px;table-layout:fixed;{_paint(b['surface'])}border:1px solid {p['line']};border-radius:{p['radius']}px;">
<tr><td class="pad" style="padding:22px 28px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td valign="middle" style="color:{p['ink']};{mark_style}white-space:nowrap;padding-right:12px;">{p['wordmark']}</td>
<td valign="middle" align="right" style="font-size:10px;line-height:16px;font-weight:bold;letter-spacing:2px;color:{accent_label};">{env}{_esc(label)}</td></tr></table></td></tr>
<tr><td class="pad" style="padding:22px 28px 18px;">{heading}</td></tr>
{body_rows}
<tr><td class="pad" style="padding:0 28px 22px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="border-top:1px solid {p['line']};padding-top:14px;font-size:12px;line-height:19px;color:{p['muted']};">{note}</td></tr></table></td></tr>
</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;"><tr><td align="center" style="padding:16px 20px 0;font-size:11px;line-height:18px;color:{p['muted']};">{(p['footer'] + '<br>') if p['footer'] else ''}{p['name']} · {_esc(kind_line)} · {_esc(year)} · <a href="mailto:{p['contact_email']}" style="color:{p['muted']};text-decoration:underline;word-break:break-all;">{p['contact_email']}</a><br>{_esc(reason) if reason else 'You received this email about your ' + p['name'] + ' account. ' + p['name'] + ' will never ask for your password by email.'}</td></tr></table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>'''
