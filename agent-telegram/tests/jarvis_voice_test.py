import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(CLAUDE_CODE_OAUTH_TOKEN="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42",
                  GMAIL_ADDRESS="b@gmail.com", GMAIL_APP_PASSWORD="abcdefghijklmnop")
import agent.main as m
from agent import storage, stt, voice, tools, config
storage.init()
OUT=[]
class Bot:
    async def send_chat_action(s,c,a): pass
    async def send_message(s,c,t,**k): OUT.append(("texte",t[:90]))
class File:
    async def download_to_drive(s,p): open(p,"wb").write(b"OggS")
class Voice: file_size=12000
    
async def get_file(): return File()
Voice.get_file=staticmethod(get_file)
class Msg:
    def __init__(s): s.voice=Voice(); s.audio=None; s.message_id=7
    async def reply_text(s,t,**k): OUT.append(("reply",t[:90]))
class Chat: id=42; type="private"
class User: id=42
class Upd: effective_user=User(); effective_chat=Chat(); message=Msg()
class Ctx: bot=Bot(); args=[]
async def fake_tr(p): assert os.path.exists(p); return "allume la lumière du salon et dis moi mes mails"
stt.transcribe=fake_tr; stt.is_downloaded=lambda: True
async def fake_voice_send(cid, text, caption=""): OUT.append(("VOCAL", text[:60])); return True
voice.send=fake_voice_send
SEEN=[]
async def fake_think(chat_id, text, ctx=None, use_history=True, model=None, history_text=None):
    SEEN.append((text[:70], history_text)); 
    if "clients" in MODE: ctx["client_data"]=True
    return "C'est fait, le salon est allumé. Tu as 2 mails non lus."
m.think=fake_think
MODE=""
async def go():
    global MODE
    await m.on_voice(Upd(), Ctx()); print("A)", OUT); print("   prompt:", SEEN[-1][0], "| historique:", SEEN[-1][1])
    print("   fichier temporaire supprimé:", not any(p.name.startswith("vocal-") for p in config.DATA_DIR.iterdir()))
    OUT.clear(); MODE="clients"; await m.on_voice(Upd(), Ctx()); print("B) données clients →", OUT)
    OUT.clear(); MODE=""; config.VOICE_REPLY="voix"; await m.on_voice(Upd(), Ctx()); print("C) VOICE_REPLY=voix →", OUT)
    OUT.clear(); config.VOICE_REPLY="texte"; await m.on_voice(Upd(), Ctx()); print("D) VOICE_REPLY=texte →", OUT)
    async def empty(p): return ""
    stt.transcribe=empty; OUT.clear(); await m.on_voice(Upd(), Ctx()); print("E) vocal vide →", OUT)
    print("F) mail depuis l'enceinte :", (await tools.run("mail_search",{},{"chat_id":0,"allowed":set(config.HOME_VOICE_TOOLS)}))[0])
    class Intrus: id=999
    class U2(Upd): effective_user=Intrus()
    OUT.clear(); await m.on_voice(U2(), Ctx()); print("G) inconnu →", OUT)
asyncio.run(go())
