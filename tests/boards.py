"""Shared test boards: a realistic clean one, and a hostile one with markup and built-in property names everywhere."""
import json, datetime as dt
t = dt.date.today(); D = lambda n: (t - dt.timedelta(days=n)).isoformat()
H = '<img src=x onerror="window.__pwned=1"><b class="canary">x</b>"><svg onload=window.__pwned=2></textarea><meta http-equiv=refresh content="0;url=http://127.0.0.1:9/">&amp;'
CODE = 'good-code-123-abcdefghij'
def habit(i, name, **k): return dict({"id": i, "name": name, "icon": "🚴", "color": "#2f6fed", "schedule": {"type": "daily"}, "track": "check", "goal": 1, "unit": "", "workout": False, "archived": False, "createdAt": "2026-01-01T00:00:00Z"}, **k)
clean = {"schema": 1, "habits": [habit('cyc', 'Cycling', workout=True), habit('read', 'Reading', icon='📖', track='count', goal=20, unit='pages & notes'), habit('old', 'Old habit', archived=True)],
         "log": {"cyc": {D(i): True for i in range(1, 30, 2)}, "read": {D(i): 25 for i in range(0, 30, 3)}}, "notes": {"cyc": {D(1): 'Windy & cold <3'}},
         "metrics": {"cyc": {D(i): {"dist": 20, "min": 60, "rpe": 6, "w": 150} for i in range(1, 30, 2)}},
         "entries": [{"id": "e%d" % i, "date": D(i), "text": "Felt good & strong. Rode 20 miles <fast>.", "mood": 1 + i % 5, "prompt": "What mattered most today?"} for i in range(12)],
         "decisions": [{"id": "d1", "date": D(40), "title": "Buy a trainer", "prediction": "I'll ride more", "conf": 70, "context": "", "reviewOn": D(1), "outcome": None},
                       {"id": "d2", "date": D(60), "title": "New saddle", "prediction": "Less pain", "conf": 60, "context": "", "reviewOn": D(10), "outcome": "yes", "reviewedOn": D(9), "reflection": "Worth it"}],
         "experiments": [{"id": "x1", "name": "No coffee after noon", "change": "", "outcome": "mood", "design": "random", "start": D(20), "days": 28, "seed": "abcdef0123456789"}],
         "weights": {D(i): 180 - i * 0.1 for i in range(40)}, "dayRatings": {D(i): 1 + i % 5 for i in range(20)}, "ui": {"view": "today"}, "gam": {},
         "settings": {"celebrate": False, "goalMin": 300, "goalDist": 60, "goalWeight": 170}, "coach": {"code": CODE, "habitId": "cyc"}}
clean["habits"].append(habit('swim', 'Swimming', icon='💧'))
clean["log"]["swim"] = {D(d): True for d in range(30, 50, 2)}
clean["entries"].append({"id": "sw1", "date": D(30), "text": "Swim felt easy & smooth today, a good one.", "mood": 5, "prompt": ""})
clean["es"] = {"items": [{"id": "s1", "es": "echar de menos", "en": "to miss", "ctx": "Echo de menos el mar & la playa.", "src": "NYT", "note": "Spain; “extrañar” in much of Latin America", "add": D(3)},
                         {"id": "s2", "es": "madrugar", "en": "to get up early", "add": D(2), "r": {"s": 3.7, "d": 5, "due": D(0), "last": D(4), "n": 1, "l": 0}}],
               "writes": [{"d": D(1), "t": "Hoy tuve que madrugar & salir.", "w": ["s2"]}]}
# a year ago today (for “On this day”) and the fun extras
try: LY = t.replace(year=t.year - 1).isoformat()
except ValueError: LY = (t - dt.timedelta(days=365)).isoformat()
clean["metrics"]["cyc"][LY] = {"dist": 31.5, "min": 105, "rpe": 6}
clean["log"]["cyc"][LY] = True
clean["entries"].append({"id": "ly1", "date": LY, "text": "First long ride of the year & it felt great <3", "mood": 5, "prompt": ""})
clean["fun"] = {"themes": ["ocean"], "theme": "ocean", "badges": ["lucky"], "jr": ["ggb"]}
hostile = json.loads(json.dumps(clean))
hostile["habits"] = [habit('cyc', H, unit=H, workout=True, icon=H[:16]), habit('toString', 'constructor', icon='constructor', track='count', goal=3, unit=H),
                     habit('read', '__proto__', icon='toString'), habit('old', H, archived=True), habit('__proto__', 'old session', track='session'), habit('h9', 'Run', icon='ZZPWN')]
hostile["log"].update({"toString": {D(1): 2}, "__proto__": {"ZZPWN": {"dist": 1, "note": ["Run", '<b class="canary">polluted</b>']}, "hasOwnProperty": {"note": "x"}}})
hostile["metrics"]["__proto__"] = {}
hostile["notes"] = {"cyc": {D(1): H, D(3): H}}   # no own "__proto__" here: the pollution attempt in "log" needs notes to lack one
hostile["entries"] = [{"id": "e1", "date": D(1), "text": H + " constructor __proto__ toString hasOwnProperty valueOf constructor", "mood": 3, "prompt": H},
                      {"id": "e2", "date": D(2), "text": "x", "mood": 2, "prompt": "constructor"}, {"id": "e3", "date": D(3), "text": "y", "mood": 0, "prompt": "__proto__"}]
for d in hostile["decisions"]: d.update(title=H, prediction=H, context=H, reflection=H)
hostile["experiments"][0].update(name=H, change=H)
hostile["ui"] = {"view": "today", "collapsed": [H, "__proto__"]}
hostile["spell"] = {"words": [H, "ok"], "slips": [["teh", H[:60]]]}
hostile["coach"].update(sum={"v": 1, "demo": False, "tw": {"title": H}, "week": {"text": H}}, held={D(2): {"dist": 1, "min": 1, "ids": [H]}})
hostile["habits"].append(habit('quiet1', H, icon=H[:16]))
hostile["log"]["quiet1"] = {D(d): True for d in range(40, 60, 2)}
hostile["entries"].append({"id": "q1e", "date": D(40), "text": H + " " + H, "mood": 5, "prompt": H})
hostile["es"] = {"items": [{"id": "h1", "es": H[:200], "en": H, "ctx": H, "src": H[:80], "note": H, "add": D(3)},
                           {"id": "__proto__", "es": "constructor", "en": "toString", "k": "__proto__", "add": D(2)},
                           {"id": "h3", "es": "x", "en": H, "add": D(1), "r": {"s": "9", "d": 5, "due": D(0), "last": D(3)}}],
                 "writes": [{"d": D(1), "t": H, "w": ["h1", "__proto__"]}], "log": {"__proto__": [1, 1, 1]}, "set": {"newPerDay": "<b>"}}
hostile["comeback"] = {"plan": {"__proto__": D(0), "quiet1": D(0), "constructor": D(1)}, "snooze": {"toString": D(-3)}}
hostile["entries"].append({"id": "lyh", "date": LY, "text": H, "mood": 5, "prompt": H})
hostile["fun"] = {"themes": ["sunset", H, "__proto__", "constructor"], "theme": H, "badges": ["lucky", H, "constructor"], "jr": ["moon", "__proto__", H], "last": H, "__proto__": {"theme": "x"}}
hostile["gam"] = {"initialized": True, "seenAch": [H, "__proto__", "first", "toString"], "seenLevel": H}
hostile["jdraft"] = {"text": H, "pIdx": "__proto__", "date": H, "mood": H}
hostile["jedit"] = {"id": "e1", "text": H, "date": D(1)}
