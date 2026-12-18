"""Bot BoxLog en écriture : blocs sur plusieurs jours, WODs de la box, durée de cycle, annulation."""
import asyncio, json, os, subprocess, sys, tempfile, time, datetime as dt, httpx
HERE = os.path.dirname(os.path.abspath(__file__)); PORT = "8782"
sys.path.insert(0, os.path.dirname(HERE))
U = lambda n: f"{n:08d}-aaaa-bbbb-cccc-000000000000"
T = dt.date.today(); monday = T - dt.timedelta(days=T.weekday())
start = monday - dt.timedelta(weeks=7)                     # programme commencé il y a 7 semaines, un lundi
nxt = lambda wd, k=1: (monday + dt.timedelta(weeks=k, days=wd)).isoformat()   # jour wd de la semaine +k
seed = {"programs": [{"id": U(1), "name": "Fitness Park prog", "start_date": start.isoformat(), "status": "active", "is_shared": True,
                      "box_id": U(50), "created_by": U(60), "athlete_id": U(60), "cycle_weeks": None},
                     {"id": U(2), "name": "Perso Léa", "start_date": start.isoformat(), "status": "active", "is_shared": False,
                      "box_id": U(50), "created_by": U(60), "athlete_id": U(61), "cycle_weeks": None}],
        "program_weeks": [{"id": U(10), "program_id": U(1), "week_number": 9}],
        "program_sessions": [{"id": U(20), "program_week_id": U(10), "day_offset": 0, "period": "AM"}],
        "program_blocks": [{"id": U(30), "program_session_id": U(20), "position": 0, "title": "Wod lundi", "prescription": "AMRAP 11'", "block_type": "amrap", "notes": None, "is_optional": False},
                           {"id": U(31), "program_session_id": U(20), "position": 1, "title": "Vieux bloc", "prescription": "x", "block_type": "exercise", "notes": None, "is_optional": False}],
        "program_block_logs": [], "chat_messages": [],
        "box_members": [{"box_id": U(50), "user_id": U(60), "role": "coach", "status": "active"},
                        {"box_id": U(50), "user_id": U(61), "role": "member", "status": "active"}],
        "wods": [{"id": U(40), "box_id": U(50), "created_by": U(60), "wod_date": nxt(1), "title": "Wod existant", "format": "for_time",
                  "description": "21-15-9", "scoring_type": "time", "status": "published", "is_benchmark": False}],
        "wod_scores": [], "notifications": []}
f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(seed, f); f.close()
srv = subprocess.Popen([sys.executable, os.path.join(HERE, "fake_rest.py"), PORT, f.name]); time.sleep(1)
os.environ.update(AGENT_PROFILE="box", CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42",
                  BOX_SUPABASE_URL=f"http://127.0.0.1:{PORT}", BOX_SUPABASE_KEY="k", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
from agent import tools, storage, confirm
from agent.tools import box_edit
box_edit.SAVE_DIR = __import__("pathlib").Path(tempfile.mkdtemp())
storage.init(); sent = []
async def snd(c, t): sent.append(t)
confirm.set_sender(snd)
dump = lambda: httpx.get(f"http://127.0.0.1:{PORT}/rest/v1/_dump").json()
blocks = lambda sid: [b["title"] for b in sorted([b for b in dump()["D"]["program_blocks"] if b["program_session_id"] == sid], key=lambda b: b["position"])]
writes = lambda: [l for l in dump()["LOG"] if l[0] != "GET"]

async def go():
    r = lambda n, a={}: tools.run(n, a, {"chat_id": 42})
    det = json.loads((await r("box_session_detail", {"program": "fitness park", "start": nxt(0), "days": 7}))[0])
    assert det["seances"][0]["blocs"][0]["lettre"] == "A" and det["wods_box"][0]["title"] == "Wod existant", det
    # Refus : oubli d'un bloc, bloc avec travail d'athlète, date avant le début, programme ambigu
    out, err = await r("box_edit_days", {"program": "Fitness Park prog", "days": [{"date": nxt(0), "blocs": [{"id": U(30)}]}]})
    assert err and "ni dans la liste ni dans « supprimer »" in out, out
    httpx.post(f"http://127.0.0.1:{PORT}/rest/v1/program_block_logs", json={"block_id": U(31), "status": "done"})
    out, err = await r("box_edit_days", {"program": "Fitness Park prog", "days": [{"date": nxt(0), "blocs": [{"id": U(30)}], "supprimer": [U(31)]}]})
    assert err and "ont déjà travaillé dessus" in out, out
    out, err = await r("box_edit_days", {"program": "Fitness Park prog", "days": [{"date": (start - dt.timedelta(days=1)).isoformat(), "blocs": [{"title": "x"}]}]})
    assert err and "avant le début" in out, out
    n0 = len(writes())
    # Renfo A/B avant le WOD du lundi (le WOD passe en C) + un nouveau jour (mardi, séance à créer) + WOD semaine suivante
    req = {"program": "Fitness Park prog", "days": [
        {"date": nxt(0), "blocs": [{"title": "Complexe snatch", "prescription": "Every 2' x 5", "type": "exercise"},
                                   {"title": "Snatch balance", "prescription": "4 x 2"}, {"id": U(30)}, {"id": U(31)}]},
        {"date": nxt(1), "blocs": [{"title": "Wod mardi", "prescription": "For time: 800 m run, 21 thrusters", "type": "for_time"}]},
        {"date": nxt(0, 2), "blocs": [{"title": "Wod 2", "prescription": "Owen", "type": "for_time"}]}]}
    out, err = await r("box_edit_days", req); await asyncio.sleep(0.05)
    assert not err, out
    recap = sent[-1]; print(recap)
    for s in ["➕ A. Complexe snatch [exercise] (NOUVEAU)", "✏️ C. Wod lundi (était A)", "(séance créée)", "3 jour(s)"]:
        assert s in recap, s
    assert len(writes()) == n0, "rien avant /ok"
    res = await confirm.execute(42); print(res); assert res.startswith("✅"), res
    assert blocks(U(20)) == ["Complexe snatch", "Snatch balance", "Wod lundi", "Vieux bloc"], blocks(U(20))
    D = dump()["D"]
    assert len(D["program_weeks"]) == 2 and len(D["program_sessions"]) == 3, "semaine 10 et 2 séances créées"
    assert all(any(k == "id" for k, v in l[2]) for l in writes() if l[0] in ("PATCH", "DELETE"))
    # Annulation : tout redevient comme avant (séances créées retirées)
    await r("box_undo_last"); await asyncio.sleep(0.05); print(await confirm.execute(42))
    D = dump()["D"]
    assert blocks(U(20)) == ["Wod lundi", "Vieux bloc"] and len(D["program_sessions"]) == 1 and len(D["program_blocks"]) == 2, D["program_sessions"]
    # Panne au milieu : remise en état
    await r("box_edit_days", req); await asyncio.sleep(0.05)
    httpx.get(f"http://127.0.0.1:{PORT}/rest/v1/_fail", params={"m": "POST", "t": "program_blocks", "n": "3"})
    res = await confirm.execute(42); print(res); assert res.startswith("❌") and "remis comme avant" in res, res
    D = dump()["D"]; assert blocks(U(20)) == ["Wod lundi", "Vieux bloc"] and len(D["program_sessions"]) == 1, blocks(U(20))
    # WODs de la box : futur sans notification, aujourd'hui avec, doublon refusé
    out, err = await r("box_add_wods", {"wods": [{"date": nxt(1), "title": "Wod existant", "description": "autre"}]})
    assert err and "déjà publiés" in out, out
    out, err = await r("box_add_wods", {"wods": [{"date": nxt(2), "title": "Wod futur", "description": "AMRAP 11'\n7 deadlifts", "format": "amrap", "time_cap_min": 11},
                                                  {"date": T.isoformat(), "title": "Wod du jour", "description": "Fran"}]}); await asyncio.sleep(0.05)
    assert not err, out; print(sent[-1]); assert "(sans notification)" in sent[-1]
    print(await confirm.execute(42))
    D = dump()["D"]; new = [w for w in D["wods"] if w["title"] in ("Wod futur", "Wod du jour")]
    assert all(w["status"] == "published" and w["created_by"] == U(60) for w in new), new
    fut = [w for w in new if w["title"] == "Wod futur"][0]
    assert fut["time_cap_sec"] == 660 and fut["scoring_type"] == "rounds_reps"
    links = [n["link"] for n in D["notifications"]]
    assert f"/dashboard/wod/{fut['id']}" not in links and len(links) == 1, links
    # Correction + suppression (refusée si scores)
    httpx.post(f"http://127.0.0.1:{PORT}/rest/v1/wod_scores", json={"wod_id": U(40), "user_id": U(61)})
    out, err = await r("box_edit_wods", {"supprimer": [U(40)]}); assert err and "scores" in out, out
    await r("box_edit_wods", {"changes": [{"id": fut["id"], "title": "Wod 28/12"}]}); await asyncio.sleep(0.05)
    assert "Wod futur → Wod 28/12" in sent[-1], sent[-1]; print(await confirm.execute(42))
    assert [w for w in dump()["D"]["wods"] if w["id"] == fut["id"]][0]["title"] == "Wod 28/12"
    await r("box_undo_last"); await asyncio.sleep(0.05); await confirm.execute(42)
    assert [w for w in dump()["D"]["wods"] if w["id"] == fut["id"]][0]["title"] == "Wod futur"
    # Durée de cycle
    await r("box_set_cycle", {"program": "Fitness Park prog", "weeks": 12}); await asyncio.sleep(0.05)
    assert "sans limite → cycle de 12 semaines" in sent[-1], sent[-1]; await confirm.execute(42)
    assert dump()["D"]["programs"][0]["cycle_weeks"] == 12
    await r("box_set_cycle", {"program": "Fitness Park prog", "weeks": 0}); await asyncio.sleep(0.05); await confirm.execute(42)
    assert dump()["D"]["programs"][0]["cycle_weeks"] is None
    # Porte d'écriture verrouillée
    for m, t, p, body in [("PATCH", "programs", [("id", f"eq.{U(1)}")], {"name": "x"}), ("DELETE", "programs", [("id", f"eq.{U(1)}")], None),
                          ("DELETE", "program_blocks", [("program_session_id", f"eq.{U(20)}")], None),
                          ("DELETE", "notifications", [("type", "eq.new_wod")], None), ("POST", "box_members", [], {}),
                          ("DELETE", "wod_scores", [("id", f"eq.{U(1)}")], None)]:
        try: await box_edit._req(m, t, p, body); raise SystemExit(f"aurait dû refuser {m} {t}")
        except PermissionError: pass
    print("OK : écriture BoxLog")
try: asyncio.run(go())
finally: srv.kill()
