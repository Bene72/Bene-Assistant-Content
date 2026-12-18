"""Coaching : MODIFIER une séance existante du programme d'un athlète (Ben-Fit).

Ce que ça permet (comme Bene le fait à la main dans l'app) : changer séries, reps, charge,
repos, tempo ou note d'un exercice, remplacer un exercice, en ajouter, en retirer, faire un
superset, réordonner, changer le nom ou les notes de la séance.

Garde-fous :
- rien n'est écrit sans le /ok de Bene, sur un récapitulatif « avant → après » écrit par le CODE ;
- un exercice ne disparaît que s'il est nommé dans « supprimer » (un oubli du modèle = refus) ;
- une seule séance à la fois, qui doit appartenir à l'athlète nommé ;
- sauvegarde complète de la séance avant chaque modification (fichier + « annule la dernière
  modif ») ; en cas d'erreur en cours de route, la séance est remise comme avant ;
- chaque écriture est une requête séparée (une ligne = une requête), puis la base est relue
  pour vérifier que tout est bien enregistré.
Les perfs des athlètes (workout_logs) ne sont jamais touchées.
"""
import datetime as dt
import json
import re

import httpx

from .. import config, confirm, storage
from . import tool
from .coaching import GROUP_TYPES, WORKOUT_TYPES, _EX, _clean_cycle, _get, _headers, _ok, _rows, _txt

_enabled = lambda: bool(config.SUPABASE_URL and config.SUPABASE_SERVICE_KEY)  # noqa: E731
_UUID = re.compile(r"^[0-9a-fA-F-]{8,40}$")
EX_COLS = ["id", "workout_id", "name", "sets", "reps", "target_weight", "rest", "note", "order_index",
           "group_type", "group_id", "image_url"]
EDITABLE = ["name", "sets", "reps", "target_weight", "rest", "note", "group_type", "group_id"]
WK_EDITABLE = ["name", "type", "day_of_week", "duration_min", "notes"]
LABELS = {"name": "nom", "sets": "séries", "reps": "reps", "target_weight": "charge", "rest": "repos",
          "note": "note", "group_type": "groupe", "group_id": "groupe", "type": "type",
          "day_of_week": "jour", "duration_min": "durée", "notes": "notes de séance"}
JOURS = ["", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
SAVE_DIR = config.DATA_DIR / "sauvegardes"


async def _req(method: str, table: str, params: list[tuple] | None = None, payload=None):
    """Seule porte d'écriture de ce fichier : tables workouts/exercises, et PATCH/DELETE sur UN id."""
    if table not in ("workouts", "exercises") or method not in ("POST", "PATCH", "DELETE"):
        raise PermissionError(f"écriture interdite : {method} {table}")
    params = list(params or [])
    if method in ("PATCH", "DELETE"):
        ids = [v for k, v in params if k == "id"]
        if len(ids) != 1 or not ids[0].startswith("eq.") or not _UUID.match(ids[0][3:]):
            raise PermissionError("modification ou suppression : un seul id précis à la fois")
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.request(method, f"{config.SUPABASE_URL}/rest/v1/{table}", params=params, json=payload,
                            headers={**_headers(), "Prefer": "return=representation"})
    if r.status_code >= 400:
        raise RuntimeError(f"Supabase {r.status_code} : {r.text[:400]}")
    out = r.json() if r.content else []
    if method == "PATCH" and not out:
        raise RuntimeError("la modification n'a touché aucune ligne")
    return out


async def _athlete(name: str):
    found = _ok(await _rows("profiles", [("select", "id,full_name,archived"), ("role", "eq.client"),
                                         ("full_name", f"ilike.*{name.strip()}*")]))
    if not found:
        return None, f"Aucun athlète trouvé pour « {name} »."
    if len(found) > 1:
        exact = [f for f in found if (f.get("full_name") or "").strip().lower() == name.strip().lower()]
        if len(exact) != 1:
            return None, {"plusieurs_resultats": [f.get("full_name") for f in found]}
        found = exact
    return found[0], None


async def _exercises(workout_id: str) -> list[dict]:
    # lecture stricte : une erreur de lecture ne doit jamais passer pour « séance vide »
    rows = (await _get("exercises", [("select", ",".join(EX_COLS)), ("workout_id", f"eq.{workout_id}"),
                                     ("order", "order_index.asc")])).json()
    return sorted(rows, key=lambda e: (e.get("order_index") or 0))


def _short(e: dict) -> str:
    if e.get("group_type") == "Workout Block":
        return e["name"]
    bits = [e["name"]]
    if e.get("sets") or e.get("reps"):
        bits.append(f"{e.get('sets') or '?'} x {e.get('reps') or '?'}")
    if e.get("target_weight"):
        bits.append(f"@ {e['target_weight']}")
    if e.get("rest"):
        bits.append(f"repos {e['rest']}")
    if e.get("group_type") and e["group_type"] != "Normal":
        bits.append(f"[{e['group_type']}]")
    return " · ".join(str(b) for b in bits)


def _cut(v, n=70):
    s = "—" if v in (None, "") else str(v).replace("\n", " ")
    return s if len(s) <= n else s[:n - 1] + "…"


@tool("coaching_session_detail",
      "Programme en cours (ou futur) d'un athlète, séance par séance, avec l'identifiant de chaque séance et "
      "de chaque exercice. À appeler AVANT coaching_edit_session : il faut les id pour modifier.",
      {"name": {"type": "string", "description": "Nom ou partie du nom de l'athlète"},
       "programme": {"type": "string", "enum": ["en_cours", "futur"]}},
      ["name"], enabled=_enabled)
async def coaching_session_detail(ctx, name: str, programme: str = "en_cours"):
    ctx["tainted"] = ctx["client_data"] = True
    p, err = await _athlete(name)
    if err:
        return err
    ws = _ok(await _rows("workouts", [("select", "id,name,type,day_of_week,duration_min,notes,cycle_name,order_index"),
                                      ("client_id", f"eq.{p['id']}"), ("is_archived", "eq.false"),
                                      ("is_future", f"eq.{'true' if programme == 'futur' else 'false'}"),
                                      ("order", "order_index.asc")]))
    out = []
    for w in sorted(ws, key=lambda x: (x.get("order_index") or 0)):
        exs = await _exercises(w["id"])
        out.append({**w, "exercises": [{k: e.get(k) for k in EX_COLS if k not in ("workout_id", "image_url")}
                                       for e in exs]})
    return {"athlete": p["full_name"], "programme": programme, "seances": out} if out else \
        f"{p['full_name']} n'a aucune séance dans son programme {programme.replace('_', ' ')}."


def _clean_value(field: str, v):
    if field == "sets":
        if v in (None, ""):
            return None
        v = int(v)
        if not 1 <= v <= 20:
            raise ValueError("nombre de séries entre 1 et 20")
        return v
    if field == "group_type":
        v = v or "Normal"
        if v not in GROUP_TYPES | {"Workout Block"}:
            raise ValueError(f"groupe inconnu : {v}")
        return v
    limits = {"name": 120, "reps": 60, "target_weight": 60, "rest": 40, "note": 1500, "group_id": 40}
    return _txt(v, limits.get(field, 200))


def _plan(workout: dict, current: list[dict], items: list, remove: list, session: dict | None) -> dict:
    """Calcule l'état voulu et le récapitulatif. Ne touche à rien."""
    if not isinstance(items, list) or not items:
        raise ValueError("donne la liste complète des exercices de la séance, dans l'ordre voulu")
    by_id = {e["id"]: e for e in current}
    remove = [r for r in (remove or []) if r]
    for r in remove:
        if r not in by_id:
            raise ValueError(f"« supprimer » : l'id {r} n'est pas un exercice de cette séance")
    tag = workout["id"][:8]
    final, seen, nblk = [], set(), 0
    for it in items:
        if not isinstance(it, dict):
            raise ValueError("chaque élément de la liste doit être un objet")
        if it.get("id"):
            eid = it["id"]
            if eid not in by_id:
                raise ValueError(f"l'id {eid} n'est pas un exercice de cette séance (relis coaching_session_detail)")
            if eid in seen or eid in remove:
                raise ValueError(f"l'exercice {by_id[eid]['name']} apparaît deux fois")
            seen.add(eid)
            row = dict(by_id[eid])
            for f in EDITABLE:
                if f in it:
                    row[f] = _clean_value(f, it[f])
            if row.get("group_type") in (None, "Normal"):
                row["group_type"], row["group_id"] = "Normal", None
            elif row.get("group_id") and len(row["group_id"]) <= 3:
                pre = "wb" if row["group_type"] == "Workout Block" else "ag"
                row["group_id"] = f"{pre}_{tag}_{row['group_id']}"
            final.append(row)
        else:  # nouvel exercice ou nouveau bloc : même format que pour un cycle
            rows = _clean_cycle([{"name": workout["name"], "exercises": [it]}])[0]["exercises"]
            if "block" in it:
                nblk += 1
            for r in rows:
                if r.get("group_id"):
                    pre = "wb" if r["group_type"] == "Workout Block" else "ag"
                    gid = f"n{nblk}" if r["group_type"] == "Workout Block" else r["group_id"]
                    r["group_id"] = f"{pre}_{tag}_{gid}"
                r.pop("order_index", None)
                final.append({**r, "id": None, "workout_id": workout["id"]})
    missing = [e for e in current if e["id"] not in seen and e["id"] not in remove]
    if missing:
        raise ValueError("ces exercices ne sont ni dans la liste ni dans « supprimer » : "
                         + ", ".join(f"{e['name']} ({e['id']})" for e in missing)
                         + ". Remets-les dans la liste, ou mets leur id dans « supprimer » si Bene veut les retirer.")
    if len(final) > 45:
        raise ValueError("trop de lignes dans la séance (45 max)")
    for i, r in enumerate(final):
        r["order_index"] = i
    # Groupes : un superset doit avoir au moins 2 exercices avec le même group_id
    groups: dict[str, int] = {}
    for r in final:
        if r.get("group_type") not in (None, "Normal"):
            if not r.get("group_id"):
                raise ValueError(f"« {r['name']} » est en {r['group_type']} sans group_id (même lettre pour les exos enchaînés)")
            groups[r["group_id"]] = groups.get(r["group_id"], 0) + 1
    lonely = [g for g, n in groups.items() if n < 2 and not g.startswith("wb_")]
    if lonely:
        raise ValueError("un superset / giant set doit regrouper au moins 2 exercices (même group_id)")
    wk_changes = {}
    for f, v in (session or {}).items():
        if f not in WK_EDITABLE:
            raise ValueError(f"champ de séance non modifiable : {f}")
        if f == "day_of_week":
            v = int(v) if v not in (None, "", 0) else None
            if v is not None and not 1 <= v <= 7:
                raise ValueError("jour : 1 (lundi) à 7 (dimanche)")
        elif f == "duration_min":
            v = int(v) if v not in (None, "") else None
        elif f == "type":
            if v and v not in WORKOUT_TYPES:
                raise ValueError(f"type de séance : {', '.join(WORKOUT_TYPES)}")
        else:
            v = _txt(v, 4000 if f == "notes" else 120)
        if v != workout.get(f):
            wk_changes[f] = v
    # Récapitulatif écrit par le code
    lines, n_changes = [], 0
    for f, v in wk_changes.items():
        lines.append(f"✏️ Séance, {LABELS[f]} : {_cut(workout.get(f))} → {_cut(v)}")
        n_changes += 1
    old_pos = {e["id"]: i for i, e in enumerate(current)}
    for i, r in enumerate(final, 1):
        if r["id"] is None:
            lines.append(f"➕ {i}. {_short(r)} (NOUVEAU)")
            if r.get("note") and r["group_type"] != "Workout Block":
                lines.append(f"     note : {_cut(r['note'], 160)}")
            n_changes += 1
            continue
        old = by_id[r["id"]]
        diffs = [f for f in EDITABLE if (old.get(f) or None) != (r.get(f) or None) and f != "group_id"]
        if (old.get("group_id") or None) != (r.get("group_id") or None) and "group_type" not in diffs:
            diffs.append("group_id")
        moved = old_pos[r["id"]] != i - 1
        if not diffs and not moved:
            lines.append(f"   {i}. {old['name']} (inchangé)")
            continue
        n_changes += 1
        head = f"✏️ {i}. {old['name']}" + (f" (déplacé, était en position {old_pos[r['id']] + 1})" if moved else "")
        lines.append(head)
        for f in diffs:
            if f == "group_id":
                lines.append("     groupe : regroupé autrement")
            else:
                lines.append(f"     {LABELS[f]} : {_cut(old.get(f), 80)} → {_cut(r.get(f), 80)}")
    for r in remove:
        lines.append(f"➖ {by_id[r]['name']} (SUPPRIMÉ)")
        n_changes += 1
    if not n_changes:
        raise ValueError("rien ne change par rapport à la séance actuelle")
    return {"final": final, "remove": remove, "wk": wk_changes, "lines": lines}


def _save_backup(athlete: str, workout: dict, current: list[dict]) -> str:
    SAVE_DIR.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
    path = SAVE_DIR / f"benfit_{stamp}_{re.sub(r'[^A-Za-z0-9]+', '-', athlete)[:30]}.json"
    data = {"athlete": athlete, "workout": workout, "exercises": current, "saved": stamp}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    storage.set_meta("last_benfit_edit", str(path))
    return path.name


def _payload(r: dict) -> dict:
    return {k: r.get(k) for k in EX_COLS if k != "id" and k in r}


async def _apply(workout: dict, current: list[dict], plan: dict):
    by_id = {e["id"]: e for e in current}
    if plan["wk"]:
        await _req("PATCH", "workouts", [("id", f"eq.{workout['id']}"), ("client_id", f"eq.{workout['client_id']}")],
                   plan["wk"])
    for r in plan["final"]:
        if r["id"] is None:
            continue
        old = by_id[r["id"]]
        patch = {f: r.get(f) for f in EDITABLE + ["order_index"] if (old.get(f) or None) != (r.get(f) or None)}
        if patch:
            await _req("PATCH", "exercises", [("id", f"eq.{r['id']}"), ("workout_id", f"eq.{workout['id']}")], patch)
    for r in plan["final"]:
        if r["id"] is None:
            new = await _req("POST", "exercises", payload=_payload(r))
            r["id"] = new[0]["id"]
    for rid in plan["remove"]:
        await _req("DELETE", "exercises", [("id", f"eq.{rid}"), ("workout_id", f"eq.{workout['id']}")])


async def _restore(workout: dict, saved: list[dict]):
    """Remet la séance exactement comme dans la sauvegarde."""
    wid = workout["id"]
    now = {e["id"]: e for e in await _exercises(wid)}
    keep = {e["id"] for e in saved}
    for eid in now:
        if eid not in keep:
            await _req("DELETE", "exercises", [("id", f"eq.{eid}"), ("workout_id", f"eq.{wid}")])
    for e in saved:
        if e["id"] in now:
            patch = {k: e.get(k) for k in EX_COLS if k not in ("id", "workout_id") and now[e["id"]].get(k) != e.get(k)}
            if patch:
                await _req("PATCH", "exercises", [("id", f"eq.{e['id']}"), ("workout_id", f"eq.{wid}")], patch)
        else:
            await _req("POST", "exercises", payload={k: e.get(k) for k in EX_COLS})
    wk = {f: workout.get(f) for f in WK_EDITABLE}
    await _req("PATCH", "workouts", [("id", f"eq.{wid}"), ("client_id", f"eq.{workout['client_id']}")], wk)


def _verify(expected: list[dict], got: list[dict]) -> list[str]:
    problems = []
    got_by = {e["id"]: e for e in got}
    if len(got) != len(expected):
        problems.append(f"{len(got)} exercices relus au lieu de {len(expected)}")
    for r in expected:
        g = got_by.get(r["id"])
        if not g:
            problems.append(f"{r['name']} introuvable après écriture")
            continue
        for f in EDITABLE + ["order_index"]:
            if (g.get(f) or None) != (r.get(f) or None):
                problems.append(f"{r['name']} : {LABELS.get(f, f)} relu « {_cut(g.get(f), 40)} »")
    return problems


async def _load(name: str, workout_id: str):
    p, err = await _athlete(name)
    if err:
        return None, None, None, err
    if not _UUID.match(workout_id or ""):
        return None, None, None, "workout_id invalide : prends l'id donné par coaching_session_detail."
    ws = _ok(await _rows("workouts", [("select", "id,client_id,name,type,day_of_week,duration_min,notes,is_future,"
                                                 "is_archived,cycle_name"),
                                      ("id", f"eq.{workout_id}"), ("client_id", f"eq.{p['id']}")]))
    if not ws:
        return None, None, None, f"Cette séance n'appartient pas à {p['full_name']}."
    if ws[0].get("is_archived"):
        return None, None, None, "Séance archivée : je ne modifie pas l'historique."
    return p, ws[0], await _exercises(workout_id), None


@tool("coaching_edit_session",
      "MODIFIE une séance existante d'un athlète (Ben-Fit) : séries, reps, charge, repos, tempo/note, "
      "remplacer, ajouter, retirer, réordonner des exercices, faire un superset, changer nom/notes/jour de la "
      "séance. Étapes : 1) coaching_session_detail pour avoir les id ; 2) envoie ICI la liste COMPLÈTE des "
      "exercices de la séance dans l'ordre voulu : un exercice existant = {id, + seulement les champs qui "
      "changent} ; un nouvel exercice = même format que coaching_propose_cycle (name, sets, reps… ou block) ; "
      "3) un exercice à retirer : son id dans « supprimer » (jamais d'oubli silencieux). Superset : même "
      "group_type ('Superset') et même group_id court (A, B…) sur les exos enchaînés. Rien n'est écrit avant "
      "le /ok de Bene sur le récapitulatif avant → après envoyé automatiquement. Une séance par appel.",
      {"name": {"type": "string", "description": "Nom ou partie du nom de l'athlète"},
       "workout_id": {"type": "string", "description": "id de la séance (coaching_session_detail)"},
       "exercises": {"type": "array", "description": "Liste complète, dans l'ordre",
                     "items": {"type": "object", "properties": {
                         **_EX["properties"],
                         "id": {"type": "string", "description": "id d'un exercice existant (sinon : nouvel exercice)"},
                         "sets": {"type": "integer"}}}},
       "supprimer": {"type": "array", "items": {"type": "string"}, "description": "id des exercices à retirer"},
       "seance": {"type": "object", "description": "Champs de la séance à changer (optionnel)",
                  "properties": {"name": {"type": "string"}, "notes": {"type": "string"},
                                 "type": {"type": "string", "enum": WORKOUT_TYPES},
                                 "day_of_week": {"type": "integer"}, "duration_min": {"type": "integer"}}}},
      ["name", "workout_id", "exercises"], enabled=_enabled)
async def coaching_edit_session(ctx, name: str, workout_id: str, exercises: list, supprimer: list | None = None,
                                seance: dict | None = None):
    ctx["tainted"] = ctx["client_data"] = True
    p, w, current, err = await _load(name, workout_id)
    if err:
        return err
    plan = _plan(w, current, exercises, supprimer or [], seance)
    where = "cycle futur (brouillon)" if w.get("is_future") else "programme EN COURS : l'athlète le verra tout de suite"
    day = f", {JOURS[w['day_of_week']]}" if w.get("day_of_week") else ""
    summary = "\n".join([f"Modifier la séance « {w['name']} » de {p['full_name']}{day}", f"({where})", ""]
                        + plan["lines"]
                        + ["", "Sauvegarde automatique avant écriture. Pour revenir en arrière : « annule la dernière modif »."])

    async def do():
        fresh = await _exercises(w["id"])
        if [(e["id"], e.get("order_index"), e.get("name"), e.get("sets"), e.get("reps")) for e in fresh] != \
                [(e["id"], e.get("order_index"), e.get("name"), e.get("sets"), e.get("reps")) for e in current]:
            return "Rien écrit : la séance a changé dans l'app depuis le récapitulatif. Redemande-moi la modification."
        backup = _save_backup(p["full_name"], w, current)
        try:
            await _apply(w, current, plan)
        except Exception as e:
            try:
                await _restore(w, current)
                return f"❌ Échec ({e}). La séance a été remise exactement comme avant. Sauvegarde : {backup}"
            except Exception as e2:
                return f"❌ Échec ({e}) ET remise en état incomplète ({e2}). Sauvegarde : {backup} : préviens Bene."
        problems = _verify(plan["final"], await _exercises(w["id"]))
        if problems:
            return ("⚠️ Écrit, mais la relecture ne colle pas : " + " ; ".join(problems[:5])
                    + f". Vérifie dans l'app (sauvegarde : {backup}, « annule la dernière modif » pour revenir).")
        return (f"✅ Séance « {w['name']} » de {p['full_name']} modifiée et relue dans la base. "
                f"Sauvegarde : {backup}. Pour revenir en arrière : « annule la dernière modif ».")

    return confirm.request(ctx["chat_id"], summary, do)


@tool("coaching_undo_last_edit",
      "Annule la dernière modification de séance faite par l'agent (coaching_edit_session) : remet la séance "
      "exactement comme dans la sauvegarde. Demande le /ok de Bene.", enabled=_enabled)
async def coaching_undo_last_edit(ctx):
    path = storage.get_meta("last_benfit_edit")
    if not path:
        return "Je n'ai modifié aucune séance récemment."
    try:
        data = json.loads(open(path, encoding="utf-8").read())
    except OSError:
        return "Sauvegarde introuvable : je ne peux pas revenir en arrière automatiquement."
    w, saved = data["workout"], data["exercises"]
    lines = [f"Remettre la séance « {w['name']} » de {data['athlete']} comme le {data['saved'][:10]} "
             f"à {data['saved'][11:13]}h{data['saved'][13:15]} :"]
    lines += [f"  {i}. {_short(e)}" for i, e in enumerate(saved, 1)]

    async def do():
        await _restore(w, saved)
        storage.set_meta("last_benfit_edit", "")
        return f"↩️ Séance « {w['name']} » de {data['athlete']} remise comme avant."

    return confirm.request(ctx["chat_id"], "\n".join(lines), do)

