"""Hostile content everywhere: markup and script in every text field of the note, built-in property names as ids, keys
and words, a "__proto__" pollution attempt, and a coach feed with markup. Every screen and dialog is opened; nothing
may run, no markup may appear, no prototype may change, nothing may be fetched from anywhere else, and the frame must
not navigate. Also: a clean board shows no markup as text, and notes Habits can't read are never overwritten."""
import json, datetime as dt
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
from boards import t, D, H, CODE, habit, clean, hostile
QUERY = r"""()=>({ pwn: window.__pwned||null, canary: document.querySelectorAll('.canary,img,iframe,object,embed,form,base,video,audio').length + document.body.querySelectorAll('meta,style,link').length + document.querySelectorAll('script').length - 1,
  onattr: [...document.querySelectorAll('*')].filter(e=>[...e.attributes].some(a=>/^on/i.test(a.name))).map(e=>e.tagName).slice(0,5),
  styles: document.querySelectorAll('style').length, proto: Object.getOwnPropertyNames(Object.prototype).sort().join(','), href: location.href })"""
SCREENS = [('Today', "v=>App._test._ui.view('today')"), ('Calendar month', "v=>{ App._test._get().ui.calZoom='month'; App._test._ui.view('calendar'); }"),
           ('Calendar 3 weeks', "v=>{ App._test._get().ui.calZoom='grid'; App._test._ui.view('calendar'); }"), ('Calendar year', "v=>{ App._test._get().ui.calZoom='year'; App._test._ui.view('calendar'); }"),
           ('Training', "v=>App._test._ui.view('training')"), ('Weight', "v=>App._test._ui.view('weight')"), ('Stats', "v=>App._test._ui.view('stats')"),
           ('Insights', "v=>App._test._ui.view('insights')"), ('Journal', "v=>App._test._ui.view('journal')"), ('Poems', "v=>App._test._ui.view('poems')"),
           ('Day panel', "v=>App._test._ui.openDayPanel(App._test.addDays(App._test.todayStr(),-1))"), ('Habit note / day', "v=>App._test._ui.openDay(App._test._get().habits[0].id, App._test.addDays(App._test.todayStr(),-1))"),
           ('Habit editor', "v=>App._test._ui.openEditor(App._test._get().habits[0].id)"), ('Archived', "v=>App._test._ui.openArchived()"), ('Settings', "v=>App._test._ui.openSettings()"),
           ('Training goal', "v=>App._test._ui.openGoalEditor()"), ('Goal weight', "v=>App._test._ui.openGoalWeight()"), ('Experiment', "v=>App._test._ui.openExperimentEditor('x1')"),
           ('Year in review', "v=>App._test._ui.openYearReview(Number(App._test.todayStr().slice(0,4)))"), ('Decision editor', "v=>App._test._ui.openDecisionEditor('d1')"),
           ('Decision review', "v=>App._test._ui.openDecisionReview('d1')"), ('Journal editor', "v=>App._test._ui.openEntryEditor({ id:App._test._get().entries[0].id, date:App._test._get().entries[0].date, text:App._test._get().entries[0].text, prompt:App._test._get().entries[0].prompt })"),
           ('Garmin import', "v=>App._test._ui.importModal(App._test.parseGarminCSV('Activity Type,Date,Distance,Time\\n'+v+',2026-01-02,10,1:00:00\\nconstructor,2026-01-03,5,0:30:00\\n__proto__,2026-01-04,5,0:30:00'))"),
           ('Spanish practice', "v=>App._test._ui.esTab('practice')"), ('Spanish review card', "v=>{ App._test._ui.esTab('practice'); App._test._ui.esStart(); }"),
           ('Spanish add', "v=>App._test._ui.esTab('add')"), ('Spanish library', "v=>App._test._ui.esTab('library')"), ('Spanish write', "v=>App._test._ui.esTab('write')"),
           ('Weight import', "v=>App._test._ui.weightImportModal(App._test.parseWeightCSV('Date,Weight,Note\\n2026-01-02,180,'+JSON.stringify(v)))")]
CLOSE = "()=>{ document.querySelectorAll('.overlay').forEach(o=>{ if(o.id==='overlay') o.classList.remove('open'); else o.remove(); }); document.querySelectorAll('.spellsheet,.rowmenu').forEach(x=>x.remove()); }"

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1100, 'height': 1400}); errs = []; reqs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('request', lambda r: reqs.append(r.url))
    F = lambda: [f for f in pg.frames if ':8768' in f.url][0]; note = lambda: pg.evaluate("localStorage.getItem('note')")
    def load(board, wait=2600):
        pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", board if isinstance(board, str) else json.dumps(board)); pg.reload(); pg.wait_for_timeout(wait)
    def tour(payload):
        out = []
        for name, js in SCREENS:
            try:
                F().evaluate(js, payload); pg.wait_for_timeout(250); q = F().evaluate(QUERY)
                text = F().evaluate("()=>document.body.innerText")
            except Exception as e:
                q, text = {'error': str(e)[:200]}, ''
            out.append((name, q, text)); F().evaluate(CLOSE)
        return out
    # baseline: clean board, no markup shown as text anywhere (coach link off here: its stand-in feed carries markup on purpose)
    setmode('linkoff'); load(clean); base = F().evaluate(QUERY)
    shown = []
    tour_clean = tour('Cycling')
    for name, q, text in tour_clean:
        if 'error' in q: shown.append((name, q['error'])); continue
        for m in ('&amp;', '&lt;', '&gt;', '&nbsp;', '&#', '<span', '<strong', '<div', '<svg', '<b>', '</'):
            if m in text.replace('<3', '').replace('<fast>', ''): shown.append((name, m))
    today_txt = ''.join(t for n, q, t in tour_clean if n == 'Today')
    ok('clean board: the thought for today, “On this day” and the Spanish tab appear; no XP or fresh-start card', 'A thought for today' in today_txt and 'On this day in' in today_txt and 'XP' not in today_txt and 'Fresh start' not in today_txt and any('Español' in t for n, q, t in tour_clean if n.startswith('Spanish')), today_txt[:200])
    ok('clean board: every screen opens, and no markup or entity is shown as text', not shown and not errs, (shown or errs)[:6])
    ok('user text keeps its own < and & characters', 'Windy & cold <3' in F().evaluate("()=>{ App._test._ui.openDayPanel(App._test.addDays(App._test.todayStr(),-1)); return document.body.innerText; }"))
    F().evaluate(CLOSE)
    # hostile board
    setmode('ok'); errs.clear(); reqs.clear(); load(hostile)
    results = tour(H)
    bad = [(n, q) for n, q, _ in results if 'error' in q or q['pwn'] or q['canary'] or q['onattr'] or q['styles'] != base['styles'] or q['proto'] != base['proto'] or q['href'] != base['href']]
    ok('hostile note: on all ' + str(len(SCREENS)) + ' screens and dialogs nothing ran, no markup appeared, no prototype changed, no navigation', not bad, bad[:3])
    ok('hostile note: the text is shown as text', any(H[:30] in t for _, _, t in results))
    es = F().evaluate("()=>{ const e=App._test._get().es||{}; return { ids:(e.items||[]).map(i=>i.id), kinds:(e.items||[]).map(i=>i.k), set:e.set||null, log:Object.keys(e.log||{}), w:(e.writes||[]).map(x=>x.w) }; }")
    cb = F().evaluate("()=>{ const d=App._test._get(); return { comeback:('comeback' in d), fun:d.fun||null, gam:d.gam, attr:document.documentElement.getAttribute('data-fun') }; }")
    ok('hostile note: Spanish data cleaned on load, old fresh-start data dropped, fun extras and badges kept to known ids only',
       '__proto__' not in es['ids'] and set(es['kinds']) <= {'w', 'p', 'i', 'g'} and es['set'] in (None, {'newPerDay': 6}) and es['log'] == [] and all('__proto__' not in w for w in es['w'])
       and cb['comeback'] is False and cb['fun']['themes'] == ['sunset'] and cb['fun']['badges'] == ['lucky'] and 'theme' not in cb['fun'] and 'last' not in cb['fun'] and cb['fun']['jr'][0] == 'moon' and all(x.isalpha() for x in cb['fun']['jr']) and set(cb['gam']) == {'seenAch', 'initialized'} and all(x.isalnum() and x not in ('toString',) for x in cb['gam']['seenAch']) and cb['attr'] is None, [es, cb])
    ok('hostile note: no page errors (built-in names as ids, prompts and words are handled)', not errs, errs[:3])
    allowed = ('http://127.0.0.1:8768/', 'http://127.0.0.1:8770/', 'http://127.0.0.1:8765/')
    ok('hostile note: nothing requested from anywhere but the plugin, the host and the coach', all(u.startswith(allowed) or u.startswith('data:') for u in reqs), [u for u in reqs if not u.startswith(allowed)][:5])
    saved = json.loads(note()) if note().startswith('{') else {}
    ok('hostile note: the pollution entry is gone after the first save, and no "__proto__" ids remain', '"__proto__"' not in note() or all(h.get('id') != '__proto__' for h in saved.get('habits', [])))
    # the same pollution attempt through a pasted backup
    load(clean); F().evaluate("()=>App._test._ui.openSettings()")
    fr = pg.frame_locator('#f'); fr.locator('textarea[aria-label="Backup text to restore"]').fill(json.dumps(hostile))
    fr.locator('button:has-text("Restore from pasted text")').click(); pg.wait_for_timeout(300); fr.locator('.overlay button.primary').last.click(); pg.wait_for_timeout(600)
    F().evaluate(CLOSE); after = tour(H)
    bad = [(n, q) for n, q, _ in after if 'error' in q or q['pwn'] or q['canary'] or q['proto'] != base['proto']]
    ok('hostile backup restored by paste: nothing ran, no prototype changed, every screen still opens', not bad and not errs, (bad or errs)[:3])
    ok('a restored backup never brings a link code (the current one is kept)', json.loads(note())['coach']['code'] == CODE)
    # notes Habits can't read are never overwritten
    def frozen(text, name, want_banner):
        load(text); fr = pg.frame_locator('#f')
        banner = fr.locator('#roBanner').count() and fr.locator('#roBanner').inner_text()
        for v in ('calendar', 'journal', 'today'): fr.locator('#viewSeg button[data-view=%s]' % v).click(); pg.wait_for_timeout(150)
        fr.locator('#addBtn').click(); fr.locator('#h_name').fill('New habit'); fr.locator('#h_name').press('Tab'); pg.wait_for_timeout(300)
        warned = 'aren’t saved' in ' '.join(fr.locator('.overlay .modal-body').all_inner_texts()); F().evaluate(CLOSE); pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('f').src='about:blank'"); pg.wait_for_timeout(800)   # closing the note: no last-moment save either
        ok(name, bool(banner) == want_banner and note() == text and pg.evaluate('window.__saves') == 0 and warned, [str(banner)[:80], pg.evaluate('window.__saves'), len(note()), warned])
    big = json.loads(json.dumps(clean)); big['entries'] = [{"id": "b%d" % i, "date": D(i % 300), "text": "x" * 500, "mood": 0, "prompt": ""} for i in range(600)]
    frozen(json.dumps(big)[:-1], 'damaged board (one character missing, 300 KB): read-only notice, nothing saved', True)
    frozen('[1,2,3]', 'JSON that isn’t a Habits board: read-only, nothing saved', True)
    frozen('{"some":"other app"}', 'another app’s JSON: read-only, nothing saved', True)
    frozen('y' * 150000, 'plain text too long for one entry (150 KB): read-only, never cut short', True)
    load('{"broken": '); F().evaluate("()=>App._test._ui.openSettings()"); fr = pg.frame_locator('#f')
    fr.locator('textarea[aria-label="Backup text to restore"]').fill(json.dumps(clean)); fr.locator('button:has-text("Restore from pasted text")').click(); pg.wait_for_timeout(300)
    asked = fr.locator('.overlay .modal-body').last.inner_text(); fr.locator('.overlay button.primary').last.click(); pg.wait_for_timeout(800)
    restored = json.loads(note()) if note().startswith('{"') and note() != '{"broken": ' else {}
    ok('restoring a backup into a note Habits couldn’t read: asks clearly, then really saves it', 'couldn’t read this note' in asked and len(restored.get('habits', [])) == len(clean['habits']) and pg.frame_locator('#f').locator('#roBanner').count() == 0, [asked[:60], note()[:60]])
    load('A short plain note.\nSecond line.'); pg.frame_locator('#f').locator('#viewSeg button[data-view=journal]').click(); pg.wait_for_timeout(600)
    kept = json.loads(note()) if note().startswith('{') else {}
    ok('short plain text becomes a journal entry, whole', [e['text'] for e in kept.get('entries', [])] == ['A short plain note.\nSecond line.'], note()[:120])
    b.close()
finish(res)
