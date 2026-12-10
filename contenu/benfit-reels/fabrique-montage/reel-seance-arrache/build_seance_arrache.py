"""Reel #18 — SÉANCE ARRACHÉ + ÉPAULES (10 déc. 2026, VID_20261210_080316_936_bsl.mp4, 2 min 53, 60 i/s, déjà mis bout à bout par Bene).

Demande : « sélectionner les moments forts, cut, motion design + sound design, très humain, 3–4 animations, 70–80 s ».
Montage à la Bene (DA reels-entrainement) : répétitions entières à vitesse réelle, coupes franches entre les reps, ordre de la séance,
aucun zoom / ralenti / flou. Le raté (« oh sh*t ») et les échanges avec le pote sont gardés : c'est ce qui fait humain.
  - Transitions : néon orange + whoosh + impact sur les 3 grands changements (Bene → le pote, haltéro → épaules, → biceps du pote),
    glissé + whoosh sur les changements de plan, coupe sèche entre deux reps du même plan.
  - 4 motion designs : titre « TRAINING » derrière Bene (« SNATCH DAY » en v1 : Bene préfère « Training », c'est une séance complète) (placement) · compte-tours RPE sur l'arraché lourd ·
    lignes manga + bulle « OH SH*T ! » sur le raté (ses mots) · contour sticker blanc sur le développé haltères.
  - v2 (10 déc., 22 h, demande de Bene) : **double / clones en canon** sur le développé haltères (2 copies nettes décalées,
    0,27 s et 0,53 s de retard, haltères compris grâce à une plaque vide du même plan), swish + clic.
  - Sound design : chaque animation a son son (whoosh titre, régime moteur, impact manga, « snap » sticker), « hit » grave sur
    la réception lourde, sons d'origine ramenés au même niveau, -14 LUFS, pas de musique.
  python build_seance_arrache.py plan | stills T… | (rien) → vidéo        ($SRC, $WORK)
"""
import os, sys, subprocess, math, re, wave
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
sys.path.insert(0, os.path.join(HERE, "..", "reel-weightlifting"))
sys.path.insert(0, os.path.join(HERE, "..", "reel-running-matin"))
import effets as fx  # noqa: E402
from build_weightlifting import neon, whoosh, impact  # noqa: E402
from build_running import glisse  # noqa: E402

SRC = os.environ.get("SRC", "/home/claude/reel/src.mp4")
WORK = os.environ.get("WORK", "/home/claude/reel/out")
W, H, FPS, SFPS = 1080, 1920, 30, 60
TR = 0.40

# (début s, fin s, type de coupe à l'entrée : None / "sec" / "glisse" / "neon")
SEG_S = [(11.00, 16.40, None),      # 0 arraché n°1 (titre pendant la mise en place)
         (18.30, 26.80, "sec"),     # 1 arraché n°2 + squat bras tendus
         (36.25, 43.40, "neon"),    # 2 le pote : tirages de face
         (44.60, 50.00, "glisse"),  # 3 le pote de profil (« you do it »)
         (54.45, 60.00, "glisse"),  # 4 arraché, autre angle
         (66.00, 71.00, "sec"),     # 5 arraché suivant
         (78.20, 82.40, "glisse"),  # 6 arraché lourd (raccourci le 10 déc.), 3e angle → compte-tours RPE
         (90.25, 95.05, "sec"),     # 7 le raté + « oh sh*t »
         (95.30, 102.00, "neon"),   # 8 développé haltères → sticker
         (114.00, 122.00, "glisse"),# 9 élévations latérales
         (138.00, 143.50, "glisse"),# 10 machine
         (157.25, 164.40, "neon")]  # 11 curls du pote + leur échange


def _snap_all():
    """Cale chaque point de coupe sur l'endroit le plus calme du son (±60 ms)."""
    sr = 16000
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                                     capture_output=True, check=True).stdout, np.int16).astype(np.float32)

    def calm(t):
        best, bt = 1e18, t
        for d in np.arange(-0.06, 0.061, 1 / SFPS):
            j = int((t + d) * sr)
            e = float(np.mean(a[max(0, j - 160):j + 160] ** 2))
            if e < best:
                best, bt = e, t + d
        return bt
    return [(int(round(calm(a_) * SFPS)), int(round(calm(b_) * SFPS)), k) for a_, b_, k in SEG_S]


SEG = _snap_all()
NEON_AT = {i for i, s in enumerate(SEG) if s[2] == "neon"}


def starts():
    st, t = [], 0
    for a, b, _ in SEG:
        st.append(t)
        t += (b - a) // 2
    return st, t


ST, TOTAL = starts()


def at(i, s):
    """Temps source s (dans le plan i) → temps du montage."""
    return (ST[i] + (s * SFPS - SEG[i][0]) / 2) / FPS


VF = f"scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int"


def stream(a, b, p=2):
    """Images du plan [a, b[ (numéros d'image source), une sur p. Recherche rapide (-ss avant -i, précise à l'image)."""
    sel = f"select='not(mod(n\\,{p}))'"
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a / SFPS:.4f}", "-i", SRC, "-vf", f"{sel},{VF}", "-vsync", "0",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    sz = W * H * 3
    n = (b - a) // p
    last = None
    for _ in range(n):
        buf = pr.stdout.read(sz)
        if len(buf) < sz:
            break
        last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield last
        n -= 1
    pr.stdout.close()
    pr.wait()
    for _ in range(n):
        yield last


def one(idx):
    return next(stream(idx, idx + 2))


# Double / clones en canon sur le développé haltères (demande du 10 déc., 22 h) : caméra fixe, plaque vide à 113,3 s
CLONE = (at(8, 96.0), at(8, 98.45))
CLONE_RETARDS = [(8, -330), (16, 330)]           # (retard en images à 30 i/s, décalage en px)
_masques = {}


def _masque(k, f):
    if k not in _masques:
        import segmentation
        if "plaque" not in _masques:
            _masques["plaque"] = one(int(round(113.3 * SFPS)))
        _masques[k] = fx.masque_plaque(f, _masques["plaque"], (240, 150, 840, 1560), person=segmentation.mask(f))
    return _masques[k]


# (temps montage, durée, nom)
MOTION = [(at(0, 11.05), 2.55, "titre"),
          (at(6, 79.45), 2.80, "compteur"),
          (at(7, 92.80), 1.20, "manga"),
          (at(8, 98.70), 1.60, "sticker")]


def habille(f, T):
    act = [(T - t0, d, n) for t0, d, n in MOTION if 0 <= T - t0 <= d]
    if not act:
        return f
    cv = fx.Canvas(f)
    for t, d, n in act:
        if n == "titre":
            fx.fx_derriere(cv, t, lignes=("TRAINING",), face=fx.NUM, y=900, interligne=1.0,
                           dur=d, step=0.25, color=fx.WHITE, max_size=330)
        elif n == "compteur":
            fx.fx_compteur(cv, t, valeur=9, affiche="9/10", label="RPE", dur=d, cx=265, cy=1220, R=215)
        elif n == "manga":
            fx.fx_manga_lignes(cv, t, cx=560, cy=640, vide=330, dur=d)
            fx.fx_manga_bulle(cv, t - 0.06, mot="OH SH*T !", cx=560, cy=1560, dur=d - 0.06)
        elif n == "sticker":
            fx.fx_decoupe(cv, t, dur=d, note="", doodles=False, dim=0.30)
    return cv.out()


def render(only=None):
    half = int(round(TR / 2 * FPS))
    prev_last = None
    for i, (a, b, kind) in enumerate(SEG):
        n = (b - a) // 2
        nk = SEG[i + 1][2] if i + 1 < len(SEG) else None
        trans_out = nk in ("neon", "glisse")
        if only is not None and not any(ST[i] / FPS - 0.5 <= x < (ST[i] + n) / FPS + 0.5 for x in only):
            prev_last = one(b - 2)
            continue
        nxt0 = one(SEG[i + 1][0]) if nk == "glisse" else None
        last = None
        hist = []
        for k, f in enumerate(stream(a, b)):
            last = f
            hist.append(f)
            if i == 8 and CLONE[0] <= (ST[i] + k) / FPS < CLONE[1] and (only is None or any(abs((ST[i] + k) / FPS - x) < 0.5 / FPS for x in only)):
                f = fx.fx_double(f, _masque(k, f), [(hist[k - r], _masque(k - r, hist[k - r]), dx) for r, dx in CLONE_RETARDS])
            g = ST[i] + k
            T = g / FPS
            if only is not None and not any(abs(T - x) < 0.5 / FPS for x in only):
                continue
            if kind in ("neon", "glisse") and k < half:
                u = (k + 0.5) / half
                f = neon(f, u) if kind == "neon" else glisse(prev_last, f, u, 1 if i % 2 else -1)
            if trans_out and k >= n - half:
                u = (k - n + 0.5) / half
                f = neon(f, u) if nk == "neon" else glisse(f, nxt0, u, 1 if (i + 1) % 2 else -1)
            yield T, habille(np.ascontiguousarray(f), T)
        prev_last = last if last is not None else one(b - 2)


# ------------------------------------------------------------------ bruitages (générés en code)
def moteur(sr, dur=1.7):
    """Montée de régime moteur (compte-tours) : dents de scie filtrées, régime qui grimpe puis bute au rupteur."""
    t = np.arange(int(dur * sr)) / sr
    rpm = 38 + 120 * np.clip((t - 0.1) / 1.1, 0, 1) ** 0.8
    rpm = rpm + np.where(t > 1.2, 6 * np.sin(2 * np.pi * 14 * t), 0)   # rupteur
    ph = np.cumsum(rpm) / sr
    x = 2 * (ph % 1) - 1 + 0.5 * (2 * ((2 * ph) % 1) - 1)
    y, s = np.zeros_like(x), 0.0
    for j in range(len(x)):
        s += 0.08 * (x[j] - s)
        y[j] = s
    y *= np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.35, 0, 1)
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def snap(sr):
    rng = np.random.default_rng(7)
    n = int(0.05 * sr)
    x = rng.standard_normal(n).astype(np.float32)
    x = np.diff(np.concatenate([[0], x])) * np.exp(-np.arange(n) / sr * 90)
    return x / np.abs(x).max()


def audio():
    SR = 48000
    buf = np.zeros(int((TOTAL / FPS + 0.5) * SR), np.float32)
    chain = f"pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65,afftdn=nr=6.4,aresample={SR}"
    full = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-af", chain, "-f", "f32le", "-"],
                                        capture_output=True, check=True).stdout, np.float32)
    # chaque plan (même lieu/caméra) ramené au même niveau
    groups = [[0, 1], [2], [3], [4, 5], [6, 7], [8], [9], [10], [11]]
    gain = {}
    for gp in groups:
        x = np.concatenate([full[int(SEG[i][0] / SFPS * SR):int(SEG[i][1] / SFPS * SR)] for i in gp])
        r = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
        for i in gp:
            gain[i] = min(0.06 / r, 4.0)
    for i, (a, b, _) in enumerate(SEG):
        x = full[int(a / SFPS * SR):int(b / SFPS * SR)].copy() * gain[i]
        f = int(0.012 * SR)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        j = int(ST[i] / FPS * SR)
        buf[j:j + len(x)] += x[:len(buf) - j]

    def put(sig, t, g):
        j = int(t * SR)
        if j < 0:
            sig, j = sig[-j:], 0
        buf[j:j + len(sig)] += sig[:len(buf) - j] * g
    for i, (_, _, kind) in enumerate(SEG):
        c = ST[i] / FPS
        if kind == "neon":
            put(whoosh(SR, 0.45, seed=i), c - 0.28, 0.22)
            put(impact(SR), c, 0.2)
        elif kind == "glisse":
            put(whoosh(SR, 0.40, seed=i), c - 0.25, 0.16)
    t0 = {n: t for t, _, n in MOTION}
    put(whoosh(SR, 0.35, seed=31), t0["titre"] + 0.02, 0.13)          # titre : mots qui arrivent
    put(whoosh(SR, 0.35, seed=32), t0["titre"] + 0.27, 0.10)
    put(moteur(SR), t0["compteur"] + 0.25, 0.09)                       # compte-tours
    put(impact(SR), at(6, 79.85), 0.22)                               # hit grave : réception de l'arraché lourd
    put(impact(SR), t0["manga"], 0.24)                                # manga : impact sec
    put(snap(SR), t0["manga"] + 0.02, 0.10)
    put(snap(SR), t0["sticker"] + 0.05, 0.14)
    put(whoosh(SR, 0.30, seed=41), CLONE[0] - 0.12, 0.16)                 # double : « swish » à l'apparition
    put(snap(SR), CLONE[0], 0.10)
    put(snap(SR), CLONE[1], 0.10)                                          # … et clic quand ils disparaissent                         # sticker : « snap »
    buf = buf[:int(TOTAL / FPS * SR)]
    tmp = os.path.join(WORK, "seance_raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    m = subprocess.run(["ffmpeg", "-i", tmp, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
    out = os.path.join(WORK, "seance_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    f"pan=stereo|c0=0.708*c0|c1=0.708*c0,volume={-14 - I:.2f}dB,alimiter=limit=0.89:level=false",
                    out], check=True)
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    v = os.path.join(WORK, "seance_v.mp4")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-vf",
                           "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-profile:v", "high", "-tune", "film",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                           v], stdin=subprocess.PIPE)
    for _, f in render():
        wr.stdin.write(np.ascontiguousarray(f).tobytes())
    wr.stdin.close()
    wr.wait()
    final = os.path.join(WORK, "BENFIT_training.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", audio(), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, TOTAL / FPS, "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for T, f in render(only=[float(x) for x in sys.argv[2:]]):
            Image.fromarray(f).resize((360, 640), Image.LANCZOS).save(os.path.join(WORK, f"vs_{T:06.3f}.png"))
    elif len(sys.argv) > 1 and sys.argv[1] == "plan":
        for i, (a, b, k) in enumerate(SEG):
            print(i, f"{ST[i] / FPS:6.2f}s", f"src {a / SFPS:6.2f}-{b / SFPS:6.2f}", k or "")
        print("motion", [(round(t, 2), n) for t, _, n in MOTION])
        print("total", TOTAL / FPS)
    else:
        video()
