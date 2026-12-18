"""Faux serveur Supabase REST générique (GET / POST / PATCH / DELETE) pour les tests d'écriture.
Usage : python3 fake_rest.py PORT FICHIER_JSON_DE_DEPART   ·   GET /rest/v1/_dump → état + journal."""
import json, sys, uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qsl
PORT = int(sys.argv[1]); D = json.load(open(sys.argv[2])); LOG = []
FAIL = {"on": None}  # {"on": ["PATCH","exercises", n]} : la n-ième requête de ce type échoue

def flt(rows, q):
    for k, v in q:
        if k in ("select", "order", "limit", "or"): continue
        neg = v.startswith("not.")
        if neg: v = v[4:]
        if v.startswith("eq."): f = lambda r, k=k, x=v[3:]: str(r.get(k)).lower() == x.lower()
        elif v.startswith("in.("): f = lambda r, k=k, x=v[4:-1].split(","): str(r.get(k)) in x
        elif v.startswith("ilike."): f = lambda r, k=k, x=v[6:].strip("*").lower(): x in str(r.get(k) or "").lower()
        elif v.startswith("gte."): f = lambda r, k=k, x=v[4:]: str(r.get(k) or "") >= x
        elif v.startswith("lte."): f = lambda r, k=k, x=v[4:]: str(r.get(k) or "") <= x
        elif v.startswith("gt."): f = lambda r, k=k, x=v[3:]: str(r.get(k) or "") > x
        elif v.startswith("is.null"): f = lambda r, k=k: r.get(k) is None
        else: continue
        rows = [r for r in rows if f(r) != neg]
    return rows

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        self.send_response(code); self.send_header("content-type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(obj).encode())
    def _t(self):
        u = urlparse(self.path); return u.path.split("/rest/v1/")[1], parse_qsl(u.query)
    def _body(self):
        n = int(self.headers.get("content-length") or 0); return json.loads(self.rfile.read(n)) if n else None
    def _fail(self, m, t):
        f = FAIL["on"]
        if f and f[0] == m and f[1] == t:
            f[2] -= 1
            if f[2] == 0: FAIL["on"] = None; self._send(500, {"message": "panne simulée"}); return True
        return False
    def do_GET(self):
        t, q = self._t()
        if t == "_dump": return self._send(200, {"D": D, "LOG": LOG})
        if t == "_fail": FAIL["on"] = [dict(q)["m"], dict(q)["t"], int(dict(q)["n"])]; return self._send(200, {})
        src = D.get(t, [])
        if t == "program_sessions_expanded":  # la vue de BoxLog, recalculée
            import datetime as dt
            src = []
            for ps in D.get("program_sessions", []):
                pw = next(w for w in D["program_weeks"] if w["id"] == ps["program_week_id"])
                p = next(x for x in D["programs"] if x["id"] == pw["program_id"])
                day = dt.date.fromisoformat(p["start_date"]) + dt.timedelta(days=(pw["week_number"] - 1) * 7 + ps["day_offset"])
                src.append({"session_id": ps["id"], "program_id": p["id"], "box_id": p["box_id"], "week_number": pw["week_number"],
                            "day_offset": ps["day_offset"], "period": ps["period"], "session_date": day.isoformat()})
        rows = flt(src, q)
        order = dict(q).get("order")
        if order:
            col = order.split(".")[0]; rows = sorted(rows, key=lambda r: (r.get(col) is None, r.get(col) or 0))
        self._send(200, rows)
    def do_POST(self):
        t, q = self._t(); body = self._body(); LOG.append(["POST", t])
        if self._fail("POST", t): return
        rows = body if isinstance(body, list) else [body]
        for r in rows:
            if not r.get("id"): r["id"] = uuid.uuid4().hex
            if any(x.get("id") == r["id"] for x in D.setdefault(t, [])): return self._send(409, {"message": "doublon"})
            if t == "wods" and r.get("status") is None: r["status"] = "pending"   # comme set_wod_status sans coach connecté
        D[t] += rows
        if t == "wods":
            for r in rows:
                if r.get("status") == "published": D.setdefault("notifications", []).append({"id": uuid.uuid4().hex, "type": "new_wod", "link": "/dashboard/wod/" + r["id"]})
        self._send(201, rows)
    def do_PATCH(self):
        t, q = self._t(); body = self._body(); LOG.append(["PATCH", t, q])
        if self._fail("PATCH", t): return
        hit = flt(D.get(t, []), q)
        for r in hit:
            was = r.get("status"); r.update(body)
            if t == "wods" and was != "published" and r.get("status") == "published":
                D.setdefault("notifications", []).append({"id": uuid.uuid4().hex, "type": "new_wod", "link": "/dashboard/wod/" + r["id"]})
        self._send(200, hit)
    def do_DELETE(self):
        t, q = self._t(); LOG.append(["DELETE", t, q])
        if self._fail("DELETE", t): return
        gone = flt(D.get(t, []), q); D[t] = [r for r in D[t] if r not in gone]; self._send(200, gone)

HTTPServer(("127.0.0.1", PORT), H).serve_forever()
