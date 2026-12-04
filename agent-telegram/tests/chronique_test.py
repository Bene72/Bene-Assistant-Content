import os
import asyncio, sys, tempfile, pathlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import config, storage
config.DB_PATH = pathlib.Path(tempfile.mkdtemp()) / "t.db"
storage.init() if hasattr(storage, "init") else None
from agent import chronique, brain, voice
# le vrai cahier des charges est privé (pas dans le dépôt) : on en crée un faux
_spec = pathlib.Path(tempfile.mkdtemp()) / "chronique.md"; _spec.write_text("Cahier des charges de test.", encoding="utf-8")
chronique.SPEC = _spec
prompts = []
async def fake_think(chat_id, text, ctx=None, use_history=True, model=None, history_text=None):
    prompts.append((text, ctx))
    n = len(prompts)
    return f"""CHRONIQUES DE LA PENSÉE
Épisode {n} — Le tonneau de Diogène

Thème : liberté
Auteur(s) : Diogène de Sinope
Période : IVe siècle av. J.-C.

""" + "Texte de la chronique. " * 40 + """

À RETENIR :
Une idée.

POUR ALLER PLUS LOIN :
Diogène Laërce, Vies et doctrines des philosophes illustres, IIIe siècle.

LA QUESTION DU JOUR :
De quoi pourrais-tu te passer ?"""
brain.think = fake_think
spoken = []
async def fake_voice(chat_id, text, caption=""):
    spoken.append(text); return True
voice.send = fake_voice
sent = []
async def send(cid, t): sent.append(t)
async def main():
    await chronique.deliver(1, send)
    await chronique.deliver(1, send)            # 2e fois le même jour : rien
    assert len(prompts) == 1 and len(sent) == 1 and len(spoken) == 1
    assert prompts[0][1]["allowed"] == set() and "Épisode 1" in prompts[0][0] and "aucun" in prompts[0][0]
    await chronique.deliver(1, send, force=True)
    assert "Le tonneau de Diogène | liberté | Diogène de Sinope" in prompts[1][0], prompts[1][0][:400]
    print(chronique.episodes())
    print("--- vocal ---\n" + spoken[0][:120], "...", spoken[0][-160:])
    assert "Thème" not in spoken[0] and "Laërce" not in spoken[0] and "question du jour" in spoken[0].lower()
    print("OK")
asyncio.run(main())
