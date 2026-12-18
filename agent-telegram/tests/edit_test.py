"""Modifier une séance Ben-Fit (coaching_edit_session) : récap avant/après, /ok, sauvegarde,
écriture ligne par ligne, relecture, remise en état en cas de panne, annulation."""
import asyncio, json, os, subprocess, sys, tempfile, time, httpx
HERE = os.path.dirname(os.path.abspath(__file__)); PORT = "8781"
sys.path.insert(0, os.path.dirname(HERE))
W = "7b04c5df-3a8c-4ca0-ab72-94d43227244e"; W2 = "d1ed86c7-efbf-47f3-9f2d-c2edadcd30d1"
E = lambda n: f"0000000{n}-aaaa-bbbb-cccc-000000000000"
seed = {"profiles": [{"id": "a1", "full_name": "Wisâm", "role": "client"}, {"id": "a2", "full_name": "Autre", "role": "client"}],
        "workouts": [{"id": W, "client_id": "a1", "name": "Séance 1", "type": "Legs", "day_of_week": 1, "notes": "70 min",
                      "is_future": False, "is_archived": False, "order_index": 0, "cycle_name": "Cycle 4"},
                     {"id": W2, "client_id": "a2", "name": "Autre séance", "is_future": False, "is_archived": False, "order_index": 0}],
        "exercises": [{"id": E(1), "workout_id": W, "name": "Squat", "sets": 5, "reps": "5", "target_weight": "RPE 7-8", "rest": "2 min", "note": "Tempo 4-1-1-0", "order_index": 0, "group_type": "Normal", "group_id": None},
                      {"id": E(2), "workout_id": W, "name": "Développé couché", "sets": 4, "reps": "6-8", "target_weight": "RPE 7-8", "rest": "120s", "note": None, "order_index": 1, "group_type": "Normal", "group_id": None},
                      {"id": E(3), "workout_id": W, "name": "Minute paire : burpees", "sets": 1, "reps": "", "order_index": 2, "group_type": "Workout Block", "group_id": "wb_x_b3", "note": ""},
                      {"id": E(9), "workout_id": W2, "name": "Pas à lui", "sets": 3, "reps": "8", "order_index": 0, "group_type": "Normal"}],
        "workout_logs": []}
f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(seed, f); f.close()
srv = subprocess.Popen([sys.executable, os.path.join(HERE, "fake_rest.py"), PORT, f.name]); time.sleep(1)
data = tempfile.mkdtemp()
os.environ.update(CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42", SUPABASE_URL=f"http://127.0.0.1:{PORT}",
                  SUPABASE_SERVICE_KEY="k", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
from agent import tools, storage, confirm, config
from agent.tools import coaching_edit
coaching_edit.SAVE_DIR = __import__("pathlib").Path(data)
storage.init(); sent = []
async def snd(c, t): sent.append(t)
confirm.set_sender(snd)
dump = lambda: httpx.get(f"http://127.0.0.1:{PORT}/rest/v1/_dump").json()
ex = lambda: sorted([e for e in dump()["D"]["exercises"] if e["workout_id"] == W], key=lambda e: e["order_index"])

async def go():
    r = lambda n, a: tools.run(n, a, {"chat_id": 42})
    det = json.loads((await r("coaching_session_detail", {"name": "wisâm"}))[0])
    assert det["seances"][0]["id"] == W and len(det["seances"][0]["exercises"]) == 3, det
    # Refus : oubli d'un exercice, id d'un autre athlète, séance d'un autre athlète
    out, err = await r("coaching_edit_session", {"name": "Wisâm", "workout_id": W, "exercises": [{"id": E(1), "sets": 4}, {"id": E(2)}]})
    assert err and "ni dans la liste ni dans « supprimer »" in out, out
    out, err = await r("coaching_edit_session", {"name": "Wisâm", "workout_id": W, "exercises": [{"id": E(9)}, {"id": E(1)}, {"id": E(2)}, {"id": E(3)}]})
    assert err and "n'est pas un exercice de cette séance" in out, out
    out, _ = await r("coaching_edit_session", {"name": "Wisâm", "workout_id": W2, "exercises": [{"id": E(9), "sets": 4}]})
    assert "n'appartient pas" in out, out
    out, err = await r("coaching_edit_session", {"name": "Wisâm", "workout_id": W, "exercises": [{"id": E(1)}, {"id": E(2)}, {"id": E(3)}]})
    assert err and "rien ne change" in out, out
    assert not [l for l in dump()["LOG"] if l[0] != "GET"], "aucune écriture avant /ok"
    # La vraie modif de Wisâm : pyramide, superset plyo, suppression, nouvel exo en tête
    edit = {"name": "Wisâm", "workout_id": W, "supprimer": [E(3)], "seance": {"notes": "70 min, puissance"},
            "exercises": [{"name": "Lancer de med-ball en rotation", "sets": 4, "reps": "4/côté", "rest": "60s"},
                          {"id": E(1), "sets": 4, "reps": "3-5-8-10", "target_weight": "90-85-75-65 % 1RM", "note": "Tempo 4-1-X-0"},
                          {"id": E(2), "reps": "10-8-6-4", "group_type": "Superset", "group_id": "A"},
                          {"name": "Plyo push-up", "sets": 4, "reps": "5", "group_type": "Superset", "group_id": "A"}]}
    out, err = await r("coaching_edit_session", edit); await asyncio.sleep(0.05)
    assert not err and "confirmation" in out, out
    recap = sent[-1]; print(recap)
    for s in ["➕ 1. Lancer de med-ball", "reps : 5 → 3-5-8-10", "séries : 5 → 4", "➖ Minute paire : burpees (SUPPRIMÉ)",
              "notes de séance : 70 min → 70 min, puissance", "groupe : Normal → Superset", "l'athlète le verra tout de suite"]:
        assert s in recap, s
    assert not [l for l in dump()["LOG"] if l[0] != "GET"], "toujours rien avant /ok"
    res = await confirm.execute(42); print(res); assert res.startswith("✅"), res
    rows = ex()
    assert [e["name"] for e in rows] == ["Lancer de med-ball en rotation", "Squat", "Développé couché", "Plyo push-up"], rows
    assert rows[1]["reps"] == "3-5-8-10" and rows[1]["sets"] == 4 and rows[2]["group_id"] == rows[3]["group_id"] == "ag_7b04c5df_A"
    assert [e for e in dump()["D"]["exercises"] if e["id"] == E(9)][0]["sets"] == 3, "l'autre athlète n'est pas touché"
    w = [x for x in dump()["D"]["workouts"] if x["id"] == W][0]; assert w["notes"] == "70 min, puissance"
    writes = [l for l in dump()["LOG"] if l[0] in ("PATCH", "DELETE")]
    assert all(any(k == "id" and v.startswith("eq.") for k, v in l[2]) for l in writes), "chaque écriture vise UN id"
    assert len(os.listdir(data)) == 1, "une sauvegarde"
    # Annulation : tout redevient comme avant
    await r("coaching_undo_last_edit", {}); await asyncio.sleep(0.05); print(await confirm.execute(42))
    rows = ex()
    assert [(e["id"], e["name"], e["sets"], e["reps"], e["order_index"]) for e in rows] == \
           [(e["id"], e["name"], e["sets"], e["reps"], e["order_index"]) for e in seed["exercises"] if e["workout_id"] == W], rows
    assert [x for x in dump()["D"]["workouts"] if x["id"] == W][0]["notes"] == "70 min"
    # Panne au milieu : la séance est remise comme avant
    await r("coaching_edit_session", edit); await asyncio.sleep(0.05)
    httpx.get(f"http://127.0.0.1:{PORT}/rest/v1/_fail", params={"m": "DELETE", "t": "exercises", "n": "1"})
    res = await confirm.execute(42); print(res); assert res.startswith("❌") and "remise exactement comme avant" in res, res
    assert [(e["id"], e["reps"]) for e in ex()] == [(E(1), "5"), (E(2), "6-8"), (E(3), "")], ex()
    # La séance change dans l'app entre le récap et le /ok → rien n'est écrit
    await r("coaching_edit_session", edit); await asyncio.sleep(0.05)
    httpx.patch(f"http://127.0.0.1:{PORT}/rest/v1/exercises", params={"id": f"eq.{E(1)}"}, json={"reps": "6"})
    res = await confirm.execute(42); assert res.startswith("Rien écrit"), res
    # Porte d'écriture verrouillée
    for m, t, p in [("PATCH", "profiles", [("id", f"eq.{E(1)}")]), ("DELETE", "exercises", [("workout_id", f"eq.{W}")]),
                    ("PATCH", "exercises", [("id", "in.(a,b)")]), ("GET", "exercises", [])]:
        try: await coaching_edit._req(m, t, p, {}); raise SystemExit(f"aurait dû refuser {m} {t}")
        except PermissionError: pass
    print("OK : modification de séance Ben-Fit")
try: asyncio.run(go())
finally: srv.kill()
