# Habits tests

These check Habits against stand-ins, so they never touch your real notes or your real Cycling Coach:

- **a local copy of the plugin** (`index.html` from this repo, served on port 8768);
- **a stand-in Standard Notes** (`host/`) that embeds the plugin, sends it a test note and stores what it saves;
- **a stand-in Cycling Coach** (`mock_coach.py`, port 8765) that checks link v2 signatures exactly as the real coach must, and can imitate problems: a switched-off link, an impostor on the port, an old unsigned coach, a different link code, oversized or garbled replies.

GitHub runs them automatically on every change (the **tests** job in `.github/workflows/release.yml`), and a release is only made if they pass.

## What they cover

| Suite | Checks |
|---|---|
| `test_vectors` | The link v2 test values from the coach brief, in Python and in a real browser running Habits |
| `test_link` | Sync, Today card, ride log (no duplicates, hand-entered days left alone), morning feel, coach stopped, wrong code, only one host contacted |
| `test_plan` | "Followed the plan" habit, XP and badges, Training card, optional recovery numbers |
| `test_signed` | Signed requests: impostor, switched-off link, old coach, mismatched code; the link code never appears in a request |
| `test_security` | Built-in names as ride ids, 8 MB replies, oversized imports, spreadsheet formulas in the CSV export |
| `test_sandbox` | A sandboxed frame like Standard Notes desktop: `Origin: null`, exports fall back to Copy, theme rules |
| `test_ux` | Toolbar More menu, backup reminder, folding Today cards, habits-first setting |
| `test_spell` | Journal spelling and light grammar check: prepared only when used, steps through issues in order, each grammar rule, your dictionary and slips, Escape and F7, no network use |

## Running them yourself

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r tests/requirements.txt && python -m playwright install chromium
python tests/run_all.py            # everything
python tests/run_all.py signed     # just one suite
```

Ports 8765, 8768 and 8770 must be free, so quit Cycling Coach first (it uses 8765). Node.js is needed for one check.
