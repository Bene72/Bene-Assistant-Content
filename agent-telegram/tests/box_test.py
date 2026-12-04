import asyncio, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(AGENT_PROFILE="box", CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42", BOX_SUPABASE_URL="http://127.0.0.1:8772", BOX_SUPABASE_KEY="k", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
from agent import tools, storage, diag, brain, config
import agent.main
storage.init()
async def go():
    r=lambda n,a={}: tools.run(n,a,{"chat_id":42})
    print((await r("box_programs"))[0]); print((await r("box_programs",{"scope":"tout"}))[0][:400].count("programme"),"programmes en scope tout")
    p=json.loads((await r("box_programming"))[0]); print(p["periode"], "| wods:", [w["titre"] for w in p["wods_du_jour"]], "| séances:", [(s["jour"],s["programme"],[b["titre"] for b in s["blocs"]]) for s in p["seances_programmes"]])
    p=json.loads((await r("box_programming",{"days":30,"start":(__import__('datetime').date.today()-__import__('datetime').timedelta(days=20)).isoformat()}))[0]); print("avec le futur:", [s["blocs"][0]["titre"] for s in p["seances_programmes"]])
    m=json.loads((await r("box_search_movement",{"query":"thruster"}))[0]); print("thruster:", m["apparitions"], "fois, dernière", m["derniere_fois"], "il y a", m["jours_depuis"], "j |", [(h["source"],h["titre"]) for h in m["detail"]])
    m=json.loads((await r("box_search_movement",{"query":"snatch"}))[0]); print("snatch (salle):", m["apparitions"]); m=json.loads((await r("box_search_movement",{"query":"snatch","scope":"tout"}))[0]); print("snatch (tout):", m["apparitions"])
    print("injection filtre:", (await r("box_search_movement",{"query":"a*),status.eq.pending,(x"}))[0][:120])
    print("guide:", len((await r("box_programming_guide"))[0]))
    print(await diag.run())
    print("prompt box:", "BoxLog" in brain._system()[0]["text"], "| outils coaching absents:", not any("coaching" in t["name"] or "github" in t["name"] for t in tools.definitions()), "| dossier:", config.DATA_DIR.name)
asyncio.run(go())
