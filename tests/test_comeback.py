"""Comeback mode: a habit quiet for 2+ weeks gets a fresh-start card (no broken streak), fresh-start days, your own
evidence (ratings, a line from your journal) only when there's enough of it, a comeback counter, XP and a badge."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
from boards import t, D, habit
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
ride_days = [30 + 2 * i for i in range(12)]          # 12 rides, the last one 30 days ago
board = {"schema": 1, "habits": [habit('cyc', 'Cycling', workout=True), habit('read', 'Reading', icon='📖'), habit('med', 'Meditate', icon='🧘'), habit('new', 'Brand new', icon='💧')],
         "log": {"cyc": {D(d): True for d in ride_days}, "read": {D(d): True for d in range(0, 20)}, "med": {D(d): True for d in (40, 41, 42, 43)}, "new": {D(25): True}},
         "dayRatings": dict({D(d): 5 if d % 4 else 4 for d in ride_days}, **{D(d): 2 if d % 3 else 3 for d in range(31, 60, 2)}),
         "entries": [{"id": "e1", "date": D(32), "text": "Great ride along the coast today. Legs felt fresh and the wind was finally behind me.", "mood": 5, "prompt": ""},
                     {"id": "e2", "date": D(33), "text": "Rest day, tired.", "mood": 2, "prompt": ""}],
         "ui": {"view": "today"}, "settings": {"celebrate": False}}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1000, 'height': 1400}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    setmode('linkoff'); pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(board)); pg.reload(); pg.wait_for_timeout(2400)
    fr = pg.frame_locator('#f'); F = lambda: [f for f in pg.frames if ':8768' in f.url][0]; note = lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    q = F().evaluate("()=>{ const d=App._test._get(); return d.habits.map(h=>[h.id, App._test.quietInfo(h)]); }")
    ok('quiet = done 3+ times before and nothing for 14+ days (a new or active habit isn’t quiet)', [x[0] for x in q if x[1]] == ['cyc', 'med'] and dict(q)['cyc']['gap'] == 30, q)
    card = fr.locator('.cb-card').inner_text()
    ok('Today shows one “Fresh start” card for the habit with the most history', 'Fresh start' in card and 'Cycling: 30 days since you last did it' in card, card[:160])
    ok('no broken streak shown for it, and no “at risk” warning', fr.locator('.hrow:has-text("Cycling") .streak').count() == 0 and fr.locator('.riskbanner').count() == 0)
    ok('your own evidence: ratings on ride days vs other days', 'you rated your day 4.' in card and 'vs 2.' in card and 'a pattern rather than proof' in card, card)
    ok('a line in your own words from a good ride day (rated 4–5), not from a bad day', 'Great ride along the coast today.' in card and 'Rest day' not in card)
    ok('other quiet habits listed, and you can switch to one', 'Also quiet' in card and fr.locator('.cb-card .linklike:has-text("Meditate")').count() == 1)
    fr.locator('.cb-card .linklike:has-text("Meditate")').click(); pg.wait_for_timeout(200); c2 = fr.locator('.cb-card').inner_text()
    ok('switched: Meditate, with no evidence line (not enough rated days)', 'Meditate: ' in c2 and 'rated your day' not in c2, c2[:160])
    fr.locator('.cb-card .linklike:has-text("Cycling")').click(); pg.wait_for_timeout(200)
    days = F().evaluate("()=>App._test.cbStartDays()")
    ok('fresh-start days: today, tomorrow, the coming Monday, the 1st of next month', days[0][1] == 'Today' and days[1][1] == 'Tomorrow' and len(days) >= 3 and days[-1][0].endswith('-01'), days)
    fr.locator('.cb-days button:has-text("Tomorrow")').click(); pg.wait_for_timeout(500)
    ok('picking a day saves the plan and says so', note().get('comeback', {}).get('plan', {}).get('cyc') == D(-1) and 'Fresh start planned for' in fr.locator('.cb-card').inner_text())
    fr.locator('.cb-days button:has-text("Today")').click(); pg.wait_for_timeout(300)
    ok('…and on the day itself: “Today’s your fresh start”', 'Today’s your fresh start' in fr.locator('.cb-card').inner_text())
    xp0 = F().evaluate("()=>App._test.totalXP()")
    fr.locator('.hrow:has-text("Cycling") .bigcheck').click(); pg.wait_for_timeout(500)
    F().evaluate("()=>document.querySelectorAll('.overlay').forEach(o=>{ if(o.id!=='overlay') o.remove(); })")
    card = fr.locator('.cb-card').inner_text(); xp1 = F().evaluate("()=>App._test.totalXP()")
    ok('doing it turns the card into a comeback counter', 'Cycling: back at it, 1 done since' in card, card[:160])
    ok('a restart earns +30 XP on top of the usual 10', xp1 - xp0 == 40, xp1 - xp0)
    ok('…and the “Fresh start” badge', 'restart' in F().evaluate("()=>App._test.earnedAchievements().map(a=>a.id)"))
    fr.locator('#undoBtn').click(); pg.wait_for_timeout(400)   # one Undo, even though the tick also unlocked a badge
    ok('Undo takes the restart (and its XP) back', F().evaluate("()=>App._test.totalXP()") == xp0 and 'Fresh start' in fr.locator('.cb-card').inner_text())
    if fr.locator('.cb-card .linklike:has-text("Cycling")').count(): fr.locator('.cb-card .linklike:has-text("Cycling")').click(); pg.wait_for_timeout(200)
    fr.locator('.cb-days button:has-text("Not now")').click(); pg.wait_for_timeout(800)
    c3 = fr.locator('.cb-card').inner_text() if fr.locator('.cb-card').count() else ''
    ok('“Not now” hides that habit for a week (the next quiet one shows instead)', 'Cycling' not in c3 and note().get('comeback',{}).get('snooze',{}).get('cyc') == D(-7), [c3[:200], note().get('comeback')])
    tc = F().evaluate("()=>App._test.tidyComeback({ plan:{ '__proto__':'2026-01-01', cyc:'2026-02-30', ok1:'2026-01-05', 'bad id!':'2026-01-05' }, snooze:'x', other:1 })")
    ok('hand-edited comeback data cleaned: bad ids and dates dropped', tc == {'plan': {'ok1': '2026-01-05'}}, tc)
    ok('no page errors', not errs, errs[:3])
    b.close()
finish(res)
