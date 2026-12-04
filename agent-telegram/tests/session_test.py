import asyncio, os, sys, json, httpx, subprocess, time
port = "8794"
srv = subprocess.Popen([sys.executable, "fake_supa4.py", "", port])  # argv[1] vide = pas d'échec simulé
time.sleep(1)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42",
                  SUPABASE_URL=f"http://127.0.0.1:{port}", SUPABASE_SERVICE_KEY="k", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
from agent import tools, storage, confirm
storage.init(); sent = []
async def snd(c, t): sent.append(t)
confirm.set_sender(snd)
dump = lambda: httpx.get(f"http://127.0.0.1:{port}/rest/v1/_dump").json()
W = {"name": "Rappel haut du corps", "type": "Upper", "day_of_week": 1, "duration_min": 45, "exercises": [
    {"name": "Développé couché", "sets": 4, "reps": "6", "target_weight": "RPE 8", "rest": "2 min"},
    {"block": {"format": "AMRAP", "cap": "10", "movements": ["10 pompes", "10 rowing TRX"]}}]}
async def go():
    r = lambda n, a: tools.run(n, a, {"chat_id": 42})
    out = (await r("coaching_add_session", {"name": "athl", "workout": W}))[0]; await asyncio.sleep(0.05)
    print("avant /ok, écritures :", [l for l in dump()["LOG"] if l[0] != "GET"])
    print("-----\n" + sent[-1] + "\n-----")
    print(await confirm.execute(42))
    d = dump()
    print("séances :", [(w["name"], w.get("is_future"), w.get("order_index"), w.get("cycle_name")) for w in d["D"]["workouts"]])
    assert any(w["id"] == "cur1" and w["name"] == "Actuel" for w in d["D"]["workouts"])
    assert not any(l[0] == "PATCH" for l in d["LOG"])
    # l'athlète enregistre une perf -> retrait refusé
    httpx.post(f"http://127.0.0.1:{port}/rest/v1/workout_logs", json={"client_id": "a1", "exercise_name": "Développé couché", "logged_at": "2999-01-01T00:00:00+00:00"})
    await r("coaching_cancel_last_session", {}); await asyncio.sleep(0.05); print("retrait avec perf :", await confirm.execute(42))
    # sans perf -> retrait OK, l'ancienne séance reste
    d = dump(); d["D"]["workout_logs"].clear()
    httpx.delete(f"http://127.0.0.1:{port}/rest/v1/workout_logs?client_id=eq.a1")
    await r("coaching_cancel_last_session", {}); await asyncio.sleep(0.05); print("retrait :", await confirm.execute(42))
    d = dump(); print("après :", [w["name"] for w in d["D"]["workouts"]], [e["name"] for e in d["D"]["exercises"]])
    print("futur :", (await r("coaching_add_session", {"name": "athl", "programme": "futur", "workout": W}))[0][:40]); await asyncio.sleep(0.05)
    print(sent[-1].splitlines()[2]); print(await confirm.execute(42))
try: asyncio.run(go())
finally: srv.kill()
