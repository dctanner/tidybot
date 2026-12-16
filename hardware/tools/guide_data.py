"""Parse the guide's source documents (BOM, printing, assembly) into HTML fragments."""
import hashlib, html, json, re, posixpath
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SOURCES = ['docs/ASSEMBLY.md', 'BOM.md', 'PRINTING.md', 'docs/WRIST_CAMERA.md',
           'docs/WHEEL_LINERS.md', 'docs/GEMINI_MOUNT.md',
           'docs/FRONT_PANEL.md', 'docs/REAR_CONTROLS.md', 'docs/SHOULDER_INSERT.md', 'docs/STATUS.md', 'POWER.md',
           'docs/ELECTRONICS.md', 'docs/DDSM_STACK.md', 'docs/OPERATION.md',
           'docs/CAMERA_CALIBRATION.md', 'docs/CAD_WORKFLOW.md', 'docs/PRINT_CHECK_FINDINGS.md',
           'fit-check/README.md']

def sha(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()

def source_hashes():
    return {s: sha(s) for s in SOURCES}

def article_id(path):
    if path == 'fit-check/README.md': return 'fit-check'
    return 'wiring' if path == 'POWER.md' else slug(Path(path).stem)

def inline(s):
    """Escape markup and keep links to guide sources inside the app."""
    out, codes = [], []
    def stash(m):
        codes.append('<code>' + html.escape(m.group(1)) + '</code>'); return f'\x00{len(codes) - 1}\x00'
    s = re.sub(r'`([^`]+)`', stash, s)
    s = html.escape(s, quote=False)
    def link(m):
        text, url = m.group(1), m.group(2)
        if re.match(r'https?://', url):
            return f'<a href="{html.escape(html.unescape(url))}" target="_blank" rel="noopener noreferrer">{text}</a>'
        relative = url.split('#')[0]
        for candidate in (posixpath.normpath(relative), posixpath.normpath('docs/' + relative)):
            if candidate in SOURCES:
                href = '#/buy' if candidate == 'BOM.md' else '#/power/' + article_id(candidate)
                return f'<a href="{href}">{text}</a>'
        return f'<span class="doc" title="{html.escape(url)}">{text}</span>'
    # Keep balanced parentheses in Waveshare's HAT (A) wiki and schematic URLs.
    s = re.sub(r'\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)', link, s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<![*\w])\*([^*]+)\*(?![*\w])', r'<i>\1</i>', s)
    return re.sub(r'\x00(\d+)\x00', lambda m: codes[int(m.group(1))], s)


def split_row(line):
    return [c.strip() for c in re.split(r'(?<!\\)\|', line.strip().strip('|'))]


def table_html(lines):
    rows = [split_row(l) for l in lines if not re.fullmatch(r'\s*\|[\s:|-]+\|\s*', l)]
    if not rows: return ''
    head = ''.join(f'<th>{inline(c)}</th>' for c in rows[0])
    body = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in rows[1:])
    return f'<table class="mini"><tr>{head}</tr>{body}</table>'


def backticks(s):
    return re.findall(r'`([^`]+)`', s)


def plain(s):
    return re.sub(r'[`*]', '', re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s))


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', plain(s).lower()).strip('-')[:48]


def unit_price(value, supply):
    match = re.fullmatch(r'(≈?)\$(\d+)\.(\d{2})', value)
    if not match:
        raise ValueError('Expected a USD unit price, got: ' + value)
    cents = int(match[2]) * 100 + int(match[3])
    if (cents == 0) != (supply == 'included'):
        raise ValueError('Only included items should cost $0.00')
    return dict(unit_usd_cents=cents, allowance=bool(match[1]))


def parse_bom(text=None):
    text = text if text is not None else (ROOT / 'BOM.md').read_text()
    section, purchased, hardware, notes = '', [], [], []
    for ln in text.split('\n'):
        m = re.match(r'## (.+)', ln)
        if m: section = m.group(1).strip(); continue
        if section == '' and ln.strip() and not ln.startswith('#'):
            notes.append(inline(ln.strip()))
        if not ln.startswith('|') or re.fullmatch(r'\s*\|[\s:|-]+\|\s*', ln): continue
        c = split_row(ln)
        if section in ('Purchased','Included accessories','Optional purchases') and c[0] != 'Item':
            item, qty, price, notes_text, source = c
            q = re.match(r'(\d+)', qty)
            supply = {'Purchased':'buy','Included accessories':'included','Optional purchases':'optional'}[section]
            purchased.append(dict(id=slug(item), item=plain(item), item_html=inline(item),
                                  qty=int(q[1]) if q else None, qty_text=qty, supply=supply,
                                  notes_html=inline(notes_text), source_html='' if source in ('—', '-', '') else inline(source),
                                  text=plain(' '.join(c)), **unit_price(price, supply)))
        elif section in ('Hardware','Included hardware') and c[0] != 'Code':
            code, item, qty, price, use, source = c
            q = re.match(r'(\d+)', qty)
            supply = 'included' if section == 'Included hardware' else 'buy'
            hardware.append(dict(code=code, item=plain(item), item_html=inline(item),
                                 qty=int(q[1]) if q else None, qty_text=qty, supply=supply,
                                 use_html=inline(use), source_html='' if source in ('—', '-', '') else inline(source),
                                 **unit_price(price, supply)))
    ids = [p['id'] for p in purchased]
    if len(set(ids)) != len(ids): raise ValueError('BOM item slugs are not unique')
    if len({h['code'] for h in hardware}) != len(hardware): raise ValueError('Duplicate hardware code')
    required = [p for p in purchased + hardware if p['supply'] == 'buy']
    if any(not p['qty'] for p in required):
        raise ValueError('Every required part needs a positive quantity')
    total = sum(p['qty'] * p['unit_usd_cents'] for p in required)
    return dict(purchased=purchased, hardware=hardware, notes=notes, total_usd_cents=total)



def section(path, heading):
    """The text under one exact heading, up to the next heading."""
    text = (ROOT / path).read_text()
    lines = text.splitlines()
    matches = [i for i, line in enumerate(lines) if re.fullmatch(r'#{2,3} ' + re.escape(heading), line)]
    if len(matches) != 1:
        raise ValueError(f'Missing or ambiguous section {path}: {heading}')
    start = matches[0] + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith(('## ', '### '))), len(lines))
    return '\n'.join(lines[start:end]).strip()


def blocks(text):
    """Render each source paragraph, bullet or table without dropping instructions."""
    result = []
    for block in re.split(r'\n\s*\n', text):
        # Markdown images are document figures, not instructions.
        block = '\n'.join(l for l in block.splitlines() if not re.fullmatch(r'\s*!\[[^\]]*\]\([^)]+\)\s*', l))
        if not block.strip(): continue
        lines = block.splitlines()
        if all(line.startswith('|') for line in lines): result.append(table_html(lines))
        elif lines[0].startswith('- '):
            result.append('<ul>' + ''.join('<li>' + inline(x.strip()[2:]) + '</li>' for x in lines) + '</ul>')
        else: result.append(inline(block).replace('\n', '<br>'))
    return result


def article(path):
    """Read a guide document, preserving diagrams and numbered procedures."""
    text = (ROOT / path).read_text()
    title = re.match(r'^# (.+)', text)
    body = text[title.end():] if title else text
    rendered = []
    for i, chunk in enumerate(re.split(r'^ {0,3}```[^\n]*\n?', body, flags=re.M)):
        if i % 2:
            rendered.append('<pre>' + html.escape(chunk.rstrip()) + '</pre>')
            continue
        for paragraph in re.split(r'\n\s*\n', chunk.strip()):
            if not paragraph:
                continue
            if paragraph.startswith('##'):
                rendered.append('<h3>' + inline(paragraph.lstrip('# ')) + '</h3>')
            elif first := re.match(r'^(\d+)\. ', paragraph):
                items = re.split(r'^\d+\. ', paragraph, flags=re.M)[1:]
                rendered.append(f'<ol start="{first[1]}">' + ''.join(f'<li>{inline(s.strip())}</li>' for s in items) + '</ol>')
            else:
                for fragment in blocks(paragraph):
                    rendered.append(fragment if fragment.startswith(('<ul>', '<table')) else f'<p>{fragment}</p>')
    return dict(id=article_id(path), file=path, title=plain(title[1]) if title else Path(path).stem,
                html=''.join(rendered))


def substep(text, key):
    """The one table row whose first cell is `key`, or the one bullet that starts with `key`, as
    (title, html). A table row is rendered against its header: 'Header: cell' for each further column."""
    header, found = None, []
    for line in text.splitlines():
        if line.startswith('|'):
            if re.fullmatch(r'\s*\|[\s:|-]+\|\s*', line): continue
            cells = split_row(line)
            if header is None: header = cells; continue
            if cells[0] == key:
                found.append((plain(key), '<br>'.join(f'<b>{inline(h)}:</b> {inline(c)}' for h, c in zip(header[1:], cells[1:]))))
        else:
            header = None
            item = line.strip()[2:] if line.strip().startswith('- ') else None
            if item and item.startswith(key):
                title = plain(key).strip().rstrip(':')
                # a bold lead-in is the title; plain opening words stay part of the instruction
                found.append((title, inline(item[len(key):].strip() if key.startswith('**') else item)))
    if len(found) != 1:
        raise ValueError(f'Sub-step must match exactly one row or bullet: {key!r} ({len(found)} matches)')
    return found[0]
