"""'Followed the plan' habit and badges, weekly goal from the plan, Training card, optional recovery numbers."""
import json, datetime as dt, subprocess
from playwright.sync_api import sync_playwright
from harness import S, finish, start_coach, stop_coach; t=dt.date.today(); D=lambda n:(t-dt.timedelta(days=n)).isoformat()
def setmode(m): open(S+'/mode.txt','w').write(m)
res=[]; ok=lambda n,c,x='': res.append(('PASS' if c else 'FAIL')+'  '+n+(('  ['+str(x)+']') if x!='' else ''))
board={"schema":1,"habits":[{"id":"cyc","name":"Cycling","icon":"🚴","color":"#2f6fed","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":True,"archived":False,"createdAt":"2026-01-01T00:00:00Z"},
  {"id":"read","name":"Reading","icon":"📖","color":"#f5a623","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":False,"archived":False,"createdAt":"2026-01-01T00:00:00Z"}],
  "log":{"read":{D(1):True,D(2):True}},"notes":{},"metrics":{},"entries":[],"ui":{"view":"today"},"gam":{},"settings":{"celebrate":False},
  "coach":{"code":"good-code-123-abcdefghij","habitId":"cyc","hard":{D(5):1}}}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1000,'height':1600}); errs=[]; pg.on('console',lambda m: errs.append(m.text) if m.type=='error' else None)
    setmode('ok'); pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(2500)
    fr=pg.frame_locator('#f'); F=lambda: [f for f in pg.frames if ':8768' in f.url][0]; note=lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    setmode('planB'); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(1200); n=note()
    ph=[h for h in n['habits'] if h.get('auto')=='coach']
    ok('“Followed the plan” habit created automatically', len(ph)==1, ph[0]['name'] if ph else None)
    lg=n['log'].get(ph[0]['id'],{}) if ph else {}
    ok('followed days ticked (incl. long ride and hard session)', all(lg.get(D(k))==True for k in (7,6,5,1)), lg)
    ok('planned rest day the coach tracked counts as followed', lg.get(D(4))==True)
    ok('excused (sick/away) = rest day: no tick, streak kept', lg.get(D(3))=='skip')
    ok('missed and partial left unticked', D(2) not in lg and D(9) not in lg)
    ok('untracked day (status null) left alone', D(8) not in lg)
    ok('XP is gone: no bonus or hard-day bookkeeping kept (old values dropped)', 'bonus' not in n['coach'] and 'hard' not in n['coach'] and F().evaluate("typeof App._test.totalXP")=='undefined', [k for k in n['coach']])
    hid=ph[0]['id']
    ok('streaks: current 1 (missed day breaks it), longest 4 (excused day doesn’t)', F().evaluate("id=>{const h=App._test._get().habits.find(x=>x.id===id); return [App._test.currentStreak(h),App._test.longestStreak(h)]}",hid)==[1,4],
       F().evaluate("id=>{const h=App._test._get().habits.find(x=>x.id===id); return [App._test.currentStreak(h),App._test.longestStreak(h)]}",hid))
    sub=fr.locator('#subhead').inner_text()
    ok('not counted in today’s to-do (subhead counts 2 habits)', ' of 2 done today' in sub, sub)
    row=fr.locator('.hrow:has-text("Followed the plan")')
    ok('Today shows it as set by the coach, with yesterday’s verdict, no check button', row.count()==1 and 'Yesterday: followed ✓' in row.inner_text() and row.locator('.bigcheck').count()==0, row.inner_text().replace('\n',' | '))
    # hand ticks blocked: 3-week grid cell + day panel
    before=json.dumps(note()['log'].get(hid))
    fr.locator('#viewSeg button[data-view=calendar]').click(); fr.locator('.calzoom-btn:has-text("3 weeks")').click(); pg.wait_for_timeout(200)
    fr.locator('.gridv .glabel:has-text("Followed the plan") ~ .cell').nth(20).click(); pg.wait_for_timeout(200)
    fr.locator('.calzoom-btn:has-text("Month")').click(); fr.locator('.dl-cell[role=button]').nth(1).click(); pg.wait_for_timeout(200)
    tag=fr.locator('.daypanel .dp-h:has-text("Followed the plan") .dp-tag').count(); fr.locator('.daypanel button[aria-label=Close]').click()
    ok('cannot be ticked by hand (grid tap ignored, day panel shows a label)', json.dumps(note()['log'].get(hid))==before and tag>=1)
    # Training card
    fr.locator('#viewSeg button[data-view=training]').click(); pg.wait_for_timeout(300); tc=fr.locator('.cc-train').inner_text()
    ok('Training: plan %, FTP now vs target, race countdown + verdict, weekly summary', all(s in tc for s in ['94%','180 W','target 280 W','100-mile race: 103 days to go · On track','Week of','Good week.']), tc.replace('\n',' | ')[:220])
    fr.locator('.cc-train').screenshot(path=S+'/train.png')
    # weekly goal comes from the coach's plan (no goal of your own to set while linked)
    ws=F().evaluate("()=>{ const t=new Date(); const off=(t.getDay()+6)%7; t.setDate(t.getDate()-off); return t.toISOString().slice(0,10); }")
    plan=F().evaluate("ws=>App._test.coachWeekPlan(ws)",ws); g=F().evaluate("ws=>App._test.weekGoal(ws)",ws)
    summ=fr.locator('.tr-summary:not(.cc-train)').first.inner_text()
    ok('weekly goal = the plan’s riding time this week; “Weekly goal” button hidden while linked', g['src']=='coach' and (plan is None and g['min']==0 or plan and g['min']==plan['min']) and fr.locator('button:has-text("Weekly goal")').count()==0, [plan, g])
    ok('Training explains where the goal comes from', ('Cycling Coach’s plan' in summ) or ('No plan from Cycling Coach' in summ), summ.replace('\n',' | ')[:200])
    # recovery: off by default, then on, then off again
    ok('recovery numbers not stored by default', 'rec' not in note()['coach'] and 'hrv' not in json.dumps(note()))
    fr.locator('#settingsBtn').click(); fr.locator('.coachsec label:has-text("sleep, HRV")').locator('input').check(); pg.wait_for_timeout(1300)
    rec=note()['coach'].get('rec',{})
    ok('recovery on: only the last 14 days, gaps skipped', sorted(rec.keys())==[D(k) for k in (9,7,6,5,4,2,1)] and 'hrv' not in rec.get(D(6),{}), rec.get(D(6)))
    fr.locator('.overlay:last-child .modal-head button.iconbtn').last.click(); fr.locator('#viewSeg button[data-view=insights]').click(); pg.wait_for_timeout(300)
    ic=fr.locator('.ins-card:has-text("Recovery")').inner_text()
    ok('Insights shows sleep, HRV, resting HR', 'Sleep' in ic and 'HRV' in ic and 'Resting heart rate' in ic, ic.split('\n')[1] if '\n' in ic else ic)
    fr.locator('#settingsBtn').click(); fr.locator('.coachsec label:has-text("sleep, HRV")').locator('input').uncheck(); pg.wait_for_timeout(300)
    ok('recovery off: numbers deleted from the note', 'rec' not in note()['coach'] and 'recOn' not in note()['coach'])
    # switch the plan habit off -> archived (history kept); on again -> back
    fr.locator('.coachsec label:has-text("Followed the plan")').locator('input').uncheck(); pg.wait_for_timeout(300)
    n=note(); h2=[h for h in n['habits'] if h.get('auto')=='coach'][0]
    ok('plan switch off: habit archived, history kept', h2['archived'] and len(n['log'].get(h2['id'],{}))>0)
    fr.locator('.coachsec label:has-text("Followed the plan")').locator('input').check(); pg.wait_for_timeout(1300)
    ok('plan switch on again: habit back, no duplicate', [h['archived'] for h in note()['habits'] if h.get('auto')=='coach']==[False])
    # deleting the habit: not recreated on the next sync
    fr.locator('.overlay:last-child .modal-head button.iconbtn').last.click()
    F().evaluate("id=>{ const d=App._test._get(); d.habits=d.habits.filter(h=>h.id!==id); }",hid)
    fr.locator('#viewSeg button[data-view=today]').click(); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(1200)
    ok('deleted plan habit is not recreated', not [h for h in note()['habits'] if h.get('auto')=='coach'] and note()['coach'].get('planOff')==True)
    ok('no console errors', not [e for e in errs if 'Failed to load' not in e], errs[:2])
    b.close()
setmode('ok')
finish(res)
