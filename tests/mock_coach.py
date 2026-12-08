# Stand-in for the Cycling Coach app, used by the Habits tests. It listens on 127.0.0.1:8765, checks link v2
# signatures exactly as the coach must (see the signed-requests brief), signs its replies, and can imitate
# problems: switched-off link, an impostor on the port, an old unsigned coach, a different link code, bad data.
# The behaviour is chosen by the word in $HABITS_TEST_WORK/mode.txt; every request is logged to stdout.
# Stand-in Cycling Coach: modes read from mode.txt on each request (ok, demo, v2, 401, 403, 429, garbage).
import http.server, json, datetime as dt, sys, time, hmac
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import linksig as L
CODE='good-code-123-abcdefghij'; KEY=L.derive_key(CODE); OTHER=L.derive_key('a-different-code'); SEEN={}
S=os.environ['HABITS_TEST_WORK']   # holds mode.txt (which behaviour to imitate) and the request log
def mode():
    try: return open(S+'/mode.txt').read().strip()
    except: return 'ok'
def summary():
    t=dt.date.today(); D=lambda n:(t-dt.timedelta(days=n)).isoformat()
    return {"version":1,"generatedAt":"2026-12-07T06:10:00.000Z","today":t.isoformat(),"demo":mode()=='demo',
      "todayWorkout":{"title":"Endurance <img src=x onerror=window.__pwned=1>","minutes":75,"changedByCheckin":True,"originalTitle":"Threshold","rodeMin":0},
      "readiness":{"level":"easy","selfRating":(4 if mode()=="rated" else None)},
      "upcoming":[{"date":(t+dt.timedelta(days=i)).isoformat(),"title":["Endurance","Rest day",None,"Intervals","Endurance","Long ride","Rest day"][i],"minutes":[75,0,0,60,60,180,0][i],"hard":i==3} for i in range(7)],
      "past":[{"date":D(14-i),"planned":{"title":"Endurance","min":60},"rodeMin":62,"status":["followed","partial","missed","excused",None][i%5],"hrv":41,"restingHr":58,"sleepHours":7.1,"sleepScore":80,"stress":30} for i in range(14)],
      "rides":[{"id":"r1","date":D(1),"name":"Indoor","type":"indoor_cycling","cycling":True,"minutes":60,"km":30.0,"avgWatts":150,"load":40},
               {"id":"r2","date":D(1),"name":"Commute","type":"cycling","cycling":True,"minutes":30,"km":10.0,"avgWatts":None,"load":None},
               {"id":123456,"date":D(2),"name":"<b>Road</b>","type":"road_biking","cycling":True,"minutes":90,"km":45.5,"avgWatts":170,"load":80},
               {"id":"r4","date":D(3),"name":"Outdoor","type":"cycling","cycling":True,"minutes":45,"km":20.0,"avgWatts":140,"load":30},
               {"id":"run1","date":D(1),"name":"Run","type":"running","cycling":False,"minutes":30,"km":5.0,"avgWatts":None,"load":20},
               *([{"id":"r5","date":D(1),"name":"Evening","type":"cycling","cycling":True,"minutes":20,"km":8.0,"avgWatts":120,"load":10},{"id":"r6","date":D(3),"name":"Extra","type":"cycling","cycling":True,"minutes":20,"km":8.0,"avgWatts":120,"load":10}] if mode()=='more' else []),
               {"id":"bad id!","date":D(4),"cycling":True,"minutes":10,"km":3},
               {"id":"fut","date":(t+dt.timedelta(days=1)).isoformat(),"cycling":True,"minutes":10,"km":3}],
      **({"past":[
        {"date":D(9),"planned":{"title":"Endurance","min":60},"rodeMin":30,"status":"partial","hrv":38,"restingHr":60,"sleepHours":6.5},
        {"date":D(8),"planned":None,"rodeMin":0,"status":None},
        {"date":D(7),"planned":{"title":"Endurance","min":60},"rodeMin":62,"status":"followed","hrv":41,"restingHr":58,"sleepHours":7.1},
        {"date":D(6),"planned":{"title":"Long ride","min":150},"rodeMin":155,"status":"followed","hrv":None,"restingHr":57,"sleepHours":8.0},
        {"date":D(5),"planned":{"title":"Intervals","min":60},"rodeMin":60,"status":"followed","hrv":44,"restingHr":56,"sleepHours":7.4},
        {"date":D(4),"planned":{"title":"Rest day","min":0},"rodeMin":0,"status":None,"hrv":46,"restingHr":55,"sleepHours":8.2},
        {"date":D(3),"planned":{"title":"Endurance","min":60},"rodeMin":0,"status":"excused"},
        {"date":D(2),"planned":{"title":"Endurance","min":60},"rodeMin":0,"status":"missed","hrv":40,"restingHr":59,"sleepHours":6.9},
        {"date":D(1),"planned":{"title":"Endurance","min":60},"rodeMin":90,"status":"followed","hrv":42,"restingHr":57,"sleepHours":7.0}]} if mode()=='planB' else {}),
      "lastRide":({"id":"r1","date":D(1),"name":"Indoor <i>Cycling</i>","minutes":62,"planned":{"title":"Endurance","min":60},"avgWatts":114,"pctInTarget":92,"effortRating":6} if mode() not in ('lastnull','lastbad','nolast')
         else {"id":"r1","date":D(1),"name":"Indoor","minutes":62,"planned":None,"avgWatts":None,"pctInTarget":None,"effortRating":None} if mode()=='lastnull'
         else {"id":"r1","date":(t+dt.timedelta(days=2)).isoformat(),"name":"Future","minutes":62,"pctInTarget":150,"effortRating":11} if mode()=='lastbad' else None),
      "streakDays":3,"planFollowedPct":94,"ftp":{"current":180,"target":280,"targetDate":"2027-07-02","onPace":True},
      "race":{"name":"100-mile race","daysTo":103,"verdict":"on"},"weeklySummary":{"weekOf":D(7),"text":"Good week."},"extraField":{"x":1}}
class H(http.server.BaseHTTPRequestHandler):
    def cors(self):
        o=self.headers.get('Origin'); self.send_header('Access-Control-Allow-Origin','null' if o=='null' else '*'); print('ORIGIN',o,flush=True); self.send_header('Access-Control-Allow-Headers','Authorization, Content-Type')
        self.send_header('Access-Control-Allow-Methods','GET, POST, OPTIONS'); self.send_header('Access-Control-Allow-Private-Network','true'); self.send_header('Access-Control-Expose-Headers','X-Link-Sig')
    def reply(self,st,obj):
        body=json.dumps(obj).encode(); self.send_response(st); self.cors(); self.send_header('Content-Type','application/json')
        n=getattr(self,'nonce',None); m=mode()
        if n and m not in ('legacy','squatter','linkoff'):
            # sigother / sigstatus / sigbody: a genuine signature, but for another request's nonce, another status or another body
            sn,ss,sb=(('A'*24) if m=='sigother' else n),(st+1 if m=='sigstatus' else 200 if m=='sigas200' else st),(body+b' ' if m=='sigbody' else body)
            self.send_header('X-Link-Sig', L.sign(OTHER if m=='401' else KEY, L.response_canon(sn,ss,sb)))
        if m=='badsig' and n: pass
        self.end_headers(); self.wfile.write(body)
    def do_OPTIONS(self): print('REQ OPTIONS',self.path,flush=True); self.send_response(204); self.cors(); self.end_headers()
    def auth(self,body=b''):
        h=self.headers.get('Authorization',''); m=mode(); self.nonce=None
        print('AUTH',self.command,self.path,'|',h,'| body=',body.decode(errors='replace'),flush=True)
        if m=='squatter': return 200
        if m=='linkoff': self.nonce=None; return 403
        if m=='legacy': return 200 if h=='Bearer '+CODE else 401
        a=L.parse_auth(h)
        if not a: return 401
        self.nonce=a['nonce']
        if m in ('403','429','401'): return int(m)
        try: ts=int(a['ts'])
        except: return 401
        if abs(time.time()*1000-ts)>120000: return 401
        now=time.time(); [SEEN.pop(k) for k in [k for k,v in SEEN.items() if now-v>300]]
        if a['nonce'] in SEEN or not (16<=len(a['nonce'])<=64): return 401
        good=L.sign(KEY,L.request_canon(self.command,self.path,a['ts'],a['nonce'],body))
        if not hmac.compare_digest(good,a['sig']): return 401
        SEEN[a['nonce']]=now; return 200
    def do_GET(self):
        st=self.auth(b''); print('REQ GET',self.path,'->',st if st!=200 else mode(),flush=True)
        if st!=200: return self.reply(st,{"ok":False})
        if mode()=='sigas200': return self.reply(429,{"ok":False})   # a 429, signed as if it were a 200
        if self.path=='/link/v1/ping': return self.reply(200,{"ok":True,"version":1})
        if self.path=='/link/v1/summary':
            m=mode()
            if m in ('planB','rated','lastnull','lastbad','nolast'): return self.reply(200,summary())
            if m=='evilids':
                x=summary(); t2=dt.date.today(); x['rides']=[{"id":i,"date":(t2-dt.timedelta(days=1)).isoformat(),"cycling":True,"minutes":30,"km":10} for i in ("constructor","__proto__","toString","hasOwnProperty")]+[{"id":"okride","date":(t2-dt.timedelta(days=2)).isoformat(),"cycling":True,"minutes":40,"km":20}]
                return self.reply(200,x)
            if m in ('huge','hugecl'):
                self.send_response(200); self.cors(); self.send_header('Content-Type','application/json')
                if m=='hugecl': self.send_header('Content-Length',str(8_000_000))
                self.end_headers()
                try:
                    self.wfile.write(b'{"version":1,"pad":"')
                    for _ in range(80): self.wfile.write(b'x'*100_000)
                    self.wfile.write(b'"}')
                except Exception: pass
                return
            if m=='v2': return self.reply(200,dict(summary(),version=2))
            if m=='bigsigned': return self.reply(200,dict(summary(),pad='p'*400000))   # correctly signed, but over the plugin's 300 KB limit
            if m=='fuzz':   # signed, but every field hostile: wrong types, out of range, over-long, unknown and prototype keys
                t2=dt.date.today(); D2=lambda k:(t2-dt.timedelta(days=k)).isoformat(); big='x'*20000; mid='y'*300
                return self.reply(200,{"version":1,"generatedAt":big,"today":"2026-02-30","demo":"yes","__proto__":{"polluted":1},"constructor":{"prototype":{"polluted":1}},
                  "todayWorkout":{"title":["<b>"],"minutes":-5,"changedByCheckin":"true","originalTitle":big,"rodeMin":1e9,"extra":1},
                  "readiness":{"level":"<script>","selfRating":9},
                  "upcoming":[{"date":"2026-13-01","title":"x","minutes":30}]+[{"date":D2(-i),"title":mid,"minutes":"60","hard":"yes","__proto__":{"p":1}} for i in range(1,40)],
                  "past":[{"date":D2(i),"planned":{"title":mid,"min":99999},"rodeMin":-1,"status":"<i>","hrv":9999} for i in range(1,60)]+[{"date":"__proto__"},"junk",None,7],
                  "rides":[{"id":"__proto__","date":D2(1),"cycling":True,"minutes":30},{"id":{"x":1},"date":D2(1),"cycling":True,"minutes":30},{"id":"r1","date":D2(1),"cycling":"yes","minutes":30},
                           {"id":"r2","date":D2(1),"cycling":True,"minutes":1e12,"km":-3,"avgWatts":"200"}],
                  "streakDays":-1,"planFollowedPct":250,"ftp":{"current":"180","target":1e9,"targetDate":"soon","onPace":"yes"},
                  "race":{"name":big,"daysTo":"103","verdict":"winning"},"weeklySummary":{"weekOf":"x","text":big},
                  "lastRide":{"date":D2(-3),"name":big,"minutes":62}})
            if m=='garbage':
                gb=b'<html>not json'; self.send_response(200); self.cors()
                if self.nonce: self.send_header('X-Link-Sig', L.sign(KEY, L.response_canon(self.nonce,200,gb)))
                self.end_headers(); self.wfile.write(gb); return
            return self.reply(200,summary())
        self.reply(404,{})
    def do_POST(self):
        n=int(self.headers.get('Content-Length') or 0); body=self.rfile.read(n).decode()
        st=self.auth(body.encode()); print('REQ POST',self.path,'body=',body,'->',st,flush=True)
        self.reply(st,{"ok":st==200})
    def log_message(self,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',8765),H).serve_forever()
