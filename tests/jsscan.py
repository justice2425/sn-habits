"""Small JavaScript scanner used by test_static.py: finds the plugin's script, skips strings, comments and regular
expressions correctly, and pulls out the expressions that are written into the page as HTML."""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)

def page():
    return open(os.path.join(REPO, 'index.html'), encoding='utf-8').read()

def script(html=None):
    html = html or page()
    found = re.findall(r'<script\b[^>]*>(.*?)</script>', html, re.S)
    assert len(found) == 1, 'expected exactly one <script>'
    return found[0]

VENDOR_START = '/* nspell 2.1.5'
def own_code(js):
    """The plugin's own code: everything before the vendored spell checker and dictionary (which are pinned by hash)."""
    i = js.find(VENDOR_START); assert i > 0, 'vendored spell checker not found'
    tail = js[js.rfind('\n', 0, js.find('document.addEventListener(\'DOMContentLoaded\'')):]
    return js[:i] + tail

REGEX_PREV = set('(,=:[!&|?{};+-*%<>~^') | {''}
REGEX_WORDS = {'return', 'typeof', 'case', 'in', 'of', 'delete', 'void', 'throw', 'new', 'else', 'do'}

def skip(js, i):
    """If js[i] starts a string, template, comment or regex literal, return the index just after it; else None."""
    c = js[i]
    if c in '\'"':
        j = i + 1
        while j < len(js):
            if js[j] == '\\': j += 2; continue
            if js[j] == c: return j + 1
            if js[j] == '\n': raise ValueError('unterminated string at %d' % i)
            j += 1
        raise ValueError('unterminated string')
    if c == '`':
        j = i + 1; depth = 0
        while j < len(js):
            if js[j] == '\\': j += 2; continue
            if js[j] == '`' and depth == 0: return j + 1
            if js[j:j+2] == '${': depth += 1; j += 2; continue
            if js[j] == '}' and depth: depth -= 1
            j += 1
        raise ValueError('unterminated template')
    if js.startswith('//', i):
        j = js.find('\n', i); return len(js) if j < 0 else j
    if js.startswith('/*', i):
        j = js.find('*/', i + 2); return j + 2
    if c == '/':
        k = i - 1
        while k >= 0 and js[k] in ' \t\r\n': k -= 1
        prev = js[k] if k >= 0 else ''
        m = re.search(r'([A-Za-z_$][\w$]*)$', js[max(0, k - 20):k + 1]) if k >= 0 else None
        if prev in REGEX_PREV or (m and m.group(1) in REGEX_WORDS):
            j = i + 1; cls = False
            while j < len(js):
                ch = js[j]
                if ch == '\\': j += 2; continue
                if ch == '[': cls = True
                elif ch == ']': cls = False
                elif ch == '/' and not cls:
                    j += 1
                    while j < len(js) and js[j].isalpha(): j += 1
                    return j
                elif ch == '\n': return None
                j += 1
    return None

def args_at(js, open_paren):
    """Top-level arguments of the call whose '(' is at open_paren, and the index after ')'."""
    i = open_paren + 1; depth = 0; start = i; out = []
    while i < len(js):
        s = skip(js, i)
        if s is not None: i = s; continue
        c = js[i]
        if c in '([{': depth += 1
        elif c in ')]}':
            if depth == 0:
                out.append(js[start:i].strip()); return out, i + 1
            depth -= 1
        elif c == ',' and depth == 0:
            out.append(js[start:i].strip()); start = i + 1
        i += 1
    raise ValueError('unbalanced call at %d' % open_paren)

def expr_at(js, i):
    """The expression starting at i, up to a top-level ';' or ',' or an unmatched closer."""
    depth = 0; start = i
    while i < len(js):
        s = skip(js, i)
        if s is not None: i = s; continue
        c = js[i]
        if c in '([{': depth += 1
        elif c in ')]}':
            if depth == 0: break
            depth -= 1
        elif c in ';,' and depth == 0: break
        elif c == '\n' and depth == 0 and js[start:i].strip(): break
        i += 1
    return js[start:i].strip()

def code_positions(js, pattern):
    """Matches of pattern that are in code, not inside strings, comments or regexes."""
    hits = []; i = 0; rx = re.compile(pattern)
    while i < len(js):
        s = skip(js, i)
        if s is not None: i = s; continue
        m = rx.match(js, i)
        if m: hits.append(m); i = m.end(); continue
        i += 1
    return hits

def html_sinks(js):
    """Every expression written into the page as HTML: el(tag, cls, HTML), x.innerHTML = HTML,
    insertAdjacentHTML(pos, HTML), outerHTML = HTML. Returns (kind, expression, line)."""
    out = []
    line = lambda pos: js.count('\n', 0, pos) + 1
    for m in code_positions(js, r'(?<![\w$.])el\('):
        a, _ = args_at(js, m.end() - 1)
        if len(a) >= 3 and a[2] not in ('', 'null', 'undefined'): out.append(('el', a[2], line(m.start())))
    for m in code_positions(js, r'\.(innerHTML|outerHTML)\s*=(?!=)'):
        out.append((m.group(1), expr_at(js, m.end()), line(m.start())))
    for m in code_positions(js, r'\.insertAdjacentHTML\('):
        a, _ = args_at(js, m.end() - 1); out.append(('insertAdjacentHTML', a[1] if len(a) > 1 else '', line(m.start())))
    for m in code_positions(js, r'(?<![\w$.])document\.write(ln)?\('):
        out.append(('document.write', 'document.write', line(m.start())))
    return out

def split_top(expr, sep):
    parts = []; depth = 0; start = 0; i = 0
    while i < len(expr):
        s = skip(expr, i)
        if s is not None: i = s; continue
        c = expr[i]
        if c in '([{': depth += 1
        elif c in ')]}': depth -= 1
        elif depth == 0 and expr.startswith(sep, i):
            parts.append(expr[start:i]); start = i + len(sep); i += len(sep); continue
        i += 1
    parts.append(expr[start:]); return [p.strip() for p in parts]

def strip_parens(e):
    e = e.strip()
    while e.startswith('(') and e.endswith(')'):
        try:
            _, end = args_at(e, 0)
        except ValueError:
            break
        if end != len(e): break
        e = e[1:-1].strip()
    return e

def ternary(e):
    """(cond, a, b) if e is a top-level ternary, else None."""
    depth = 0; i = 0; q = -1; nest = 0
    while i < len(e):
        s = skip(e, i)
        if s is not None: i = s; continue
        c = e[i]
        if c in '([{': depth += 1
        elif c in ')]}': depth -= 1
        elif depth == 0 and c == '?' and e[i+1:i+2] not in ('.', '?') and e[i-1:i] != '?':
            if q < 0: q = i
            else: nest += 1
        elif depth == 0 and c == ':' and q >= 0:
            if nest: nest -= 1
            else: return e[:q].strip(), e[q+1:i].strip(), e[i+1:].strip()
        i += 1
    return None

def is_string_literal(t):
    if len(t) >= 2 and t[0] == t[-1] and t[0] in '\'"`':
        try: return skip(t, 0) == len(t) and not (t[0] == '`' and '${' in t)
        except ValueError: return False
    return False

def is_safe(expr, safe_calls, safe_names):
    """True when every piece of a concatenation is a literal, a number, esc(...), or a vetted builder."""
    e = strip_parens(expr)
    t = ternary(e)
    if t: return is_safe(t[1], safe_calls, safe_names) and is_safe(t[2], safe_calls, safe_names)
    parts = split_top(e, '+')
    if len(parts) > 1: return all(is_safe(p, safe_calls, safe_names) for p in parts)
    if is_string_literal(e) or re.fullmatch(r'\d+(\.\d+)?', e): return True
    m = re.match(r'([A-Za-z_$][\w$.]*)\(', e)
    if m and m.group(1) in safe_calls:
        try:
            _, end = args_at(e, m.end() - 1)
        except ValueError:
            return False
        return end == len(e)
    return e in safe_names
