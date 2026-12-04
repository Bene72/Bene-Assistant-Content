import asyncio, os, sys, json, base64, httpx
os.environ.update(AGENT_PROFILE="creation", GITHUB_TOKEN="t", CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import config, tools
from agent.tools import creation as C
print("outils du profil :", sorted(t for t in tools.REGISTRY))
FILE = {"text": open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "contenu", "agent-creation", "boite-a-idees.md"), encoding="utf-8").read(), "sha": "s1"}
calls = []; conflict = {"n": 1}
def handler(req):
    path = req.url.path.split("/contents/")[1]
    calls.append((req.method, path))
    if req.method == "GET":
        if path == C.IDEAS or path.startswith("contenu/"):
            return httpx.Response(200, json={"content": base64.b64encode(FILE["text"].encode()).decode(), "sha": FILE["sha"]})
        return httpx.Response(404, json={})
    if req.method == "PUT":
        assert path == C.IDEAS, path
        body = json.loads(req.content)
        if conflict["n"]:
            conflict["n"] -= 1; return httpx.Response(409, json={"message": "conflict"})
        assert body["sha"] == FILE["sha"]
        FILE["text"] = base64.b64decode(body["content"]).decode(); FILE["sha"] += "x"
        return httpx.Response(200, json={})
orig = httpx.AsyncClient
httpx.AsyncClient = lambda **kw: orig(transport=httpx.MockTransport(handler), **kw)
async def go():
    r = lambda n, a: tools.run(n, a, {"chat_id": 1})
    print(await r("idee_ajouter", {"pole": "Story", "idee": "Story sondage : tu préfères Hyrox ou CrossFit ?"}))
    print(await r("idee_ajouter", {"pole": "Reel", "idee": "Effet tornade avec les athlètes", "lien": "https://www.instagram.com/reel/abc/"}))
    print(await r("idee_ajouter", {"pole": "Reel", "idee": "x", "lien": "javascript:alert(1)"}))
    print(await r("idee_cocher", {"numero": 2}))
    print((await r("idee_lister", {"pole": "reels"}))[0][:300])
    print((await r("creation_lire", {"chemin": "agent-telegram/.env"}))[0])
    print(FILE["text"])
    assert "- [ ] #8 · " in FILE["text"] and "## Story\n- [ ] #8" in FILE["text"]
    assert "- [x] #2 " in FILE["text"] and "#9 · " in FILE["text"]
    print("écritures :", [c for c in calls if c[0] == "PUT"])
    print("OK")
asyncio.run(go())
