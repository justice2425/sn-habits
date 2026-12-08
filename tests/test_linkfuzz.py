"""Link v2 replies that must be ignored (a real signature but for another nonce, status or body; unsigned; the old
method), and a signed but hostile feed that the sanitiser must cut down to known fields, types, ranges and lengths."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
from boards import D, CODE, habit
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
board = {"schema": 1, "habits": [habit('cyc', 'Cycling', workout=True)], "log": {}, "notes": {}, "metrics": {}, "entries": [], "ui": {"view": "today"}, "gam": {},
         "settings": {"celebrate": False}, "coach": {"code": CODE, "habitId": "cyc"}}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1000, 'height': 1400}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    note = lambda: pg.evaluate("localStorage.getItem('note')"); fr = pg.frame_locator('#f'); F = lambda: [f for f in pg.frames if ':8768' in f.url][0]
    setmode('ok'); pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(board)); pg.reload(); pg.wait_for_timeout(2600)
    good = json.loads(note()); ok('a genuine signed sync is stored', 'sum' in good['coach'] and good['coach']['sum']['streak'] == 3)
    snap = note()
    for mode, what in (('sigother', 'signed for another request'), ('sigstatus', 'signed for another status'), ('sigbody', 'signed for another body'),
                       ('squatter', 'unsigned (something else on the port)'), ('legacy', 'old unsigned coach'), ('sigas200', 'a 429 signed as if it were a 200'),
                       ('bigsigned', 'correctly signed but over the size limit')):
        setmode(mode); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(900)
        card = fr.locator('.cc-card').inner_text()
        ok('reply ' + what + ': ignored, nothing stored changes', note() == snap and ('doesn’t match' in card or 'No verifiable' in card), card.split('\n')[-1][:100])
    # signed, hostile feed
    setmode('fuzz'); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(1200)
    n = json.loads(note()); s = n['coach'].get('sum', {})
    strs = []
    def walk(v):
        if isinstance(v, str): strs.append(v)
        elif isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, list): [walk(x) for x in v]
    walk(s)
    known = {'v', 'demo', 'gen', 'today', 'tw', 'ready', 'up', 'past', 'streak', 'pct', 'ftp', 'race', 'week', 'last'}
    ok('hostile feed: only known fields kept', set(s) <= known and '__proto__' not in json.dumps(s) and 'constructor' not in s, sorted(set(s) - known))
    ok('hostile feed: strings cut to their limits (80 for names, 4000 for the weekly text)', strs and max(len(x) for x in strs) <= 4000 and len(s['tw'].get('orig') or '') <= 80 and all(len(u.get('title') or '') <= 80 for u in s['up']), max(len(x) for x in strs) if strs else 0)
    ok('hostile feed: wrong types and out-of-range values dropped', s['today'] is None and s['tw']['title'] is None and s['tw']['min'] == 0 and s['ready']['level'] is None and s['ready']['self'] is None
       and s['streak'] is None and s['pct'] is None and s['ftp']['tgt'] is None and s['ftp']['onPace'] is None and s['race']['verdict'] is None and s['last'] is None, {k: s.get(k) for k in ('today', 'streak', 'pct', 'ftp', 'last')})
    ok('hostile feed: lists capped (14 upcoming, 31 past), bad dates dropped', len(s['up']) <= 14 and len(s['past']) <= 31 and all(len(x['d']) == 10 for x in s['up'] + s['past']), (len(s['up']), len(s['past'])))
    ok('hostile feed: no ride with a bad id, wrong type or impossible values logged', json.dumps(n.get('metrics', {})) == json.dumps(good.get('metrics', {})) and set(n['coach'].get('rides', {})) == set(good['coach'].get('rides', {})), n['coach'].get('rides'))
    ok('hostile feed: no prototype changed, note stays small, no page errors', F().evaluate("()=>({}).polluted===undefined && Object.prototype.polluted===undefined") and len(note()) < 60000 and not errs, (len(note()), errs[:2]))
    # short link codes are never used, and an old saved "code doesn't match" state is dropped
    open(S + '/coach2.log', 'w').close(); setmode('ok')
    weak = dict(board, coach={"code": "short-code-1234", "habitId": "cyc", "state": "unverified"})
    pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(weak)); pg.reload(); pg.wait_for_timeout(2600)
    card = fr.locator('.cc-card').inner_text()
    ok('a short link code is never used: no request at all, and a clear message', 'REQ' not in open(S + '/coach2.log').read() and 'too short' in card, card.split('\n')[1][:90])
    ok('an old saved “code doesn’t match” state is dropped on load', 'state' not in F().evaluate("()=>App._test._get().coach"))
    fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(700)
    ok('…tapping Sync doesn’t use it either', 'REQ' not in open(S + '/coach2.log').read())
    F().evaluate("()=>App._test._ui.openSettings()"); fr.locator('.coachsec button:has-text("Turn off")').first.click() if fr.locator('.coachsec button:has-text("Turn off")').count() else None
    pg.wait_for_timeout(300)
    if fr.locator('.overlay button.primary:has-text("Turn off")').count(): fr.locator('.overlay button.primary:has-text("Turn off")').last.click(); pg.wait_for_timeout(300)
    if fr.locator('.coachsec input[type=password]').count():
        fr.locator('.coachsec input[type=password]').fill('only-15-chars-x'); fr.locator('.coachsec button:has-text("Save code")').click(); pg.wait_for_timeout(400)
        ok('Settings refuses a short code when you enter it', 'too short' in fr.locator('.coachsec').inner_text() and F().evaluate("()=>(App._test._get().coach||{}).code")!='only-15-chars-x')
    else:
        ok('Settings refuses a short code when you enter it', False, 'code field not found')
    b.close()
finish(res)
