"""1.33 fun extras and clean-ups: XP and the fresh-start card are gone, a thought for today (with its source), On this day,
journeys, surprises (once a day at most), colours, secret badges and easter eggs, the weekly goal (yours when not linked),
and one Undo still takes back a tick that unlocked a badge."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
from boards import t, D, habit, LY
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
rides = {D(i): {"dist": 20, "min": 60, "rpe": 5} for i in range(1, 21)}   # 20 rides x 20 mi = 400 mi
rides[LY] = {"dist": 31.5, "min": 105, "rpe": 6}                            # a year ago today
board = {"schema": 1, "habits": [habit('cyc', 'Cycling', workout=True), habit('read', 'Reading', icon='📖'), habit('med', 'Meditate', icon='🧘')],
         "log": {"cyc": dict({d: True for d in rides}), "read": {D(i): True for i in range(2, 9)}}, "metrics": {"cyc": rides},
         "entries": [{"id": "ly", "date": LY, "text": "First long ride of the year & it felt great <3", "mood": 5, "prompt": ""}],
         "ui": {"view": "today"}, "settings": {"celebrate": False, "goalMin": 300},
         "gam": {"initialized": True, "seenAch": ["first"], "seenLevel": 4}, "comeback": {"plan": {"cyc": D(0)}},
         "coach": {"bonus": {D(2): "hard"}, "hard": {D(2): 1}},
         "fun": {"badges": ["early", "owl"]}}   # owned already, so the time of day the tests run doesn't matter
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1000, 'height': 1500}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    setmode('linkoff'); pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(board)); pg.reload(); pg.wait_for_timeout(2400)
    fr = pg.frame_locator('#f'); F = lambda: [f for f in pg.frames if ':8768' in f.url][0]; note = lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    ev = lambda js, *a: F().evaluate(js, *a)
    ev("()=>App._test.funRng(()=>0.99)")   # no surprises until the surprise tests
    # --- XP and the fresh-start card are gone; old data dropped
    today = fr.locator('.todayview').inner_text()
    ok('Today: no level bar, no XP, no fresh-start card', fr.locator('.levelbar').count() == 0 and 'XP' not in today and 'Fresh start' not in today and fr.locator('.cb-card').count() == 0)
    fr.locator('.hrow:has-text("Meditate") .bigcheck').click(); pg.wait_for_timeout(600); n = note()
    ok('old XP and fresh-start data dropped from the note on the next save', 'comeback' not in n and 'seenLevel' not in n['gam'] and 'bonus' not in n.get('coach', {}) and 'hard' not in n.get('coach', {}), [n['gam'], n.get('coach')])
    ok('no XP functions left', ev("()=>['totalXP','levelInfo','restartXP','quietInfo'].every(k=>!(k in App._test))"))
    # --- a thought for today
    q = ev("()=>App._test.quoteFor(App._test.todayStr())"); card = fr.locator('.fun-q')
    ok('Today shows the day’s thought, with its author', card.count() == 1 and q['t'].split('\n')[0] in card.inner_text() and q['a'] in card.inner_text(), card.inner_text()[:160])
    ok('the source is folded away until asked for', not fr.locator('.fun-q .fq-src span').is_visible())
    fr.locator('.fun-q .fq-src summary').click(); pg.wait_for_timeout(150)
    ok('…and shown on a tap', fr.locator('.fun-q .fq-src span').is_visible() and fr.locator('.fun-q .fq-src span').inner_text() == q['s'])
    qs = ev("()=>App._test.QUOTES"); seq = ev("()=>{ const out=[]; for(let i=0;i<App._test.QUOTES.length;i++) out.push(App._test.quoteFor(App._test.addDays('2026-01-01',i)).t); return out; }")
    ok('every quote has text, an author and a source', all(x['t'].strip() and x['a'].strip() and len(x['s']) > 8 for x in qs), len(qs))
    ok('no quote repeats until all have been shown', len(set(seq)) == len(qs) and len(qs) >= 30, len(set(seq)))
    ok('a different quote tomorrow', ev("()=>App._test.quoteFor(App._test.addDays(App._test.todayStr(),1)).t!==App._test.quoteFor(App._test.todayStr()).t"))
    # --- on this day
    otd = fr.locator('.fq-otd').all_inner_texts()
    ok('On this day: last year’s ride, habits and journal line', len(otd) == 1 and ('On this day in ' + LY[:4]) in otd[0] and 'Cycling 31.5 mi' in otd[0] and 'felt great <3' in otd[0], otd)
    # --- weekly goal of your own (not linked to the coach)
    fr.locator('#viewSeg button[data-view=training]').click(); pg.wait_for_timeout(300)
    summ = fr.locator('.tr-summary').first.inner_text()
    ok('not linked: your own weekly goal, and its button, as before', fr.locator('button:has-text("Weekly goal")').count() == 1 and 'Time' in summ and ev("()=>App._test.weekGoal(App._test.todayStr()).src") == 'you', summ[:120])
    # --- journeys
    jr = fr.locator('.fun-jr').inner_text()
    ok('Journey: total, the last stop passed and the next', 'add up to 432 mi' in jr and 'Seattle to Portland' in jr and 'Paris–Brest–Paris' in jr and '319 mi to go' in jr, jr.replace('\n', ' | ')[:240])
    ok('first look notes the stops already passed, quietly', note()['fun'].get('jr') == ['ggb', 'everest', 'alpe', 'ventoux', 'channel', 'marathon', 'century', 'roubaix', 'sanremo', 'stp'] and fr.locator('.fun-toast').count() == 0)
    ev("()=>{ const d=App._test._get(); d.settings.celebrate=true; for(let i=21;i<=30;i++) App._test.setMetric('cyc', App._test.addDays(App._test.todayStr(),-i), {dist:33, min:120, rpe:5}); App._test._ui.view('training'); }")
    pg.wait_for_timeout(400); toast = fr.locator('.fun-toast').inner_text() if fr.locator('.fun-toast').count() else ''
    ok('passing a stop gets a moment, once', 'Paris–Brest–Paris' in toast and 'pbp' in note()['fun']['jr'], toast)
    fr.locator('.fun-toast button[aria-label=Dismiss]').click(); ev("()=>App._test._ui.view('training')"); pg.wait_for_timeout(300)
    ok('…not again on the next look', fr.locator('.fun-toast').count() == 0)
    ev("()=>{ App._test.setMetric('cyc', App._test.todayStr(), {dist:70, min:240, rpe:7}); App._test._ui.view('training'); }"); pg.wait_for_timeout(300)
    ok('secret badge for a big ride: metric century, not yet a century', ev("()=>{ const e=App._test.earnedAchievements().map(a=>a.id); return e.includes('metric')&&!e.includes('centuryride'); }"))
    fr.locator('.overlay .modal.reward button.primary').first.click() if fr.locator('.overlay .modal.reward').count() else None
    pg.wait_for_timeout(200)
    # --- surprises
    ev("()=>{ const d=App._test._get(); d.settings.celebrate=false; App._test.funRng(()=>0); App._test._ui.view('today'); }"); pg.wait_for_timeout(200)
    fr.locator('.hrow:has-text("Meditate") .bigcheck').click(); pg.wait_for_timeout(300)   # undo the earlier tick
    fr.locator('.hrow:has-text("Meditate") .bigcheck').click(); pg.wait_for_timeout(400)
    t1 = fr.locator('.fun-toast').inner_text() if fr.locator('.fun-toast').count() else ''
    ok('ticking a habit can bring a surprise (here: confetti and a cheer)', 'Surprise' in t1 and note()['fun'].get('last') == t.isoformat() and fr.locator('.fun-fx .fun-bit').count() > 0, t1)
    fr.locator('.fun-toast button[aria-label=Dismiss]').click(); fr.locator('.hrow:has-text("Reading") .bigcheck').click(); pg.wait_for_timeout(400)
    ok('at most one surprise a day', fr.locator('.fun-toast').count() == 0)
    seq = [0.1, 0.5, 0.0]   # chance, kind (theme), which colour
    ev("s=>{ App._test._get().fun.last='2000-01-01'; let i=0; App._test.funRng(()=>s[Math.min(i++,s.length-1)]); }", seq)
    fr.locator('.hrow:has-text("Reading") .bigcheck').click(); pg.wait_for_timeout(200); fr.locator('.hrow:has-text("Reading") .bigcheck').click(); pg.wait_for_timeout(400)
    t2 = fr.locator('.fun-toast').inner_text() if fr.locator('.fun-toast').count() else ''
    ok('a surprise can unlock a colour', 'New colour unlocked: Sunset' in t2 and 'sunset' in note()['fun'].get('themes', []), t2)
    fr.locator('.fun-toast button:has-text("Try it")').click(); pg.wait_for_timeout(300)
    acc = ev("()=>[document.documentElement.getAttribute('data-fun'), getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()]")
    ok('“Try it” applies it (accent colour only) and remembers it', acc == ['sunset', '#c2410c'] and note()['fun'].get('theme') == 'sunset', acc)
    fr.locator('#viewSeg button[data-view=stats]').click(); pg.wait_for_timeout(300)
    sw = fr.locator('.fun-swatches').inner_text()
    ok('Stats: colours found so far, the rest locked', 'Sunset' in sw and 'Ocean' not in sw and fr.locator('.fun-sw.locked').count() == 6, sw.replace('\n', ' '))
    fr.locator('.fun-sw:has-text("Theme")').click(); pg.wait_for_timeout(300)
    ok('back to your own theme in one tap', ev("()=>document.documentElement.getAttribute('data-fun')") is None and 'theme' not in note()['fun'])
    tr = fr.locator('.trophies').first.inner_text()
    ok('trophy case: “N of M badges”, secrets shown as ??? until found', ' badges' in tr and 'Level' not in tr and '???' in tr and 'Metric century' in tr and 'Early bird' in tr and 'Four-leaf clover' not in tr, tr.split('\n')[0])
    # --- easter eggs
    fr.locator('#viewSeg button[data-view=today]').click(); pg.wait_for_timeout(200)
    fr.locator('.viewhead, #subhead').first.click(); pg.keyboard.type('allez'); pg.wait_for_timeout(300)
    ok('typing “allez” outside a text box finds a secret badge', 'allez' in note()['fun'].get('badges', []))
    for _ in range(5): fr.locator('.tp-ring').click(); pg.wait_for_timeout(60)
    pg.wait_for_timeout(300)
    ok('tapping the progress ring five times sends a bike past and finds another', 'bike' in note()['fun'].get('badges', []) and fr.locator('.fun-bike').count() == 1)
    pg.emulate_media(reduced_motion='reduce'); ev("()=>{ App._test._get().fun.last='2000-01-01'; App._test.funRng(()=>0); }"); pg.wait_for_timeout(4600)
    fr.locator('.hrow:has-text("Reading") .bigcheck').click(); pg.wait_for_timeout(200); fr.locator('.hrow:has-text("Reading") .bigcheck').click(); pg.wait_for_timeout(300)
    ok('reduced motion: no confetti, just the message', fr.locator('.fun-toast').count() == 1 and fr.locator('.fun-fx').count() == 0)
    pg.emulate_media(reduced_motion='no-preference')
    # --- pieces
    tf = ev("()=>App._test.tidyFun({ themes:['ocean','ocean','<b>','__proto__'], theme:'grape', badges:['lucky','toString'], jr:'x', last:'2026-02-30', extra:1 })")
    ok('hand-edited fun data cleaned (known ids only; the colour must be one you found)', tf == {'themes': ['ocean'], 'badges': ['lucky']}, tf)
    moons = ev("()=>['2024-01-25','2024-05-23','2025-02-12','2026-01-03'].map(App._test.fullMoonOn).concat(['2024-01-11','2025-10-21','2026-01-18'].map(App._test.fullMoonOn))")
    ok('full moons found on the right dates (and not on new moons)', moons == [True] * 4 + [False] * 3, moons)
    ok('no page errors', not errs, errs[:3])
    b.close()
# --- one Undo takes back a tick that also unlocked a badge
board2 = {"schema": 1, "habits": [habit('a', 'Stretch', icon='🧘')], "log": {}, "ui": {"view": "today"}, "settings": {"celebrate": False}}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1000, 'height': 1200}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(board2)); pg.reload(); pg.wait_for_timeout(2200)
    fr = pg.frame_locator('#f'); F = lambda: [f for f in pg.frames if ':8768' in f.url][0]; note = lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    F().evaluate("()=>App._test.funRng(()=>0.99)")
    fr.locator('.hrow .bigcheck').click(); pg.wait_for_timeout(500)
    ok('first tick earns “First step”', 'first' in note()['gam']['seenAch'])
    fr.locator('#undoBtn').click(); pg.wait_for_timeout(500)
    ok('one Undo takes the tick back (the badge bookkeeping isn’t its own Undo step)', not note()['log'].get('a'), note()['log'])
    ok('no page errors', not errs, errs[:3])
    b.close()
finish(res)
