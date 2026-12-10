"""Runs every Habits test suite against stand-ins: a local copy of the plugin, a stand-in Standard Notes page, and a
stand-in Cycling Coach. Nothing here touches real notes or the real coach. Exit code is non-zero if anything fails.

    python tests/run_all.py              # all suites
    python tests/run_all.py signed ux    # only suites whose names contain these words
"""
import os, sys, subprocess, time, socket, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
os.environ.setdefault('HABITS_TEST_WORK', tempfile.mkdtemp(prefix='habits-tests-'))
sys.path.insert(0, HERE)
import harness

SUITES = ['test_static', 'test_vectors', 'test_link', 'test_plan', 'test_signed', 'test_security', 'test_sandbox', 'test_ux', 'test_spell', 'test_inject', 'test_linkfuzz', 'test_imports', 'test_messaging', 'test_spanish', 'test_fun', 'test_draft']

def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.3); return s.connect_ex(('127.0.0.1', port)) == 0

def wait_port(port, name):
    for _ in range(100):
        if port_open(port): return
        time.sleep(0.1)
    sys.exit(f'{name} did not start on port {port}')

def main():
    for port in (8765, 8768, 8770):
        if port_open(port): sys.exit(f'port {port} is already in use; stop whatever is using it and try again')
    quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    procs = [subprocess.Popen([sys.executable, '-m', 'http.server', '8768', '--bind', '127.0.0.1', '--directory', REPO], **quiet),
             subprocess.Popen([sys.executable, '-m', 'http.server', '8770', '--bind', '127.0.0.1', '--directory', os.path.join(HERE, 'host')], **quiet)]
    harness.setmode('ok'); open(harness.LOG, 'w').close(); harness.start_coach()
    for port, name in ((8768, 'plugin server'), (8770, 'stand-in Standard Notes'), (8765, 'stand-in coach')): wait_port(port, name)
    picked = [s for s in SUITES if not sys.argv[1:] or any(w in s for w in sys.argv[1:])]
    results = {}
    try:
        for s in picked:
            harness.setmode('ok'); open(harness.LOG, 'w').close()
            print(f'\n=== {s} ===', flush=True)
            results[s] = subprocess.run([sys.executable, os.path.join(HERE, s + '.py')], env=os.environ).returncode
    finally:
        harness.stop_coach()
        for p in procs: p.terminate()
    print('\n=== summary ===')
    for s, rc in results.items(): print(('PASS ' if rc == 0 else 'FAIL ') + s)
    sys.exit(0 if results and all(rc == 0 for rc in results.values()) else 1)

if __name__ == '__main__': main()
