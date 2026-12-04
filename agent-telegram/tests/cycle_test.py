import asyncio, os, sys, json, httpx
port=sys.argv[1]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42", SUPABASE_URL=f"http://127.0.0.1:{port}", SUPABASE_SERVICE_KEY="k", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
from agent import tools, storage, confirm
from agent.tools import coaching
storage.init(); sent=[]
async def snd(c,t): sent.append(t)
confirm.set_sender(snd)
W=[{"name":"Force bas","type":"Force","day_of_week":1,"duration_min":70,"notes":"S1-S4 +2,5 kg, S5 décharge","exercises":[
     {"name":"Back Squat","sets":5,"reps":"3","target_weight":"80% 1RM","rest":"3 min","note":"Stop si la vitesse chute"},
     {"name":"RDL","sets":3,"reps":"8","target_weight":"RPE 7","group_type":"Superset","group_id":"A"},
     {"name":"KB Swing","sets":3,"reps":"10","group_type":"Superset","group_id":"A"}]},
   {"name":"Séance 2 — Moteur","type":"WOD","exercises":[
     {"name":"Power clean","sets":5,"reps":"2","target_weight":"80-85 %","rest":"120s"},
     {"block":{"format":"EMOM","cap":"20","objective":"régularité","movements":["15 cal row","12 wall balls"]}},
     {"block":{"format":"RFT","rounds":3,"rest":"90s","coach_note":"Pas à l'échec","movements":["8 DB thrusters","6 power cleans","8 burpees","20 s battle rope"]}}]}]
def dump(): return httpx.get(f"http://127.0.0.1:{port}/rest/v1/_dump").json()
async def go():
    r=lambda n,a: tools.run(n,a,{"chat_id":42})
    print("guide:", len((await r("coaching_programming_guide",{}))[0]), "caractères")
    for bad,why in [([{"name":"x","day_of_week":9,"exercises":[{"name":"a"}]}],"jour"),([{"name":"x","day_of_week":1,"exercises":[]}],"vide"),([{"name":"x","day_of_week":1,"exercises":[{"name":"a","group_type":"WOD"}]}],"type"),([{"name":"x","exercises":[{"block":{"format":"Chipper","movements":["a"]}}]}],"format")]:
        print("refus", why, "->", (await r("coaching_propose_cycle",{"name":"athl","cycle_name":"C","workouts":bad}))[0][:70])
    out=(await r("coaching_propose_cycle",{"name":"athl","cycle_name":"Cycle 4 · Force","workouts":W}))[0]; await asyncio.sleep(0.05)
    print("propose ->", out[:45]); print("écritures avant /ok:", dump()["LOG"]); print("-----\n"+sent[-1]+"\n-----")
    res=await confirm.execute(42); print(res[:90]); d=dump()
    print("workouts:", [(w["name"],w.get("is_future"),w.get("day_of_week"),w.get("order_index")) for w in d["D"]["workouts"]])
    [print("  ", e.get("order_index"), e["name"], "|", e.get("group_type"), (e.get("group_id") or "")[:3], "| sets", e.get("sets"), "| rest", e.get("rest"), "|", (e.get("note") or "")[:95]) for e in d["D"]["exercises"]]
    if "✅" in res:
        await r("coaching_cancel_last_cycle",{}); await asyncio.sleep(0.05); print(await confirm.execute(42)); d=dump()
        print("après annulation:", [w["name"] for w in d["D"]["workouts"]], [e["name"] for e in d["D"]["exercises"]])
        print("méthodes utilisées:", sorted({l[0] for l in d["LOG"]}))
    try: await coaching._write("POST","profiles",payload={})
    except Exception as e: print("écriture hors périmètre:", e)
    try: await coaching._write("PATCH","workouts",payload={})
    except Exception as e: print("modification:", e)
asyncio.run(go())
