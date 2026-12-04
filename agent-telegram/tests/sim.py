import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(ANTHROPIC_API_KEY="x", TELEGRAM_BOT_TOKEN="1:x", ALLOWED_USER_IDS="42", SUPABASE_URL="https://x.supabase.co", SUPABASE_SERVICE_KEY="k")
from anthropic.types import Message
from agent import storage, scheduler, brain, tools, main as m
storage.init()
sent=[]
async def send(c,t): sent.append(t)
scheduler.set_sender(send)

def msg(content, stop):
    return Message.model_validate({"id":"m","type":"message","role":"assistant","model":"x","content":content,
      "stop_reason":stop,"stop_sequence":None,"usage":{"input_tokens":1,"output_tokens":1}})
script=[
  msg([{"type":"text","text":"Je crée la tâche."},{"type":"tool_use","id":"t1","name":"create_scheduled_task","input":{"name":"Point lundi","cron":"0 8 * * mon","prompt":"Liste les cycles"}},
       {"type":"tool_use","id":"t2","name":"remember","input":{"topic":"athlètes","content":"Athlète compète le 12/12"}}],"tool_use"),
  msg([{"type":"text","text":"C'est fait."}],"end_turn"),
  msg([{"type":"text","text":"Rapport auto"}],"end_turn"),
]
calls=[]
class FakeMsgs:
    async def create(self, **kw):
        calls.append(kw); return script.pop(0)
brain.client.messages = FakeMsgs()

async def go():
    scheduler.scheduler.start()
    r = await brain.think(42, "Chaque lundi 8h fais le point")
    print("REPONSE:", r)
    print("tool_results:", calls[1]["messages"][-1]["content"])
    print("tools envoyés:", [t["name"] for t in calls[0]["tools"]])
    print("notes in system 2nd call?", "Athlète" in calls[1]["system"][0]["text"])
    print("tâches:", storage.list_tasks(), scheduler.next_run(1))
    await scheduler._run_task(1)
    print("envoyé:", sent)
    print("history:", storage.history(42, 20))
    bad = await tools.run("create_scheduled_task", {"name":"x","cron":"bad","prompt":"p"}, {"chat_id":42})
    print("cron invalide ->", bad)
    print(m.split("a"*9000)[0][:5], len(m.split("a\n"*5000)))
asyncio.run(go())
