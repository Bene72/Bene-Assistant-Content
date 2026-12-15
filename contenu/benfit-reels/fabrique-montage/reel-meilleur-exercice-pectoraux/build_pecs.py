"""Reel #21 « Le meilleur exercice pour les pectoraux » — face caméra canapé, 2 angles (15 déc. 2026).

Demande de Bene : SEULEMENT les coupes, le sound design, 2 animations max (tout compris) et les sous-titres ;
il gère le reste (pas d'étalonnage, pas de carte de fin, pas de transition).
Sous-titres : police Coda (ExtraBold, comme dans CapCut), palette « mélange 2 » : bleu nuit #141B3C, lilas #C9B8F5,
orange #FF7A2F.
Rendu en UNE SEULE PASSE (coupes + angles + animations + sous-titres → encodeur) :
  python plan.py ; python regard.py ; python align.py      → plan, regard.json, mots.json
  python build_pecs.py stills 2 20 40 …                    → images de contrôle ($WORK/stills)
  python build_pecs.py son                                 → voix « moins isolée » -14 LUFS + bruitages
  DRAFT=1 python build_pecs.py final                       → brouillon 720p (veryfast, CRF 23)
  python build_pecs.py final                               → rendu final 1080x1920, CRF 12 preset slow, AAC 320k
"""
import os, sys, json, subprocess, re, wave
import numpy as np
import cv2
import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.environ.get("EFFETS", os.path.join(HERE, "..", "effets")))
import effets as fx  # noqa: E402
import plan  # noqa: E402
import regard  # noqa: E402

WORK = os.environ.get("WORK", "/home/claude/work/pecs/out")
WAV = os.environ.get("WAV", "/home/claude/work/f/cam16.wav")
YUNET = os.environ.get("YUNET", "/home/claude/work/models/face/yunet.onnx")
W, H, FPS = 1080, 1920, 30
SP = plan.SPEED
DRAFT = os.environ.get("DRAFT") == "1"
os.makedirs(WORK, exist_ok=True)

# palette « mélange 2 » (demandée le 15 déc.)
NUIT = (0x14 / 255, 0x1B / 255, 0x3C / 255)
LILAS = (0xC9 / 255, 0xB8 / 255, 0xF5 / 255)
ORANGE = (1.0, 0x7A / 255, 0x2F / 255)

P = plan.plans(WAV)
MOTS = json.load(open(os.path.join(HERE, "mots.json")))
N = len(P)
F0 = [0]
acc = 0.0
for a, b, *_ in P:
    acc += (b - a) / SP
    F0.append(int(round(acc * FPS)))
NF = [F0[i + 1] - F0[i] for i in range(N)]
TOTAL_F = F0[-1]
TOTAL = TOTAL_F / FPS


def tout(i, ts):
    return F0[i] / FPS + (ts - P[i][0]) / SP


def tw(i, mot, n=1):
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


# ---------------------------------------------------------------- cadrage
# punch-ins : plan -> [(instant caméra, nouveau zoom)] (coupes sèches serré / large)
PUNCH = {
    1: [(17.10, 1.12), (22.00, 1.00)],      # « mais on va voir » / « Tout simplement »
    7: [(87.40, 1.10)],                     # « qui doit permettre »
    10: [(132.90, 1.12), (135.30, 1.00)],   # « puisque par exemple » / « mais toi tu vas te dire »
    12: [(149.10, 1.12)],                   # « et dont tu sens les résultats »
}
ZMIN_TEL = 1.10
_E = plan.energie(WAV)
ANGLES = {i: regard.angles(i, _E) for i in range(N)}
for _i, _l in ANGLES.items():                 # après recalage, pas de passage < 0,8 s sur un angle
    k = 1
    while k < len(_l):
        fin = _l[k + 1][0] if k + 1 < len(_l) else P[_i][1]
        if fin - _l[k][0] < 0.8 or _l[k][1] == _l[k - 1][1]:
            _l.pop(k)
        else:
            k += 1


def angle_at(i, ts):
    ang = ANGLES[i][0][1]
    for t0, a in ANGLES[i]:
        if ts >= t0:
            ang = a
    return ang


def zoom_at(i, ts, ang):
    z = P[i][3]
    for t0, z1 in PUNCH.get(i, []):
        if ts >= t0:
            z = z1
    if ang == "P":
        z = max(z, ZMIN_TEL)
    return z


def src(i, ang):
    a = P[i][0]
    if ang == "F":
        return plan.CAM, a
    return plan.TEL, a + plan.OFF_TEL


DEC = "scale=in_color_matrix=bt709:in_range=tv,format=rgb24"     # lecture BT.709 (sinon teintes décalées)


def read_frame(path, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", DEC,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(2560, 1440, 3)


def tete(i, ang):
    """Centre du visage (fraction de l'image) au milieu du plan i, par YuNet (cache tetes.json)."""
    cache = os.path.join(WORK, "tetes.json")
    d = json.load(open(cache)) if os.path.exists(cache) else {}
    key = f"{i}:{P[i][0]:.3f}:{ang}"
    if key not in d:
        path, s0 = src(i, ang)
        f = read_frame(path, s0 + (P[i][1] - P[i][0]) / 2)
        sm = cv2.resize(f[..., ::-1], (360, 640), interpolation=cv2.INTER_AREA)
        det = cv2.FaceDetectorYN.create(YUNET, "", (360, 640), 0.6)
        _, faces = det.detect(sm)
        if faces is not None and len(faces):
            r = max(faces, key=lambda r: r[2] * r[3])
            d[key] = [round(float((r[0] + r[2] / 2) / 360), 4), round(float((r[1] + r[3] / 2) / 640), 4)]
        else:
            d[key] = [0.5, 0.42]
        json.dump(d, open(cache, "w"), indent=0)
    return d[key]


def crop(f, z, cx, cy):
    h, w = f.shape[:2]
    cw, ch = w / z, h / z
    x0 = min(max(cx * w - cw / 2, 0), w - cw)
    y0 = min(max(cy * h - ch * 0.42, 0), h - ch)
    M = np.float32([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]])
    return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)


def frames():
    """Générateur des images de base (sans habillage), plan après plan, les 2 angles décodés en parallèle."""
    for i in range(N):
        dur = (P[i][1] - P[i][0]) + 0.2
        decs = {}
        for ang in ("F", "P"):
            path, s0 = src(i, ang)
            decs[ang] = [subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.3f}", "-t", f"{dur:.3f}", "-i", path,
                                           "-vf", f"setpts=(PTS-STARTPTS)/{SP},fps={FPS},{DEC}",
                                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE),
                         None, tete(i, ang)]
        sz = 1440 * 2560 * 3
        for k in range(NF[i]):
            for dd in decs.values():
                buf = dd[0].stdout.read(sz)
                if len(buf) == sz:
                    dd[1] = np.frombuffer(buf, np.uint8).reshape(2560, 1440, 3)
            ts = P[i][0] + k / FPS * SP
            ang = angle_at(i, ts)
            cx, cy = decs[ang][2]
            yield crop(decs[ang][1], zoom_at(i, ts, ang), cx, cy)
        for dd in decs.values():
            dd[0].stdout.close()
            dd[0].kill()
            dd[0].wait()


# ---------------------------------------------------------------- habillage
def blend(frame, draw_fn, y0=0, y1=H):
    hh = y1 - y0
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, hh)
    c = cairo.Context(s)
    c.translate(0, -y0)
    draw_fn(c)
    s.flush()
    a = np.ndarray((hh, W, 4), np.uint8, s.get_data())
    al = a[..., 3:4].astype(np.uint16)
    band = frame[y0:y1].astype(np.uint16)
    rgb = a[..., [2, 1, 0]].astype(np.uint16)
    frame[y0:y1] = ((band * (255 - al) + rgb * 255 + 127) // 255).clip(0, 255).astype(np.uint8)
    return frame


# --- sous-titres : Coda ExtraBold blanc, contour bleu nuit ; mots-clés en bloc lilas, mots chocs en bloc orange
SUB_Y = 1235
KEYS = {  # (plan, mot) -> couleur du bloc
    (0, "pectoraux."): "L", (0, "décliné."): "O",
    (1, "débat,"): "L", (1, "pas"): "O",
    (2, "objectif."): "O",
    (3, "morphologie"): "L", (3, "levier."): "L",
    (4, "55"): "L", (5, "70"): "L",
    (6, "barre"): "L", (6, "haltères."): "L",
    (7, "efficace"): "O", (7, "stimulation,"): "L", (7, "progression"): "L", (7, "exécution"): "L",
    (9, "charger"): "L", (9, "d'adaptation."): "L",
    (10, "toi,"): "O", (10, "ressenti,"): "L", (10, "décriés,"): "L", (10, "j'adore."): "O",
    (11, "sensations,"): "L", (11, "pumpé."): "L",
    (12, "bien"): "L", (12, "vois"): "O",
    (13, "profil"): "L", (13, "pourquoi"): "O",
}
SKIP = {":", "«", "»"}


def sous_titres():
    rows = []
    for i in range(N):
        seen = set()
        for m, ts in MOTS[i]:
            if m in SKIP:
                continue
            kw = KEYS.get((i, m)) if (i, m) not in seen else None
            if kw:
                seen.add((i, m))
            rows.append((m.replace("\u00a0", " "), tout(i, ts), kw, i))
    lines, cur = [], []
    for j, (m, t, kw, i) in enumerate(rows):
        cur.append((m, t, kw))
        nxt = rows[j + 1] if j + 1 < len(rows) else None
        n = sum(len(x[0]) + 1 for x in cur)
        nn = n + (len(nxt[0]) if nxt else 0)
        if len(cur) >= 4 or nn > 22 or (m[-1] in ".,?" and len(cur) >= 2) or nxt is None or \
                (nxt and nxt[1] - t > 0.7):
            lines.append(cur)
            cur = []
    res = []
    for k, L in enumerate(lines):
        s = L[0][1] - 0.04
        e = lines[k + 1][0][1] - 0.04 if k + 1 < len(lines) else TOTAL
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
    size = 62
    fx.font(c, fx.SANS_B, size)
    sp = c.text_extents(" ").x_advance
    widths = [c.text_extents(m).x_advance + (30 if kw else 0) for m, _, kw in L]
    tot = sum(widths) + sp * (len(L) - 1)
    sc = min(1.0, 920 / tot)
    a = min(1.0, (t - s) / 0.08)
    c.save()
    c.translate(W / 2, SUB_Y)
    c.scale(sc, sc)
    x = -tot / 2
    for (m, tm, kw), w_ in zip(L, widths):
        on = kw and t >= tm - 0.02                          # le bloc s'allume quand le mot est dit
        tx = x + (15 if kw else 0)
        if on:
            fx.rrect(c, x, -size * 0.92, w_, size * 1.22, 10)
            c.set_source_rgba(*(ORANGE if kw == "O" else LILAS), a)
            c.fill()
        c.move_to(tx, 0)
        c.text_path(m)
        if on:
            c.set_source_rgba(*NUIT, a)
            c.fill()
        else:
            c.set_source_rgba(*NUIT, a)
            c.set_line_width(10)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.stroke_preserve()
            c.set_source_rgba(1, 1, 1, a)
            c.fill()
        x += w_ + sp
    c.restore()


# --- ANIMATION 1 : bras de levier — « 55 CM » puis « 70 CM » en blocs bleu nuit (Anton), trait lilas
def anim1_events():
    return dict(items=[(tw(4, "bras"), "BRAS + AVANT-BRAS", 64), (tw(4, "55"), "55 CM", 150), (tw(5, "70"), "70 CM", 150)],
                fin=tw(6, "haltères") + 0.75)


def draw_anim1(c, t, ev):
    items, fin = ev["items"], ev["fin"]
    if t < items[0][0] - 0.05 or t > fin:
        return
    out = fx.eio((t - (fin - 0.25)) / 0.25)
    x, y = 64, 300
    for k, (t0, txt, size) in enumerate(items):
        p = fx.eo((t - t0 + 0.04) / 0.22)
        y += size * 1.12 if k else 0
        if p <= 0:
            continue
        fx.font(c, fx.NUM, size)
        w_ = c.text_extents(txt).x_advance
        x0 = x + 18 - (1 - p) * 50
        c.rectangle(x0 - 18, y - size * 0.92, (w_ + 36) * p, size * 1.12)
        c.set_source_rgba(*NUIT, 0.95 * (1 - out))
        c.fill()
        c.move_to(x0, y)
        c.text_path(txt)
        c.set_source_rgba(1, 1, 1, p * (1 - out))
        c.fill()
        if k == 2:                                           # 70 cm souligné lilas : « pas le même rapport »
            q = fx.eo((t - tw(6, "pas") + 0.05) / 0.3)
            c.rectangle(x0 - 18, y + size * 0.2, (w_ + 36) * q, 10)
            c.set_source_rgba(*LILAS, 1 - out)
            c.fill()
        if k == 2:                                           # « ≠ » entre les deux tailles
            q = fx.eo((t - t0 - 0.15) / 0.25)
            if q > 0:                                        # Anton n'a pas le glyphe « ≠ » : dessiné au trait
                cx_, cy_ = x0 + w_ + 80, y - size * 0.40
                c.set_source_rgba(*ORANGE, q * (1 - out))
                c.set_line_width(14)
                c.set_line_cap(cairo.LINE_CAP_ROUND)
                for dy in (-17, 17):
                    c.move_to(cx_ - 34, cy_ + dy)
                    c.line_to(cx_ + 34, cy_ + dy)
                c.move_to(cx_ + 18, cy_ - 44)
                c.line_to(cx_ - 18, cy_ + 44)
                c.stroke()


# --- ANIMATION 2 : la liste qui s'allume DERRIÈRE lui — STIMULATION / PROGRESSION / EXÉCUTION
LISTE = (("STIMULATION", "stimulation"), ("PROGRESSION", "progression"), ("EXÉCUTION", "exécution"))


def anim2_etat(t):
    t1, t2 = tw(7, "permettre") - 0.05, seg_end(7) - 0.03
    if not t1 <= t <= t2:
        return None
    a_in = fx.eo((t - t1) / 0.25) * (1 - fx.eio((t - (t2 - 0.2)) / 0.2))
    return a_in, [fx.eo((t - tw(7, m) + 0.03) / 0.12) for _, m in LISTE]


def anim2(cv, t):
    st = anim2_etat(t)
    if st is None:
        return False
    a_in, ons = st

    def d(c):
        size = 400
        while max(fx.tw(c, q, fx.NUM, size) for q, _ in LISTE) > W - 90:
            size -= 4
        pas = size * 0.95
        y = 560 - pas + size * 0.37
        for (q, _), e in zip(LISTE, ons):
            col = tuple(NUIT[k] * e + LILAS[k] * (1 - e) for k in range(3))
            fx.text(c, q, W / 2 - fx.tw(c, q, fx.NUM, size) / 2, y, fx.NUM, size, col, a_in * (0.55 + 0.4 * e))
            y += pas
    fx._behind(cv, d)
    return True


A1 = None


def habille(f, g):
    global A1
    if A1 is None:
        A1 = anim1_events()
    t = g / FPS
    if anim2_etat(t) is not None:
        cv = fx.Canvas(np.ascontiguousarray(f))
        anim2(cv, t)
        f = cv.out()
    f = np.array(f, copy=True)
    if A1["items"][0][0] - 0.05 <= t <= A1["fin"]:
        f = blend(f, lambda c: draw_anim1(c, t, A1), 120, 760)
    return blend(f, lambda c: draw_sub(c, t), SUB_Y - 95, SUB_Y + 45)


# ---------------------------------------------------------------- son
def whoosh(sr, dur=0.5, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    x = rng.standard_normal(n).astype(np.float32)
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


def clic(sr, seed=4):
    n = int(0.03 * sr)
    x = np.random.default_rng(seed).standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / sr * 160)
    return np.diff(np.concatenate([[0], x])) * 0.6


def tick(sr):
    t = np.arange(int(0.06 * sr)) / sr
    return (np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 90) * 0.5).astype(np.float32)


def lufs(path):
    m = subprocess.run(["ffmpeg", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])


VOIX = ("highpass=f=65,afftdn=nr=6.4,equalizer=f=3000:t=q:w=1.2:g=1.2,"
        "acompressor=ratio=2:threshold=-24dB:attack=10:release=150")


def son():
    SR = 48000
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
    tmp = os.path.join(WORK, "voix_st.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vx, "-af", "pan=stereo|c0=c0|c1=c0", tmp], check=True)
    buf *= 10 ** ((-14 - lufs(tmp)) / 20)
    ref = 0.18

    def put(sig, at, g):
        j = int(at * SR)
        if j < 0:
            sig, j = sig[-j:], 0
        buf[j:j + len(sig)] += sig[:len(buf) - j] * g * ref

    # accroche : petit « thump » sur « décliné » (la fausse promesse)
    put(impact(SR), tw(0, "décliné"), 0.7)
    # punch-ins : souffle très court sur chaque recadrage
    for i, lst in PUNCH.items():
        for t0, _ in lst:
            put(whoosh(SR, 0.22, seed=int(t0)), tout(i, t0) - 0.12, 0.45)
    # animation 1 : tick à chaque bloc, impact sur « ≠ »
    ev = anim1_events()
    for t0, _, _ in ev["items"]:
        put(tick(SR), t0, 0.5)
    put(impact(SR), ev["items"][2][0] + 0.15, 0.6)
    put(whoosh(SR, 0.25, seed=12), ev["fin"] - 0.25, 0.35)
    # animation 2 : whoosh à l'apparition de la liste, clic à chaque mot qui s'allume
    put(whoosh(SR, 0.3, seed=3), tw(7, "permettre") - 0.2, 0.5)
    for _, m in LISTE:
        put(clic(SR), tw(7, m), 1.3)
    buf = buf[:int(TOTAL * SR)]
    mix = os.path.join(WORK, "mix_mono.wav")
    with wave.open(mix, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf, -1, 1) * 32767).astype(np.int16).tobytes())
    out = os.path.join(WORK, "mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mix, "-af",
                    "pan=stereo|c0=0.7071*c0|c1=0.7071*c0,volume=1.4125,alimiter=limit=0.89:level=false",
                    "-ar", str(SR), out], check=True)
    print("son", out, "LUFS", lufs(out))
    return out


# ---------------------------------------------------------------- rendu (une seule passe)
def stills(ts):
    from PIL import Image
    os.makedirs(os.path.join(WORK, "stills"), exist_ok=True)
    for T in ts:
        g = int(round(T * FPS))
        i = max(k for k in range(N) if F0[k] <= g)
        k = g - F0[i]
        tsrc = P[i][0] + k / FPS * SP
        ang = angle_at(i, tsrc)
        path, s0 = src(i, ang)
        f = crop(read_frame(path, s0 + k / FPS * SP), zoom_at(i, tsrc, ang), *tete(i, ang))
        Image.fromarray(habille(f, g)).save(os.path.join(WORK, "stills", f"s_{T:06.2f}.jpg"), quality=88)


def final():
    mix = os.path.join(WORK, "mix.wav")
    out = os.path.join(WORK, "BROUILLON_pectoraux_720p.mp4" if DRAFT else "BENFIT_meilleur_exercice_pectoraux.mp4")
    vf = "scale=720:1280:flags=lanczos," if DRAFT else ""
    vf += "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", mix, "-map", "0:v", "-map", "1:a", "-vf", vf,
                           "-c:v", "libx264", "-preset", "veryfast" if DRAFT else "slow", "-crf", "23" if DRAFT else "12",
                           "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart",
                           "-shortest", out], stdin=subprocess.PIPE)
    for g, f in enumerate(frames()):
        wr.stdin.write(np.ascontiguousarray(habille(f, g)).tobytes())
        if g % 300 == 0:
            print("image", g, "/", TOTAL_F, flush=True)
    wr.stdin.close()
    wr.wait()
    print("ok", out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "son":
        son()
    elif cmd == "stills":
        stills([float(x) for x in sys.argv[2:]])
    elif cmd == "final":
        final()
    elif cmd == "info":
        for i in range(N):
            print(i, f"{seg_start(i):6.2f}-{seg_end(i):6.2f}", ANGLES[i], P[i][5][:50])
        print("total", round(TOTAL, 2))
