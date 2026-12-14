"""Reel #20 « Vouloir développer toutes ses qualités en même temps » — face caméra canapé, 2 angles (14 déc. 2026).

Rushs : caméra de face (son, 1440x2560) + téléphone de profil (1080x1920), synchro par le son (plan.py).
Étapes :
  python plan.py                → plan de coupe recalé au point le plus calme
  python align.py               → mots.json (temps de chaque mot, texte EXACT de Bene)
  python build_qualites.py base → base.mkv (angles, punch-ins, étalonnage naturel, ×1,05)
  python build_qualites.py stills 1.5 20 …  → images de contrôle (habillage complet) dans $WORK/stills
  python build_qualites.py son  → voix -14 LUFS + bruitages
  python build_qualites.py final → BENFIT_qualites_en_meme_temps.mp4
Habillage : 4 motion designs (interrupteurs qui s'éteignent · graphe stagnation / priorités · compte-tours qui monte
puis redescend · titre gravé sur le mur), 5 écritures Anton (blocs marine), 3 transitions (néon, glissé, passage),
sous-titres Coda bords bleus + mots-clés en bloc #2E6BFF, carte de fin avec question.
"""
import os, sys, json, math, subprocess, re, wave
import numpy as np
import cv2
import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as fx  # noqa: E402
import plan  # noqa: E402

WORK = os.environ.get("WORK", "/home/claude/work/q")
WAV = os.environ.get("WAV", "/home/claude/work/a_070625_091.wav")
W, H, FPS = 1080, 1920, 30
SP = plan.SPEED
GRADE = "eq=contrast=1.04:saturation=1.04:brightness=0.02:gamma=1.07,colorbalance=rm=0.012:bm=-0.012"
# profil (téléphone) : retouche très légère demandée le 14 déc. (« pas propre au niveau des lumières ») —
# hautes lumières adoucies (t-shirt / mur blanc moins brûlés), image un peu plus dense, teinte rapprochée de la face.
GRADE_TEL = ("curves=all='0/0 0.25/0.23 0.5/0.48 0.75/0.72 1/0.94',eq=contrast=1.03:saturation=1.02:gamma=0.96,"
             "colorbalance=rh=-0.015:bh=0.01:rm=0.01")
DRAFT = os.environ.get("DRAFT") == "1"                # brouillon rapide à valider, puis UN rendu final qualité max
FINAL_VF = "unsharp=5:5:0.25"   # piqué léger ; pas de grain ajouté : les rushs ont déjà le leur (avec grain : 1,5 Go)
os.makedirs(WORK, exist_ok=True)

P = plan.plans(WAV)
MOTS = json.load(open(os.path.join(HERE, "mots.json")))
N = len(P)
F0 = [0]
acc = 0.0
for a, b, *_ in P:
    acc += (b - a) / SP
    F0.append(int(round(acc * FPS)))
NF = [F0[i + 1] - F0[i] for i in range(N)]
FIN_F = int(round(plan.FIN_CARTE * FPS))
TOTAL_F = F0[-1] + FIN_F
TOTAL = TOTAL_F / FPS


def tout(i, ts):
    """Temps de sortie (s) d'un instant ts du fichier caméra, dans le plan i."""
    return F0[i] / FPS + (ts - P[i][0]) / SP


def tw(i, mot, n=1):
    """Temps de sortie du n-ième mot du plan i qui commence par `mot`."""
    k = 0
    for m, ts in MOTS[i]:
        if m.lower().startswith(mot.lower()):
            k += 1
            if k == n:
                return tout(i, ts)
    raise KeyError((i, mot))


def seg_start(i):
    return F0[i] / FPS


def seg_end(i):
    return F0[i + 1] / FPS


# ---------------------------------------------------------------- punch-ins (zoom serré / large en alternance)
# plan -> [(instant caméra du changement, nouveau zoom)] ; le zoom de départ est celui du plan.
PUNCH = {
    0: [(35.42, 1.12)],              # « durant ta prépa physique »
    3: [(46.70, 1.26)],              # « T'en choisis un et t'es focus »
    5: [(59.58, 1.12)],              # « ou un exemple du MMA »
    6: [(77.45, 1.24)],              # « sans tout autant oublier tes acquis »
    7: [(110.86, 1.10)],             # « Donc le corps possède… »
    8: [(126.25, 1.24)],             # « des fois 72 heures »
    10: [(136.12, 1.10)],            # « derrière, la prochaine »
    11: [(167.40, 1.00)],            # « selon la compétition »
    13: [(203.66, 1.22)],            # « mais mieux s'organiser » (le titre du mur change sur cette coupe)
    14: [(231.52, 1.16)],            # « Ça prend des années »
    17: [(266.72, 1.20)],            # « il ne faut surtout pas lâcher »
}
ZMIN_TEL = 1.10                      # profil : toujours un peu recadré pour centrer Bene


def zoom_at(i, ts, ang=None):
    z = P[i][3]
    for t0, z1 in PUNCH.get(i, []):
        if ts >= t0:
            z = z1
    if (ang or P[i][2]) == "P":
        z = max(z, ZMIN_TEL)
    return z


import regard  # noqa: E402
_E = plan.energie(WAV)
ANGLES = {i: regard.angles(i, _E) for i in range(N)}     # l'angle suit son regard (regard.py)


def angle_at(i, ts):
    ang = ANGLES[i][0][1]
    for t0, a in ANGLES[i]:
        if ts >= t0:
            ang = a
    return ang


def src(i, ang=None):
    a, b = P[i][:2]
    ang = ang or P[i][2]
    if ang == "F":
        return plan.CAM, a, 1440, 2560, GRADE
    return plan.TEL, a + plan.OFF_TEL, 1080, 1920, GRADE_TEL


def read_frame(path, t, w, h, grade):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf",
                          grade + ",format=rgb24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def tete(i, ang=None):
    """Centre de la tête (fraction de l'image source) au milieu du plan i, par détourage (cache tetes.json)."""
    cache = os.path.join(WORK, "tetes.json")
    d = json.load(open(cache)) if os.path.exists(cache) else {}
    ang = ang or P[i][2]
    key = f"{i}:{P[i][0]:.3f}:{ang}"
    if key not in d:
        import segmentation
        path, s0, w, h, grade = src(i, ang)
        f = read_frame(path, s0 + (P[i][1] - P[i][0]) / 2, w, h, grade)
        m = segmentation.mask(cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA)) > 0.5
        rows = np.where(m.any(1))[0]
        top = rows[0]
        band = m[top:top + int(960 * 0.11)]
        xs = np.where(band.any(0))[0]
        cx = (np.where(band)[1].mean()) / 540 if len(xs) else 0.5
        cy = (top + 960 * 0.075) / 960
        d[key] = [round(float(cx), 4), round(float(cy), 4)]
        json.dump(d, open(cache, "w"), indent=0)
    return d[key]


def crop(f, z, cx, cy):
    h, w = f.shape[:2]
    cw, ch = w / z, h / z
    x0 = min(max(cx * w - cw / 2, 0), w - cw)
    y0 = min(max(cy * h - ch * 0.42, 0), h - ch)     # tête au 42 % de la hauteur du cadre
    M = np.float32([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]])
    interp = cv2.INTER_AREA if W / cw < 1 else cv2.INTER_CUBIC
    return cv2.warpAffine(f, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)


# ---------------------------------------------------------------- 1. base
def base():
    out = os.path.join(WORK, "base.mkv")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "8",
                            "-pix_fmt", "yuv444p", out], stdin=subprocess.PIPE)
    sz_last = None
    for i in range(N):
        dur = (P[i][1] - P[i][0]) + 0.2
        decs = {}
        for ang in ("F", "P"):                               # les 2 angles décodés en parallèle
            path, s0, w, h, grade = src(i, ang)
            decs[ang] = [subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.3f}", "-t", f"{dur:.3f}", "-i", path,
                                           "-vf", f"setpts=(PTS-STARTPTS)/{SP},fps={FPS},{grade},format=rgb24",
                                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE),
                         w * h * 3, (h, w, 3), None, tete(i, ang)]
        for k in range(NF[i]):
            for ang, dd in decs.items():
                buf = dd[0].stdout.read(dd[1])
                if len(buf) == dd[1]:
                    dd[3] = np.frombuffer(buf, np.uint8).reshape(dd[2])
            ts = P[i][0] + k / FPS * SP
            ang = angle_at(i, ts)
            last, (cx, cy) = decs[ang][3], decs[ang][4]
            fr = crop(last, zoom_at(i, ts, ang), cx, cy)
            enc.stdin.write(np.ascontiguousarray(fr).tobytes())
            if k == 0:
                cv2.imwrite(os.path.join(WORK, f"first_{i:02d}.png"), fr[..., ::-1])
            sz_last = fr
        cv2.imwrite(os.path.join(WORK, f"last_{i:02d}.png"), sz_last[..., ::-1])
        for dd in decs.values():
            dd[0].stdout.close()
            dd[0].kill()
        print("plan", i, NF[i], "images", flush=True)
    for _ in range(FIN_F):                                   # carte de fin : dernière image figée
        enc.stdin.write(np.ascontiguousarray(sz_last).tobytes())
    enc.stdin.close()
    enc.wait()
    print("ok", out, TOTAL_F, "images", round(TOTAL, 2), "s")


# ---------------------------------------------------------------- 2. transitions
TRANS = {i: P[i][4] for i in range(N) if P[i][4]}
HALF = 4                                                     # ±4 images autour de la coupe (≈ 0,27 s)
_fl = {}


def first_last(kind, i):
    k = (kind, i)
    if k not in _fl:
        _fl[k] = cv2.imread(os.path.join(WORK, f"{kind}_{i:02d}.png"))[..., ::-1].copy()
    return _fl[k]


ORANGE = np.array([255, 110, 20], np.float32)
CORE = np.array([255, 225, 190], np.float32)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)


def neon(frame, u):
    """Filet néon orange en diagonale qui balaie l'écran (repris de reel-weightlifting) ; u de -1 à 1."""
    p = (u + 1) / 2
    pos = -0.3 * W + p * 1.6 * W
    d = (_xx - pos) + (_yy - H / 2) * 0.35
    core = np.exp(-(d / 8) ** 2)
    glow = np.exp(-(d / 90) ** 2) * 0.55
    wash = np.exp(-(d / 400) ** 2) * 0.16 * (1 - abs(u))
    f = frame.astype(np.float32)
    f = f * (1 - wash[..., None]) + ORANGE * wash[..., None]
    f = f + ORANGE * glow[..., None]
    f = f * (1 - core[..., None]) + CORE * core[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)


def transition(g, f):
    for i, kind in TRANS.items():
        d = g - F0[i]
        if not -HALF <= d < HALF:
            continue
        u = (d + 0.5) / HALF                                  # -1 → 1
        p = (d + HALF + 0.5) / (2 * HALF)                     # 0 → 1
        if kind == "neon":
            return neon(f, u)
        a = f if d < 0 else first_last("last", i - 1)
        b = first_last("first", i) if d < 0 else f
        if kind == "glisse":
            return fx.transition_swipe(a, b, p, sens=1)
        if kind == "passage":
            return fx.tr_passage(a, b, p, direction=-1)
    return f


# ---------------------------------------------------------------- 3. habillage
def blend(frame, draw_fn, y0=0, y1=H):
    """Calque cairo composé seulement sur la bande y0..y1 (rapide, uint8)."""
    hh = y1 - y0
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, hh)
    c = cairo.Context(s)
    c.translate(0, -y0)
    draw_fn(c)
    s.flush()
    a = np.ndarray((hh, W, 4), np.uint8, s.get_data())
    al = a[..., 3:4].astype(np.uint16)
    band = frame[y0:y1].astype(np.uint16)
    rgb = a[..., [2, 1, 0]].astype(np.uint16)                 # prémultiplié
    frame[y0:y1] = ((band * (255 - al) + rgb * 255 + 127) // 255).clip(0, 255).astype(np.uint8)
    return frame


# --- sous-titres
SUB_Y = 1185
KEYS = {"fort,", "rapide,", "endurant", "explosif", "rêve,", "lapins.", "focus.", "mauvais.", "crossfit", "MMA",
        "prioriser", "cycler", "jamais", "limitées.", "repos", "intelligemment,", "intense,", "light", "priorités",
        "pifomètre,", "maximiser,", "s'organiser,", "années.", "quoi", "deux", "ans.", "lâcher."}
KEY_ONCE = {"repos"}        # « repos » : seulement la 2e fois (« au repos »), pas « 72 heures de repos »


def sous_titres():
    rows = []
    for i in range(N):
        for k, (m, ts) in enumerate(MOTS[i]):
            kw = m in KEYS and not (m in KEY_ONCE and i == 8)
            rows.append((m.replace("\u00a0", " "), tout(i, ts), kw, i))
    lines, cur = [], []
    for j, (m, t, kw, i) in enumerate(rows):
        cur.append((m, t, kw))
        nxt = rows[j + 1] if j + 1 < len(rows) else None
        n = sum(len(x[0]) + 1 for x in cur)
        new_seg = nxt is None or nxt[3] != i
        if len(cur) >= 4 or n > 20 or (m[-1] in ".,?…" and len(cur) >= 2) or new_seg or \
                (nxt and nxt[1] - t > 0.7):
            lines.append(cur)
            cur = []
    res = []
    for k, L in enumerate(lines):
        s = L[0][1] - 0.04
        e = lines[k + 1][0][1] - 0.04 if k + 1 < len(lines) else F0[-1] / FPS
        e = min(e, L[-1][1] + 1.1)
        res.append((s, e, L))
    return res


LIGNES = sous_titres()


def draw_sub(c, t):
    for s, e, L in LIGNES:
        if s <= t < e:
            break
    else:
        return
    size = 60
    fx.font(c, fx.SANS_B, size)
    sp = c.text_extents(" ").x_advance
    widths = [c.text_extents(m).x_advance + (28 if kw else 0) for m, _, kw in L]
    tot = sum(widths) + sp * (len(L) - 1)
    sc = min(1.0, 920 / tot)
    a = min(1.0, (t - s) / 0.08)
    c.save()
    c.translate(W / 2, SUB_Y)
    c.scale(sc, sc)
    x = -tot / 2
    for (m, tm, kw), w_ in zip(L, widths):
        on = t >= tm - 0.02                                # le mot-clé s'allume quand il est dit
        if kw and on:
            fx.rrect(c, x, -size * 0.92, w_, size * 1.22, 10)
            c.set_source_rgba(*fx.BLUE, a)
            c.fill()
            tx = x + 14
        else:
            tx = x + (14 if kw else 0)
        c.move_to(tx, 0)
        c.text_path(m)
        if not (kw and on):
            c.set_source_rgba(*fx.BLUE, a)
            c.set_line_width(9)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.stroke_preserve()
        c.set_source_rgba(1, 1, 1, a)
        c.fill()
        x += w_ + sp
    c.restore()


# --- écritures Anton (blocs marine, texte blanc, trait bleu vif) : (plan, [(mot déclencheur, texte)], fin)
def ecr_events():
    return [
        dict(items=[(tw(3, "T'en"), "T'EN CHOISIS"), (tw(3, "un"), "UN."), (tw(3, "t'es"), "T'ES FOCUS.")],
             fin=seg_end(3) - 0.02, x=64, y0=330, size=104, souligne=2),
        dict(items=[(tw(6, "prioriser"), "PRIORISER"), (tw(6, "cycler"), "& CYCLER")],
             fin=seg_end(6), x=64, y0=330, size=112, souligne=0),
        dict(items=[(tw(8, "24"), "24 H"), (tw(8, "48"), "48 H"), (tw(8, "72"), "72 H")],
             fin=seg_end(8), x=64, y0=330, size=112, souligne=2),
        dict(items=[(tw(14, "deux"), "2 MOIS"), (tw(14, "trois"), "3 MOIS"), (tw(14, "six"), "6 MOIS"),
                    (tw(14, "années") - 0.05, "DES ANNÉES.")],
             fin=seg_start(15) + 1.0, x=64, y0=330, size=104, souligne=3, barre=tw(14, "Ça")),
    ]


def draw_ecr(c, t, ev):
    items, fin = ev["items"], ev["fin"]
    if t < items[0][0] - 0.05 or t > fin:
        return
    out = fx.eio((t - (fin - 0.25)) / 0.25)
    size, x, y0 = ev["size"], ev["x"], ev["y0"]
    pas = size * 1.12
    barre = ev.get("barre")
    for k, (t0, txt) in enumerate(items):
        p = fx.eo((t - t0 + 0.04) / 0.22)
        if p <= 0:
            continue
        y = y0 + k * pas + (pas * 0.25 if barre and k == len(items) - 1 else 0)
        sz = size * (1.15 if barre and k == len(items) - 1 else 1.0)
        fx.font(c, fx.NUM, sz)
        w_ = c.text_extents(txt).x_advance
        x0 = x + 18 - (1 - p) * 50
        c.rectangle(x0 - 18, y - sz * 0.92, (w_ + 36) * p, sz * 1.12)
        c.set_source_rgba(*fx.NAVY, 0.94 * (1 - out))
        c.fill()
        c.move_to(x0, y)
        c.text_path(txt)
        c.set_source_rgba(1, 1, 1, p * (1 - out))
        c.fill()
        if k == ev.get("souligne", -1):                     # trait bleu vif sous le mot qui compte
            q = fx.eo((t - t0 - 0.2) / 0.3)
            c.rectangle(x0 - 18, y + sz * 0.2, (w_ + 36) * q, 9)
            c.set_source_rgba(*fx.BLUE, 1 - out)
            c.fill()
        if barre and k < len(items) - 1:                    # 2 / 3 / 6 mois barrés au feutre bleu
            q = fx.eo((t - barre - 0.12 * k) / 0.25)
            if q > 0:
                c.move_to(x0 - 24, y - sz * 0.32)
                c.line_to(x0 - 24 + (w_ + 48) * q, y - sz * 0.36)
                c.set_source_rgba(*fx.BLUE, 1 - out)
                c.set_line_width(12)
                c.set_line_cap(cairo.LINE_CAP_ROUND)
                c.stroke()


# --- MD1 : les 4 qualités en grand DERRIÈRE Bene (marine sur le mur blanc), qui s'allument une à une dans l'accroche
# puis « s'éteignent » une à une sur « tu t'y perds, tu es mauvais ». Remplace les cartes en verre (jugées « IA », 14 déc.).
QUAL = ("FORCE", "VITESSE", "ENDURANCE", "EXPLOSIVITÉ")
MD_CY, MD_CX = 1425, 515
PALE = (0.80, 0.82, 0.86)


def qual_etat(t):
    """(liste des 4 états 0..1 : 1 = allumé marine, 0 = éteint/absent, visibles?) ou None."""
    t1, t2 = seg_start(0), seg_end(0) - 0.02
    if t1 <= t <= t2:
        ons = [tw(0, "fort"), tw(0, "rapide"), tw(0, "endurant"), tw(0, "explosif")]
        return [1.0 if t >= x - 0.03 else None for x in ons]
    t1, t2 = tw(4, "à") - 0.1, seg_end(4) - 0.02
    if t1 <= t <= t2:
        offs = [tw(4, "t'y"), tw(4, "perds"), tw(4, "es"), tw(4, "mauvais")]
        out = []
        for x in offs:
            u = t - x
            if u < 0:
                out.append(1.0)
            elif u < 0.16:                                   # petit grésillement d'ampoule qui lâche
                out.append(0.25 if int(u / 0.04) % 2 == 0 else 0.85)
            else:
                out.append(0.0)
        return out
    return None


def md_qualites(cv, t):
    etats = qual_etat(t)
    if etats is None:
        return False
    marge, cy = 40, 600

    def d(c):
        size = 400
        while max(fx.tw(c, q, fx.NUM, size) for q in QUAL) > W - 2 * marge:
            size -= 4
        pas = size * 0.86
        y = cy - pas * 1.5 + size * 0.37
        for q, e in zip(QUAL, etats):
            if e is not None:
                col = tuple(fx.NAVY[k] * e + PALE[k] * (1 - e) for k in range(3))
                fx.text(c, q, W / 2 - fx.tw(c, q, fx.NUM, size) / 2, y, fx.NUM, size, col, 0.93)
            y += pas
    fx._behind(cv, d)
    return True


# --- mots-clés incrustés DERRIÈRE Bene (demandés le 14 déc.) : marine sur le mur, apparition sur une coupe, sans animation
def derriere_events():
    return [(tw(11, "priorités") - 0.03, seg_end(11) - 0.02, "PRIORITÉS"),
            (tw(17, "temps") - 0.05, seg_end(17) - 0.02, "DU TEMPS")]


def md_derriere(cv, t):
    for t0, t1, mot in derriere_events():
        if t0 <= t <= t1:
            def d(c, mot=mot):
                size = 400
                while fx.tw(c, mot, fx.NUM, size) > W - 80:
                    size -= 4
                fx.text(c, mot, W / 2 - fx.tw(c, mot, fx.NUM, size) / 2, 560 + size * 0.37, fx.NUM, size, fx.NAVY, 0.93)
            fx._behind(cv, d)
            return True
    return False


# --- MD2 : graphe en aplat marine net (sans verre, sans ombre) : « tout en même temps » stagne, « par priorités » monte
def md_graphe(cv, t):
    t1, t2 = tw(7, "si") - 0.1, seg_end(7) - 0.05
    if not t1 <= t <= t2:
        return False
    lt = t - t1
    rev = fx.eio(lt / 0.3) * (1 - fx.eio((t - (t2 - 0.2)) / 0.2))          # volet net gauche → droite, puis sortie
    p1 = fx.eio((t - tw(7, "si")) / max(0.5, tw(7, "monter") + 0.3 - tw(7, "si")))
    p2 = fx.eio((t - tw(7, "Donc")) / 2.4)
    w, h = 820, 380
    x0, y0 = MD_CX - w / 2, MD_CY + 20 - h / 2
    zig = [0.10, 0.34, 0.16, 0.38, 0.14, 0.36, 0.18, 0.37, 0.15, 0.35, 0.17]
    stairs = []
    for k in range(4):
        yy = 0.12 + 0.22 * k
        stairs += [(k / 4, yy), ((k + 1) / 4, yy + 0.20)]

    def d(c):
        c.rectangle(x0, y0, w * rev, h)
        c.clip()
        c.rectangle(x0, y0, w, h)
        c.set_source_rgba(*fx.NAVY, 0.95)
        c.fill()
        c.rectangle(x0, y0, 10, h)                               # liseré bleu vif à gauche
        c.set_source_rgba(*fx.BLUE, 1)
        c.fill()
        fx.text(c, "TOUT EN MÊME TEMPS", x0 + 44, y0 + 62, fx.NUM, 40, fx.WHITE, 0.9)
        if p2 > 0:
            fx.text(c, "PAR PRIORITÉS", x0 + w - 40, y0 + 62, fx.NUM, 40, fx.BLUE_L, min(1, p2 * 3), "r")
        gx0, gx1, gy0, gy1 = x0 + 44, x0 + w - 40, y0 + h - 44, y0 + 100
        c.move_to(gx0, gy0)
        c.line_to(gx1, gy0)
        c.set_source_rgba(1, 1, 1, 0.35)
        c.set_line_width(2)
        c.stroke()

        def poly(pts, prog, col, lw):
            P_ = [(gx0 + (gx1 - gx0) * x, gy0 + (gy1 - gy0) * y) for x, y in pts]
            tot = (len(P_) - 1) * prog
            k = int(tot)
            path = P_[:k + 1]
            if k < len(P_) - 1:
                fr = tot - k
                path.append((P_[k][0] + (P_[k + 1][0] - P_[k][0]) * fr, P_[k][1] + (P_[k + 1][1] - P_[k][1]) * fr))
            c.set_line_join(cairo.LINE_JOIN_MITER)
            c.set_line_cap(cairo.LINE_CAP_BUTT)
            c.move_to(*path[0])
            for q in path[1:]:
                c.line_to(*q)
            c.set_source_rgba(*col, 1)
            c.set_line_width(lw)
            c.stroke()
            return path[-1]
        if p1 > 0:
            hx, hy = poly([(k / (len(zig) - 1), v) for k, v in enumerate(zig)], p1, (1, 1, 1), 5)
            if p1 >= 1:
                fx.text(c, "ÇA STAGNE", hx, hy - 20, fx.NUM, 30, fx.WHITE, 0.8, "r")
        if p2 > 0:
            hx, hy = poly(stairs, p2, fx.BLUE, 9)
            c.rectangle(hx - 9, hy - 9, 18, 18)
            c.set_source_rgba(1, 1, 1, 1)
            c.fill()
    cv.draw(d)
    return True


# --- MD3 : compte-tours qui monte au rupteur (séance très intense) puis redescend (light / repos)
def md_compteur(cv, t):
    t1, t2 = tw(10, "grosse") - 0.35, seg_end(10) - 0.15
    if not t1 <= t <= t2:
        return False
    up0, up1 = tw(10, "grosse"), tw(10, "intense") + 0.25
    dn0 = tw(10, "light") - 0.1
    v = 1.2 + 8.4 * fx.eio((t - up0) / (up1 - up0))
    if t > up1:                                              # rupteur
        v = 9.6 + 0.35 * math.exp(-(t - up1) * 3.0) * math.sin((t - up1) * 24)
    if t > dn0:
        v = 9.6 - 7.4 * fx.eio((t - dn0) / 0.9)
    if t > tw(10, "repos") - 0.05:
        v = 2.2 - 1.6 * fx.eio((t - tw(10, "repos") + 0.05) / 0.5)
    lab = "INTENSE" if t < dn0 else ("LIGHT" if t < tw(10, "repos") else "REPOS")
    fx.fx_compteur(cv, t - t1, maxi=10, rouge=8, label="RPE", affiche=lab, dur=t2 - t1, cx=300, cy=1440,
                   R=250, v_force=v, echelle=0.8)
    return True


def md_mur_lignes(t):
    i = 13
    if not seg_start(i) <= t < seg_end(i):
        return None
    return ("S'ORGANISER",) if t >= tout(i, PUNCH[13][0][0]) else ("TOUT DÉVELOPPER",)


MUR_Y = {False: 345, True: 365}                              # centre vertical du titre (large / serré)


def carte_fin(cv, t):
    lt = t - F0[-1] / FPS
    if lt < 0:
        return
    cv.frost(min(1, lt / 0.3) * 0.85)
    a = fx.eo(lt / 0.35)

    def d(c):
        fx.place(c, W / 2, 900 + 30 * (1 - a), -1.5)
        w, h = 860, 400
        fx.rrect(c, -w / 2, -h / 2, w, h, 36)
        c.set_source_rgba(*fx.NAVY, 0.94 * a)
        c.fill()
        fx.text(c, "ET TOI ?", 0, -h / 2 + 120, fx.NUM, 104, fx.WHITE, a, "c")
        fx.text(c, "Quelle qualité tu mets", 0, -h / 2 + 205, fx.SANS_B, 50, fx.WHITE, a, "c")
        fx.text(c, "en priorité en ce moment ?", 0, -h / 2 + 268, fx.SANS_B, 50, fx.WHITE, a, "c")
        q = fx.eo((lt - 0.35) / 0.3)
        fx.rrect(c, -250, h / 2 - 92, 500, 64, 14)
        c.set_source_rgba(*fx.BLUE, a * q)
        c.fill()
        fx.text(c, "Réponds en commentaire", 0, h / 2 - 48, fx.SANS_B, 36, fx.WHITE, a * q, "c")
    cv.draw(d)


ECR = None


def habille(f, g):
    """Image finale g (uint8 RGB) : transition → titre mur → motion design → écritures → sous-titres."""
    global ECR
    if ECR is None:
        ECR = ecr_events()
    t = g / FPS
    f = transition(g, f)
    if g >= F0[-1]:
        cv = fx.Canvas(np.ascontiguousarray(f))
        carte_fin(cv, t)
        return cv.out()
    mur = md_mur_lignes(t)
    need = mur is not None
    cv = None
    if need:
        cv = fx.Canvas(np.ascontiguousarray(f))
        serre = t >= tout(13, PUNCH[13][0][0])
        fx.fx_titre_mur(cv, 0.5, lignes=mur, dur=10, y=MUR_Y[serre], opacite=0.80, couleur=fx.NAVY)
    for md in (md_qualites, md_derriere, md_graphe):   # compte-tours retiré à la demande de Bene (v2)
        if not md_actif(md, t):
            continue
        c2 = cv if cv is not None else fx.Canvas(np.ascontiguousarray(f))
        if c2 is not None and md(c2, t):
            cv = c2
    if cv is not None:
        f = cv.out()
    f = np.array(f, copy=True)
    act = [ev for ev in ECR if ev["items"][0][0] - 0.05 <= t <= ev["fin"]]
    if act:
        f = blend(f, lambda c: [draw_ecr(c, t, ev) for ev in act], 180, 900)
    return blend(f, lambda c: draw_sub(c, t), SUB_Y - 90, SUB_Y + 40)


def md_actif(md, t):
    if md is md_qualites:
        return qual_etat(t) is not None
    if md is md_derriere:
        return any(t0 <= t <= t1 for t0, t1, _ in derriere_events())
    if md is md_graphe:
        return tw(7, "si") - 0.1 <= t <= seg_end(7)
    if md is md_compteur:
        return tw(10, "grosse") - 0.35 <= t <= seg_end(10) - 0.15
    return False


# ---------------------------------------------------------------- 4. son
def whoosh(sr, dur=0.5, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    x = rng.standard_normal(n).astype(np.float32)
    from scipy.signal import lfilter
    # filtre passe-bas dont la fréquence suit une cloche (souffle qui passe)
    y = np.zeros(n, np.float32)
    s = 0.0
    k = (0.015 + 0.35 * np.sin(np.pi * np.arange(n) / n) ** 2).astype(np.float32)
    for i_ in range(n):
        s += k[i_] * (x[i_] - s)
        y[i_] = s
    y = y * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return y / (np.abs(y).max() + 1e-9)


def impact(sr, dur=0.35):
    t = np.arange(int(dur * sr)) / sr
    f = 70 * np.exp(-t * 6) + 42
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 11)
    return (y / np.abs(y).max()).astype(np.float32)


def clic(sr, seed=4, grave=False):
    n = int(0.03 * sr)
    x = np.random.default_rng(seed).standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / sr * 160)
    y = np.diff(np.concatenate([[0], x])) * 0.6
    if grave:                                                # clic « off » plus sourd
        from scipy.signal import lfilter
        y = lfilter([0.25], [1, -0.75], y).astype(np.float32) * 1.6
    return y


def tick(sr):
    t = np.arange(int(0.06 * sr)) / sr
    return (np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 90) * 0.5).astype(np.float32)


def moteur(sr, dur=1.5, descente=False):
    t = np.arange(int(dur * sr)) / sr
    rpm = 38 + 120 * np.clip((t - 0.05) / 1.0, 0, 1) ** 0.8
    if descente:
        rpm = 158 - 115 * np.clip(t / 0.9, 0, 1) ** 0.7
    else:
        rpm = rpm + np.where(t > 1.05, 6 * np.sin(2 * np.pi * 14 * t), 0)
    ph = np.cumsum(rpm) / sr
    x = 2 * (ph % 1) - 1 + 0.5 * (2 * ((2 * ph) % 1) - 1)
    from scipy.signal import lfilter
    y = lfilter([0.08], [1, -0.92], x)
    y *= np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.3, 0, 1)
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def tissu(sr, dur=0.35, seed=7):
    n = int(dur * sr)
    x = np.random.default_rng(seed).standard_normal(n).astype(np.float32)
    from scipy.signal import lfilter
    y = lfilter([1, -1], [1, -0.6], x)
    y = lfilter([0.3], [1, -0.7], y) * np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def lufs(path):
    m = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])


VOIX = ("highpass=f=65,afftdn=nr=6.4,equalizer=f=3000:t=q:w=1.2:g=1.2,"
        "acompressor=ratio=2:threshold=-24dB:attack=10:release=150")


def son():
    SR = 48000
    # 1) voix : morceaux de la caméra (fondu 8 ms), bout à bout, ×1,05, chaîne « moins isolée »
    parts = []
    for a, b, *_ in P:
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", plan.CAM,
                                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                         capture_output=True).stdout, np.float32).copy()
        f_ = int(0.008 * SR)
        x[:f_] *= np.linspace(0, 1, f_)
        x[-f_:] *= np.linspace(1, 0, f_)
        parts.append(x)
    raw = os.path.join(WORK, "voix_brute.wav")
    with wave.open(raw, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(np.concatenate(parts), -1, 1) * 32767).astype(np.int16).tobytes())
    vx = os.path.join(WORK, "voix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"atempo={SP},{VOIX}", "-ar", str(SR),
                    "-ac", "1", vx], check=True)
    v = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", vx, "-f", "f32le", "-"],
                                     capture_output=True).stdout, np.float32).copy()
    buf = np.zeros(int(TOTAL * SR) + SR, np.float32)
    buf[:len(v)] += v
    # gain voix : -14 LUFS mesuré en stéréo (mono dupliqué)
    tmp = os.path.join(WORK, "voix_st.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vx, "-af", "pan=stereo|c0=c0|c1=c0", tmp], check=True)
    gain = 10 ** ((-14 - lufs(tmp)) / 20)
    buf *= gain
    ref = 0.18                                              # niveau de base des bruitages (discret sous la voix)

    def put(sig, at, g):
        j = int(at * SR)
        if j < 0:
            sig, j = sig[-j:], 0
        buf[j:j + len(sig)] += sig[:len(buf) - j] * g * ref

    # transitions
    for i, kind in TRANS.items():
        t = F0[i] / FPS
        if kind == "neon":
            put(whoosh(SR, 0.4, seed=i), t - 0.25, 0.9)
            put(impact(SR), t, 1.0)
        elif kind == "glisse":
            put(whoosh(SR, 0.35, seed=i + 20), t - 0.2, 1.1)
        elif kind == "passage":
            put(whoosh(SR, 0.45, seed=i + 40), t - 0.3, 0.9)
            put(tissu(SR), t - 0.15, 0.6)
    # MD1 interrupteurs : clic à chaque allumage / extinction
    for m in ("fort", "rapide", "endurant", "explosif"):
        put(clic(SR), tw(0, m), 1.3)
    for m in ("t'y", "perds", "es", "mauvais"):
        put(clic(SR, seed=9, grave=True), tw(4, m), 1.5)
    put(whoosh(SR, 0.3, seed=3), tw(4, "à") - 0.2, 0.5)
    # MD2 graphe
    put(whoosh(SR, 0.35, seed=5), tw(7, "si") - 0.25, 0.6)
    for k in range(4):
        put(tick(SR), tw(7, "Donc") + 2.4 * (k + 0.5) / 4, 0.5)
    # (compte-tours retiré en v2 : plus de bruitage moteur)
    # MD4 titre gravé sur le mur : « thump » grave sur chaque coupe
    put(impact(SR), seg_start(13), 0.8)
    put(impact(SR), tout(13, PUNCH[13][0][0]), 0.8)
    # écritures : petit tick à chaque bloc
    for ev in ecr_events():
        for t0, _ in ev["items"]:
            put(tick(SR), t0, 0.35)
        if ev.get("barre"):
            put(whoosh(SR, 0.2, seed=11), ev["barre"], 0.35)
    for t0, _, _ in derriere_events():                      # mots derrière : « thump » grave à l'apparition
        put(impact(SR), t0, 0.7)
    # carte de fin
    put(whoosh(SR, 0.4, seed=30), F0[-1] / FPS - 0.15, 0.6)
    put(clic(SR), F0[-1] / FPS + 0.35, 1.0)
    buf = buf[:int(TOTAL * SR)]
    mix = os.path.join(WORK, "mix_mono.wav")
    with wave.open(mix, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf, -1, 1) * 32767).astype(np.int16).tobytes())
    out = os.path.join(WORK, "mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mix, "-af",
                    "pan=stereo|c0=c0|c1=c0,alimiter=limit=0.89:level=false", "-ar", str(SR), out], check=True)
    print("son", out, "LUFS", lufs(out))
    return out


# ---------------------------------------------------------------- 5. final
def final(stills=None):
    basef = os.path.join(WORK, "base.mkv")
    if stills:
        from PIL import Image
        os.makedirs(os.path.join(WORK, "stills"), exist_ok=True)
        for T in stills:
            g = int(round(T * FPS))
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", basef, "-vf", f"select=eq(n\\,{g})", "-frames:v", "1",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            f = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
            Image.fromarray(habille(f, g)).save(os.path.join(WORK, "stills", f"s_{T:06.2f}.png"))
        return
    mix = os.path.join(WORK, "mix.wav")
    out = os.path.join(WORK, "BROUILLON_qualites_en_meme_temps.mp4" if DRAFT else "BENFIT_qualites_en_meme_temps.mp4")
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", basef, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", mix, "-map", "0:v", "-map", "1:a",
                           "-vf", FINAL_VF + ",format=yuv420p", "-c:v", "libx264", "-preset", "veryfast" if DRAFT else "slow",
                           "-crf", "24" if DRAFT else "12",
                           "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart",
                           "-shortest", out], stdin=subprocess.PIPE)
    sz = W * H * 3
    for g in range(TOTAL_F):
        buf = rd.stdout.read(sz)
        if len(buf) < sz:
            break
        wr.stdin.write(np.ascontiguousarray(habille(np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(), g)).tobytes())
        if g % 300 == 0:
            print("image", g, "/", TOTAL_F, flush=True)
    wr.stdin.close()
    wr.wait()
    print("ok", out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "base":
        base()
    elif cmd == "son":
        son()
    elif cmd == "stills":
        final([float(x) for x in sys.argv[2:]])
    elif cmd == "final":
        final()
    elif cmd == "info":
        for i in range(N):
            print(i, f"{seg_start(i):6.2f}-{seg_end(i):6.2f}", P[i][2], P[i][4] or "", P[i][5][:50])
        print("total", round(TOTAL, 2))
