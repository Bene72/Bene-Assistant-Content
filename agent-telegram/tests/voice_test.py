import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42")
from agent import brief, voice, brain, storage, scheduler, tools
import agent.main
from pathlib import Path
storage.init()
for r in ["", "vocal", "Vocal", "audio", "les deux", "texte", "n'importe"]: print(repr(r), "->", brief.parse_format(r))
print(voice.for_speech("☀️ Dimanche 15/11 — fête : Albert\n📅 Rendez-vous :\n- 18h30 Drink Benoit x M\n- 9h Hyrox\n🌍 Actu https://x.com/a"))
sent=[]
async def fake_think(chat_id, text, ctx=None, use_history=True, model=None, history_text=None): return "ORAL" if "NOTE VOCALE" in text else "TEXTE ☀️ brief"
brain.think = fake_think
async def fake_synth(t):
    p=Path("/tmp/x.mp3"); p.write_bytes(b"ID3fake"); sent.append(("synth", t)); return p
voice.synthesize = fake_synth
async def sv(c,p,cap): sent.append(("voice", cap, p.read_bytes()[:3]))
voice.set_sender(sv)
async def st(c,t): sent.append(("text", t))
async def go():
    for f in ["texte","vocal","les deux"]:
        sent.clear(); await brief.run(42, f, st); print(f, sent)
    # échec synthèse -> texte de secours
    async def boom(t): raise RuntimeError("no net")
    voice.synthesize = boom; sent.clear(); await brief.run(42, "vocal", st); print("fallback", sent)
    # tool
    voice.synthesize = fake_synth; sent.clear()
    print(await tools.run("send_voice_note", {"text":"Salut"}, {"chat_id":42}), sent)
    # scheduled brief
    scheduler.set_sender(st); brief.ensure_daily_task(); sent.clear()
    tid=[t for t in storage.list_tasks() if t["name"]==brief.NAME][0]["id"]
    from agent import config; config.BRIEF_FORMAT="vocal"
    await scheduler._run_task(tid); print("scheduled vocal", sent)
asyncio.run(go())
