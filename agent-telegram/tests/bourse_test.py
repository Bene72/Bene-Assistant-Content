import asyncio, os, sys, tempfile, pathlib, datetime as dt, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import config, storage
config.DB_PATH = pathlib.Path(tempfile.mkdtemp()) / "t.db"
storage.init() if hasattr(storage, "init") else None
import httpx
from agent.tools import bourse, run, REGISTRY

now = int(time.time()); day = 86400
def fake_chart(sym, price, closes, cur="EUR"):
    ts = [now - (len(closes)-1-i)*day for i in range(len(closes))]
    return {"chart": {"result": [{"meta": {"regularMarketPrice": price, "currency": cur, "longName": sym,
            "regularMarketTime": now}, "timestamp": ts, "indicators": {"quote": [{"close": closes}]}}]}}
PRICES = {"CW8.PA": (550, [500]*25 + [540, 550]), "ESE.PA": (30, [25]*25 + [31, 30]),
          "USDEUR=X": (0.9, [0.9]*27)}
def handler(req):
    if "search" in req.url.path:
        return httpx.Response(200, json={"quotes": [{"symbol": "CW8.PA", "longname": "Amundi MSCI World", "quoteType": "ETF", "exchDisp": "Paris"}]})
    sym = req.url.path.rsplit("/", 1)[1]
    if sym in PRICES: return httpx.Response(200, json=fake_chart(sym, *PRICES[sym]))
    if sym == "URTH": return httpx.Response(200, json=fake_chart(sym, 150, [140]*27, "USD"))
    return httpx.Response(200, json={"chart": {"result": None}})
orig = httpx.AsyncClient
httpx.AsyncClient = lambda **kw: orig(transport=httpx.MockTransport(handler), **kw)

async def main():
    ctx = {}
    q = await bourse.quote("cw8.pa"); print(q)
    assert q["var_jour_pct"] == round((550/540-1)*100, 2)
    print(await run("portfolio_set", {"symbole": "CW8.PA", "quantite": 10, "prix_revient": 450, "cible_pct": 80}, ctx))
    print(await run("portfolio_set", {"symbole": "ESE.PA", "quantite": 50, "prix_revient": 28, "cible_pct": 20}, ctx))
    print(await run("portfolio_set", {"symbole": "XXX.PA"}, ctx))
    snap = await bourse.portfolio_snapshot(); print(snap)
    assert snap["valeur_totale_eur"] == 7000 and snap["plus_value_eur"] == 7000 - 5900
    oral = await bourse.portfolio_snapshot(amounts=False)
    assert "valeur_totale_eur" not in oral and all("valeur_eur" not in l for l in oral["lignes"])
    bd = await bourse.brief_data(); print(bd["marches"]["CAC 40"], bd["marches"]["MSCI World (ETF iShares, en $)"])
    print(await run("investment_strategy_set", {"texte": "80% World, 20% S&P, 200€/mois"}, ctx))
    print(await run("investment_strategy_get", {}, ctx))
    print(await run("market_search", {"recherche": "FR0010315770"}, ctx))
    print(await run("portfolio_remove", {"symbole": "ese.pa"}, ctx))
    from agent.tools.personal import daily_brief_data
    d = await daily_brief_data({"tainted": False}, oral=True); print("brief bourse ok:", "lignes" in d["bourse"]["portefeuille"])
    print("OK")
asyncio.run(main())
