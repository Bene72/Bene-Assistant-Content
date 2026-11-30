"""Reel #12 « WEIGHT LIFTING SESSION » (v2) — la suite de la séance à deux (Reel #11), 30 nov. 2026.

Source : une seule vidéo de Bene (VID_20261130_064630_420_bsl.mp4, 4 min 05, 1440×2560, 30 i/s, BT.709),
déjà mise bout à bout par lui (arrachés, épaulés-jetés, squats, fin au sol + selfie).

Règles du jour (demande de Bene) :
  - ≤ 1 min 10 ; plans à vitesse réelle, répétitions ENTIÈRES, coupes franches entre les reps ;
  - v2 : « SNATCH » et « CLEAN & JERK » en texte écho sur le mur, + un arraché réussi de Thomas (le pote) ;
  - AUCUN autre texte que le titre « WEIGHT LIFTING SESSION » derrière Bene (fx_derriere, Anton blanc) au début :
    le plan d'ouverture s'y prête (mur vide, puis Bene passe devant la caméra et marche jusqu'à la barre) ;
  - 3 transitions néon orange + whoosh / impact (sans flou de mouvement : « pas de flou ») ;
  - pas de zoom, pas de ralenti, pas de flash, pas de sous-titres, pas de musique ;
  - couleurs d'origine BT.709, aucun étalonnage, aucun grain ;
  - export 1080×1920, 30 i/s, H.264 CRF 12 preset slow, AAC 320k.

  python build_weightlifting.py            → vidéo finale
  python build_weightlifting.py stills T…  → images de contrôle aux temps T (s, temps du montage)
  ($SRC = rush, $WORK = dossier de sortie)
"""
import os, sys, subprocess, math, re, wave
import numpy as np
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as fx  # noqa: E402

SRC = os.environ.get("SRC", "/home/claude/run/src/rush.mp4")
WORK = os.environ.get("WORK", "/home/claude/run/out")
W, H, FPS = 1080, 1920, 30

# Morceaux du rush (temps source, s), ordre chronologique de la séance
SEG = [
    (0.00, 9.40),      # titre sur le mur vide → Bene passe devant → arraché n°1 (jusqu'au lâcher de barre)
    (29.80, 33.50),    # Thomas : arraché réussi
    (64.00, 72.30),    # Thomas : arraché… il tombe en arrière et éclate de rire
    (81.00, 87.50),    # Thomas : arraché en squat RÉUSSI (debout, barre au-dessus de la tête) — ajouté v2
    (92.90, 99.30),    # Bene : arraché lourd
    (123.00, 136.00),  # Bene : se place (« CLEAN & JERK » sur le mur) puis épaulé-jeté complet
    (172.50, 182.30),  # Thomas : jeté depuis le rack + sa joie
    (211.60, 218.40),  # squats à deux
    (229.30, 243.50),  # fin : Thomas au sol « …en charge », « cette séance était comment ? », selfie « à la prochaine »
]
TRANSITIONS = [1, 5, 7]   # néon AVANT le morceau i : ouverture → pote, arraché → épaulé-jeté, → squats
TR = 0.42                 # durée d'une transition (s), centrée sur la coupe
TITLE = dict(t0=0.20, dur=4.40)   # titre derrière Bene, temps du montage
# Texte écho derrière Bene (v2, demande de Bene) : (mot, n° du morceau, début dans le morceau en s, durée)
# Toujours AVANT que la barre monte au-dessus de la tête (le détourage ne couvre que Bene, pas la barre).
ECHOS = [("SNATCH", 0, 4.70, 2.55), ("CLEAN & JERK", 5, 0.25, 2.60)]


# ------------------------------------------------------------------ coupes calées sur le point le plus calme (±60 ms)
def _snap_all():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)

    def snap(t):
        if t <= 0:
            return 0.0
        best, bt = 1e9, t
        for d in np.arange(-0.06, 0.0601, 0.01):
            j = int((t + d) * 16000)
            e = float(np.mean(a[j - 80:j + 80] ** 2)) if j > 80 else 1e9
            if e < best:
                best, bt = e, t + d
        return round(bt * FPS) / FPS          # sur une image entière
    return [(snap(x), snap(y)) for x, y in SEG]


SEG = _snap_all() if os.path.exists(SRC) else SEG


def starts():
    t, out = 0.0, []
    for a, b in SEG:
        out.append(t)
        t += round((b - a) * FPS) / FPS
    return out, t


def decode(a, b):
    """Images une par une, réduites en Lanczos 1440×2560 → 1080×1920, lues en BT.709."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", SRC, "-t", f"{b - a + 0.2:.3f}", "-vf",
                          f"fps={FPS},scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n, sz, last = int(round((b - a) * FPS)), W * H * 3, None
    for _ in range(n):
        x = p.stdout.read(sz)
        if len(x) == sz:
            last = np.frombuffer(x, np.uint8).reshape(H, W, 3)
        yield last
    p.stdout.close()
    p.wait()


# ------------------------------------------------------------------ néon orange (sans flou)
ORANGE = np.array([255, 110, 20], np.float32)
CORE = np.array([255, 225, 190], np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def neon(frame, u):
    """u de -1 à 1 (0 = la coupe) : filet néon orange en diagonale qui balaie l'écran + lueur douce."""
    p = (u + 1) / 2
    pos = -0.3 * W + p * 1.6 * W
    d = (xx - pos) + (yy - H / 2) * 0.35
    core = np.exp(-(d / 8) ** 2)
    glow = np.exp(-(d / 90) ** 2) * 0.55
    wash = np.exp(-(d / 400) ** 2) * 0.16 * (1 - abs(u))
    f = frame.astype(np.float32)
    f = f * (1 - wash[..., None]) + ORANGE * wash[..., None]
    f = f + ORANGE * glow[..., None]
    f = f * (1 - core[..., None]) + CORE * core[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)


def title(frame, T):
    t = T - TITLE["t0"]
    if t < 0 or t > TITLE["dur"]:
        return frame
    cv = fx.Canvas(frame)
    fx.fx_derriere(cv, t, lignes=("WEIGHT", "LIFTING", "SESSION"), face=fx.NUM, y=1100, interligne=0.9,
                   dur=TITLE["dur"], step=0.32, color=fx.WHITE, max_size=330)
    return cv.out()


def echo(frame, i, k):
    """Texte écho (mot plein + copies en contour) sur le mur derrière Bene, Anton blanc."""
    for mot, seg, t0, dur in ECHOS:
        t = k / FPS - t0
        if seg != i or t < 0 or t > dur:
            continue
        import segmentation
        cv = fx.Canvas(frame)
        size = 230
        while _width(mot, size) > 980:
            size -= 10
        fx.fx_texte_echo(cv, segmentation.mask(frame), t, mot=mot, y=620, size=size, n=2, dur=dur)
        frame = cv.out()
    return frame


def _width(mot, size):
    import cairo
    c = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 10, 10))
    fx.font(c, fx.NUM, size)
    return c.text_extents(mot).x_advance


def render(only=None):
    st, total = starts()
    cuts = [st[i] for i in TRANSITIONS]
    for i, (a, b) in enumerate(SEG):
        n = int(round((b - a) * FPS))
        idx = [k for k in range(n) if only is None or any(abs(st[i] + k / FPS - T) < 0.5 / FPS for T in only)]
        if not idx:
            continue
        want = set(idx)
        for k, f in enumerate(decode(a, b)):
            if k not in want:
                continue
            T = st[i] + k / FPS
            f = title(f, T)
            f = echo(f, i, k)
            for c in cuts:
                if abs(T - c) < TR / 2:
                    f = neon(f, (T - c) / (TR / 2))
            yield T, f


# ------------------------------------------------------------------ son
def whoosh(sr, dur=0.5, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    x = rng.standard_normal(n).astype(np.float32)
    y, s = np.zeros(n, np.float32), 0.0
    for i in range(n):
        u = i / n
        s += (0.015 + 0.35 * math.sin(math.pi * u) ** 2) * (x[i] - s)
        y[i] = s
    y = y * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return y / (np.abs(y).max() + 1e-9)


def impact(sr, dur=0.35):
    t = np.arange(int(dur * sr)) / sr
    f = 70 * np.exp(-t * 6) + 42
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 11)
    return (y / np.abs(y).max()).astype(np.float32)


def lufs(path, ss=None, t=None):
    cmd = ["ffmpeg"] + (["-ss", str(ss), "-t", str(t)] if ss is not None else []) + ["-i", path, "-af", "ebur128", "-f", "null", "-"]
    m = subprocess.run(cmd, capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])


def audio():
    st, total = starts()
    SR = 48000
    buf = np.zeros(int((total + 0.5) * SR), np.float32)
    # une seule chaîne : réglage voix validé le 21 nov. (coupe-bas 65 Hz, afftdn 6.4, présence +1,2 dB, comp. 2:1)
    chain = ("pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65,afftdn=nr=6.4,equalizer=f=3000:t=q:w=1:g=1.2,"
             f"acompressor=ratio=2:threshold=-24dB:attack=10:release=150,aresample={SR}")
    for i, (a, b) in enumerate(SEG):
        n = int(round((b - a) * FPS)) / FPS
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{n:.3f}", "-i", SRC, "-af", chain,
                              "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).copy()
        f = int(0.015 * SR)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        j = int(st[i] * SR)
        buf[j:j + len(x)] += x[:len(buf) - j]
    ref = float(np.sqrt(np.mean(buf ** 2)) + 1e-9)
    fxb = np.zeros_like(buf)
    for k, i in enumerate(TRANSITIONS):
        c = st[i]
        w = whoosh(SR, 0.5, seed=k) * ref * 4.0
        j = int((c - 0.30) * SR)
        fxb[j:j + len(w)] += w
        im = impact(SR) * ref * 3.2
        j = int(c * SR)
        fxb[j:j + len(im)] += im
    mix = buf + fxb
    tmp = os.path.join(WORK, "wl_mix_raw.wav")
    with wave.open(tmp, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix / max(1.0, np.abs(mix).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    # -14 LUFS mesuré sur la VOIX (la fin parlée), mono → stéréo à -3 dB compensé (+3)
    I = lufs(tmp, st[-1], total - st[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    f"pan=stereo|c0=0.708*c0|c1=0.708*c0,volume={-14 - I + 3:.2f}dB,alimiter=limit=0.89:level=false",
                    "-ar", str(SR), os.path.join(WORK, "wl_mix.wav")], check=True)


def video():
    os.makedirs(WORK, exist_ok=True)
    out = os.path.join(WORK, "wl_v.mp4")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-vf",
                           "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-profile:v", "high", "-tune", "film",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                           "-color_range", "tv", out], stdin=subprocess.PIPE)
    for _, f in render():
        wr.stdin.write(np.ascontiguousarray(f).tobytes())
    wr.stdin.close()
    wr.wait()
    audio()
    final = os.path.join(WORK, "BENFIT_weightlifting_session.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-i", os.path.join(WORK, "wl_mix.wav"), "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, round(starts()[1], 2), "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "plan":
        st, total = starts()
        for (a, b), s in zip(SEG, st):
            print(f"{s:6.2f}  src {a:7.2f} → {b:7.2f}  ({b - a:4.2f} s)")
        print("total", round(total, 2))
    elif len(sys.argv) > 1 and sys.argv[1] == "stills":
        from PIL import Image
        for T, f in render(only=[float(x) for x in sys.argv[2:]]):
            Image.fromarray(f).resize((360, 640), Image.LANCZOS).save(os.path.join(WORK, f"st_{T:05.2f}.png"))
    else:
        video()
