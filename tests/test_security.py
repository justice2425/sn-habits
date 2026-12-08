"""Hostile input: built-in names as ride ids, oversized replies, oversized imports, spreadsheet formulas in the CSV export."""
import json, datetime as dt, time, os, subprocess
from playwright.sync_api import sync_playwright
from harness import S, REPO, finish, setmode
res=[]; ok=lambda n,c,x='': res.append(('PASS' if c else 'FAIL')+'  '+n+(('  ['+str(x)+']') if x!='' else ''))
t=dt.date.today(); D=lambda n:(t-dt.timedelta(days=n)).isoformat()
# CSV export: the guard function itself, run with Node straight from index.html
js=r"""const h=require('fs').readFileSync(process.argv[1],'utf8'); const src=h.match(/function csvCell\(v\)\{[^\n]*\}/)[0]; const csvCell=new Function(src+'; return csvCell;')();
const cases={'=HYPERLINK("http://x","a")':'"\'=HYPERLINK(""http://x"",""a"")"','+cmd|calc!A0':"'+cmd|calc!A0",'-2+3':"'-2+3",'@SUM(A1)':"'@SUM(A1)",'-3':'-3','+2.5':'+2.5','12':'12','a, b':'"a, b"'};
let bad=Object.entries(cases).filter(([i,o])=>csvCell(i)!==o); console.log(JSON.stringify(bad));"""
out=subprocess.run(['node','-e',js,os.path.join(REPO,'index.html')],capture_output=True,text=True)
ok('CSV export: formula-like cells become text, plain numbers stay numbers', out.returncode==0 and out.stdout.strip()=='[]', out.stdout.strip() or out.stderr[:200])
board={"schema":1,"habits":[{"id":"cyc","name":"Cycling","icon":"🚴","color":"#2f6fed","schedule":{"type":"daily"},"track":"check","goal":1,"unit":"","workout":True,"archived":False,"createdAt":"2026-01-01T00:00:00Z"}],
  "log":{},"notes":{},"metrics":{},"entries":[],"ui":{"view":"today"},"gam":{},"settings":{"celebrate":False},"coach":{"code":"good-code-123-abcdefghij","habitId":"cyc"}}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1000,'height':1400}); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
    setmode('evilids'); pg.goto('http://127.0.0.1:8770/host.html'); pg.evaluate("n=>localStorage.setItem('note',n)",json.dumps(board)); pg.reload(); pg.wait_for_timeout(2500)
    fr=pg.frame_locator('#f'); F=[f for f in pg.frames if ':8768' in f.url][0]; note=lambda: json.loads(pg.evaluate("localStorage.getItem('note')"))
    n=note(); ok('ride ids that are JavaScript built-in names are rejected; the normal ride logs', sorted(n['metrics'].get('cyc',{}).keys())==[D(2)] and sorted(n['coach'].get('rides',{}).keys())==['okride'], sorted(n['metrics'].get('cyc',{}).keys()))
    ok('object prototype untouched', F.evaluate("({}).polluted===undefined && Object.getPrototypeOf({})===Object.prototype"))
    setmode('ok'); fr.locator('.cc-card button:has-text("Sync")').click(); pg.wait_for_timeout(1000)
    for md in ('huge','hugecl'):
        setmode(md); t0=time.time(); fr.locator('.cc-card button:has-text("Sync")').click()
        for _ in range(100):
            pg.wait_for_timeout(100)
            if 'Syncing' not in fr.locator('.cc-card').inner_text(): break
        ok('8 MB reply ('+('with' if md=='hugecl' else 'without')+' a size header): cut off quickly, last plan kept', time.time()-t0<8 and 'Today: Endurance' in fr.locator('.cc-card').inner_text(), round(time.time()-t0,1))
    setmode('ok')
    big=os.path.join(S,'big.csv'); open(big,'wb').write(b'a,b\n'+b'x'*(21*1024*1024))
    fr.locator('#viewSeg button[data-view=training]').click(); pg.wait_for_timeout(200)
    with pg.expect_file_chooser() as fc: fr.locator('button:has-text("Import Garmin CSV")').click()
    fc.value.set_files(big); pg.wait_for_timeout(500)
    ok('21 MB Garmin CSV refused before reading', 'over 20 MB' in fr.locator('body > .overlay:last-child').inner_text())
    fr.locator('body > .overlay:last-child button:has-text("Close")').click()
    huge=os.path.join(S,'big.json'); open(huge,'wb').write(b'{"habits":[]'+b' '*(51*1024*1024)+b'}')
    fr.locator('#settingsBtn').click(); fr.locator('.modal input[type=file]').set_input_files(huge); pg.wait_for_timeout(500)
    ok('51 MB backup restore refused before reading', 'over 50 MB' in fr.locator('body > .overlay:last-child').inner_text())
    os.remove(big); os.remove(huge)
    ok('no page errors', not errs, errs[:2])
    b.close()
finish(res)
