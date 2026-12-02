"""Story 15 s « WEIGHT LIFTING SESSION » (2 déc. 2026) — « un truc qui claque, qui donne envie ».

Les meilleurs instants des deux séances haltéro, à vitesse réelle, un temps fort par plan :
séance du 30 nov. (rush `VID_20261130_064630_420_bsl`, 30 i/s) + séance Apocalypse du 26 nov.
(Release « rushs » : `VID_20261126_151817`, 60 i/s → 30 i/s).
Titre derrière Bene (fx_derriere, Anton blanc) sur le plan d'ouverture, puis plus aucun texte.
Transitions par-dessus chaque coupe : néon orange + impact (3) et glissé sans flou (3), + whoosh.
Couleurs d'origine BT.709, son d'origine des plans + bruitages, pas de musique (Bene met le son de la story).

  python build_story.py [stills T…]   ($WL = rush 30 nov., $A817 = VID_20261126_151817, $WORK = sortie)
"""
import os, sys, subprocess, math, wave, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as fx  # noqa: E402

WL = os.environ.get("WL", "/home/claude/run/story/src/wl.mp4")
A817 = os.environ.get("A817", "/home/claude/run/story/src/a817.mp4")
WORK = os.environ.get("WORK", "/home/claude/run/story/out")
W, H, FPS = 1080, 1920, 30

SEG = [  # (source, début, fin) en secondes source
    (WL, 0.80, 2.80),       # mur vide → Bene passe devant la caméra : titre derrière lui
    (WL, 93.80, 96.60),     # Bene : arraché lourd, tirage → réception → debout
    (WL, 82.80, 84.40),     # Thomas : arraché, tirage → réception en squat
    (A817, 58.30, 60.60),   # Bene (séance Apocalypse) : jeté fendu
    (WL, 131.90, 134.10),   # Bene : jeté fendu, barre verrouillée
    (WL, 175.20, 178.40),   # Thomas : jeté en squat… il lâche et explose de joie
    (WL, 242.60, 243.50),   # selfie, le sourire de fin
]
KIND = ["neon", "glisse", "neon", "glisse", "neon", "glisse"]   # transition sur la coupe AVANT le plan i+1
TR = 0.40


def ease(x):
    x = min(1.0, max(0.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


ORANGE = np.array([255, 110, 20], np.float32)
CORE = np.array([255, 225, 190], np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def neon(frame, u, sens=1):
    p = (u + 1) / 2
    pos = -0.3 * W + p * 1.6 * W
    x = xx if sens > 0 else (W - xx)
    d = (x - pos) + (yy - H / 2) * 0.35
    core = np.exp(-(d / 8) ** 2)
    glow = np.exp(-(d / 90) ** 2) * 0.55
    wash = np.exp(-(d / 400) ** 2) * 0.16 * (1 - abs(u))
    f = frame.astype(np.float32)
    f = f * (1 - wash[..., None]) + ORANGE * wash[..., None]
    f = f + ORANGE * glow[..., None]
    f = f * (1 - core[..., None]) + CORE * core[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)


def glisse(out_f, in_f, u, sens):
    off = int(round(ease((u + 1) / 2) * W))
    img = np.empty_like(out_f)
    if sens > 0:
        img[:, :W - off] = out_f[:, off:]
        img[:, W - off:] = in_f[:, :off]
    else:
        img[:, off:] = out_f[:, :W - off]
        img[:, :off] = in_f[:, W - off:]
    return img


def decode(src, a, b):
    n = int(round((b - a) * FPS))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a + 0.2:.3f}", "-vf",
                          f"fps={FPS},scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int",
                          "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    fr = [np.frombuffer(raw[i * W * H * 3:(i + 1) * W * H * 3], np.uint8).reshape(H, W, 3) for i in range(len(raw) // (W * H * 3))]
    while len(fr) < n:
        fr.append(fr[-1])
    return fr


def title(f, t):
    if t > 2.0:
        return f
    cv = fx.Canvas(f)
    fx.fx_derriere(cv, max(0.0, t - 0.05), lignes=("WEIGHT", "LIFTING", "SESSION"), face=fx.NUM, y=1100,
                   interligne=0.9, dur=2.05, step=0.14, color=fx.WHITE, max_size=330)
    return cv.out()


def starts():
    st, t = [], 0
    for _, a, b in SEG:
        st.append(t)
        t += int(round((b - a) * FPS))
    return st, t


def render(only=None):
    st, total = starts()
    half = int(round(TR / 2 * FPS))
    prev_last = None
    nxt = decode(*SEG[0])
    for i in range(len(SEG)):
        cur = nxt
        nxt = decode(*SEG[i + 1]) if i + 1 < len(SEG) else None
        for k, f in enumerate(cur):
            g = st[i] + k
            T = g / FPS
            if only is not None and not any(abs(T - x) < 0.5 / FPS for x in only):
                continue
            if i == 0:
                f = title(f, T)
            # coupe d'entrée (avant ce plan)
            if i > 0 and k < half:
                kind, d = KIND[i - 1], k
                u = (d + 0.5) / half
                f = neon(f, u, 1 if i % 4 == 1 else -1) if kind == "neon" else glisse(prev_last, f, u, 1 if i % 4 == 2 else -1)
            # coupe de sortie (après ce plan)
            if nxt is not None and k >= len(cur) - half:
                kind, d = KIND[i], k - len(cur)
                u = (d + 0.5) / half
                f = neon(f, u, 1 if (i + 1) % 4 == 1 else -1) if kind == "neon" else glisse(f, nxt[0], u, 1 if (i + 1) % 4 == 2 else -1)
            yield T, f
        prev_last = cur[-1]


# ------------------------------------------------------------------ son
def whoosh(sr, dur=0.45, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    x = rng.standard_normal(n).astype(np.float32)
    y, s = np.zeros(n, np.float32), 0.0
    for i in range(n):
        s += (0.015 + 0.35 * math.sin(math.pi * i / n) ** 2) * (x[i] - s)
        y[i] = s
    y = y * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return y / (np.abs(y).max() + 1e-9)


def impact(sr, dur=0.35):
    t = np.arange(int(dur * sr)) / sr
    y = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 6) + 42) / sr) * np.exp(-t * 11)
    return (y / np.abs(y).max()).astype(np.float32)


def audio():
    SR = 48000
    st, total = starts()
    buf = np.zeros(int((total / FPS + 0.5) * SR), np.float32)
    chain = f"pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65,afftdn=nr=6.4,aresample={SR}"
    for i, (src, a, b) in enumerate(SEG):
        n = int(round((b - a) * FPS)) / FPS
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{n:.3f}", "-i", src, "-af",
                                          chain, "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).copy()
        # chaque plan ramené au même niveau (les deux séances n'ont pas été filmées pareil)
        r = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
        x *= 0.06 / r
        f = int(0.015 * SR)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        j = int(st[i] / FPS * SR)
        buf[j:j + len(x)] += x[:len(buf) - j]
    for k, kind in enumerate(KIND):
        c = st[k + 1] / FPS
        w = whoosh(SR, seed=k) * 0.22
        j = int((c - 0.28) * SR)
        buf[j:j + len(w)] += w
        if kind == "neon":
            im = impact(SR) * 0.2
            j = int(c * SR)
            buf[j:j + len(im)] += im
    tmp = os.path.join(WORK, "story_raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    m = subprocess.run(["ffmpeg", "-i", tmp, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
    out = os.path.join(WORK, "story_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    f"pan=stereo|c0=0.708*c0|c1=0.708*c0,volume={-14 - I + 3:.2f}dB,alimiter=limit=0.89:level=false",
                    out], check=True)
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    v = os.path.join(WORK, "story_v.mp4")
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
    final = os.path.join(WORK, "BENFIT_story_weightlifting.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", audio(), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, starts()[1] / FPS, "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        from PIL import Image
        for T, f in render(only=[float(x) for x in sys.argv[2:]]):
            Image.fromarray(f).resize((270, 480), Image.LANCZOS).save(os.path.join(WORK, f"ss_{T:06.3f}.png"))
    else:
        video()
