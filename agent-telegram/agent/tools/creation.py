"""Bot « Création » : le carnet de l'Agent Création BEN&FIT.

Il récolte les idées de Bene (Reels, motion design, stories, carrousels) dans la boîte à idées du
dépôt Bene-Assistant-Content, que le studio (projet Claude) lit avant de créer. Il lit aussi les
fiches de direction artistique pour écrire scripts, accroches, captions et plans de story.

Écriture : UNIQUEMENT le fichier de la boîte à idées (ajouter / cocher une ligne). Tout le reste
du dépôt est en lecture seule.
"""
import base64
import datetime as dt
import re
from zoneinfo import ZoneInfo

import httpx

from .. import config
from . import tool

API = "https://api.github.com"
IDEAS = "contenu/agent-creation/boite-a-idees.md"
POLES = {"reel": "Reel", "motion": "Motion", "story": "Story", "carrousel": "Carrousel"}
READABLE = ("contenu/", "CLAUDE.md")
_enabled = lambda: bool(config.GITHUB_TOKEN)  # noqa: E731
_LINE = re.compile(r"^- \[( |x)\] #(\d+) · (\S+) · (\w+) · (.*)$")


def _repo() -> str:
    return config.CREATION_REPO if "/" in config.CREATION_REPO else f"{config.GITHUB_OWNER}/{config.CREATION_REPO}"


async def _call(method: str, path: str, **kw):
    headers = {"Authorization": f"Bearer {config.GITHUB_TOKEN}",
               "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.request(method, f"{API}/repos/{_repo()}/contents/{path}", headers=headers, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"GitHub {r.status_code} : {r.text[:300]}")
    return r.json() if r.content else {}


async def _read(path: str) -> tuple[str, str]:
    d = await _call("GET", path)
    return base64.b64decode(d["content"]).decode("utf-8", errors="replace"), d["sha"]


async def _save_ideas(change, message: str):
    """Relit la boîte, applique change(texte) -> texte, réécrit. Une nouvelle tentative si conflit."""
    for attempt in range(2):
        text, sha = await _read(IDEAS)
        new = change(text)
        try:
            await _call("PUT", IDEAS, json={
                "message": message, "sha": sha,
                "content": base64.b64encode(new.encode("utf-8")).decode()})
            return
        except RuntimeError as e:
            if "409" not in str(e) or attempt:
                raise


def _ideas(text: str) -> list[dict]:
    out = []
    for line in text.splitlines():
        m = _LINE.match(line.strip())
        if m:
            out.append({"num": int(m[2]), "fait": m[1] == "x", "date": m[3], "pole": m[4], "idee": m[5]})
    return out


def _pole(pole: str) -> str:
    key = pole.strip().lower().rstrip("s")
    key = {"carousel": "carrousel", "miniature": "carrousel", "motion design": "motion", "reels": "reel"}.get(key, key)
    if key not in POLES:
        raise ValueError(f"pôle inconnu : {pole} (Reel, Motion, Story ou Carrousel)")
    return POLES[key]


@tool("idee_ajouter", "Ajoute une idée de création dans la boîte à idées du studio (dépôt "
      "Bene-Assistant-Content). pole : Reel, Motion, Story ou Carrousel (miniatures = Carrousel). "
      "idee : une phrase claire, avec les détails utiles de Bene (ses mots). lien : Reel ou post "
      "d'inspiration s'il y en a un.",
      {"pole": {"type": "string", "enum": list(POLES.values())},
       "idee": {"type": "string"}, "lien": {"type": "string"}},
      ["pole", "idee"], enabled=_enabled)
async def idee_ajouter(ctx, pole: str, idee: str, lien: str | None = None):
    section = _pole(pole)
    idee = " ".join(idee.split())[:400]
    if lien:
        lien = lien.strip()
        if not re.match(r"^https?://\S+$", lien):
            return "Lien invalide : envoie une adresse qui commence par https://"
    today = dt.datetime.now(ZoneInfo(config.TIMEZONE)).date().isoformat()
    added = {}

    def change(text: str) -> str:
        num = max([i["num"] for i in _ideas(text)] + [0]) + 1
        line = f"- [ ] #{num} · {today} · {section} · {idee}" + (f" ({lien})" if lien else "")
        added["num"] = num
        lines = text.rstrip("\n").split("\n")
        head = f"## {section}"
        if head not in lines:
            lines += ["", head]
        i = lines.index(head) + 1
        while i < len(lines) and not lines[i].startswith("## "):
            i += 1
        while i > 0 and not lines[i - 1].strip():  # avant les lignes vides de fin de section
            i -= 1
        lines.insert(i, line)
        return "\n".join(lines) + "\n"

    await _save_ideas(change, f"Boîte à idées : nouvelle idée {section}")
    return {"ok": True, "numero": added["num"], "pole": section}


@tool("idee_lister", "Liste les idées de la boîte à idées (par défaut : celles pas encore réalisées).",
      {"pole": {"type": "string", "description": "Reel, Motion, Story ou Carrousel (vide = tous)"},
       "toutes": {"type": "boolean", "description": "inclure les idées déjà réalisées"}},
      enabled=_enabled)
async def idee_lister(ctx, pole: str | None = None, toutes: bool = False):
    text, _ = await _read(IDEAS)
    ideas = _ideas(text)
    if pole:
        ideas = [i for i in ideas if i["pole"] == _pole(pole)]
    if not toutes:
        ideas = [i for i in ideas if not i["fait"]]
    return ideas or "Aucune idée pour l'instant."


@tool("idee_cocher", "Marque une idée comme réalisée (seulement quand Bene le dit).",
      {"numero": {"type": "integer"}}, ["numero"], enabled=_enabled)
async def idee_cocher(ctx, numero: int):
    found = {}

    def change(text: str) -> str:
        out = []
        for line in text.split("\n"):
            m = _LINE.match(line.strip())
            if m and int(m[2]) == numero:
                found["idee"] = m[5]
                line = line.replace("- [ ]", "- [x]", 1)
            out.append(line)
        return "\n".join(out)

    await _save_ideas(change, f"Boîte à idées : idée #{numero} réalisée")
    return {"ok": bool(found), "idee": found.get("idee")} if found else f"Pas d'idée #{numero}."


@tool("creation_lire", "Lit une fiche du cerveau de création (lecture seule) : CLAUDE.md, "
      "contenu/agent-creation/README.md (pôles), contenu/da/<fiche>.md (reels-face-camera, "
      "reels-entrainement, reels-effets-gestes, motion-design, stories, carrousels-storytelling, "
      "carrousels-briefing, miniatures, publications-instagram, references), "
      "contenu/benfit-reels/fabrique-montage/effets/README.md (catalogue d'effets), "
      "contenu/benfit-reels/suivi-performances.md, contenu/agent-creation/journal.md.",
      {"chemin": {"type": "string"}}, ["chemin"], enabled=_enabled)
async def creation_lire(ctx, chemin: str):
    chemin = chemin.strip().strip("/")
    if not chemin.startswith(READABLE) or ".." in chemin.split("/"):
        return "Je ne lis que CLAUDE.md et le dossier contenu/."
    text, _ = await _read(chemin)
    return text
