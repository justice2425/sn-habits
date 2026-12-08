"""Inside a sandboxed frame like Standard Notes desktop: Origin null, signed sync still works, exports fall back to copy, themes."""
import json, datetime as dt
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
res=[]; ok=lambda n,c,x='': res.append(('PASS' if c else 'FAIL')+'  '+n+(('  ['+str(x)+']') if x!='' else ''))
t=dt.date.today(); D=lambda n:(t-dt.timedelta(days=n)).isoformat()
board={"schema":1,"habits":[{"id":"cyc","name":"Cycling","icon":"🚴","color":"#2f6fed","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":True,"archived":False,"createdAt":"2026-01-01T00:00:00Z"}],
  "log":{},"notes":{},"metrics":{},"entries":[],"ui":{"view":"today"},"gam":{},"settings":{"celebrate":False},"coach":{"code":"good-code-123-abcdefghij","habitId":"cyc"}}
setmode('ok')
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1000,'height':1400}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e))); dls=[]; pg.on('download',lambda d: dls.append(d))
    pg.goto('http://127.0.0.1:8770/host_sbx.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(2600)
    fr=pg.frame_locator('#f'); note=lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    n=note(); ok('signed sync works from an opaque origin (rides logged, saves reach the host)', bool(n['coach'].get('sum')) and bool(n['metrics'].get('cyc')) and pg.evaluate('window.__saves')>0)
    ok('the coach saw Origin: null', 'ORIGIN null' in open(S+'/coach2.log').read())
    fr.locator('#settingsBtn').click(); fr.locator('.coachsec button:has-text("Test connection")').click(); pg.wait_for_timeout(1500)
    out=fr.locator('.coach-out').inner_text()
    ok('Test connection: verified, and shows the real origin (null)', out.startswith('✓ Connected and verified') and 'Plugin origin (sent with requests): null' in out)
    blk=fr.locator('.field:has(label:text("Full backup (JSON) — restore-able"))')
    ok('exports: Copy is the main button and the sandbox note is shown', 'downloads are blocked' in blk.inner_text() and 'primary' in (blk.locator('button:has-text("Copy")').get_attribute('class') or ''))
    blk.locator('button:has-text("Download")').click(); pg.wait_for_timeout(500)
    ok('Download in the sandbox: no file, so the text is shown ready to copy', not dls and blk.locator('textarea').is_visible() and len(blk.locator('textarea').input_value())>50)
    ok('no page errors', not errs, errs[:2])
    b.close()
    # themes (normal frame): allowed theme applies, others are never fetched, theme images are blocked by the CSP
    b=p.chromium.launch(); pg=b.new_page(); reqs=[]; failed=[]; pg.on('request',lambda r: reqs.append(r.url)); pg.on('requestfailed',lambda r: failed.append((r.url,r.failure)))
    pg.goto('http://127.0.0.1:8770/host_theme.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(2500)
    F=[f for f in pg.frames if ':8768' in f.url][0]
    ok('allowed theme stylesheet applies', F.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sn-stylekit-info-color').trim()")=='#ff7a00')
    ok('theme from a disallowed address is never requested', not any('evil.example' in u for u in reqs))
    ok('…and is never even added to the page (the URL check, not only the CSP)', F.evaluate("()=>[...document.querySelectorAll('link.sn-theme')].every(l=>!l.href.includes('evil.example'))") and F.evaluate("()=>document.querySelectorAll('link.sn-theme').length")>=1)
    ok('image referenced by a theme is stopped by the CSP', any('tile.png' in u and f=='csp' for u,f in failed), [f for u,f in failed if 'tile.png' in u])
    b.close()
finish(res)
