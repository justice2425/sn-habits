"""Journal drafts are saved in the note as you type: leaving the note (or the page reloading) doesn't lose a reflection
you haven't added yet, nor unsaved changes to an old one. Drafts stay with their own note and aren't Undo steps."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish
from boards import D, habit, H
res = []; ok = lambda n, c, x='': res.append(('PASS' if c else 'FAIL') + '  ' + n + (('  [' + str(x)[:300] + ']') if x != '' else ''))
board = {"schema": 1, "habits": [habit('read', 'Reading', icon='📖')], "log": {}, "ui": {"view": "journal"}, "settings": {"celebrate": False},
         "entries": [{"id": "e1", "date": D(2), "text": "An older reflection.", "mood": 3, "prompt": ""}]}
other = {"schema": 1, "habits": [habit('x', 'Other note habit')], "log": {}, "ui": {"view": "journal"}, "settings": {"celebrate": False}, "entries": []}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1100, 'height': 1400}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    def load(bd): pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)", json.dumps(bd)); pg.reload(); pg.wait_for_timeout(2200)
    def reopen(): pg.reload(); pg.wait_for_timeout(2200)
    load(board)
    fr = pg.frame_locator('#f'); F = lambda: [f for f in pg.frames if ':8768' in f.url][0]; note = lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    fr.locator('#viewSeg button[data-view=today]').click(); fr.locator('.hrow:has-text("Reading") .bigcheck').click(); pg.wait_for_timeout(400)
    fr.locator('#viewSeg button[data-view=journal]').click(); pg.wait_for_timeout(200)
    fr.locator('.jinput').click(); pg.keyboard.type('Rode to the lake & back. Thinking about'); pg.wait_for_timeout(800)
    ok('typing saves the draft into the note as you go', note().get('jdraft', {}).get('text') == 'Rode to the lake & back. Thinking about', note().get('jdraft'))
    fr.locator('#undoBtn').click(); pg.wait_for_timeout(400); fr.locator('#viewSeg button[data-view=journal]').click(); pg.wait_for_timeout(300)
    ok('a draft isn’t an Undo step: Undo takes back the tick before it and leaves the draft alone', not note()['log'].get('read') and note().get('jdraft', {}).get('text', '').startswith('Rode to the lake') and fr.locator('.jinput').input_value().startswith('Rode to the lake'), note()['log'])
    reopen()
    ok('leave the note and come back: the draft is still there', fr.locator('.jinput').input_value() == 'Rode to the lake & back. Thinking about' and fr.locator('.jsaved').count() == 1)
    saved = pg.evaluate("localStorage.getItem('note')")
    load(other)
    ok('another note doesn’t show this note’s draft', fr.locator('.jinput').input_value() == '' and 'jdraft' not in note())
    pg.evaluate("n=>localStorage.setItem('note',n)", saved); reopen()
    # full-screen editor: closing keeps the writing as the draft
    fr.locator('.jexpand').click(); pg.wait_for_timeout(300); fr.locator('.jbig').press('End'); pg.keyboard.type(' what comes next.'); pg.wait_for_timeout(700)
    ok('full-screen editor saves as you type too', note().get('jdraft', {}).get('text') == 'Rode to the lake & back. Thinking about what comes next.', note().get('jdraft'))
    fr.locator('.jeditor button[aria-label=Close]').click(); pg.wait_for_timeout(300)
    ok('closing it keeps the writing as the draft (no “discard?” question)', fr.locator('.jeditor').count() == 0 and fr.locator('.jinput').input_value().endswith('what comes next.'))
    # writing about another day doesn't overwrite the draft
    F().evaluate("()=>App._test._ui.openEntryEditor({ date:App._test.addDays(App._test.todayStr(),-3), prompt:'' })"); pg.wait_for_timeout(300)
    pg.keyboard.type('Something else'); pg.wait_for_timeout(500)
    ok('a second new reflection doesn’t overwrite the draft', note()['jdraft']['text'].endswith('what comes next.'))
    fr.locator('.jeditor button[aria-label=Close]').click(); pg.wait_for_timeout(200)
    ok('…and closing that one asks before discarding it', fr.locator('.overlay .modal:has-text("Discard your changes?")').count() == 1)
    fr.locator('.overlay .modal:has-text("Discard your changes?") button:has-text("Discard")').click(); pg.wait_for_timeout(300)
    fr.locator('.jactions button:has-text("Add entry")').click(); pg.wait_for_timeout(700); n = note()
    ok('Add entry: the reflection is added and the draft cleared', 'jdraft' not in n and any(e['text'].endswith('what comes next.') for e in n['entries']) and fr.locator('.jinput').input_value() == '')
    # unsaved changes to an older reflection
    F().evaluate("()=>{ const e=App._test._get().entries.find(x=>x.id==='e1'); App._test._ui.openEntryEditor({ id:e.id, date:e.date, text:e.text, mood:e.mood, prompt:e.prompt }); }"); pg.wait_for_timeout(300)
    fr.locator('.jbig').press('End'); pg.keyboard.type(' Added a thought.'); pg.wait_for_timeout(700)
    ok('changes to an old reflection are kept as you type, the entry itself unchanged until Save', note().get('jedit', {}).get('text') == 'An older reflection. Added a thought.' and [e for e in note()['entries'] if e['id'] == 'e1'][0]['text'] == 'An older reflection.')
    reopen()
    F().evaluate("()=>{ const e=App._test._get().entries.find(x=>x.id==='e1'); App._test._ui.openEntryEditor({ id:e.id, date:e.date, text:e.text, mood:e.mood, prompt:e.prompt }); }"); pg.wait_for_timeout(300)
    ok('reopening it brings the unsaved changes back, and says so', fr.locator('.jbig').input_value() == 'An older reflection. Added a thought.' and fr.locator('.jeditor .jsaved').count() == 1)
    fr.locator('.jeditor button:has-text("Cancel")').click(); pg.wait_for_timeout(200); fr.locator('.overlay .modal:has-text("Discard your changes?") button:has-text("Discard")').click(); pg.wait_for_timeout(600)
    ok('Cancel → Discard really discards them', 'jedit' not in note() and [e for e in note()['entries'] if e['id'] == 'e1'][0]['text'] == 'An older reflection.')
    # hand-edited drafts
    t = F().evaluate("h=>{ const d=App._test.migrate({ entries:[{id:'e1',date:'2026-01-02',text:'x'}], jdraft:{ text:h, date:'2026-02-30', mood:9, pIdx:999 }, jedit:{ id:'__proto__', text:'y' } }); return [d.jdraft, 'jedit' in d]; }", H)
    ok('hand-edited drafts cleaned (text kept as text, bad dates and ids dropped)', t[0]['text'] == H and 'date' not in t[0] and t[0]['mood'] == 5 and t[1] is False, t)
    ok('no page errors', not errs, errs[:3])
    b.close()
finish(res)
