"""Imports and exports: a genuine backup restores exactly; hostile backups (pasted or as a file) and hostile Garmin and
weight CSV files neither run anything nor damage the note; the link code never appears in any export or on any screen."""
import json, os
from playwright.sync_api import sync_playwright
from harness import S, finish, setmode
from boards import t, D, H, CODE, habit, clean
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
CLOSE = "()=>{ document.querySelectorAll('.overlay').forEach(o=>{ if(o.id==='overlay') o.classList.remove('open'); else o.remove(); }); }"
canon = lambda d: json.dumps(d, sort_keys=True)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1100, 'height': 1400}); errs = []; logs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: logs.append(m.text))
    fr = pg.frame_locator('#f'); F = lambda: [f for f in pg.frames if ':8768' in f.url][0]; note = lambda: pg.evaluate("localStorage.getItem('note')")
    def load(board):
        pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(board)); pg.reload(); pg.wait_for_timeout(2400)
    def paste(text, confirm=True):
        F().evaluate("()=>App._test._ui.openSettings()"); fr.locator('textarea[aria-label="Backup text to restore"]').fill(text)
        fr.locator('button:has-text("Restore from pasted text")').click(); pg.wait_for_timeout(300)
        msg = fr.locator('.overlay .modal-body').last.inner_text()
        if confirm and 'Replace ALL' in msg: fr.locator('.overlay button.primary').last.click(); pg.wait_for_timeout(500)
        F().evaluate(CLOSE); return msg
    setmode('linkoff')
    # genuine round trip
    load(clean); backup = F().evaluate("()=>JSON.stringify(App._test.dataWithoutSecrets())"); before = json.loads(backup)
    load({"schema": 1, "habits": [habit('zz', 'Something else')], "log": {}, "entries": [], "ui": {"view": "today"}, "settings": {}})
    paste(backup); after = F().evaluate("()=>App._test.dataWithoutSecrets()")
    ok('a genuine backup restores exactly', canon(after) == canon(before), [k for k in before if canon(before.get(k)) != canon(after.get(k))])
    ok('the backup has no link code; restoring it doesn’t invent one', CODE not in backup and 'code' not in (after.get('coach') or {}))
    # hostile backups
    load(clean); snap = note()
    m = paste(backup[:-40]); ok('truncated backup: refused with a clear message, note unchanged', 'valid JSON' in m and note() == snap, m[:80])
    m = paste('{"habits":"not a list"}'); ok('wrong shape: refused, note unchanged', 'doesn’t look like a Habits backup' in m and note() == snap, m[:80])
    m = paste('[{"habits":[]}]'); ok('a JSON list: refused, note unchanged', 'doesn’t look like a Habits backup' in m and note() == snap, m[:80])
    weird = {"habits": [{"id": 5, "name": {"x": 1}, "icon": ["a"], "color": "red;x:url(y)", "schedule": {"type": "days", "days": ["<b>", 9, 2]}, "goal": "1e9", "track": "count"},
                        {"id": "ok1", "name": "A" * 100000, "unit": H * 50}],
             "log": [], "notes": "str", "metrics": 7, "entries": "x", "decisions": {"a": 1}, "experiments": [None, 1, {"name": "", "start": "x"}],
             "weights": {"2026-01-01": "<b>", "1900-01-01": 150, "2026-02-30": 150, "__proto__": 150}, "dayRatings": {"2026-01-02": 7}, "settings": {"unit": "<b>", "goalMin": -5},
             "ui": "x", "coach": {"code": "planted-code-0123456789-abcdef", "sum": "x"}, "spell": {"words": [1, H], "slips": "x"}, "backup": [1], "__proto__": {"polluted": 1}}
    load(clean); m = paste(json.dumps(weird)); d = F().evaluate("()=>App._test._get()")
    ok('wrong types everywhere: restored without errors, every field cleaned', not errs and len(d['habits']) == 2 and d['habits'][0]['name'] == 'Untitled' and len(d['habits'][1]['name']) == 500
       and d['habits'][0]['color'].startswith('#') and d['weights'] == {} and d['dayRatings'] == {} and d['settings']['unit'] == 'mi', (errs[:2], [h['name'][:20] for h in d['habits']], d.get('weights')))
    ok('with a link code set, a backup’s code doesn’t replace it', CODE == json.loads(note())['coach'].get('code'), json.loads(note()).get('coach', {}).get('code'))
    nocode = json.loads(json.dumps(clean)); del nocode['coach']; load(nocode); paste(json.dumps(weird))
    ok('with no link code set, a backup can’t plant one', 'code' not in (json.loads(note()).get('coach') or {}), json.loads(note()).get('coach'))
    ok('nothing polluted', F().evaluate("()=>({}).polluted===undefined"))
    # the file path does the same
    load(clean); snap = note(); path = os.path.join(S, 'hostile-backup.json'); open(path, 'w').write(backup[:-10])
    F().evaluate("()=>App._test._ui.openSettings()"); fr.locator('input[type=file][accept*=json]').set_input_files(path); pg.wait_for_timeout(500)
    m = fr.locator('.overlay .modal-body').last.inner_text(); F().evaluate(CLOSE)
    ok('backup file that is cut off: refused, note unchanged', 'valid JSON' in m and note() == snap, m[:60])
    # hostile Garmin CSV
    load(clean); before = F().evaluate("()=>JSON.stringify(App._test._get())")
    csv = ('Activity Type,Date,Distance,Time,Title\n'
           '"' + H.replace('"', '""') + '",' + D(3) + ',10,1:00:00,=HYPERLINK("http://x")\n'
           '__proto__,' + D(4) + ',5,0:30:00,x\nconstructor,' + D(5) + ',5,0:30:00,x\n'
           'Cycling,0999-13-45,10,1:00:00,bad date\nCycling,' + (t.replace(year=t.year + 1)).isoformat() + ',10,1:00:00,future\n'
           'Cycling,' + D(6) + ',' + '9' * 400 + ',99:99:99,huge\nCycling,' + D(7) + ',"12.5","1:15:00","fine"\n"unterminated,' + D(8))
    parsed = F().evaluate("c=>App._test.parseGarminCSV(c)", csv)
    ok('Garmin CSV: impossible and future dates skipped', all(a['date'] <= t.isoformat() and a['date'] > '1970' for a in parsed['activities']), [a['date'] for a in parsed['activities']])
    F().evaluate("p=>App._test._ui.importModal(p)", parsed); pg.wait_for_timeout(300)
    inj = F().evaluate("()=>document.querySelectorAll('.canary,img,[onerror]').length + (window.__pwned?1:0)")
    for sel in fr.locator('.overlay select').all():
        try: sel.select_option('cyc')
        except Exception: pass
    fr.locator('.overlay button.primary').last.click(); pg.wait_for_timeout(500); F().evaluate(CLOSE)
    d = F().evaluate("()=>App._test._get()")
    ok('Garmin CSV: activity names with markup shown as text, nothing ran', inj == 0)
    ok('Garmin CSV: only real habits get data; no odd keys; no errors', set(d['metrics']) <= {h['id'] for h in clean['habits']} and set(d['log']) <= {h['id'] for h in clean['habits']} and not errs and all(len(k) == 10 for k in d['metrics'].get('cyc', {})), (sorted(d['metrics']), errs[:2]))
    # hostile weight CSV
    wcsv = 'Date,Weight,Note\n' + D(2) + ',181.5,"' + H.replace('"', '""') + '"\n0999-13-45,180,x\n' + D(3) + ',99999,x\n' + D(4) + ',-5,x\n' + D(5) + ',<b>,x\n' + D(6) + ',"=1+1",x\n__proto__,180,x'
    wp = F().evaluate("c=>App._test.parseWeightCSV(c)", wcsv)
    pts = wp.get('points') or []
    ok('weight CSV: only the one real date with a plausible weight accepted', len(pts) == 1 and json.dumps(pts).count('181.5') == 1 and wp.get('bad') == 6, wp)
    F().evaluate("p=>App._test._ui.weightImportModal(p)", wp); pg.wait_for_timeout(300)
    ok('weight CSV: nothing ran in the import dialog', F().evaluate("()=>document.querySelectorAll('.canary,img,[onerror]').length + (window.__pwned?1:0)") == 0)
    F().evaluate(CLOSE)
    # the link code never appears in exports or on screen
    load(dict(clean, coach={"code": CODE, "habitId": "cyc"}))
    outs = F().evaluate("()=>[JSON.stringify(App._test.dataWithoutSecrets()), App._test.buildCSV(), App._test.buildAIExport(), App._test.yearText(App._test.yearStats(Number(App._test.todayStr().slice(0,4))))]")
    ok('link code not in the backup, the CSV, the AI export or the year summary', all(CODE not in o for o in outs), [i for i, o in enumerate(outs) if CODE in o])
    seen = []
    for js in ("()=>App._test._ui.openSettings()", "()=>App._test._ui.view('today')", "()=>App._test._ui.view('training')", "()=>App._test._ui.view('stats')", "()=>App._test._ui.view('insights')"):
        F().evaluate(js); pg.wait_for_timeout(200)
        txt = F().evaluate("()=>document.body.innerText + [...document.querySelectorAll('input,textarea')].map(i=>i.value).join(' ') + [...document.querySelectorAll('*')].map(e=>[...e.attributes].map(a=>a.value).join(' ')).join(' ')")
        if CODE in txt: seen.append(js)
        F().evaluate(CLOSE)
    ok('link code not in any screen’s text, fields or attributes', not seen, seen)
    ok('nothing written to the console by the plugin', not [l for l in logs if not l.startswith('Failed to load resource')], logs[:3])
    b.close()
finish(res)
