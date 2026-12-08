"""Coach link basics: sync, Today card, ride log, morning feel, failure handling, and only one host contacted."""
import json, datetime as dt, re
from playwright.sync_api import sync_playwright
from harness import S, finish, start_coach, stop_coach
t=dt.date.today(); D=lambda n:(t-dt.timedelta(days=n)).isoformat()
def setmode(m): open(S+'/mode.txt','w').write(m)
def coachlog(): return open(S+'/coach2.log').read().splitlines()
board={"schema":1,"habits":[{"id":"cyc","name":"Cycling","icon":"🚴","color":"#2f6fed","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":True,"archived":False,"createdAt":"2026-01-01T00:00:00Z"},
  {"id":"read","name":"Reading","icon":"📖","color":"#f5a623","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":False,"archived":False,"createdAt":"2026-01-01T00:00:00Z"}],
  "log":{},"notes":{},"metrics":{"cyc":{D(3):{"dist":12,"min":40,"rpe":6}}},"entries":[],"ui":{"view":"today"},"gam":{},"settings":{"celebrate":False}}
res=[]
def ok(name,cond,extra=''): res.append(('PASS' if cond else 'FAIL')+'  '+name+(('  ['+str(extra)+']') if extra!='' else '')); 
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1100,'height':1500}); pg=ctx.new_page()
    reqs=[]; pg.on('request',lambda r: reqs.append(r.url)); errs=[]; pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None)
    pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(1500)
    fr=lambda: pg.frame_locator('#f'); F=lambda: [f for f in pg.frames if ':8768' in f.url][0]
    note=lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    setmode('ok'); open(S+'/coach2.log','w').close()
    # link + choose habit
    fr().locator('#settingsBtn').click(); fr().locator('.coachsec input[type=password]').fill('good-code-123-abcdefghij'); fr().locator('.coachsec button:has-text("Save code")').click(); pg.wait_for_timeout(800)
    fr().locator('.coachsec select').select_option('cyc'); pg.wait_for_timeout(1000)
    n=note(); m=n['metrics']['cyc']
    ok('code stored in the note',n.get('coach',{}).get('code')=='good-code-123-abcdefghij')
    ok('two rides on one day summed (40 km → 24.85 mi, 90 min, power from the ride that had it)', m.get(D(1))=={'dist':24.85,'min':90,'rpe':0,'w':150}, m.get(D(1)))
    ok('ride with numeric id logged (45.5 km, 90 min, 170 W)', m.get(D(2))=={'dist':28.27,'min':90,'rpe':0,'w':170}, m.get(D(2)))
    ok('day you entered yourself left alone', m.get(D(3))=={'dist':12,'min':40,'rpe':6}, m.get(D(3)))
    ok('runs, bad ids and future dates ignored', set(m.keys())=={D(1),D(2),D(3)}, sorted(m.keys()))
    ok('cycling habit NOT ticked (stats only)', not n.get('log',{}).get('cyc'))
    fr().locator('.overlay:last-child .modal-head button.iconbtn').last.click(); pg.wait_for_timeout(300)
    card=fr().locator('.cc-card').inner_text()
    ok('Today card: workout as plain text', 'Today: Endurance <img src=x onerror=window.__pwned=1> · 1h 15m' in card, card.split('\n')[1] if '\n' in card else card)
    ok('Today card: changed by check-in', 'Changed after your morning check-in (was Threshold).' in card)
    ok('Today card: readiness in words + not ridden', 'Take it easy · Not ridden yet' in card)
    ok('no markup executed', F().evaluate('window.__pwned')is None and F().evaluate("document.querySelectorAll('.cc-card img').length")==0)
    # sync twice: no duplicates
    before=json.dumps(note()['metrics']); fr().locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(900)
    ok('syncing again adds no duplicate rides', json.dumps(note()['metrics'])==before)
    # new rides later: added onto coach-written day, kept off hand-entered day
    setmode('more'); fr().locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(900); m=note()['metrics']['cyc']
    ok('later ride added to a coach-filled day (+8 km, +20 min, power re-averaged)', m.get(D(1))=={'dist':29.82,'min':110,'rpe':0,'w':143}, m.get(D(1)))
    ok('later ride still kept off the hand-entered day', m.get(D(3))=={'dist':12,'min':40,'rpe':6})
    ok('sync message reports what was left out', 'left out on' in fr().locator('.cc-card').inner_text(), fr().locator('.cc-foot').inner_text())
    setmode('ok')
    # morning feel → POST with only {"feel":4}
    open(S+'/coach2.log','w').close(); fr().locator('.cc-card .jmood-b').nth(3).click(); pg.wait_for_timeout(1200)
    posts=[l for l in coachlog() if l.startswith('REQ POST')]
    ok('feel sent: body is exactly {"feel": 4}', posts==['REQ POST /link/v1/checkin body= {"feel":4} -> 200'], posts)
    ok('feel saved in the note + confirmation shown', note().get('feel',{}).get(t.isoformat())==4 and 'Sent to Cycling Coach ✓' in fr().locator('.cc-card').inner_text())
    # reopen: exactly one automatic sync
    open(S+'/coach2.log','w').close(); pg.reload(); pg.wait_for_timeout(2200)
    gets=[l for l in coachlog() if l.startswith('REQ GET')]
    ok('reopening syncs exactly once', len(gets)==1, gets)
    # coach stopped: opens normally, shows last data + date, no pop-ups
    stop_coach(); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(2500); card=fr().locator('.cc-card').inner_text()
    ok('coach stopped: still shows plan + last synced date, no pop-up', 'Today: Endurance' in card and 'Last synced' in card and fr().locator('.overlay[style*="flex"]').count()==0, card.split('\n')[-1])
    open(S+'/coach2.log','w').close(); start_coach(); pg.wait_for_timeout(800)
    # wrong code: clear message, then stops trying
    setmode('401'); pg.reload(); pg.wait_for_timeout(2200); card=fr().locator('.cc-card').inner_text()
    ok('wrong code: clear message', 'link code doesn’t match' in card, card.split('\n')[1])
    open(S+'/coach2.log','w').close(); pg.reload(); pg.wait_for_timeout(2200)
    ok('wrong code: one automatic attempt per opening, none repeated', len([l for l in coachlog() if l.startswith('REQ GET')])==1, coachlog())
    setmode('ok'); fr().locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(900)
    ok('tapping Sync after fixing clears the warning', 'Couldn’t verify' not in fr().locator('.cc-card').inner_text())
    # demo + unreadable feeds
    setmode('demo'); fr().locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(900)
    ok('demo feed: shows only the demo note', 'demo numbers' in fr().locator('.cc-card').inner_text() and 'Endurance' not in fr().locator('.cc-card').inner_text())
    setmode('ok'); fr().locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(900)
    for md in ('v2','garbage'):
        setmode(md); fr().locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(900); c=fr().locator('.cc-card').inner_text()
        ok('unreadable feed ('+md+'): keeps last data, says so', 'Today: Endurance' in c and 'can’t read' in c, c.split('\n')[-1])
    setmode('ok')
    ok('note stays small', len(json.dumps(note().get('coach')))<6000, str(len(json.dumps(note().get('coach'))))+' bytes for the link data')
    ok('recovery numbers not stored (release B, off by default)', 'hrv' not in json.dumps(note()))
    # turn off: code gone from note and from undo
    fr().locator('#settingsBtn').click(); fr().locator('.coachsec button:has-text("Turn off link")').click(); fr().locator('.overlay:last-child button:has-text("Turn off")').click(); pg.wait_for_timeout(400)
    ok('turn off: code + plan removed from the note, logged rides kept', 'good-code-123-abcdefghij' not in json.dumps(note()) and 'sum' not in note().get('coach',{}) and D(1) in note()['metrics']['cyc'])
    fr().locator('.overlay:last-child .modal-head button.iconbtn').last.click(); pg.keyboard.press('Control+z'); pg.wait_for_timeout(300)
    ok('Undo cannot bring the code back', 'good-code-123-abcdefghij' not in json.dumps(note()))
    hosts=sorted(set(re.match(r'https?://[^/]+',u).group(0) for u in reqs))
    ok('only hosts contacted: the page, the host page, 127.0.0.1:8765', hosts==['http://127.0.0.1:8765','http://127.0.0.1:8768','http://127.0.0.1:8770'], hosts)
    ok('no unexpected console errors', not [e for e in errs if 'Failed to load resource' not in e and 'ERR_CONNECTION_REFUSED' not in e], [e for e in errs if 'Failed to load resource' not in e][:3])
    b.close()
finish(res)
