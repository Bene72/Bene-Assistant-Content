"""Faux Home Assistant : REST (/api/...) + websocket (/api/websocket) sur le même port."""
import asyncio, json, sys
from aiohttp import web
TOKEN="tok"; CALLS=[]; CLIENTS=[]
STATES=[{"entity_id":"light.salon","state":"off","attributes":{"friendly_name":"Salon"}},
        {"entity_id":"light.cuisine","state":"on","attributes":{"friendly_name":"Cuisine","brightness":128}},
        {"entity_id":"binary_sensor.mouvement_cuisine","state":"off","attributes":{"friendly_name":"Mouvement cuisine","device_class":"motion"}},
        {"entity_id":"sensor.temp_salon","state":"19.5","attributes":{"friendly_name":"Température salon","device_class":"temperature","unit_of_measurement":"°C"}},
        {"entity_id":"sensor.wifi_signal","state":"-50","attributes":{"friendly_name":"Wifi","device_class":"signal_strength"}},
        {"entity_id":"lock.porte","state":"locked","attributes":{"friendly_name":"Porte"}},
        {"entity_id":"update.core","state":"off","attributes":{"friendly_name":"Update"}},
        {"entity_id":"assist_satellite.voice_salon","state":"idle","attributes":{"friendly_name":"Voice salon"}}]
def auth(r):
    if r.headers.get("Authorization")!=f"Bearer {TOKEN}": raise web.HTTPUnauthorized()
async def states(r): auth(r); return web.json_response(STATES)
async def config(r): auth(r); return web.json_response({"location_name":"Maison","version":"2026.11.2"})
async def template(r):
    auth(r); t=(await r.json())["template"]
    if "device_entities" in t: return web.Response(text="assist_satellite.voice_salon")
    if "area_name" in t:
        ids=json.loads(t.split(" in ")[1].split(" %}")[0])
        return web.Response(text=json.dumps([[e, "Salon" if "salon" in e else ("Cuisine" if "cuisine" in e else "")] for e in ids]))
    return web.Response(text="")
async def service(r):
    auth(r); CALLS.append((r.match_info["d"], r.match_info["s"], await r.json())); return web.json_response([])
async def calls(r): return web.json_response(CALLS)
async def fire(r):
    data=await r.json()
    for ws in CLIENTS: await ws.send_json({"id":1,"type":"event","event":{"event_type":"jarvis_routine","data":data}})
    return web.json_response({"clients":len(CLIENTS)})
async def wsh(r):
    ws=web.WebSocketResponse(); await ws.prepare(r)
    await ws.send_json({"type":"auth_required"})
    msg=await ws.receive_json()
    if msg.get("access_token")!=TOKEN:
        await ws.send_json({"type":"auth_invalid"}); await ws.close(); return ws
    await ws.send_json({"type":"auth_ok"})
    sub=await ws.receive_json(); assert sub["type"]=="subscribe_events" and sub["event_type"]=="jarvis_routine", sub
    await ws.send_json({"id":sub["id"],"type":"result","success":True})
    CLIENTS.append(ws)
    async for _ in ws: pass
    CLIENTS.remove(ws); return ws
app=web.Application()
app.add_routes([web.get("/api/states",states), web.get("/api/config",config), web.post("/api/template",template),
                web.post("/api/services/{d}/{s}",service), web.get("/_calls",calls), web.post("/_fire",fire), web.get("/api/websocket",wsh)])
web.run_app(app, host="127.0.0.1", port=int(sys.argv[1]) if len(sys.argv)>1 else 8773, print=None)
