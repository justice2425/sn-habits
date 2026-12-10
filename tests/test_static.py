"""Static security checks on index.html (no browser): the Content-Security-Policy, every network and navigation API,
every place HTML is written into the page, the vetted HTML builders, the vendored spell checker, and the workflow.
Anything new or changed in these areas fails here until it has been reviewed (see the messages)."""
import os, re, json, hashlib
import jsscan
from harness import finish
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:400] + ']') if x != '' else ''))
html = jsscan.page(); js = jsscan.script(html); own = jsscan.own_code(js)
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()

# a. Content-Security-Policy: exactly as intended
meta = re.findall(r'<meta[^>]*http-equiv="Content-Security-Policy"[^>]*content="([^"]*)"', html, re.I)
pol = {}
for part in (meta[0] if meta else '').split(';'):
    bits = part.split()
    if bits: pol[bits[0].lower()] = bits[1:]
want = {"default-src": ["'none'"], "style-src": ["'unsafe-inline'", "data:", "https://app.standardnotes.com", "http://localhost:*", "http://127.0.0.1:*"],
        "font-src": ["data:", "https://app.standardnotes.com"], "img-src": ["data:", "blob:"], "connect-src": ["http://127.0.0.1:8765"],
        "media-src": ["'none'"], "frame-src": ["'none'"], "worker-src": ["'none'"], "manifest-src": ["'none'"], "object-src": ["'none'"],
        "base-uri": ["'none'"], "form-action": ["'none'"]}
digest = "'sha256-" + __import__('base64').b64encode(hashlib.sha256(js.encode()).digest()).decode() + "'"
ok('CSP: exactly one policy, every directive exactly as intended (fonts and images never from local ports)', len(meta) == 1 and {k: v for k, v in pol.items() if k != 'script-src'} == want, pol)
ok('CSP: script-src is only the hash of the one inline script', pol.get('script-src') == [digest], pol.get('script-src'))
ok('no other http-equiv or refresh meta tags', len(re.findall(r'http-equiv', html, re.I)) == 1)

# b. Markup outside the script: nothing that loads, embeds, submits or runs
outside = re.sub(r'<script\b[^>]*>.*?</script>', '', html, flags=re.S); outside = re.sub(r'<!--.*?-->', '', outside, flags=re.S)
bad_tags = re.findall(r'<(script|link|img|iframe|frame|form|object|embed|base|audio|video|source|track|portal)\b', outside, re.I)
ok('page markup: no external script, link, image, frame, form, object or base tags', not bad_tags, bad_tags)
ok('page markup: no inline event handlers (on…=) and no javascript: URLs', not re.search(r'\son[a-z]+\s*=', outside, re.I) and 'javascript:' not in html.lower())
css = '\n'.join(re.findall(r'<style>(.*?)</style>', html, re.S))
ok('page styles: url(...) only for data: or local fragments', all(u.strip('\'" ').startswith(('data:', '#')) for u in re.findall(r'url\(([^)]*)\)', css)), re.findall(r'url\(([^)]*)\)', css))

# c. Network and navigation in the script (own code and the vendored spell checker)
def hits(src, pat): return jsscan.code_positions(src, pat)
for name, pat in [('XMLHttpRequest / WebSocket / EventSource / sendBeacon / workers / import()', r'XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|SharedWorker|serviceWorker|new\s+Worker|(?<![\w$.])import\('),
                  ('eval / new Function / string timers', r'(?<![\w$.])eval\(|new\s+Function|(?<![\w$.])Function\(|set(Timeout|Interval)\(\s*[\'"`]'),
                  ('document.write / srcdoc / DOMParser / createContextualFragment / outerHTML', r'document\.write|srcdoc|DOMParser|createContextualFragment|\.outerHTML\s*='),
                  ('window.open / location changes / form submit', r'(?<![\w$.])open\(|\.open\(|location\s*=(?!=)|location\.(href|assign|replace)|\.submit\(|formAction'),
                  ('console output (could log note text or the code)', r'console\.')]:
    found = hits(js, pat)
    ok('no ' + name, not found, [js[max(0, h.start() - 40):h.end() + 30] for h in found][:3])
f = hits(js, r'(?<![\w$.])fetch\(')
ok('fetch: only the two calls in coachFetch, both to COACH_BASE', len(f) == 2 and all(js.startswith('fetch(COACH_BASE+path,', h.start()) for h in f), [js[h.start():h.end() + 25] for h in f])
ok('COACH_BASE is exactly the coach address', re.findall(r"const COACH_BASE='([^']*)'", js) == ['http://127.0.0.1:8765'])
lits = []; i = 0
while i < len(own):
    s = jsscan.skip(own, i)
    if s is not None:
        if own[i] in '\'"`': lits.append(own[i:s])
        i = s; continue
    i += 1
urls = sorted(set(l for l in lits if re.search(r'(https?|wss?|ftp)://', l)))
ok('URL strings in the code: only the coach address', urls == ["'http://127.0.0.1:8765'"], urls)
ok('link paths: exactly ping, summary and checkin', sorted(set(l for l in lits if '/link/' in l)) == ["'/link/v1/checkin'", "'/link/v1/ping'", "'/link/v1/summary'"], sorted(set(l for l in lits if '/link/' in l)))
calls = [h for h in hits(own, r'(?<![\w$.])coachCall\(') if not own[:h.start()].endswith('function ')]
paths = [jsscan.args_at(own, h.end() - 1)[0][0] for h in calls]
ok('every coachCall uses one of the three paths, as a literal', paths and all(p in ("'/link/v1/ping'", "'/link/v1/summary'", "'/link/v1/checkin'") for p in paths), paths)
cf = [h for h in hits(own, r'(?<![\w$.])coachFetch\(') if not own[:h.start()].endswith('function ')]
ok('coachFetch is called only from coachCall, with its path', len(cf) == 1 and own.startswith('coachFetch(path,{ method, headers, body:bodyStr==null?undefined:bodyStr, signal })', cf[0].start()) if cf else False, [own[h.start():h.end()+40] for h in cf])
fb = [jsscan.args_at(own, h.end() - 1)[0][2] for h in calls if 'checkin' in jsscan.args_at(own, h.end() - 1)[0][0]]
ok('the only request body is the morning feel', fb == ['JSON.stringify({ feel:v })'], fb)
hr = hits(own, r'\.href\s*=(?!=)')
ok('href set only for theme stylesheets (checked URLs) and data: downloads', len(hr) == 2 and 'link.href = url' in own and "a.href='data:'+" in own, [own[h.start() - 20:h.end() + 20] for h in hr])
ok('theme URLs: data:text/css, Standard Notes’ web app, or the desktop app’s local server only', "if (p.protocol === 'https:' && THEME_HOSTS.includes(p.hostname)) return true;" in js and "const THEME_HOSTS = ['app.standardnotes.com'];" in js)
pm = hits(js, r'postMessage\(')
ok('postMessage: one call, to the pinned host origin (\'*\' only when the host has no http(s) origin)', len(pm) == 1 and "const target = /^https?:\\/\\/[^/]+$/i.test(parentOrigin) ? parentOrigin : '*';" in js and 'window.parent.postMessage(isMobile() ? JSON.stringify(message) : message, target);' in js)
ok('incoming messages: parent frame only, origin pinned at registration', "if (event.source && event.source !== window.parent) return;" in js and "} else if (origin !== parentOrigin) return;" in js)
ok('built-in prototypes can’t be extended (defence against "__proto__" keys)', re.search(r'"use strict";\s*\n(//[^\n]*\n)*try \{ Object\.preventExtensions\(Object\.prototype\); Object\.preventExtensions\(Array\.prototype\);', js) is not None)

# d. Every place HTML is written: a constant, escaped, a vetted builder, or listed (with a reason) below
SAFE_CALLS = {'esc', 'habitIconHTML', 'moodFace', 'safeColor', 'metric', 'moodEmoji'}
SAFE_NAMES = {'FLAME', 'CHEVRON', 'BIKE_SVG', 'POEM_ICON[slot]', 'POEM_ICON[now]'}
REVIEWED = {  # expression -> why it is safe
    ('innerHTML', 'html'): 'the el() helper itself: its third argument is checked at every call site',
    ('insertAdjacentHTML', "svg+'</svg>'"): 'weight chart: built only from fixed markup, numbers through N()=toFixed(1), class names from booleans and colours through safeColor()',
}
sinks = jsscan.html_sinks(own)
unproven = [(k, e, l) for k, e, l in sinks if not jsscan.is_safe(e, SAFE_CALLS, SAFE_NAMES) and (k, e) not in REVIEWED]
ok('HTML sinks: every one is constant, escaped or a vetted builder (' + str(len(sinks)) + ' checked)', not unproven, ['line %d %s: %s' % (l, k, e[:120]) for k, e, l in unproven])
seen = {(k, e) for k, e, _ in sinks}
ok('the list of reviewed sinks has no stale entries', all(r in seen for r in REVIEWED), [r for r in REVIEWED if r not in seen])
# The builders above produce HTML themselves, so their source is pinned: if one changes, review it, then update the hash.
def snip(name):
    pats = {'esc': r"\n  const esc=s=>[^\n]*", 'el': r"\n  const el=\(tag,cls,html\)=>[^\n]*", 'tx': r"\n  function tx\(tag,cls,text\)[^\n]*",
            'habitIconHTML': r"\n  function habitIconHTML\(icon\)\{[^\n]*\n[^\n]*\n[^\n]*", 'moodFace': r"\n  function moodFace\(v\)\{[^\n]*\n[^\n]*",
            'metric': r"\n *const metric=\(n,l\)=>[^\n]*", 'safeColor': r"\n  function safeColor\(c,fallback\)\{[^\n]*", 'moodEmoji': r"\n  function moodEmoji\(v\)\{[^\n]*",
            'FLAME': r"\n  const FLAME='[^'\n]*';", 'CHEVRON': r"\n  const CHEVRON='[^'\n]*';", 'BIKE_SVG': r"\n  const BIKE_SVG='[^'\n]*';", 'POEM_ICON': r"\n  const POEM_ICON=\{[^\n]*",
            'habitIconKey': r"\n  const habitIconKey=[^\n]*", 'HABIT_SVG_BY_KEY': r"\n  const HABIT_SVG_BY_KEY=[^\n]*"}
    if name == 'vendor':
        a = js.find(jsscan.VENDOR_START); b = js.find("document.addEventListener('DOMContentLoaded'"); return js[a:b]
    m = re.findall(pats[name], js); return m[0] if len(m) == 1 else None
PINNED = {'esc': 'b891134ebcde011afb6d39056203b01cb5d8d12556e6e010bbfc2510f57954c3', 'el': 'd2454dd4be48c9a2e7cb689c77f7458ded3252a73f42daa565d11be172f67676',
          'tx': '2e37d1f6ee00f364415b903baf771bdcd7a728b845c5089aaf82e27ea71a6908', 'habitIconHTML': '183e32a6420c28ad997661a95dae1246cbaf04b9b0c5d1d3b0e7e88009e4a1a3',
          'moodFace': '766b78ac3044beef9be80047dbc03fbf63ebe1c4711f4eeb91563e03389f62c4', 'metric': '24ed24aeb844be49e6ca1415d1a1d75e83cdb8e37c44a1f0b19123e34c2e241f',
          'safeColor': '7f117c776577f8ce2a552ce0f085a846307372de4b286057216efb2a21e235bd', 'moodEmoji': 'bb5ebb233dbee2c8adabf78d831618c7dc8a4b94a04aea27c63f2f974ff64528',
          'FLAME': 'ece9c4615450e71a18e151fee92832912ab9acf4a5c7e75df80dd4b80790f0e4', 'CHEVRON': '09884843454f7023717901c12d77ab2307e8a826ed5f84f66f005a7c47d35afa',
          'POEM_ICON': 'de0e4d6e236ec02fd637cf5412bea3d1d9f1446347951ab5280043a7d641787e', 'habitIconKey': '569f48d9341537049798e1b006d26f32013106850c05d7124270a444ad010c80',
          'BIKE_SVG': '22b7517f14def6702d0e7668cd795a8b80111e64ae87d1bfda83bdd43c18f30e',
          'HABIT_SVG_BY_KEY': '99c33e22ed078ea90d1f2ae426816d3a03835ab68e640a3cdb171daa47c351fd'}
changed = [n for n, h in PINNED.items() if snip(n) is None or sha(snip(n)) != h]
ok('vetted HTML builders unchanged since review', not changed, changed)
block = re.search(r'\n  const HABIT_SVG=\{\n(.*?)\n  \};', js, re.S)
entries = block.group(1).split('\n') if block else []
ok('drawn icons: every entry is a pair of fixed strings', entries and all(re.fullmatch(r"\s*(//.*|'[^'\\]+':\['[^'\\]+','[^'\\]*'\],)", e) for e in entries), [e[:80] for e in entries if not re.fullmatch(r"\s*(//.*|'[^'\\]+':\['[^'\\]+','[^'\\]*'\],)", e)][:3])

# e. Data literals and the vendored spell checker
for name in ('POEM_AUTHORS', 'POEM_SOURCES', 'POEMS'):
    m = re.search(r'\n  const ' + name + r'=(.*);\n', js); good = False
    try: json.loads(m.group(1)); good = True
    except Exception: pass
    ok(name + ' is plain JSON data', good)
ok('vendored spell checker and dictionary unchanged (nspell 2.1.5, dictionary-en 4.0.0)', sha(snip('vendor')) == '181d22d6320356d7eebb778c29400b907a8897ab9af959eecd507240526cbd86')

# f. Release workflow basics
wf = open(os.path.join(jsscan.REPO, '.github/workflows/release.yml'), encoding='utf-8').read()
uses = re.findall(r'uses:\s*(\S+)', wf)
ok('workflow: every action pinned to a full commit SHA', uses and all(re.fullmatch(r'[\w./-]+@[0-9a-f]{40}', u) for u in uses), uses)
ok('workflow: read-only by default; write only for the release job; no saved credentials', 'permissions:\n  contents: read' in wf and wf.count('contents: write') == 1 and wf.count('persist-credentials: false') == wf.count('actions/checkout@'))
ok('workflow: release only after the checks and the tests pass', 'needs: [check, tests]' in wf and 'python tests/run_all.py' in wf)
finish(res)
