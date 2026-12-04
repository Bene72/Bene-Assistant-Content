import asyncio, os, sys, json, httpx
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42",
                  HA_URL="http://127.0.0.1:8773", HA_TOKEN="tok", HA_SATELLITE="assist_satellite.voice_salon",
                  NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
from agent import tools, storage, home, routines, brief, brain, diag, config
import agent.brain_sdk as bsdk
storage.init()
async def calls():
    async with httpx.AsyncClient(trust_env=False) as c: return (await c.get("http://127.0.0.1:8773/_calls")).json()
async def fire(d):
    async with httpx.AsyncClient(trust_env=False) as c: return (await c.post("http://127.0.0.1:8773/_fire", json=d)).json()
sent=[]; seen_ctx=[]
async def snd(c,t): sent.append(t)
async def fake_think(chat_id, text, ctx=None, use_history=True, model=None, history_text=None):
    seen_ctx.append((chat_id, ctx, text[:60]))
    if ctx is not None and ctx.get("allowed"):  # le canal enceinte doit refuser le mail et le coaching
        r1 = await tools.run("mail_search", {}, {**ctx})
        r2 = await tools.run("home_status", {"query":"salon"}, {**ctx})
        return f"Il fait 19,5 degrés au salon. [mail→{r1[0][:30]}]"
    return "BRIEF OU MESSAGE"
brain.think = fake_think
routines.set_sender(snd)
async def fake_brief_run(cid, fmt, send): await send(cid, f"brief {fmt}")
brief.run = fake_brief_run
async def go():
    r=lambda n,a,c=None: tools.run(n,a,c or {"chat_id":42})
    print("outils maison:", [t["name"] for t in tools.definitions() if t["name"].startswith("home")])
    print("1 status:", (await r("home_status",{}))[0].replace("\n","")[:420])
    print("2 filtre:", json.loads((await r("home_status",{"query":"cuisine"}))[0]))
    print("3 commande:", (await r("home_control",{"entity_ids":["light.salon"],"action":"on","brightness_pct":150,"color_temp_kelvin":2700}))[0], (await calls())[-1])
    print("4 serrure refusée:", (await r("home_control",{"entity_ids":["lock.porte"],"action":"off"}))[0][:70])
    print("5 chauffage borné:", (await r("home_control",{"entity_ids":["climate.salon"],"action":"set_temperature","temperature":35}))[0], (await calls())[-1][2])
    print("6 annonce bloquée si données clients:", (await r("home_announce",{"message":"x"},{"chat_id":42,"client_data":True}))[0][:70])
    print("7 canal restreint, outils exposés à l'enceinte:", sorted(n.split("__")[-1] for n in bsdk._server({"chat_id":0,"allowed":set(config.HOME_VOICE_TOOLS)})[1]))
    listener = asyncio.create_task(home.listen(routines.handle))
    for _ in range(50):
        await asyncio.sleep(0.1)
        if home.connected: break
    print("8 écoute websocket:", home.connected)
    print(await diag.run())
    await fire({"routine":"question","text":"il fait combien au salon","satellite":"devid123"}); await asyncio.sleep(0.5)
    print("9 question enceinte → think chat", seen_ctx[-1][0], "| allowed:", sorted(seen_ctx[-1][1]["allowed"])[:3], "…")
    print("   annonce HA:", (await calls())[-1]); print("   trace Telegram:", sent[-1].replace("\n"," | "))
    await fire({"routine":"brief"}); await asyncio.sleep(0.3); await fire({"routine":"brief"}); await asyncio.sleep(0.3)
    print("10 brief au réveil (1 seul par jour):", [s for s in sent if s.startswith("brief")], "| sent_today:", brief.sent_today())
    for i in range(3): await fire({"routine":"message","text":f"test {i}"})
    await asyncio.sleep(0.4); print("11 anti-rafale (même routine < 20 s):", sum(1 for s in sent if s=="BRIEF OU MESSAGE"), "message(s) traité(s) sur 3")
    await fire({"routine":"inconnue"}); await asyncio.sleep(0.3); print("12", sent[-1])
    listener.cancel()
asyncio.run(go())
