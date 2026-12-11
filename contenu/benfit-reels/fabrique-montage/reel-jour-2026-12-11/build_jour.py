"""Reel du 11 déc. 2026 — v2 : T2B +1 s avec sticker + numéro de rep, clones en canon sur l'arraché haltère.
 (VID_20261211_063226_117_bsl.mp4, 1 min 45) — 19,5 s, style « simple et efficace »
+ motion design et transitions des références aimées (demande de Bene : « motions design, effets de transitions, stylé
comme ceux que je t'ai fait voir »).
Base : `reel-court-simple/build_court.py` (salle sombre, mots sur fond noir, écran partagé, fondus, têtes floutées).
Ajouts :
  - squat : titre « TRAINING » gravé sur le mur derrière lui (réf. PUSH DAY) puis compte-tours RPE 9/10 (Supra) ;
  - SkiErg → arraché haltère : passage devant l'objectif (tr_passage) ;
  - → toes-to-bar : néon orange (+ impact) ;
  - fin (il marche vers la caméra) : « BEN&FIT » en lettres empilées sur le bord droit, lueur bleue + traînée (réf. zain_en5).
Sound design : whoosh / impact / régime moteur / clic sur chaque effet ; sons du rush en fond (-20 LUFS, son tendance ajouté par Bene).
  python build_jour.py [stills T…]     ($SRC, $WORK)"""
import os, sys, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FAB = os.path.join(HERE, "..")
for d in ("reel-court-simple", "effets", "reel-weightlifting"):
    sys.path.insert(0, os.path.join(FAB, d))
os.environ.setdefault("SRC", "/home/claude/j11/src.mp4")
os.environ.setdefault("WORK", "/home/claude/j11/out")
import build_court as bc  # noqa: E402
import effets as fx  # noqa: E402
from build_weightlifting import neon, whoosh, impact  # noqa: E402

W, H, FPS = bc.W, bc.H, bc.FPS
SRC, WORK = os.environ["SRC"], os.environ["WORK"]

# (type, durée, source, entrée)
PLAN = [("split", 2.5, (27.20, 41.00), None),      # squat lourd (haut) + SkiErg (bas)
        ("mots", 1.5, ["NO", "DAYS", "OFF"], None),
        ("clip", 3.0, 22.80, None),                # squat : titre sur le mur puis compte-tours
        ("clip", 2.5, 46.00, None),                # SkiErg
        ("clip", 3.0, 75.20, "passage"),           # arraché haltère — v2 : clones en canon
        ("mots", 1.5, ["KEEP", "GOING"], None),
        ("clip", 4.0, 95.10, "neon"),              # toes-to-bar, 3 reps (v2 : +1 s) — contour sticker au sommet de chaque rep
        ("clip", 2.5, 101.30, None)]               # il marche vers la caméra + BEN&FIT vertical, fondu au noir
TR = 9                                             # 0,3 s de transition


def starts():
    t, st = 0.0, []
    for p in PLAN:
        st.append(t)
        t += p[1]
    return st, t


ST, TOTAL = starts()


# ---------- « BEN&FIT » vertical lumineux (calque fixe, dessiné une fois) ----------
def calque_vertical(mot="BEN&FIT"):
    font = ImageFont.truetype(bc.FONT, 150)
    pas = 158
    y0 = (H - pas * len(mot)) / 2 - 60

    def masque(dx):
        im = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(im)
        y = y0
        for c in mot:
            w_ = d.textlength(c, font=font)
            d.text((W - 110 - w_ / 2 - dx, y), c, font=font, fill=255)
            y += pas
        return np.asarray(im).astype(np.float32) / 255
    net = masque(0)
    trainee = sum(masque(dx) * 0.5 * (1 - k / 7) for k, dx in enumerate(range(8, 100, 13)))
    lueur = sum(np.asarray(Image.fromarray((net * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255 * g
                for r, g in ((6, 0.9), (22, 0.6), (55, 0.35)))
    bleu = np.array([46, 107, 255], np.float32)
    col = np.zeros((H, W, 3), np.float32)
    a = np.zeros((H, W), np.float32)
    for m, c, k in ((np.clip(trainee, 0, 1), bleu, 0.55), (np.clip(lueur, 0, 1), bleu, 0.85), (net, np.array([240, 246, 255], np.float32), 1.0)):
        kk = m * k
        col = col * (1 - kk[..., None]) + c * kk[..., None]
        a = a + kk * (1 - a)
    return col, a


VERT = None


def vertical(f, t, dur):
    global VERT
    if VERT is None:
        VERT = calque_vertical()
    col, a = VERT
    e = min(1.0, t / 0.12)                          # arrive sur un clic (très court), reste
    k = (a * e)[..., None]
    return (f * (1 - k) + col * k).astype(np.uint8)


# ---------- habillage par plan ----------
def habille(i, k, f):
    t = k / FPS
    if i == 2:                                      # squat
        if t < 1.4:
            cv = fx.Canvas(f)
            fx.fx_titre_mur(cv, t, lignes=("TRAINING",), y=470, dur=1.4)
            return cv.out()
        cv = fx.Canvas(f)
        fx.fx_compteur(cv, t - 1.4, valeur=9, affiche="9/10", label="RPE", dur=1.6, cx=250, cy=1330, R=200)
        return cv.out()
    if i == 6:                                      # toes-to-bar : sticker + numéro de rep au sommet de chaque rep
        for r, pic in enumerate(PICS_T2B):
            if 0 <= t - pic <= 0.55:
                cv = fx.Canvas(f)
                fx.fx_decoupe(cv, t - pic, dur=0.55, note="", doodles=False, dim=0.30)
                return cv.out()                      # v3 : plus de numéro de rep (Bene : « enlève le décompte »)
        return f
    if i == 7:
        return vertical(f, t, PLAN[7][1])
    return f


PICS_T2B = [0.28, 2.02, 3.45]                       # sommets des reps (95,4 / 97,1 / 98,6 s), sticker 0,55 s


def compteur_rep(f, n, t):
    """Numéro de la rep en grand (Anton blanc, contour marine), à droite de lui, arrive en 0,08 s."""
    im = Image.fromarray(f)
    d = ImageDraw.Draw(im)
    ft = ImageFont.truetype(bc.FONT, int(330 * min(1.0, 0.85 + t / 0.5)))
    txt = f"{n}"
    w_ = d.textlength(txt, font=ft)
    d.text((W - 170 - w_ / 2, 760), txt, font=ft, fill=(255, 255, 255), stroke_width=10, stroke_fill=(10, 32, 107))
    return np.asarray(im)


# ---------- clones en canon sur l'arraché haltère (v2) ----------
CLONE_RETARDS = [(8, -330), (16, 330)]            # (retard en images, décalage px)


def plaque_db():
    """Image vide du plan haltères : pour chaque pixel, la 1re image où Bene n'y est pas (il entre par la droite)."""
    import segmentation
    import cv2
    plaque, reste = None, None
    for t in (73.0, 71.5, 72.0, 72.5, 76.5, 79.5):
        f = bc._lire(t, 0.04)[0]
        m = cv2.dilate((segmentation.mask(f) > 0.3).astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
        if plaque is None:
            plaque, reste = f.copy(), m
        else:
            prend = reste & ~m
            plaque[prend] = f[prend]
            reste &= m
    return plaque


def plan_frames(i):
    p = PLAN[i]
    kind, dur = p[0], p[1]
    n = int(round(dur * FPS))
    if kind == "mots":
        return [bc.carte_mots(p[2], k, n) for k in range(n)]
    if kind == "split":
        hh = H // 2
        a = bc.lire(p[2][0], dur, hh, crop=(H - hh) // 2)
        b = bc.lire(p[2][1], dur, hh, crop=(H - hh) // 2 + 120)
        out = []
        for k in range(n):
            f = np.concatenate([a[min(k, len(a) - 1)], b[min(k, len(b) - 1)]], 0)
            f[hh - 3:hh + 3] = 0
            f = bc.cinema(f)
            if k < 12:
                f = (f * (k / 12)).astype(np.uint8)
            out.append(f)
        return out
    if i == 4:
        return clones_db(p, n)
    c = bc.lire(p[2], dur)
    out = []
    for k in range(n):
        f = bc.cinema(c[min(k, len(c) - 1)])
        f = habille(i, k, f)
        if i == len(PLAN) - 1 and k >= n - 18:
            f = (f * ((n - k) / 18)).astype(np.uint8)
        out.append(f)
    return out


def clones_db(p, n):
    import segmentation
    avance = max(r for r, _ in CLONE_RETARDS)
    c = bc.lire(p[2] - avance / FPS, p[1] + avance / FPS)
    plaque = plaque_db()
    cache = {}

    def m(j):
        if j not in cache:
            cache[j] = fx.masque_plaque(c[j], plaque, None, person=segmentation.mask(c[j]))
        return cache[j]
    out = []
    for k in range(n):
        j = min(k + avance, len(c) - 1)
        f = c[j]
        if k >= 6:                                       # les clones arrivent juste après le passage
            f = fx.fx_double(f, m(j), [(c[j - r], m(j - r), dx) for r, dx in CLONE_RETARDS])
        out.append(bc.cinema(f))
    return out


def frames(only=None):
    prev = None
    for i in range(len(PLAN)):
        if only is not None and not any(ST[i] <= x < ST[i] + PLAN[i][1] for x in only):
            prev = None
            continue
        fr = plan_frames(i)
        entree = PLAN[i][3]
        if entree == "passage" and prev is not None:          # passage devant l'objectif : à cheval sur la coupe
            h = TR // 2
            a_img, b_img = prev[-1], fr[0]
            for k in range(h):
                fr[k] = fx.tr_passage(a_img, b_img, 0.5 + (k + 0.5) / TR)
            yield from (("fin", x) for x in [fx.tr_passage(a_img, b_img, (k + 0.5) / TR) for k in range(TR - h)])
        elif entree == "neon":
            for k in range(TR // 2):
                fr[k] = neon(fr[k], (k + 0.5) / (TR // 2))
        if i + 1 < len(PLAN) and PLAN[i + 1][3] == "neon":
            for k in range(TR // 2):
                j = len(fr) - TR // 2 + k
                fr[j] = neon(fr[j], (k + 0.5) / (TR // 2))
        if i + 1 < len(PLAN) and PLAN[i + 1][3] == "passage":
            prev = fr
            fr = fr[:-(TR - TR // 2)]                          # la fin du plan est remplacée par le passage
        else:
            prev = fr
        for f in fr:
            yield ("img", f)


# ---------- sons ----------
def moteur(sr, dur=1.5):
    t = np.arange(int(dur * sr)) / sr
    rpm = 38 + 120 * np.clip((t - 0.05) / 1.0, 0, 1) ** 0.8
    rpm = rpm + np.where(t > 1.05, 6 * np.sin(2 * np.pi * 14 * t), 0)
    ph = np.cumsum(rpm) / sr
    x = 2 * (ph % 1) - 1 + 0.5 * (2 * ((2 * ph) % 1) - 1)
    from scipy.signal import lfilter
    y = lfilter([0.08], [1, -0.92], x)
    y *= np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.3, 0, 1)
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def clic(sr):
    n = int(0.03 * sr)
    x = np.random.default_rng(4).standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / sr * 160)
    return np.diff(np.concatenate([[0], x])) * 0.6


def audio():
    SR = 48000
    buf = np.zeros(int(TOTAL * SR) + SR, np.float32)

    def put(sig, at, g):
        j = int(at * SR)
        if j < 0:
            sig, j = sig[-j:], 0
        buf[j:j + len(sig)] += sig[:len(buf) - j] * g
    for i, p in enumerate(PLAN):
        t, dur = ST[i], p[1]
        if p[0] == "mots":
            for w in range(len(p[2])):
                put(clic(SR), t + w * dur / len(p[2]), 0.25)
            continue
        for s in (p[2] if p[0] == "split" else (p[2],)):
            x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-t", f"{dur:.3f}", "-i", SRC, "-ac", "1",
                                              "-ar", str(SR), "-af", "highpass=f=80", "-f", "f32le", "-"],
                                             capture_output=True).stdout, np.float32).copy()
            f_ = int(0.02 * SR)
            x[:f_] *= np.linspace(0, 1, f_)
            x[-f_:] *= np.linspace(1, 0, f_)
            put(x, t, 0.5 / (2 if p[0] == "split" else 1))
        if p[3] == "passage":
            put(whoosh(SR, 0.45, seed=i), t - 0.3, 0.22)
        if p[3] == "neon":
            put(whoosh(SR, 0.4, seed=i), t - 0.25, 0.18)
            put(impact(SR), t, 0.2)
    put(impact(SR), ST[2], 0.15)                       # titre sur le mur : « thump » sur la coupe
    put(clic(SR), ST[2] + 1.4, 0.25)                   # compte-tours
    put(moteur(SR), ST[2] + 1.45, 0.10)
    put(whoosh(SR, 0.3, seed=12), ST[4] + 6 / FPS - 0.12, 0.15)   # clones : swish à l'apparition
    for pic in PICS_T2B:                               # toes-to-bar : clic + impact léger à chaque sommet
        put(clic(SR), ST[6] + pic, 0.3)
        put(impact(SR), ST[6] + pic, 0.08)
    put(clic(SR), ST[7], 0.3)                          # BEN&FIT vertical
    put(whoosh(SR, 0.3, seed=9), ST[7] - 0.1, 0.12)
    buf = buf[:int(TOTAL * SR)]
    tmp = os.path.join(WORK, "jour_raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    out = os.path.join(WORK, "jour_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-20:TP=-2:LRA=11,pan=stereo|c0=0.708*c0|c1=0.708*c0",
                    "-ar", str(SR), out], check=True)
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    v = os.path.join(WORK, "jour_v.mp4")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                           "-preset", "slow", "-crf", "12", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", v], stdin=subprocess.PIPE)
    n = 0
    for _, f in frames():
        wr.stdin.write(np.ascontiguousarray(f).tobytes())
        n += 1
    wr.stdin.close()
    wr.wait()
    final = os.path.join(WORK, "BENFIT_seance_2026-12-11.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", audio(), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, n / FPS, "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        ts = [float(x) for x in sys.argv[2:]]
        k = 0
        imgs = []
        for _, f in frames():
            T = k / FPS
            if any(abs(T - x) < 0.5 / FPS for x in ts):
                imgs.append(Image.fromarray(f).resize((270, 480)))
            k += 1
        o = Image.new("RGB", (270 * len(imgs), 480))
        for j, im in enumerate(imgs):
            o.paste(im, (270 * j, 0))
        o.save(os.path.join(WORK, "stills.png"))
    else:
        video()
