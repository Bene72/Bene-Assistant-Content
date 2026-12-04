import json, sys, uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qsl
D={"profiles":[{"id":"a1","full_name":"Athlète Test","role":"client"}],
   "workouts":[{"id":"cur1","client_id":"a1","name":"Actuel","is_future":False,"is_archived":False,"day_of_week":1,"order_index":3,"cycle_name":"Cycle 3"}],"exercises":[{"id":"e0","workout_id":"cur1","name":"Squat"}],"workout_logs":[]}
LOG=[]; FAIL=len(sys.argv)>1 and sys.argv[1]=="fail"
def flt(rows,q):
    for k,v in q:
        if k in("select","order","limit"): continue
        if v.startswith("eq."):
            val=v[3:]; rows=[r for r in rows if str(r.get(k)).lower()==val.lower()]
        elif v.startswith("in.("):
            vals=v[4:-1].split(","); rows=[r for r in rows if r.get(k) in vals]
        elif v.startswith("ilike."): rows=[r for r in rows if v[7:-1].lower() in r.get(k,"").lower()]
    return rows
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _send(self,code,obj):
        self.send_response(code); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(json.dumps(obj).encode())
    def _t(self):
        u=urlparse(self.path); return u.path.split("/rest/v1/")[1], parse_qsl(u.query)
    def do_GET(self):
        t,q=self._t()
        if t=="_dump": return self._send(200,{"D":D,"LOG":LOG})
        self._send(200,flt(D.get(t,[]),q))
    def do_POST(self):
        t,q=self._t(); body=json.loads(self.rfile.read(int(self.headers["content-length"]))); LOG.append(("POST",t))
        if FAIL and t=="exercises" and len([l for l in LOG if l==("POST","exercises")])==2: return self._send(400,{"message":"boom"})
        rows=body if isinstance(body,list) else [body]
        for r in rows: r["id"]=uuid.uuid4().hex
        D[t]+=rows; self._send(201,rows)
    def do_DELETE(self):
        t,q=self._t(); LOG.append(("DELETE",t,q)); gone=flt(D[t],q); D[t]=[r for r in D[t] if r not in gone]; self._send(200,gone)
    def do_PATCH(self): LOG.append(("PATCH",)); self._send(200,[])
HTTPServer(("127.0.0.1",int(sys.argv[2]) if len(sys.argv)>2 else 8770),H).serve_forever()
