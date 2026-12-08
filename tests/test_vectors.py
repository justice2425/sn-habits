"""Link v2 test values: the reference signer and a real browser running Habits must both reproduce them exactly."""
import json
from playwright.sync_api import sync_playwright
from harness import S, finish
import linksig as L
res=[]; ok=lambda n,c,x='': res.append(('PASS' if c else 'FAIL')+'  '+n+(('  ['+str(x)+']') if x!='' else ''))
CODE, TS, NONCE = 'test-link-code-0123456789abcdefghij', '1765111200000', 'AAECAwQFBgcICQoLDA0ODxAR'
WANT = { 'key':'R-ypEjvC9tcLgsd9Y5mGnhtXU99KzkPwxGYTyTeJoTE',
  'ping':'CoachLink v=2,ts=1765111200000,nonce=AAECAwQFBgcICQoLDA0ODxAR,sig=bLVjxHLnAh6dvc2zhaFLyHXAZAyArBryJyyx-_QO6RE',
  'feel':'0eYuMC-hKBKkd9PLZdqyzKZ_hxcyqykcHjrzuMjG-fk', 'r200':'neKHu3oJPhpQGwcyQ6uyO8Bl-4hzu1hgi-pEDgpBtvE', 'r401':'k4JKbAe7wZ83nLLeYC9s0F7hApRT30rhPumbrlUMhH8' }
K=L.derive_key(CODE)
ok('reference: derived key', L.b64u(K)==WANT['key'])
ok('reference: GET ping header', L.auth_header(CODE,'GET','/link/v1/ping',TS,NONCE)==WANT['ping'])
ok('reference: POST checkin signature', L.auth_header(CODE,'POST','/link/v1/checkin',TS,NONCE,b'{"feel":4}').endswith('sig='+WANT['feel']))
ok('reference: reply 200 signature', L.sign(K,L.response_canon(NONCE,200,b'{"ok":true,"version":1}'))==WANT['r200'])
ok('reference: reply 401 signature', L.sign(K,L.response_canon(NONCE,401,b''))==WANT['r401'])
PIN="Date.now=()=>1765111200000; const g=crypto.getRandomValues.bind(crypto); crypto.getRandomValues=a=>{ if(a&&a.length===18){ for(let i=0;i<18;i++) a[i]=i; return a; } return g(a); };"
seen=[]
def handle(route):
    seen.append(route.request.headers.get('authorization'))
    route.fulfill(status=200, body='{"ok":true,"version":1}', headers={'Content-Type':'application/json','Access-Control-Allow-Origin':'*','Access-Control-Expose-Headers':'X-Link-Sig','X-Link-Sig':WANT['r200']})
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.add_init_script(PIN); pg.route('http://127.0.0.1:8765/**',handle)
    pg.goto('http://127.0.0.1:8768/index.html'); pg.wait_for_timeout(1800)
    pg.click('#settingsBtn'); pg.fill('.coachsec input[type=password]',CODE); pg.click('.coachsec button:has-text("Save code")'); pg.wait_for_timeout(500)
    seen.clear(); pg.click('.coachsec button:has-text("Test connection")'); pg.wait_for_timeout(1200)
    ok('browser: Habits sends exactly the test-value header', bool(seen) and seen[-1]==WANT['ping'], seen[-1] if seen else None)
    ok('browser: Habits accepts a reply signed with the test value', pg.inner_text('.coach-out').startswith('✓ Connected and verified'))
    b.close()
finish(res)
