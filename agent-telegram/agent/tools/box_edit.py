"""BoxLog : ÉCRIRE la programmation de la salle (blocs des programmes, WODs de la box, durée de cycle).

Ce que ça permet (ce que Bene a fait le 18 déc. avec Claude) :
- ajouter, modifier, réordonner ou retirer les blocs (A, B, C…) des séances d'un programme, sur un ou
  plusieurs jours d'un coup (ex. 13 WODs, ou 2 blocs de renfo avant chaque WOD) ;
- publier des « WOD de la box » (carte 🔥 WOD), sans spammer les adhérents de notifications pour des
  WODs à venir ; corriger ou retirer un WOD ;
- fixer la durée d'un cycle (ou repasser « sans limite »).

Garde-fous :
- rien n'est écrit sans le /ok de Bene, sur un récapitulatif écrit par le CODE ;
- un bloc ne disparaît que s'il est nommé dans « supprimer », et jamais s'il contient le travail
  d'un athlète (séance cochée, note, message) ; un WOD avec des scores n'est jamais supprimé ;
- sauvegarde avant chaque écriture + « annule la dernière modif BoxLog » ; remise en état si une
  écriture échoue en cours de route ; relecture de la base après écriture ;
- une écriture = une ligne précise (un id), jamais de modification « en masse ».
"""
import datetime as dt
import json
import re
from zoneinfo import ZoneInfo

import httpx

from .. import config, confirm, storage
from . import tool
from .box import _get

_enabled = lambda: bool(config.BOX_SUPABASE_URL and config.BOX_SUPABASE_KEY)  # noqa: E731
_UUID = re.compile(r"^[0-9a-fA-F-]{8,40}$")
BLOCK_TYPES = ["exercise", "superset", "circuit", "emom", "amrap", "for_time", "warmup", "finisher", "note"]
WOD_FORMATS = ["for_time", "amrap", "emom", "strength", "custom"]
SCORING = ["time", "rounds_reps", "load", "reps", "none"]
DEFAULT_SCORING = {"for_time": "time", "amrap": "rounds_reps", "emom": "none", "strength": "load", "custom": "none"}
BLOCK_COLS = ["id", "program_session_id", "position", "title", "prescription", "block_type", "notes", "is_optional"]
BLOCK_EDIT = ["title", "prescription", "block_type", "notes", "is_optional"]
WOD_COLS = ["id", "box_id", "created_by", "wod_date", "title", "format", "time_cap_sec", "emom_interval_sec",
            "emom_rounds", "description", "scoring_type", "is_benchmark", "status"]
WOD_EDIT = ["wod_date", "title", "format", "time_cap_sec", "emom_interval_sec", "emom_rounds", "description",
            "scoring_type", "is_benchmark"]
JOURS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
SAVE_DIR = config.DATA_DIR / "sauvegardes"
# Ce que le bot a le droit d'écrire, table par table
_RULES = {"program_weeks": {"POST"}, "program_sessions": {"POST", "DELETE"},
          "program_blocks": {"POST", "PATCH", "DELETE"}, "wods": {"POST", "PATCH", "DELETE"},
          "notifications": {"DELETE"}, "programs": {"PATCH"}}


async def _req(method: str, table: str, params: list[tuple] | None = None, payload=None):
    if method not in _RULES.get(table, set()):
        raise PermissionError(f"écriture interdite : {method} {table}")
    params = list(params or [])
    if method in ("PATCH", "DELETE"):
        if table == "notifications":
            p = dict(params)
            if p.get("type") != "eq.new_wod" or not re.match(r"^eq\./dashboard/wod/[0-9a-fA-F-]{8,40}$", p.get("link", "")):
                raise PermissionError("notifications : seulement celles d'un WOD précis")
        else:
            ids = [v for k, v in params if k == "id"]
            if len(ids) != 1 or not ids[0].startswith("eq.") or not _UUID.match(ids[0][3:]):
                raise PermissionError("modification ou suppression : un seul id précis à la fois")
        if table == "programs" and set(payload or {}) - {"cycle_weeks"}:
            raise PermissionError("programme : seule la durée du cycle est modifiable")
    k = config.BOX_SUPABASE_KEY
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.request(method, f"{config.BOX_SUPABASE_URL}/rest/v1/{table}", params=params, json=payload,
                            headers={"apikey": k, "Authorization": f"Bearer {k}", "Prefer": "return=representation"})
    if r.status_code >= 400:
        raise RuntimeError(f"BoxLog {r.status_code} : {r.text[:400]}")
    out = r.json() if r.content else []
    if method == "PATCH" and not out:
        raise RuntimeError("la modification n'a touché aucune ligne")
    return out


def _today() -> dt.date:
    return dt.datetime.now(ZoneInfo(config.TIMEZONE)).date()


def _d(s) -> dt.date:
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except ValueError:
        raise ValueError(f"date invalide : {s!r} (format AAAA-MM-JJ)")


def _jour(d: dt.date) -> str:
    return f"{JOURS[d.weekday()]} {d:%d/%m}"


def _txt(v, n):
    return None if v in (None, "") else str(v).strip()[:n]


def _cut(v, n=60):
    s = "—" if v in (None, "") else str(v).replace("\n", " / ")
    return s if len(s) <= n else s[:n - 1] + "…"


def _save(kind: str, data: dict, path=None) -> str:
    """Écrit la sauvegarde (ou la complète si `path` est donné) et la retient pour « annule »."""
    SAVE_DIR.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
    path = path or SAVE_DIR / f"boxlog_{stamp}_{kind}.json"
    path.write_text(json.dumps({"kind": kind, "saved": stamp, **data}, ensure_ascii=False, indent=1, default=str),
                    encoding="utf-8")
    storage.set_meta("last_box_edit", str(path))
    return path


async def _program(name: str) -> dict:
    progs = await _get("programs", [("select", "id,name,start_date,status,is_shared,box_id,created_by,cycle_weeks"),
                                    ("status", "in.(draft,active,completed)"), ("name", f"ilike.*{name.strip()}*")]
                       + ([("box_id", f"eq.{config.BOX_ID}")] if config.BOX_ID else []))
    if not progs:
        raise ValueError(f"aucun programme ne s'appelle « {name} » (vois box_programs)")
    if len(progs) > 1:
        exact = [p for p in progs if p["name"].strip().lower() == name.strip().lower()]
        if len(exact) != 1:
            raise ValueError("plusieurs programmes correspondent : " + ", ".join(p["name"] for p in progs))
        progs = exact
    return progs[0]


def _where(prog: dict, day: dt.date) -> tuple[int, int]:
    start = _d(prog["start_date"])
    if day < start:
        raise ValueError(f"{_jour(day)} est avant le début du programme ({_jour(start)})")
    n = (day - start).days
    return n // 7 + 1, n % 7


async def _blocks(session_id: str) -> list[dict]:
    rows = await _get("program_blocks", [("select", ",".join(BLOCK_COLS)), ("program_session_id", f"eq.{session_id}"),
                                         ("order", "position.asc")])
    return sorted(rows, key=lambda b: (b.get("position") or 0))


async def _sessions_on(prog: dict, day: dt.date) -> list[dict]:
    return await _get("program_sessions_expanded", [("select", "session_id,week_number,day_offset,period,session_date"),
                                                    ("program_id", f"eq.{prog['id']}"), ("session_date", f"eq.{day}")])


async def _athlete_data(block_ids: list[str]) -> set[str]:
    """Blocs qui contiennent le travail d'un athlète (coché, noté ou commenté) : intouchables en suppression."""
    if not block_ids:
        return set()
    lst = f"in.({','.join(block_ids)})"
    logs = await _get("program_block_logs", [("select", "block_id,status,athlete_note"), ("block_id", lst)])
    msgs = await _get("chat_messages", [("select", "program_block_id"), ("program_block_id", lst)])
    busy = {l["block_id"] for l in logs if l.get("status") != "pending" or (l.get("athlete_note") or "").strip()}
    return busy | {m["program_block_id"] for m in msgs}


# ─── Lecture avec les id ───────────────────────────────────────────────────────────────

@tool("box_session_detail",
      "BoxLog : séances d'un programme sur un ou plusieurs jours, avec l'id de chaque bloc (A, B, C…), et les "
      "WODs de la box de ces jours-là avec leur id. À appeler AVANT box_edit_days ou box_edit_wods.",
      {"program": {"type": "string", "description": "Nom (ou partie) du programme, ex. 'Fitness Park'"},
       "start": {"type": "string", "description": "Premier jour AAAA-MM-JJ"},
       "days": {"type": "integer", "description": "Nombre de jours (défaut 1, max 42)"}},
      ["program", "start"], enabled=_enabled)
async def box_session_detail(ctx, program: str, start: str, days: int = 1):
    ctx["tainted"] = True
    prog = await _program(program)
    s = _d(start)
    e = s + dt.timedelta(days=max(1, min(int(days), 42)) - 1)
    sess = await _get("program_sessions_expanded", [("select", "session_id,week_number,day_offset,period,session_date"),
                                                    ("program_id", f"eq.{prog['id']}"), ("session_date", f"gte.{s}"),
                                                    ("session_date", f"lte.{e}"), ("order", "session_date.asc")])
    wods = await _get("wods", [("select", ",".join(WOD_COLS)), ("box_id", f"eq.{prog['box_id']}"),
                               ("wod_date", f"gte.{s}"), ("wod_date", f"lte.{e}"), ("order", "wod_date.asc")])
    out = []
    for x in sorted(sess, key=lambda r: (r["session_date"], r["period"])):
        bl = await _blocks(x["session_id"])
        busy = await _athlete_data([b["id"] for b in bl])
        out.append({"date": x["session_date"], "jour": _jour(_d(x["session_date"])), "moment": x["period"],
                    "session_id": x["session_id"],
                    "blocs": [{**{k: b.get(k) for k in BLOCK_COLS if k != "program_session_id"},
                               "lettre": chr(65 + i), "travail_athlete": b["id"] in busy} for i, b in enumerate(bl)]})
    return {"programme": prog["name"], "debut_programme": prog["start_date"],
            "duree_cycle_semaines": prog.get("cycle_weeks"), "seances": out,
            "wods_box": [{k: w.get(k) for k in WOD_COLS if k not in ("box_id", "created_by")} for w in wods]}


# ─── Blocs des programmes (un ou plusieurs jours, un seul /ok) ─────────────────────────

def _clean_block(it: dict) -> dict:
    out = {}
    if "title" in it:
        out["title"] = _txt(it["title"], 120)
        if not out["title"]:
            raise ValueError("un bloc doit avoir un titre")
    if "prescription" in it:
        out["prescription"] = _txt(it["prescription"], 4000)
    if "notes" in it:
        out["notes"] = _txt(it["notes"], 1500)
    if "type" in it or "block_type" in it:
        t = it.get("type", it.get("block_type")) or "exercise"
        if t not in BLOCK_TYPES:
            raise ValueError(f"type de bloc inconnu : {t} (autorisés : {', '.join(BLOCK_TYPES)})")
        out["block_type"] = t
    if "optional" in it or "is_optional" in it:
        out["is_optional"] = bool(it.get("optional", it.get("is_optional")))
    return out


async def _plan_day(prog: dict, d: dict) -> dict:
    day = _d(d.get("date"))
    week, offset = _where(prog, day)
    period = d.get("moment") or d.get("period")
    if period and period not in ("AM", "PM", "unique"):
        raise ValueError("moment : AM, PM ou unique")
    sessions = await _sessions_on(prog, day)
    if period:
        sessions = [s for s in sessions if s["period"] == period]
    elif len(sessions) > 1:
        raise ValueError(f"{_jour(day)} a plusieurs séances ({', '.join(s['period'] for s in sessions)}) : précise 'moment'")
    session = sessions[0] if sessions else None
    current = await _blocks(session["session_id"]) if session else []
    by_id = {b["id"]: b for b in current}
    remove = [r for r in (d.get("supprimer") or []) if r]
    for r in remove:
        if r not in by_id:
            raise ValueError(f"{_jour(day)} : l'id {r} à supprimer n'est pas un bloc de cette séance")
    busy = await _athlete_data(remove)
    if busy:
        raise ValueError(f"{_jour(day)} : je ne supprime pas « {', '.join(by_id[b]['title'] for b in busy)} » : des athlètes "
                         "ont déjà travaillé dessus (coché, noté ou commenté). Modifie le bloc plutôt que de le retirer.")
    items = d.get("blocs") or []
    if not items and not remove:
        raise ValueError(f"{_jour(day)} : aucun bloc")
    final, seen = [], set()
    for it in items:
        if not isinstance(it, dict):
            raise ValueError("chaque bloc doit être un objet")
        if it.get("id"):
            if it["id"] not in by_id:
                raise ValueError(f"{_jour(day)} : l'id {it['id']} n'est pas un bloc de cette séance (relis box_session_detail)")
            if it["id"] in seen or it["id"] in remove:
                raise ValueError(f"{_jour(day)} : le bloc {by_id[it['id']]['title']} apparaît deux fois")
            seen.add(it["id"])
            final.append({**by_id[it["id"]], **_clean_block(it)})
        else:
            b = {"title": None, "prescription": None, "notes": None, "block_type": "exercise", "is_optional": False,
                 **_clean_block(it)}
            if not b["title"]:
                raise ValueError(f"{_jour(day)} : un nouveau bloc doit avoir un titre")
            final.append({**b, "id": None})
    missing = [b for b in current if b["id"] not in seen and b["id"] not in remove]
    if missing:
        raise ValueError(f"{_jour(day)} : ces blocs ne sont ni dans la liste ni dans « supprimer » : "
                         + ", ".join(f"{b['title']} ({b['id']})" for b in missing)
                         + ". Remets-les dans la liste (à leur place), ou mets leur id dans « supprimer ».")
    if len(final) > 12:
        raise ValueError(f"{_jour(day)} : 12 blocs maximum")
    for i, b in enumerate(final):
        b["position"] = i
    head = f"📅 {_jour(day)}" + ("" if session else " (séance créée)") + (f" · {period}" if period else "")
    lines, n = [head], 0
    old_pos = {b["id"]: i for i, b in enumerate(current)}
    for i, b in enumerate(final):
        L = chr(65 + i)
        if b["id"] is None:
            lines.append(f"  ➕ {L}. {b['title']} [{b['block_type']}] (NOUVEAU)")
            if b["prescription"]:
                lines.append("       " + _cut(b["prescription"], 140))
            n += 1
            continue
        old = by_id[b["id"]]
        diffs = [f for f in BLOCK_EDIT if (old.get(f) or None) != (b.get(f) or None)]
        if not diffs and old_pos[b["id"]] == i:
            lines.append(f"     {L}. {old['title']} (inchangé)")
            continue
        n += 1
        lines.append(f"  ✏️ {L}. {old['title']}" + (f" (était {chr(65 + old_pos[b['id']])})" if old_pos[b["id"]] != i else ""))
        for f in diffs:
            lines.append(f"       {f.replace('_', ' ')} : {_cut(old.get(f))} → {_cut(b.get(f))}")
    for r in remove:
        lines.append(f"  ➖ {by_id[r]['title']} (SUPPRIMÉ)")
        n += 1
    return {"day": day, "week": week, "offset": offset, "period": period or "AM", "session": session,
            "current": current, "final": final, "remove": remove, "lines": lines, "changes": n}


async def _ensure_session(prog: dict, p: dict, created: list) -> str:
    if p["session"]:
        return p["session"]["session_id"]
    weeks = await _get("program_weeks", [("select", "id"), ("program_id", f"eq.{prog['id']}"),
                                         ("week_number", f"eq.{p['week']}")])
    if weeks:
        wid = weeks[0]["id"]
    else:
        wid = (await _req("POST", "program_weeks", payload={"program_id": prog["id"], "week_number": p["week"]}))[0]["id"]
    sid = (await _req("POST", "program_sessions", payload={"program_week_id": wid, "day_offset": p["offset"],
                                                           "period": p["period"]}))[0]["id"]
    created.append(sid)
    return sid


async def _apply_day(prog: dict, p: dict, created: list):
    sid = await _ensure_session(prog, p, created)
    by_id = {b["id"]: b for b in p["current"]}
    for b in p["final"]:
        if b["id"] is None:
            continue
        patch = {f: b.get(f) for f in BLOCK_EDIT + ["position"] if (by_id[b["id"]].get(f) or None) != (b.get(f) or None)}
        if patch:
            await _req("PATCH", "program_blocks", [("id", f"eq.{b['id']}"), ("program_session_id", f"eq.{sid}")], patch)
    for b in p["final"]:
        if b["id"] is None:
            row = {k: b.get(k) for k in BLOCK_COLS if k != "id"}
            row["program_session_id"] = sid
            b["id"] = (await _req("POST", "program_blocks", payload=row))[0]["id"]
    for r in p["remove"]:
        await _req("DELETE", "program_blocks", [("id", f"eq.{r}"), ("program_session_id", f"eq.{sid}")])
    p["sid"] = sid


async def _restore_sessions(saved: list[dict], created: list[str]):
    """Remet chaque séance comme dans la sauvegarde ; retire les séances créées et restées vides."""
    for s in saved:
        if not s["session_id"]:
            continue
        sid = s["session_id"]
        now = {b["id"]: b for b in await _blocks(sid)}
        keep = {b["id"] for b in s["blocks"]}
        for bid in now:
            if bid not in keep:
                await _req("DELETE", "program_blocks", [("id", f"eq.{bid}"), ("program_session_id", f"eq.{sid}")])
        for b in s["blocks"]:
            if b["id"] in now:
                patch = {f: b.get(f) for f in BLOCK_EDIT + ["position"] if now[b["id"]].get(f) != b.get(f)}
                if patch:
                    await _req("PATCH", "program_blocks", [("id", f"eq.{b['id']}"), ("program_session_id", f"eq.{sid}")], patch)
            else:
                await _req("POST", "program_blocks", payload={k: b.get(k) for k in BLOCK_COLS})
    for sid in created:
        for b in await _blocks(sid):
            await _req("DELETE", "program_blocks", [("id", f"eq.{b['id']}"), ("program_session_id", f"eq.{sid}")])
        await _req("DELETE", "program_sessions", [("id", f"eq.{sid}")])


@tool("box_edit_days",
      "BoxLog : AJOUTE, MODIFIE, RÉORDONNE ou RETIRE les blocs (A, B, C…) des séances d'un programme, sur un ou "
      "plusieurs jours (max 31) avec UN seul /ok. Pour chaque jour : la liste COMPLÈTE des blocs dans l'ordre voulu "
      "(bloc existant = {id, + seulement les champs qui changent} ; nouveau bloc = {title, prescription, type, "
      "notes, optional}) et « supprimer » pour les id à retirer. Si le jour n'a pas encore de séance, elle est "
      "créée (moment AM par défaut). Exemples : poser 13 WODs dans les jours de cours ; mettre 2 blocs de renfo "
      "A et B avant le WOD (le WOD existant passe en C). Relis box_session_detail avant. Rien n'est écrit avant le "
      "/ok de Bene sur le récapitulatif envoyé automatiquement.",
      {"program": {"type": "string"},
       "days": {"type": "array", "items": {"type": "object", "required": ["date"], "properties": {
           "date": {"type": "string", "description": "AAAA-MM-JJ"},
           "moment": {"type": "string", "enum": ["AM", "PM", "unique"]},
           "blocs": {"type": "array", "items": {"type": "object", "properties": {
               "id": {"type": "string", "description": "id d'un bloc existant (sinon : nouveau bloc)"},
               "title": {"type": "string", "description": "titre court, ex. 'Complexe snatch', 'Wod 28/12'"},
               "prescription": {"type": "string", "description": "le contenu complet, une ligne par mouvement"},
               "type": {"type": "string", "enum": BLOCK_TYPES},
               "notes": {"type": "string"}, "optional": {"type": "boolean"}}}},
           "supprimer": {"type": "array", "items": {"type": "string"}}}}}},
      ["program", "days"], enabled=_enabled)
async def box_edit_days(ctx, program: str, days: list):
    ctx["tainted"] = True
    prog = await _program(program)
    if not isinstance(days, list) or not 1 <= len(days) <= 31:
        raise ValueError("entre 1 et 31 jours par demande")
    plans = [await _plan_day(prog, d) for d in days]
    keys = [(p["day"], p["period"]) for p in plans]
    if len(set(keys)) != len(keys):
        raise ValueError("le même jour apparaît deux fois : regroupe ses blocs")
    if not any(p["changes"] for p in plans):
        raise ValueError("rien ne change")
    summary = [f"BoxLog · « {prog['name']} » : {sum(p['changes'] for p in plans)} changement(s) sur {len(plans)} jour(s)"]
    for p in plans:
        summary += [""] + p["lines"]
    summary += ["", "Sauvegarde avant écriture. Pour revenir en arrière : « annule la dernière modif BoxLog »."]

    async def do():
        for p in plans:  # rien n'a bougé depuis le récapitulatif ?
            now = await _blocks(p["session"]["session_id"]) if p["session"] else []
            if [(b["id"], b.get("position"), b.get("title")) for b in now] != \
                    [(b["id"], b.get("position"), b.get("title")) for b in p["current"]]:
                return f"Rien écrit : {_jour(p['day'])} a changé dans l'app depuis le récapitulatif. Redemande-moi."
            if not p["session"] and await _sessions_on(prog, p["day"]):
                return f"Rien écrit : une séance a été créée le {_jour(p['day'])} entre-temps. Redemande-moi."
        saved = [{"session_id": p["session"]["session_id"] if p["session"] else None, "blocks": p["current"]} for p in plans]
        created: list[str] = []
        path = _save("blocs", {"program": prog["name"], "sessions": saved, "created": created})
        name = path.name
        try:
            for p in plans:
                await _apply_day(prog, p, created)
        except Exception as e:
            try:
                await _restore_sessions(saved, created)
                return f"❌ Échec ({e}). Tout a été remis comme avant. Sauvegarde : {name}"
            except Exception as e2:
                return f"❌ Échec ({e}) ET remise en état incomplète ({e2}). Sauvegarde : {name}. Vérifie dans l'app."
        _save("blocs", {"program": prog["name"], "sessions": saved, "created": created}, path)
        problems = []
        for p in plans:
            got = await _blocks(p["sid"])
            if [(b["id"], b["position"], b["title"]) for b in got] != [(b["id"], b["position"], b["title"]) for b in p["final"]]:
                problems.append(_jour(p["day"]))
        if problems:
            return f"⚠️ Écrit, mais la relecture ne colle pas pour : {', '.join(problems)}. Vérifie dans l'app."
        return (f"✅ « {prog['name']} » mis à jour sur {len(plans)} jour(s), relu dans la base. "
                "Pour revenir en arrière : « annule la dernière modif BoxLog ».")

    return confirm.request(ctx["chat_id"], "\n".join(summary), do)


# ─── WODs de la box (carte 🔥 WOD) ────────────────────────────────────────────────────

async def _box_and_coach() -> tuple[str, str]:
    box_id = config.BOX_ID
    if not box_id:
        boxes = {p["box_id"] for p in await _get("programs", [("select", "box_id"), ("limit", "200")])}
        if len(boxes) != 1:
            raise ValueError("plusieurs salles dans la base : mets BOX_ID dans .env.box")
        box_id = boxes.pop()
    coach = config.BOX_COACH_ID
    if not coach:
        coaches = await _get("box_members", [("select", "user_id"), ("box_id", f"eq.{box_id}"), ("role", "eq.coach"),
                                             ("status", "eq.active")])
        if len(coaches) != 1:
            raise ValueError("je ne sais pas au nom de quel coach publier : mets BOX_COACH_ID dans .env.box")
        coach = coaches[0]["user_id"]
    return box_id, coach


def _clean_wod(w: dict, partial=False) -> dict:
    out = {}
    if "date" in w or "wod_date" in w:
        out["wod_date"] = str(_d(w.get("date", w.get("wod_date"))))
    if "title" in w:
        out["title"] = _txt(w["title"], 120)
    if "description" in w:
        out["description"] = _txt(w["description"], 6000)
    if "format" in w:
        if w["format"] not in WOD_FORMATS:
            raise ValueError(f"format de WOD : {', '.join(WOD_FORMATS)}")
        out["format"] = w["format"]
    if "scoring" in w or "scoring_type" in w:
        s = w.get("scoring", w.get("scoring_type"))
        if s not in SCORING:
            raise ValueError(f"score : {', '.join(SCORING)}")
        out["scoring_type"] = s
    if "time_cap_min" in w:
        out["time_cap_sec"] = int(round(float(w["time_cap_min"]) * 60)) if w["time_cap_min"] not in (None, "") else None
    for k in ("emom_rounds", "emom_interval_sec"):
        if k in w:
            out[k] = int(w[k]) if w[k] not in (None, "") else None
    if "benchmark" in w or "is_benchmark" in w:
        out["is_benchmark"] = bool(w.get("benchmark", w.get("is_benchmark")))
    if not partial:
        if not out.get("title") or not out.get("description") or not out.get("wod_date"):
            raise ValueError("un WOD a besoin d'une date, d'un titre et d'une description")
        out.setdefault("format", "for_time")
        out.setdefault("scoring_type", DEFAULT_SCORING[out["format"]])
        out.setdefault("is_benchmark", False)
    return out


def _wod_line(w: dict) -> str:
    bits = [_jour(_d(w["wod_date"])), w["title"], w.get("format") or ""]
    if w.get("time_cap_sec"):
        bits.append(f"{round(w['time_cap_sec'] / 60, 1):g} min")
    return " · ".join(b for b in bits if b)


async def _publish(row: dict, notify: bool) -> str:
    new = (await _req("POST", "wods", payload=row))[0]
    if new.get("status") != "published":  # inséré « en attente » par la base : on publie comme le coach
        await _req("PATCH", "wods", [("id", f"eq.{new['id']}")], {"status": "published"})
    if not notify:
        await _req("DELETE", "notifications", [("type", "eq.new_wod"), ("link", f"eq./dashboard/wod/{new['id']}")])
    return new["id"]


@tool("box_add_wods",
      "BoxLog : publie un ou plusieurs « WOD de la box » (la carte 🔥 WOD que voient tous les adhérents ce jour-là), "
      "max 31 d'un coup, un seul /ok. Titre court type 'Wod 28/12' (ou le nom du benchmark : 'Owen'), description = "
      "le WOD complet tel que Bene l'a donné. notifier : 'auto' (défaut) = notification aux adhérents seulement pour "
      "les WODs d'aujourd'hui ou passés, pas pour les WODs à venir ; 'oui' ; 'non'.",
      {"wods": {"type": "array", "items": {"type": "object", "required": ["date", "title", "description"], "properties": {
          "date": {"type": "string"}, "title": {"type": "string"}, "description": {"type": "string"},
          "format": {"type": "string", "enum": WOD_FORMATS}, "scoring": {"type": "string", "enum": SCORING},
          "time_cap_min": {"type": "number"}, "emom_rounds": {"type": "integer"},
          "emom_interval_sec": {"type": "integer"}, "benchmark": {"type": "boolean"}}}},
       "notifier": {"type": "string", "enum": ["auto", "oui", "non"]}},
      ["wods"], enabled=_enabled)
async def box_add_wods(ctx, wods: list, notifier: str = "auto"):
    ctx["tainted"] = True
    if not isinstance(wods, list) or not 1 <= len(wods) <= 31:
        raise ValueError("entre 1 et 31 WODs par demande")
    box_id, coach = await _box_and_coach()
    rows = [_clean_wod(w) for w in wods]
    dates = sorted({r["wod_date"] for r in rows})
    existing = await _get("wods", [("select", "wod_date,title,description,status"), ("box_id", f"eq.{box_id}"),
                                   ("wod_date", f"gte.{dates[0]}"), ("wod_date", f"lte.{dates[-1]}")])
    dup = [r for r in rows if any(e["wod_date"] == r["wod_date"] and (e["title"] == r["title"] or
                                                                     e["description"] == r["description"]) for e in existing)]
    if dup:
        raise ValueError("déjà publiés (même jour, même titre ou même texte) : " + ", ".join(_wod_line(r) for r in dup))
    today = _today().isoformat()
    lines = [f"Publier {len(rows)} WOD(s) de la box :"]
    for r in rows:
        notify = notifier == "oui" or (notifier == "auto" and r["wod_date"] <= today)
        r["_notify"] = notify
        others = [e["title"] for e in existing if e["wod_date"] == r["wod_date"]]
        lines.append(f"🔥 {_wod_line(r)}" + ("" if notify else " (sans notification)")
                     + (f"  ℹ️ déjà ce jour-là : {', '.join(others)}" if others else ""))
        lines.append("     " + _cut(r["description"], 160))

    async def do():
        created = []
        try:
            for r in rows:
                row = {k: v for k, v in r.items() if not k.startswith("_")}
                created.append(await _publish({**row, "box_id": box_id, "created_by": coach, "status": "published"},
                                              r["_notify"]))
        except Exception as e:
            for wid in created:
                await _req("DELETE", "wods", [("id", f"eq.{wid}")])
            return f"❌ Échec ({e}). Les WODs déjà créés dans cette demande ont été retirés : rien n'a changé."
        _save("wods_ajoutes", {"ids": created})
        got = await _get("wods", [("select", "id,status"), ("id", f"in.({','.join(created)})")])
        ok = sum(1 for g in got if g.get("status") == "published")
        if ok != len(created):
            return f"⚠️ {len(created)} WODs créés mais {ok} seulement relus « publiés ». Vérifie dans l'app."
        return (f"✅ {ok} WOD(s) publiés et relus dans la base. "
                "Pour revenir en arrière : « annule la dernière modif BoxLog ».")

    return confirm.request(ctx["chat_id"], "\n".join(lines), do)


@tool("box_edit_wods",
      "BoxLog : corrige des WODs de la box déjà publiés (date, titre, texte, format, time cap…) ou en retire. "
      "Prends les id dans box_session_detail. Un WOD avec des scores d'adhérents n'est jamais supprimé. Un seul /ok.",
      {"changes": {"type": "array", "items": {"type": "object", "required": ["id"], "properties": {
          "id": {"type": "string"}, "date": {"type": "string"}, "title": {"type": "string"},
          "description": {"type": "string"}, "format": {"type": "string", "enum": WOD_FORMATS},
          "scoring": {"type": "string", "enum": SCORING}, "time_cap_min": {"type": "number"},
          "benchmark": {"type": "boolean"}}}},
       "supprimer": {"type": "array", "items": {"type": "string"}}}, enabled=_enabled)
async def box_edit_wods(ctx, changes: list | None = None, supprimer: list | None = None):
    ctx["tainted"] = True
    changes, supprimer = changes or [], [s for s in (supprimer or []) if s]
    ids = [c.get("id") for c in changes] + supprimer
    if not ids or not all(_UUID.match(i or "") for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("donne des id de WOD valides (box_session_detail), chacun une seule fois")
    box_id, _ = await _box_and_coach()
    cur = {w["id"]: w for w in await _get("wods", [("select", ",".join(WOD_COLS)), ("id", f"in.({','.join(ids)})"),
                                                   ("box_id", f"eq.{box_id}")])}
    unknown = [i for i in ids if i not in cur]
    if unknown:
        raise ValueError(f"WOD introuvable dans ta salle : {', '.join(unknown)}")
    if supprimer:
        scored = {s["wod_id"] for s in await _get("wod_scores", [("select", "wod_id"),
                                                                 ("wod_id", f"in.({','.join(supprimer)})")])}
        if scored:
            raise ValueError("je ne supprime pas un WOD qui a déjà des scores d'adhérents : "
                             + ", ".join(cur[s]["title"] for s in scored))
    lines, patches = ["Modifier les WODs de la box :"], []
    for c in changes:
        old = cur[c["id"]]
        new = _clean_wod({k: v for k, v in c.items() if k != "id"}, partial=True)
        diff = {k: v for k, v in new.items() if old.get(k) != v}
        if not diff:
            continue
        patches.append((c["id"], diff))
        lines.append(f"✏️ {_wod_line(old)}")
        lines += [f"     {k.replace('_', ' ')} : {_cut(old.get(k))} → {_cut(v)}" for k, v in diff.items()]
    for s in supprimer:
        lines.append(f"➖ {_wod_line(cur[s])} (SUPPRIMÉ)")
    if not patches and not supprimer:
        raise ValueError("rien ne change")

    async def do():
        _save("wods_modifies", {"before": [cur[i] for i in ids]})
        done = []
        try:
            for wid, diff in patches:
                await _req("PATCH", "wods", [("id", f"eq.{wid}"), ("box_id", f"eq.{box_id}")], diff)
                done.append(wid)
            for wid in supprimer:
                await _req("DELETE", "wods", [("id", f"eq.{wid}"), ("box_id", f"eq.{box_id}")])
        except Exception as e:
            for wid in done:
                await _req("PATCH", "wods", [("id", f"eq.{wid}")], {k: cur[wid].get(k) for k in WOD_EDIT})
            return f"❌ Échec ({e}). Remis comme avant (sauf ce qui était déjà supprimé : voir la sauvegarde)."
        return "✅ WODs mis à jour. Pour revenir en arrière : « annule la dernière modif BoxLog »."

    return confirm.request(ctx["chat_id"], "\n".join(lines), do)


# ─── Durée du cycle d'un programme ────────────────────────────────────────────────────

@tool("box_set_cycle",
      "BoxLog : fixe la durée du cycle d'un programme en semaines (comptées depuis la semaine 1 du programme), "
      "ou 0 pour repasser « sans limite » (plus de numéro de semaine affiché). Demande le /ok de Bene.",
      {"program": {"type": "string"}, "weeks": {"type": "integer", "description": "1 à 104, ou 0 = sans limite"}},
      ["program", "weeks"], enabled=_enabled)
async def box_set_cycle(ctx, program: str, weeks: int):
    prog = await _program(program)
    weeks = int(weeks)
    if not 0 <= weeks <= 104:
        raise ValueError("entre 1 et 104 semaines, ou 0 pour sans limite")
    new = weeks or None
    if new == prog.get("cycle_weeks"):
        return "C'est déjà réglé comme ça."
    now_week = (_today() - _d(prog["start_date"])).days // 7 + 1
    old_txt = f"cycle de {prog['cycle_weeks']} semaines" if prog.get("cycle_weeks") else "sans limite"
    new_txt = f"cycle de {new} semaines" if new else "sans limite"
    extra = f"\nCette semaine = semaine {now_week}." + (" ⚠️ Le cycle s'arrêterait AVANT cette semaine." if new and new < now_week else "")

    async def do():
        _save("cycle", {"program_id": prog["id"], "program": prog["name"], "before": prog.get("cycle_weeks")})
        await _req("PATCH", "programs", [("id", f"eq.{prog['id']}")], {"cycle_weeks": new})
        return f"✅ « {prog['name']} » : {new_txt}."

    return confirm.request(ctx["chat_id"], f"« {prog['name']} » : {old_txt} → {new_txt}{extra}", do)


# ─── Annuler la dernière modification ────────────────────────────────────────────────

@tool("box_undo_last",
      "BoxLog : annule la dernière modification faite par le bot (blocs, WODs publiés ou modifiés, durée de cycle), "
      "à partir de sa sauvegarde. Demande le /ok de Bene.", enabled=_enabled)
async def box_undo_last(ctx):
    path = storage.get_meta("last_box_edit")
    if not path:
        return "Je n'ai rien modifié dans BoxLog récemment."
    try:
        data = json.loads(open(path, encoding="utf-8").read())
    except OSError:
        return "Sauvegarde introuvable : je ne peux pas revenir en arrière automatiquement."
    kind = data["kind"]
    if kind == "blocs":
        text = f"Remettre « {data['program']} » comme avant sur {len(data['sessions'])} jour(s) (blocs ajoutés retirés)."

        async def do():
            await _restore_sessions(data["sessions"], data["created"])
            storage.set_meta("last_box_edit", "")
            return "↩️ Séances remises comme avant."
    elif kind == "wods_ajoutes":
        scored = {s["wod_id"] for s in await _get("wod_scores", [("select", "wod_id"),
                                                                 ("wod_id", f"in.({','.join(data['ids'])})")])} \
            if data["ids"] else set()
        text = f"Retirer les {len(data['ids'])} WOD(s) publiés par le bot" + \
               (f" (sauf {len(scored)} qui ont déjà des scores : je les garde)" if scored else "") + "."

        async def do():
            for wid in data["ids"]:
                if wid not in scored:
                    await _req("DELETE", "wods", [("id", f"eq.{wid}")])
            storage.set_meta("last_box_edit", "")
            return "↩️ WODs retirés."
    elif kind == "wods_modifies":
        text = f"Remettre {len(data['before'])} WOD(s) comme avant (y compris ceux supprimés)."

        async def do():
            have = {w["id"] for w in await _get("wods", [("select", "id"),
                                                         ("id", f"in.({','.join(w['id'] for w in data['before'])})")])}
            for w in data["before"]:
                if w["id"] in have:
                    await _req("PATCH", "wods", [("id", f"eq.{w['id']}")], {k: w.get(k) for k in WOD_EDIT})
                else:
                    await _publish({k: w.get(k) for k in WOD_COLS}, notify=False)
            storage.set_meta("last_box_edit", "")
            return "↩️ WODs remis comme avant."
    else:
        text = f"Remettre la durée de « {data['program']} » à " + \
               (f"{data['before']} semaines." if data["before"] else "sans limite.")

        async def do():
            await _req("PATCH", "programs", [("id", f"eq.{data['program_id']}")], {"cycle_weeks": data["before"]})
            storage.set_meta("last_box_edit", "")
            return "↩️ Durée du cycle remise comme avant."
    return confirm.request(ctx["chat_id"], text, do)

