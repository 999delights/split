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


def _image(src, size):
    return (f'<img src="{_esc(src)}" width="{size}" height="{size}" alt="" style="display:block;width:{size}px;'
            f'height:{size}px;border:0;outline:none;text-decoration:none;">')


def _top_line(brand, p):
    """Brand.top_line: a 3 px line in the accent colour over the card (nothing without it)"""
    if not brand.top_line:
        return ''
    return (f'<tr><td bgcolor="{p["accent"]}" style="{_paint(brand.accent)}height:3px;font-size:0;line-height:0;">'
            '&nbsp;</td></tr>\n')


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
                kind_line='Account email', reason=None, lang='en', blocks=None, show_action_url=True, hero=None):
    """One email as HTML in one language (lang: the html lang and the kit's fixed words). kind_line and reason
    change the small footer (e.g. for notification emails). blocks: {paragraph text: rows} for paragraphs that are
    drawn as rows (templates.render puts a marker paragraph in the body). show_action_url: the button's address
    also as text under it (the account emails' links, to copy when a button does not work). hero: an image address
    drawn next to the heading (Brand.icons)."""
    from .locales import words
    b = brand.palette(lang)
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
    if hero:
        heading = ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td width="60" valign="top" '
                   f'style="padding-top:2px;">{_image(hero, 56)}</td><td valign="middle" style="padding-left:16px;">'
                   f'{heading}</td></tr></table>')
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
{_top_line(brand, p)}<tr><td class="pad" style="padding:22px 28px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td valign="middle" style="color:{p['ink']};{mark_style}white-space:nowrap;padding-right:12px;">{p['wordmark']}</td>
<td valign="middle" align="right" style="font-size:10px;line-height:16px;font-weight:bold;letter-spacing:2px;color:{accent_label};">{env}{_esc(label)}</td></tr></table></td></tr>
<tr><td class="pad" style="padding:22px 28px 18px;">{heading}</td></tr>
{body_rows}
<tr><td class="pad" style="padding:0 28px 22px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="border-top:1px solid {p['line']};padding-top:14px;font-size:12px;line-height:19px;color:{p['muted']};">{note}</td></tr></table></td></tr>
</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;"><tr><td align="center" style="padding:16px 20px 0;font-size:11px;line-height:18px;color:{p['muted']};">{(p['footer'] + '<br>') if p['footer'] else ''}{p['name']} · {_esc(kind_line)} · {_esc(year)} · <a href="mailto:{p['contact_email']}" style="color:{p['muted']};text-decoration:underline;word-break:break-all;">{p['contact_email']}</a><br>{_esc(reason) if reason else 'You received this email about your ' + p['name'] + ' account. ' + p['name'] + ' will never ask for your password by email.'}</td></tr></table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>'''


# ---- 0.4.0: the account-email look (Brand.looks) ---------------------------------------------------------------
# heading with the email's icon, the line under it, fact rows (icon, name, small line, accent value or chip), the
# account-deletion days as squares, a full-width button, a note with a bar; the footer under the card.
TONES = {'good': '#4caf50', 'bad': '#e5534b', 'blue': '#4aa3f0'}
MONO = "'Courier New',Courier,monospace"


def _facts(facts, head, p, panel):
    """the fact rows: [step] icon | name + small line | value (accent, monospace) or chip"""
    out = []
    if head:
        out.append(f'<tr><td colspan="3" style="padding:12px 14px 4px;font-family:Arial,Helvetica,sans-serif;font-size:11px;'
                   f'line-height:16px;font-weight:bold;letter-spacing:2px;text-transform:uppercase;color:{p["muted"]};">{_esc(head)}</td></tr>')
    # the right column fits the longest value (monospace, about 9 px a letter) or chip
    width = 70 if any(f['step'] for f in facts) else max(90, min(190, 14 + 9 * max(
        (len(f['chip'] or f['value']) for f in facts), default=0)))
    for i, f in enumerate(facts):
        sep = f'border-top:1px solid {p["line"]};' if i or head else ''
        tone = TONES.get(f['tone'], p['accent'])
        if f['chip']:
            right = (f'<span style="display:inline-block;padding:2px 6px;border:1px solid {tone};font-family:Arial,Helvetica,'
                     f'sans-serif;font-size:10px;line-height:14px;font-weight:bold;letter-spacing:1px;color:{tone};'
                     f'white-space:nowrap;">{_esc(f["chip"])}</span>')
        else:
            right = (f'<span style="font-family:{MONO};font-size:14px;line-height:18px;font-weight:bold;color:{tone};'
                     f'white-space:nowrap;">{_esc(f["value"])}</span>')
        small = (f'<div style="font-size:12px;line-height:17px;font-weight:normal;color:{p["muted"]};padding-top:2px;">'
                 f'{_esc(f["small"])}</div>') if f['small'] else ''
        lead = (f'<td width="22" valign="middle" style="{sep}padding:11px 0 11px 14px;font-family:{MONO};font-size:15px;'
                f'font-weight:bold;color:{p["accent"]};">{_esc(f["step"])}</td>') if f['step'] else ''
        picture = _image(f['icon'], 30) if f['icon'] else '&nbsp;'
        out.append(
            f'<tr><td colspan="3" style="padding:0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="table-layout:fixed;"><tr>{lead}'
            f'<td width="44" valign="middle" style="{sep}padding:11px 0 11px {6 if lead else 14}px;">{picture}</td>'
            f'<td valign="middle" style="{sep}padding:11px 8px;font-family:Arial,Helvetica,sans-serif;font-size:14px;'
            f'line-height:19px;font-weight:bold;color:{p["ink"]};word-break:break-word;">{_esc(f["name"])}{small}</td>'
            f'<td valign="middle" align="right" width="{width}" style="{sep}padding:11px 14px 11px 0;">{right}</td>'
            '</tr></table></td></tr>')
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{_esc(panel)}" '
            f'style="{_paint(panel)}border:1px solid {p["line"]};margin:0 0 20px;">' + ''.join(out) + '</table>')


def _countdown(days, first, last, caption, p, panel):
    """the days of grace as squares: the first in the accent colour, the last (the deletion day) red"""
    cells, labels = [], []
    for i, day in enumerate(days):
        if i == 0:
            fill, border, ink = p['accent'], p['accent'], p['button_ink']
        elif i == len(days) - 1:
            fill, border, ink = TONES['bad'], TONES['bad'], '#ffffff'
        else:
            fill, border, ink = _esc(panel), p['line'], p['muted']
        gap = '<td width="4" style="font-size:0;line-height:0;">&nbsp;</td>' if i < len(days) - 1 else ''
        cells.append(f'<td align="center" valign="middle" bgcolor="{fill}" style="{_paint(fill)}border:1px solid {border};'
                     f'height:30px;font-family:{MONO};font-size:13px;font-weight:bold;color:{ink};">{_esc(day)}</td>{gap}')
        text = first if i == 0 else (last if i == len(days) - 1 else '')
        color = p['accent'] if i == 0 else TONES['bad']
        labels.append(f'<td align="center" style="padding-top:5px;font-family:Arial,Helvetica,sans-serif;font-size:10px;'
                      f'line-height:14px;font-weight:bold;letter-spacing:1px;color:{color};">{_esc(text)}</td>'
                      + ('<td width="4"></td>' if i < len(days) - 1 else ''))
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="table-layout:fixed;margin:0 0 6px;">'
            f'<tr>{"".join(cells)}</tr><tr>{"".join(labels)}</tr></table>'
            f'<p style="margin:0 0 20px;font-size:13px;line-height:19px;color:{p["muted"]};">{_esc(caption)}</p>')


def render_look_html(brand, *, lang, title, heading, sub_html, preheader, label, hero, facts, facts_head,
                     countdown, action_url, action_label, show_action_url, note_html, note_tone, environment, year,
                     kind_line, reason, mark_url=''):
    """One account email in the 0.4.0 look. Texts arrive plain (escaped here) except sub_html and note_html, which
    templates.render built from escaped pieces. facts: dicts of icon (absolute address or ''), step, name, small,
    value, chip, tone. countdown: (days, first label, last label, line) or None."""
    from .locales import words
    b = brand.palette(lang)
    p = {key: _esc(value) for key, value in b.items()}
    panel = brand.panel or brand.surface
    faint = _esc(brand.faint or brand.muted)
    radius = '3' if b['layout'] == 'console' else str(min(int(b['radius'] or 0), 12))
    body = ''
    if countdown:
        body += _countdown(*countdown, p, panel)
    if facts:
        body += _facts(facts, facts_head, p, panel)
    if action_url:
        body += (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 14px;"><tr>'
                 f'<td align="center" bgcolor="{p["accent"]}" style="{_paint(brand.accent)}border-radius:{radius}px;">'
                 f'<a href="{_esc(action_url)}" style="display:block;padding:15px 20px;border-radius:{radius}px;'
                 f'font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:22px;font-weight:bold;'
                 f'text-decoration:none;color:{p["button_ink"]};">{_esc(action_label)}</a></td></tr></table>')
        if show_action_url:
            body += (f'<p style="margin:0 0 20px;font-size:12px;line-height:18px;color:{p["muted"]};">'
                     f'{_esc(words(lang)["copy_link"])}<br><a href="{_esc(action_url)}" style="color:{p["muted"]};'
                     f'text-decoration:underline;word-break:break-all;">{_esc(action_url)}</a></p>')
    if note_html:
        bar = TONES['bad'] if note_tone == 'bad' else p['line']
        body += (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 4px;"><tr>'
                 f'<td width="3" bgcolor="{bar}" style="{_paint(bar)}font-size:0;line-height:0;">&nbsp;</td>'
                 f'<td style="padding:2px 0 2px 12px;font-family:Arial,Helvetica,sans-serif;font-size:13px;line-height:20px;'
                 f'color:{p["muted"]};">{note_html}</td></tr></table>')
    mark = f'<td width="28" valign="middle">{_image(mark_url, 24)}</td>' if mark_url else ''
    spacing = {'console': '6px', 'cinema': '-1px', 'matchday': '3px'}.get(b['layout'], '-0.5px')
    style = 'font-style:italic;' if b['layout'] == 'matchday' else ''
    env = '' if environment == 'production' else _esc({'development': 'DEV'}.get(environment, environment.upper())) + ' · '
    hero_cell = (f'<td width="60" valign="top" style="padding-top:2px;">{_image(hero, 56)}</td>' if hero else '')
    return f'''<!doctype html>
<html lang="{_esc(lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="x-apple-disable-message-reformatting"><meta name="format-detection" content="telephone=no,date=no,address=no,email=no">
<meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">
<title>{_esc(title)}</title><style>
body,table,td,a {{-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%;}}
table,td {{mso-table-lspace:0pt;mso-table-rspace:0pt;}}
body {{margin:0!important;padding:0!important;}}
a[x-apple-data-detectors] {{color:inherit!important;text-decoration:none!important;}}
@media screen and (max-width:620px) {{.outer {{padding:12px 6px!important;}}.pad {{padding-left:18px!important;padding-right:18px!important;}}}}
</style></head>
<body bgcolor="{p['background']}" style="{_paint(brand.background)}margin:0;padding:0;font-family:Arial,Helvetica,sans-serif;color:{p['ink']};">
<div style="display:none;font-size:1px;line-height:1px;color:{p['background']};max-height:0;max-width:0;opacity:0;overflow:hidden;mso-hide:all;">{_esc(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{p['background']}" style="{_paint(brand.background)}"><tr><td class="outer" align="center" style="padding:20px 12px;">
<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0"><tr><td><![endif]-->
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="{p['surface']}" style="width:100%;max-width:600px;table-layout:fixed;{_paint(brand.surface)}border:1px solid {p['line']};border-radius:{p['radius']}px;">
{_top_line(brand, p)}<tr><td class="pad" style="padding:18px 26px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
{mark}<td valign="middle" style="padding-left:{8 if mark else 0}px;font-family:Arial,Helvetica,sans-serif;font-size:20px;line-height:26px;font-weight:900;letter-spacing:{spacing};{style}color:{p['ink']};white-space:nowrap;">{p['wordmark']}</td>
<td valign="middle" align="right" style="font-family:Arial,Helvetica,sans-serif;font-size:10px;line-height:16px;font-weight:bold;letter-spacing:2px;color:{p['accent']};">{env}{_esc(label)}</td>
</tr></table></td></tr>
<tr><td class="pad" style="padding:24px 26px 20px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
{hero_cell}<td valign="middle" style="padding-left:{16 if hero else 0}px;">
<h1 style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:24px;line-height:30px;font-weight:700;color:{p['ink']};word-break:break-word;">{_esc(heading)}</h1>
{f'<p style="margin:6px 0 0;font-size:15px;line-height:22px;color:{p["muted"]};word-break:break-word;">{sub_html}</p>' if sub_html else ''}</td>
</tr></table></td></tr>
<tr><td class="pad" style="padding:0 26px 22px;color:{p['ink']};">{body}</td></tr>
</table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;"><tr><td align="center" style="padding:14px 18px 0;font-family:Arial,Helvetica,sans-serif;font-size:11px;line-height:18px;color:{faint};">
{(p['footer'] + '<br>') if p['footer'] else ''}{p['name']} · {_esc(kind_line)} · {_esc(year)} · <a href="mailto:{p['contact_email']}" style="color:{faint};text-decoration:underline;">{p['contact_email']}</a><br>{_esc(reason)}</td></tr></table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>'''

