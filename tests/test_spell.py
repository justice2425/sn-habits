"""Journal spelling and light grammar check: runs on the device, prepared only when used, steps through issues one at a time."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish
res=[]; ok=lambda n,c,x='': res.append(('PASS' if c else 'FAIL')+'  '+n+(('  ['+str(x)+']') if x!='' else ''))
board={"schema":1,"habits":[{"id":"read","name":"Reading","icon":"📖","color":"#f5a623","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":False,"archived":False,"createdAt":"2026-01-01T00:00:00Z"}],
  "log":{},"notes":{},"metrics":{},"entries":[],"ui":{"view":"journal"},"gam":{},"settings":{"celebrate":False}}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1100,'height':1400}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(2500)
    fr=pg.frame_locator('#f'); F=lambda: [f for f in pg.frames if ':8768' in f.url][0]; note=lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    reqs=[]; pg.on('request',lambda r: reqs.append(r.url))
    ok('dictionary not prepared when Habits opens', F().evaluate("App._test.spellerReady()")==False)

    # grammar rules on their own (no dictionary)
    g=lambda t: F().evaluate("t=>App._test.spellIssues(t,null).map(i=>[i.rule,i.word,(i.sugg||[]).map(s=>s.value)])",t)
    cases=[('i went home','i',['I']),('I saw the the dog','repeat',['']),('I ate a apple','article',['an']),('I took an car','article',['a']),('It was an hour','none',None),('It was a unique day','none',None),
           ('It rained. then it stopped','cap',['Then']),('See e.g. this one','none',None),('one  two','space',[' ']),('yes , no','space',['']),('red,green','space',[', ']),('today.Then','space',['. ']),
           ('I could of won','of',['have']),('You said your welcome','your',["you're"]),('Well its a deal','its',["it's"]),('It was alot of rain','alot',['a lot']),('faster then ever','then',['than']),('Just thee best','slip',['the']),
           ('See https://example.com/ab,cd.Html now','none',None),('- list item\n- another','none',None)]
    bad=[]
    for t,rule,want in cases:
        got=g(t)
        if rule=='none':
            if got: bad.append((t,got))
        elif not any(x[0]==rule and x[2]==want for x in got) and not (rule=='i' and any(x[2]==want for x in got)): bad.append((t,got))
    ok('light grammar rules: each catches its case, and the look-alikes are left alone', not bad, bad[:3])
    ok('at the start of a sentence the specific fix wins, capitalised', g('its a deal')==[['its','its',["It's"]]], g('its a deal'))
    ok('curly apostrophes are kept when the text uses them', g('Well its a ’good’ day’s work')[0][2]==['it’s'], g('Well its a ’good’ day’s work'))

    # step through an entry
    text='i recieve teh mesage. then thee journal was  good ,and a apple is better then nothing. I could of gone.'
    fr.locator('.jinput').fill(text); n0=len(reqs)
    fr.locator('.jcompose .jspell').click(); pg.wait_for_timeout(800)
    ok('dictionary prepared on first use', F().evaluate("App._test.spellerReady()")==True)
    seen=[]
    for step in range(20):
        sheet=fr.locator('.spellsheet')
        if sheet.locator('.ss-ctx').count()==0: break
        word=sheet.locator('.ss-ctx mark').inner_text(); msg=sheet.locator('.ss-msg').inner_text(); labels=sheet.locator('.ss-s').all_inner_texts()
        seen.append((word,msg,labels[:3]))
        pick={'recieve':'receive','teh':'the','mesage':'message'}.get(word)
        btn=sheet.locator('.ss-s',has_text=pick).first if pick else sheet.locator('.ss-s').first
        btn.click(); pg.wait_for_timeout(150)
    final=fr.locator('.jinput').input_value()
    ok('steps through every issue in order and applies the chosen fix', final=='I receive the message. Then the journal was good, and an apple is better than nothing. I could have gone.', final)
    ok('issues found: spelling, slips, capitals, spacing, a/an, than, have', len(seen)==12, [s[0] for s in seen])
    ok('finishes with a summary', 'No more issues' in fr.locator('.spellsheet').inner_text() and '12 changed' in fr.locator('.spellsheet').inner_text())
    fr.locator('.spellsheet button:has-text("Close")').click()
    ok('nothing fetched or sent while checking', len(reqs)==n0, reqs[n0:])
    fr.locator('.jactions button:has-text("Add entry")').click(); pg.wait_for_timeout(500)
    ok('the corrected text is what gets saved', note()['entries'][0]['text']==final)

    # your dictionary, ignore all, Escape in the full-screen editor
    fr.locator('.jitem .jedit').first.click(); pg.wait_for_timeout(300)
    fr.locator('.jbig').fill('Rode Zwift with Strava friends. Zwift was fun.')
    fr.locator('.jeditor .jspell').click(); pg.wait_for_timeout(500)
    first=fr.locator('.spellsheet .ss-ctx mark').inner_text()
    fr.locator('.spellsheet button:has-text("Ignore all")').click(); pg.wait_for_timeout(150)
    second=fr.locator('.spellsheet .ss-ctx mark').inner_text()
    fr.locator('.spellsheet button:has-text("Add to dictionary")').click(); pg.wait_for_timeout(300)
    done=fr.locator('.spellsheet').inner_text()
    ok('“Ignore all” skips every “Zwift”; “Add to dictionary” saves “Strava” in the note', first=='Zwift' and second=='Strava' and 'No more issues' in done and note().get('spell',{}).get('words')==['Strava'], [first,second,note().get('spell')])
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ok('Escape closes the check but not the editor', fr.locator('.spellsheet').count()==0 and fr.locator('.jeditor').count()==1)
    pg.keyboard.press('F7'); pg.wait_for_timeout(300)
    ok('F7 starts a check from the editor; added words stay accepted', 'No spelling or grammar issues' not in fr.locator('.spellsheet').inner_text() and fr.locator('.spellsheet .ss-ctx mark').inner_text()=='Zwift')
    fr.locator('.spellsheet button:has-text("Stop")').click(); fr.locator('.jeditor button:has-text("Cancel")').click(); pg.wait_for_timeout(200)
    if fr.locator('.overlay button:has-text("Discard")').count(): fr.locator('.overlay button:has-text("Discard")').click()

    # settings: slips and dictionary lists, cleaned on load
    fr.locator('#settingsBtn').click(); pg.wait_for_timeout(300)
    sl=fr.locator('.spellsec textarea').nth(1); ok('settings start with the default slip', sl.input_value()=='thee → the', sl.input_value())
    sl.fill('thee -> the\nteh => the\nnot a slip line'); sl.blur(); pg.wait_for_timeout(300)
    ok('slips saved; lines it can’t read are reported, not saved', note()['spell']['slips']==[['thee','the'],['teh','the']] and 'wasn’t understood' in fr.locator('.spellsec').inner_text(), note()['spell'])
    sl.fill(''); sl.blur(); pg.wait_for_timeout(300)
    ok('an empty slip list turns the default off', note()['spell']['slips']==[] and g('I said thee best')==[], note()['spell'])
    ts=F().evaluate("App._test.tidySpell({words:['ok','<img src=x>','a b','__proto__ x',123,'ok'],slips:[['x','y'],['bad word','z'],['q','\\u0007'],'junk'],other:1})")
    ok('hand-edited spelling data is cleaned on load', ts=={'words':['ok'],'slips':[['x','y']]}, ts)
    ok('no page errors', not errs, errs[:3])
    b.close()
finish(res)
