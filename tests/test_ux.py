"""Toolbar More menu, backup reminder, folding Today cards, habits-first setting, drawn icons."""
import json, datetime as dt
from playwright.sync_api import sync_playwright
from harness import S, finish, start_coach, stop_coach; t=dt.date.today(); D=lambda n:(t-dt.timedelta(days=n)).isoformat()
res=[]; ok=lambda n,c,x='': res.append(('PASS' if c else 'FAIL')+'  '+n+(('  ['+str(x)+']') if x!='' else ''))
board={"schema":1,"habits":[{"id":"cyc","name":"Cycling","icon":"🚴","color":"#2f6fed","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":True,"archived":False,"createdAt":"2026-01-01T00:00:00Z"},
  {"id":"read","name":"Reading","icon":"📖","color":"#f5a623","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":False,"archived":False,"createdAt":"2026-01-01T00:00:00Z"}],
  "log":{"read":{D(40):True,D(1):True}},"notes":{},"metrics":{},"entries":[],"ui":{"view":"today"},"gam":{},"settings":{"celebrate":False,"goalMin":300},"coach":{"code":"good-code-123-abcdefghij","habitId":"cyc"}}
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1300,'height':1500}, permissions=['clipboard-read','clipboard-write']); pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(2500)
    fr=pg.frame_locator('#f'); note=lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    # 7. More menu
    vis=lambda: fr.locator('#viewSeg button[data-view]:visible').count()
    total=fr.locator('#viewSeg button[data-view]').count()
    ok('wide window: all '+str(total)+' tabs, no More', total==9 and vis()==total and not fr.locator('#moreTab').is_visible(), vis())
    pg.set_viewport_size({'width':760,'height':1500}); pg.evaluate("document.getElementById('f').style.width='740px'"); pg.wait_for_timeout(400)
    n_vis=vis(); more=fr.locator('#moreTab')
    ok('narrower window: overflow tabs move into More', more.is_visible() and n_vis<total, more.inner_text()+' / '+str(n_vis)+' visible')
    tb=fr.locator('.toolbar').bounding_box(); segb=fr.locator('#viewSeg').bounding_box()
    ok('toolbar stays on one row', segb['height']<45, segb['height'])
    fr.locator('#viewSeg').screenshot(path=S+'/tabs.png')
    more.click(); pg.wait_for_timeout(200); items=fr.locator('.rowmenu-item'); last=items.last.inner_text(); items.last.click(); pg.wait_for_timeout(300)
    ok('picking a hidden tab opens it and keeps it visible', fr.locator('#viewSeg button.active').inner_text()==last and fr.locator('#viewSeg button.active').is_visible(), last)
    fr.locator('#viewSeg button[data-view=today]').click(); pg.wait_for_timeout(200)
    pg.set_viewport_size({'width':1300,'height':1500}); pg.evaluate("document.getElementById('f').style.width='1000px'"); pg.wait_for_timeout(400)
    # 10. backup reminder
    card=fr.locator('.bk-card')
    ok('backup reminder shows (40 days of history, never backed up)', card.count()==1 and 'No backup saved yet' in card.inner_text())
    fr.locator('.bk-card button:has-text("Copy backup")').click(); pg.wait_for_timeout(400)
    clip=pg.evaluate("navigator.clipboard.readText()")
    ok('Copy backup: copies a restorable backup without the link code, records the date, card goes', '"habits"' in clip and 'good-code-123-abcdefghij' not in clip and note().get('backup',{}).get('at')==t.isoformat() and fr.locator('.bk-card').count()==0)
    # 5. collapsible cards + habits first
    coach=fr.locator('.cc-card'); coach.locator('.tcol').click(); pg.wait_for_timeout(600)
    ok('folding the coach card leaves just its title row', fr.locator('.cc-card.is-collapsed').count()==1 and not fr.locator('.cc-card .cc-workout').is_visible())
    ok('fold is remembered in the note', 'coach' in note()['ui'].get('collapsed',[]))
    fr.locator('.cc-card .tcol').click(); pg.wait_for_timeout(200)
    ok('unfolding brings it back', fr.locator('.cc-card.is-collapsed').count()==0 and fr.locator('.cc-card .cc-workout').is_visible())
    fr.locator('.tgcard:has-text("Training this week") .tcol').click(); pg.wait_for_timeout(200)
    ok('folding the goal card doesn’t open Training', fr.locator('#viewSeg button.active').inner_text()=='Today')
    fr.locator('#settingsBtn').click(); fr.locator('label:has-text("Show habits above the cards") input').check(); fr.locator('.overlay:last-child .modal-head button.iconbtn').last.click(); pg.wait_for_timeout(300)
    order=pg.frame_locator('#f').locator('.todayview > *').evaluate_all("els=>els.map(e=>e.className.split(' ')[0])")
    ok('habits-first: habits come before the cards', order.index('hrow')<order.index('today-cards'), order[:4])
    fr.locator('.todayview').screenshot(path=S+'/today.png')
    # icons are drawn (Standard Notes desktop shows emoji as blank)
    ok('habit icons and the settings button are drawn icons, not emoji', fr.locator('.hrow .hicon').count()>=2 and fr.locator('.hrow .hicon').count()==fr.locator('.hrow .hicon svg.hico').count() and fr.locator('#settingsBtn svg').count()==1, str(fr.locator('.hrow .hicon svg.hico').count())+' of '+str(fr.locator('.hrow .hicon').count()))
    ok('no page errors', not errs, errs[:2])
    b.close()
finish(res)
