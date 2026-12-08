"""Signed requests (link v2): impostors, switched-off link, old coach, wrong code; the link code is never sent."""
import json, datetime as dt, re
from playwright.sync_api import sync_playwright
from harness import S, finish, start_coach, stop_coach
def setmode(m): open(S+'/mode.txt','w').write(m)
def log(): return open(S+'/coach2.log').read()
res=[]; ok=lambda n,c,x='': res.append(('PASS' if c else 'FAIL')+'  '+n+(('  ['+str(x)+']') if x!='' else ''))
board={"schema":1,"habits":[{"id":"cyc","name":"Cycling","icon":"🚴","color":"#2f6fed","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":True,"archived":False,"createdAt":"2026-01-01T00:00:00Z"}],
  "log":{},"notes":{},"metrics":{},"entries":[],"ui":{"view":"today"},"gam":{},"settings":{"celebrate":False},"coach":{"code":"good-code-123-abcdefghij","habitId":"cyc"}}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1000,'height':1400}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    open(S+'/coach2.log','w').close(); setmode('ok')
    pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(2500)
    fr=pg.frame_locator('#f'); note=lambda: json.loads(pg.evaluate("localStorage.getItem('note')")); card=lambda: fr.locator('.cc-card').inner_text()
    good=json.dumps(note()['coach'].get('sum')); ok('real coach: verified sync on open', note()['coach'].get('sum') and note()['metrics'].get('cyc'))
    synced=note()['coach'].get('syncedAt')
    for md,label in (('linkoff','link switched off in the coach (unsigned 403)'),('squatter','another program on the port (unsigned fake data)'),('legacy','old coach without signing')):
        setmode(md); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(1000); n=note()
        ok(label+': treated as not reachable, nothing used or changed',
           json.dumps(n['coach'].get('sum'))==good and n['coach'].get('syncedAt')==synced and 'state' not in n['coach'] and 'No verifiable answer' in card() and 'Today: Endurance' in card(),
           [l for l in card().split('\n') if 'verifiable' in l or 'Last synced' in l][:1])
    setmode('squatter'); open(S+'/coach2.log','w').close(); pg.reload(); pg.wait_for_timeout(2300)
    ok('not reachable doesn’t stop the automatic try on the next opening', 'REQ GET /link/v1/summary' in log())
    ok('…and that opening stays quiet, with the last sync shown', 'No verifiable' not in card() and 'Last synced' in card())
    fr.locator('.cc-card .jmood-b').nth(2).click(); pg.wait_for_timeout(900)
    ok('morning rating to an unverifiable listener: “saved here”, nothing else changes', 'no verifiable answer' in card() and 'state' not in note()['coach'])
    setmode('401'); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(1000)
    ok('reply signed with a different code: clear “code doesn’t match”, and nothing is saved (an impostor can’t switch the link off)', 'link code doesn’t match' in card() and 'state' not in note()['coach'])
    fr.locator('.cc-card .jmood-b').nth(3).click(); pg.wait_for_timeout(600)
    ok('…and the morning rating isn’t sent for the rest of this session', 'Not sent' in card() and 'POST' not in log().split('REQ GET')[-1])
    open(S+'/coach2.log','w').close(); pg.reload(); pg.wait_for_timeout(2300)
    ok('…the next opening tries once more (a fake reply can’t stop the link for good)', log().count('REQ GET /link/v1/summary')==1 and 'link code doesn’t match' in card(), log().count('REQ GET'))
    setmode('ok'); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(1200)
    ok('after fixing: Sync clears the warning', 'doesn’t match' not in card() and 'state' not in note()['coach'])
    fr.locator('#settingsBtn').click()
    for md,want in (('linkoff','No verifiable answer'),('401','signed with a different link code'),('ok','✓ Connected and verified')):
        setmode(md); fr.locator('.coachsec button:has-text("Test connection")').click(); pg.wait_for_timeout(1200)
        out=fr.locator('.coach-out').inner_text(); ok('Test connection ('+md+'): '+want, want in out, [l for l in out.split('\n') if l.startswith('Reply signature')])
    auths=re.findall(r'AUTH \S+ \S+ \| (.*?) \| body=',log())
    ok('link code never sent; every request signed', auths and all('good-code-123-abcdefghij' not in a and a.startswith('CoachLink v=2,') for a in auths) and 'good-code-123-abcdefghij' not in log())
    ok('no page errors', not errs, errs[:2])
    b.close()
setmode('ok'); finish(res)
