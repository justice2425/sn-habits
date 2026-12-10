"""Español tab (no AI, nothing leaves the note): FSRS scheduling, typed-answer checking, adding and editing items, a review
session that ticks the Spanish habit, the weekly challenge, the writing exercise, and cleaning of hand-edited data."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
from boards import t, D, habit
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
board = {"schema": 1, "habits": [habit('read', 'Reading', icon='📖')], "log": {}, "entries": [], "ui": {"view": "today"}, "settings": {"celebrate": False}}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1000, 'height': 1300}); errs = []; reqs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('request', lambda r: reqs.append(r.url))
    setmode('linkoff'); pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(board)); pg.reload(); pg.wait_for_timeout(2400)
    fr = pg.frame_locator('#f'); F = lambda: [f for f in pg.frames if ':8768' in f.url][0]; note = lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    F().evaluate("()=>App._test.esFuzz(false)")
    # scheduling and answer checking
    iv = F().evaluate("()=>{ const p=App._test.fsrsPreview(null,App._test.todayStr()); return [1,2,3,4].map(g=>p[g].iv); }")
    ok('FSRS, new item: Again 1 day, Hard 1, Good 4, Easy 14', iv == [1, 1, 4, 14], iv)
    grow = F().evaluate("()=>{ const T=App._test.todayStr(), A=App._test.addDays; let st=App._test.fsrsApply(null,3,T); const out=[]; let d=T; for(let i=0;i<4;i++){ d=st.due; st=App._test.fsrsApply(st,3,d); out.push(App._test.fsrsPreview(st,d)[3].iv); } return out; }")
    ok('FSRS: each Good review spaces the item further out', all(grow[i] < grow[i + 1] for i in range(3)), grow)
    lapse = F().evaluate("()=>{ const T=App._test.todayStr(); let st=App._test.fsrsApply(null,3,T); st=App._test.fsrsApply(st,3,st.due); const s0=st.s, d=st.due; const st2=App._test.fsrsApply(st,1,d); return [st2.s<s0, st2.l, st2.due===App._test.addDays(d,1)]; }")
    ok('FSRS: a miss lowers stability, counts a lapse, brings it back tomorrow', lapse == [True, 1, True], lapse)
    cmp = F().evaluate("()=>[['echar de menos','echar de menos'],['Echar de menos.','echar de menos'],['echar de menos','echar de ménos'],['desliz','el desliz'],['madrugar','madrugr'],['nada','todo'],['','x'],['extrañar','echar de menos / extrañar']].map(([a,b])=>App._test.esCompare(a,b))")
    ok('typed answers: exact, case/punctuation, accents, article, one-letter slip, wrong, blank, alternatives', cmp == ['exact', 'exact', 'accents', 'article', 'close', 'wrong', 'blank', 'exact'], cmp)
    # add items through the form
    F().evaluate("()=>App._test._ui.esTab('add')"); pg.wait_for_timeout(200)
    fr.locator('#esa_es').fill('echar de menos'); fr.locator('#esa_en').fill('to miss (someone or something)')
    fr.locator('#esa_ctx').fill('Echo de menos el mar cuando estoy en la ciudad.'); fr.locator('#esa_src').fill('NYT en Español')
    fr.locator('.es-form button.primary').click(); pg.wait_for_timeout(300)
    fr.locator('#esa_es').fill('madrugar'); fr.locator('#esa_en').fill('to get up very early'); fr.locator('.es-form button.primary').click(); pg.wait_for_timeout(300)
    fr.locator('#esa_es').fill('a lo mejor'); fr.locator('.es-form button.primary').click(); pg.wait_for_timeout(300)
    n = note(); items = n.get('es', {}).get('items', [])
    ok('items saved in the note with their fields', [x['es'] for x in items] == ['echar de menos', 'madrugar', 'a lo mejor'] and items[0]['src'] == 'NYT en Español' and items[0]['ctx'].startswith('Echo de menos'), items[:1])
    sp = [h for h in n['habits'] if h['name'] == 'Spanish practice']
    ok('a “Spanish practice” habit is created with the first item', len(sp) == 1 and n['es'].get('habitId') == sp[0]['id'])
    fr.locator('#esa_es').fill('Madrugar'); fr.locator('#esa_en').fill('x'); fr.locator('.es-form button.primary').click(); pg.wait_for_timeout(300)
    dup = fr.locator('.overlay .modal-body').last.inner_text(); fr.locator('.overlay button:has-text("Cancel")').last.click(); pg.wait_for_timeout(200)
    ok('adding the same word again asks first', 'already have' in dup and len(note()['es']['items']) == 3, dup[:80])
    # practice: only items with a meaning, recognition first
    F().evaluate("()=>App._test._ui.esTab('practice')"); pg.wait_for_timeout(200)
    ok('practice shows 2 new items (the one without a meaning waits)', fr.locator('.es-big-n').inner_text() == '2' and 'needs a meaning' in fr.locator('.es-card').first.inner_text())
    fr.locator('.es-card button:has-text("Start practice")').click(); pg.wait_for_timeout(200)
    first = fr.locator('.es-review').inner_text()
    ok('new items start with recognition (Spanish shown, meaning hidden)', 'What does it mean?' in first and 'to miss' not in first and 'to get up' not in first, first[:120])
    for _ in range(2):
        pg.keyboard.press('Space'); pg.wait_for_timeout(150); pg.keyboard.press('3'); pg.wait_for_timeout(200)
    pg.wait_for_timeout(600); done = fr.locator('.es-card').first.inner_text(); n = note()
    ok('Space shows the answer, 3 rates Good; finishing ticks Spanish practice for today', 'Done for now' in done and 'ticked' in done and n['log'].get(sp[0]['id'], {}).get(t.isoformat()) is True, done[:120])
    ok('each item now has a recognition schedule 4 days out; today counts 2 new', all(x.get('r', {}).get('due') == D(-4) for x in n['es']['items'][:2]) and n['es']['log'][t.isoformat()] == [0, 0, 2], n['es'].get('log'))
    # next day: production, typed
    F().evaluate("()=>{ const d=App._test._get(); d.es.items.forEach(it=>{ if(it.r){ it.r.last=App._test.addDays(App._test.todayStr(),-1); } }); App._test._ui.esTab('practice'); }"); pg.wait_for_timeout(200)
    fr.locator('.es-card button:has-text("Start practice")').click(); pg.wait_for_timeout(200)
    card = fr.locator('.es-review').inner_text()
    ok('the next day each item comes back the other way: meaning shown, type the Spanish', 'Say it in Spanish' in card, card[:100])
    target = 'echar de menos' if 'to miss' in card else 'madrugar'
    ok('…with its sentence blanked out when it contains the word', ('Echo de menos' not in card) if target == 'echar de menos' else True)
    fr.locator('.es-answer').fill('echar de ménos' if target == 'echar de menos' else 'madrugr'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    v = fr.locator('.es-verdict').inner_text(); sug = fr.locator('.es-grades button.sugg').inner_text()
    ok('a near miss is called out, with Hard suggested', 'Almost' in v and sug.startswith('Hard'), [v, sug])
    fr.locator('.es-grades button.sugg').click(); pg.wait_for_timeout(200)
    fr.locator('.es-answer').fill('nada que ver'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    ok('a wrong answer suggests Again', fr.locator('.es-grades button.sugg').inner_text().startswith('Again'))
    fr.locator('.es-grades button.sugg').click(); pg.wait_for_timeout(200)
    ok('Again brings the item back in the same session', fr.locator('.es-review').count() == 1 and 'once more' in fr.locator('.es-review').inner_text())
    fr.locator('.es-review button:has-text("Show answer")').click(); pg.wait_for_timeout(150); fr.locator('.es-grades button').nth(2).click(); pg.wait_for_timeout(200)
    pg.wait_for_timeout(600); lg = note()['es']['log'][t.isoformat()]
    ok('the session log counts reviews and misses once each (the repeat isn’t counted again)', lg == [2, 1, 2], lg)
    # weekly challenge
    wk = F().evaluate("()=>App._test.esWeek(App._test.todayStr())")
    ok('weekly challenge: today counts as a practice day; 2 new items so far', wk['days'] >= 1 and wk['fresh'] == 2 and wk['goal'] == 5, wk)
    # library: search, filters, edit
    F().evaluate("()=>App._test._ui.esTab('library')"); pg.wait_for_timeout(200)
    fr.locator('.pv-bar select').select_option('meaning'); pg.wait_for_timeout(150)
    ok('library filter “Needs a meaning” lists the item without one', fr.locator('.es-item').count() == 1 and 'a lo mejor' in fr.locator('.es-item').inner_text())
    fr.locator('.es-item').click(); pg.wait_for_timeout(200); fr.locator('#esm_en').fill('maybe, perhaps'); fr.locator('.overlay .es-form button.primary:has-text("Save")').click(); pg.wait_for_timeout(300)
    ok('editing adds the meaning, so it becomes practisable', any(x['es'] == 'a lo mejor' and x['en'] == 'maybe, perhaps' for x in note()['es']['items']))
    # writing exercise
    F().evaluate("()=>App._test._ui.esTab('write')"); pg.wait_for_timeout(200)
    picks = fr.locator('.es-pick').count(); ok('Write offers up to three of your items to use', picks == 3, picks)
    fr.locator('textarea[aria-label="Your Spanish writing"]').fill('Hoy tuve que madrugar. A lo mejor salgo en bici mañana; echo de menos la carretera.'); pg.wait_for_timeout(100)
    ok('…and notices which ones you used (including another verb form)', '3 of 3 used' in fr.locator('.es-body').inner_text(), fr.locator('.es-body').inner_text()[-200:])
    fr.locator('.es-body button.primary:has-text("Save")').click(); pg.wait_for_timeout(300)
    n = note(); w = n['es'].get('writes', [])
    ok('writing saved in the note with the items it used; each item’s use counted', len(w) == 1 and len(w[0]['w']) == 3 and all(x.get('u') == 1 for x in n['es']['items'] if x['id'] in w[0]['w']), w)
    # hand-edited data is cleaned on load
    td = F().evaluate("""()=>App._test.tidyEs({ items:[{id:'__proto__',es:'<b>x</b>',en:'y',k:'zz',r:{s:'5',d:99,due:'2026-02-30',last:'x'},p:{s:2,d:5,due:'2026-01-02',last:'2026-01-01'},u:-4},{es:''},'junk',{es:'a'.repeat(500)}],
      log:{'2026-01-01':[1,2,'x'],'__proto__':[1,1,1]}, set:{newPerDay:999,days:0}, habitId:'constructor', writes:[{d:'bad',t:'x'},{d:'2026-01-01',t:'hola',w:['nope']}], extra:1 })""")
    it0 = td['items'][0]
    ok('hand-edited Spanish data: bad ids replaced, bad schedules dropped, values clamped, unknown fields gone', it0['id'] != '__proto__' and it0['k'] == 'w' and 'r' not in it0 and 'p' in it0 and 'u' not in it0
       and len(td['items']) == 2 and len(td['items'][1]['es']) == 200 and td['log'] == {'2026-01-01': [1, 2, 0]} and td['set'] == {'newPerDay': 50, 'days': 1}
       and 'habitId' not in td and td['writes'] == [{'d': '2026-01-01', 't': 'hola', 'w': []}] and 'extra' not in td, td)
    ok('nothing requested from anywhere but the plugin and the host', all(u.startswith(('http://127.0.0.1:8768/', 'http://127.0.0.1:8770/')) for u in reqs if ':8765' not in u) and not [u for u in reqs if ':8765' in u and 'summary' not in u],
       [u for u in reqs if not u.startswith(('http://127.0.0.1:8768/', 'http://127.0.0.1:8770/'))][:3])
    ok('no page errors', not errs, errs[:3])
    b.close()
finish(res)
