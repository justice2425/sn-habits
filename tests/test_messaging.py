"""Messages between Habits and Standard Notes: only the host that registered Habits is listened to. A frame from another
origin in the same window can't register, push a note or change the theme; a forged reply from the host to a message
Habits never sent is ignored; and a page that embeds Habits without registering gets nothing (no demo data, no requests)."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
from boards import habit, CODE
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
board = {"schema": 1, "habits": [habit('read', 'GENUINE HABIT', icon='📖')], "log": {}, "entries": [], "ui": {"view": "today"}, "settings": {"celebrate": False}}
forged = json.dumps({"schema": 1, "habits": [habit('ev', 'FORGED BY HOST REPLY')], "log": {}, "entries": [], "ui": {"view": "today"}})
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1100, 'height': 1000}); errs = []; reqs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('request', lambda r: reqs.append(r.url))
    setmode('linkoff')
    pg.goto('http://127.0.0.1:8770/host_msg.html'); pg.evaluate("([n,f])=>{ localStorage.setItem('note',n); localStorage.setItem('forged',f); }", [json.dumps(board), forged]); pg.reload(); pg.wait_for_timeout(4500)
    ev = [f for f in pg.frames if 'evil.html' in f.url]
    ok('the hostile frame (another origin) loaded and sent its messages', ev and ev[0].evaluate('()=>document.title').startswith('sent') and ev[0].evaluate('()=>location.origin')!='http://127.0.0.1:8770', ev and ev[0].evaluate('()=>document.title+" from "+location.origin'))
    F = [f for f in pg.frames if ':8768' in f.url][0]
    shown = F.evaluate("()=>document.body.innerText")
    ok('the genuine note is shown; the hostile frame’s and the forged reply’s notes are not', 'GENUINE HABIT' in shown and 'FORGED' not in shown, shown[:120])
    ok('the hostile frame can’t switch the theme', F.evaluate("()=>document.querySelectorAll('link.sn-theme').length===0 && getComputedStyle(document.body).backgroundColor!=='rgb(255, 0, 0)'"))
    ok('host origin pinned to the real host', F.evaluate("()=>App._test._get()&&true") and 'FORGED' not in pg.evaluate("localStorage.getItem('note')"))
    pg.frame_locator('#f').locator('#viewSeg button[data-view=calendar]').click(); pg.wait_for_timeout(700)
    ok('saves still reach the real host, and carry the genuine note', pg.evaluate("window.__saves") >= 1 and all('GENUINE HABIT' in t and 'FORGED' not in t for t in pg.evaluate("window.__saved")))
    # a page that frames Habits without registering it gets nothing, even if demo data exists for this origin
    pg.goto('http://127.0.0.1:8768/index.html'); pg.evaluate("n=>localStorage.setItem('sn-habits-standalone',n)", json.dumps(dict(board, habits=[habit('d', 'DEMO DATA')]))); pg.wait_for_timeout(300)
    reqs.clear(); pg.goto('http://127.0.0.1:8770/host_noreg.html'); pg.wait_for_timeout(3000)
    F = [f for f in pg.frames if ':8768' in f.url][0]
    ok('framed but never registered: no data loaded or shown, no demo mode', 'DEMO DATA' not in F.evaluate("()=>document.body.innerText") and F.evaluate("()=>App._test._get()===null"))
    ok('…and nothing requested from the coach', not [u for u in reqs if ':8765' in u], [u for u in reqs if ':8765' in u])
    ok('no page errors', not errs, errs[:3])
    b.close()
finish(res)
