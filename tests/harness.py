"""Shared set-up for the Habits tests: paths, the stand-in coach, and a slow-machine factor for fixed waits."""
import os, sys, subprocess, tempfile, signal
from playwright.sync_api import Page

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
S = os.environ.get('HABITS_TEST_WORK') or tempfile.mkdtemp(prefix='habits-tests-')
os.environ['HABITS_TEST_WORK'] = S
MODE, LOG, PIDFILE = os.path.join(S, 'mode.txt'), os.path.join(S, 'coach2.log'), os.path.join(S, 'coach.pid')

def setmode(m): open(MODE, 'w').write(m)

def start_coach():
    p = subprocess.Popen([sys.executable, os.path.join(HERE, 'mock_coach.py')],
                         stdout=open(LOG, 'a'), stderr=subprocess.STDOUT, env=os.environ)
    open(PIDFILE, 'w').write(str(p.pid)); return p

def stop_coach():
    try: os.kill(int(open(PIDFILE).read()), signal.SIGTERM)
    except Exception: pass

# Suites use fixed waits; on a slower machine (GitHub's runners) stretch them all by HABITS_TEST_SLOW.
SLOW = float(os.environ.get('HABITS_TEST_SLOW', '1'))
if SLOW != 1:
    _wait = Page.wait_for_timeout
    Page.wait_for_timeout = lambda self, ms: _wait(self, ms * SLOW)

def finish(res):
    """Print the results of a suite and exit non-zero if anything failed."""
    print('\n'.join(res)); n = sum(r.startswith('PASS') for r in res)
    print(n, '/', len(res), 'passed'); sys.exit(0 if res and n == len(res) else 1)
