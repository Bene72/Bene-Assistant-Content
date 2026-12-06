"""Reel #14 — RUNNING DU MATIN (6 déc. 2026, VID_20261206_040024_283_bsl.mp4, 60,3 s, 60 i/s, déjà monté par Bene).

Demande : « de belles transitions, du motion design (3 effets au moins, 4 max), d'autres effets d'incrustation ».
On garde ses plans et ses coupes (lit → bord du lit → lacets → échauffement → parc → selfie en courant).
  - Transitions sur chaque coupe : néon orange + whoosh + impact sur les 3 gros changements
    (chambre → dehors, rue → parc, parc → selfie), glissé rapide + whoosh sur les 2 autres.
  - 4 motion designs : titre « MORNING RUN » marine sur le mur de la chambre · lignes manga + bulle « GO ! »
    quand il se lève · texte écho « WARM UP » derrière lui · contour sticker sur l'échauffement bras ouverts.
  - Incrustations : mots-clés Anton (HYDRATATION, C'EST PARTI) + un vrai ralenti 0,5 (rush en 60 i/s) quand il
    passe devant la caméra dans le parc.
  - Couleurs d'origine BT.709, aucun zoom, son d'origine (plans ramenés au même niveau) + bruitages, pas de musique.
  - Export 1080×1920, 30 i/s, CRF 12 preset slow, AAC 320k.

  python build_running.py               → vidéo
  python build_running.py stills T…     → images de contrôle (temps du montage)
  ($SRC = vidéo de Bene, $WORK = sortie)
"""
import os, sys, subprocess, math, re, wave
import numpy as np
import cairo
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
sys.path.insert(0, os.path.join(HERE, "..", "reel-weightlifting"))
import effets as fx  # noqa: E402
from build_weightlifting import neon, whoosh, impact  # noqa: E402

SRC = os.environ.get("SRC", "/home/claude/work/running/src.mp4")
WORK = os.environ.get("WORK", "/home/claude/work/running/out")
W, H, FPS, SFPS = 1080, 1920, 30, 60
TR = 0.40

# Plans en numéros d'image SOURCE (60 i/s) : (début, fin, pas). pas 2 = vitesse réelle, pas 1 = ralenti 0,5.
# coupe=True : vraie coupe de Bene au début du plan (→ transition) ; False : suite du même plan (ralenti).
SEG = [(0, 314, 2, False),        # lit
       (314, 1260, 2, True),      # bord du lit (eau, se lève)
       (1260, 1742, 2, True),     # lacets, contre-plongée
       (1742, 2634, 2, True),     # échauffement dans la rue
       (2634, 2778, 2, True),     # parc : il arrive au loin
       (2778, 2818, 1, False),    # ralenti 0,5 : il passe devant la caméra
       (2818, 2880, 2, False),    # parc vide
       (2880, 3618, 2, True)]     # selfie en courant + feuilles
NEON_AT = {2, 4, 7}


def starts():
    st, t = [], 0
    for a, b, p, _ in SEG:
        st.append(t)
        t += (b - a) // p
    return st, t


ST, TOTAL = starts()


def src_to_out(s):
    """Temps source (s) → temps du montage (s), pour placer les effets."""
    n = s * SFPS
    for i, (a, b, p, _) in enumerate(SEG):
        if a <= n < b:
            return (ST[i] + (n - a) / p) / FPS
    return TOTAL / FPS


VF = f"scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int"


def stream(a, b, p):
    """Images du plan, lues au fil de l'eau (un plan de 16 s ne tient pas en mémoire)."""
    sel = f"select='between(n\\,{a}\\,{b - 1})*not(mod(n-{a}\\,{p}))'"
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"{sel},{VF}", "-vsync", "0",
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
    return next(stream(idx, idx + 1, 1))


def ease(x):
    x = min(1.0, max(0.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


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


# ------------------------------------------------------------------ textes
def _layer(cv, draw_fn, shadow=0.0):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    draw_fn(c)
    s.flush()
    a = np.ndarray((H, W, 4), np.uint8, s.get_data()).astype(np.float32) / 255.0
    al = a[..., 3]
    f = cv.f
    if shadow:
        sh = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)))
        sh = np.roll(sh.astype(np.float32) / 255.0, 8, axis=0) * shadow
        deep = np.array([0x03, 0x0A, 0x1A], np.float32) / 255
        f = f * (1 - sh[..., None]) + deep * sh[..., None]
    cv.f = f * (1 - al[..., None]) + a[..., [2, 1, 0]] * al[..., None]


def mot(cv, t, txt, y, dur, color=fx.WHITE, shadow=0.45, size=170):
    """Mot-clé Anton : monte depuis une ligne invisible, puis s'efface. Pas de rebond."""
    if t < 0 or t > dur:
        return
    p = fx.eo(t / 0.32)
    out = fx.eio((t - (dur - 0.22)) / 0.22)

    def draw(c):
        fx.font(c, fx.NUM, size)
        tw = c.text_extents(txt).x_advance
        s = min(1.0, 980 / tw)
        c.save()
        c.rectangle(0, y - size * s * 1.05, W, size * s * 1.25)
        c.clip()
        c.translate(W / 2, y + (1 - p) * size * s * 1.05 - out * size * 0.25)
        c.scale(s, s)
        c.move_to(-tw / 2, 0)
        c.text_path(txt)
        c.set_source_rgba(*color, 1 - out)
        c.fill()
        c.restore()
    _layer(cv, draw, shadow)


# (début dans le montage en s, durée, nom) — temps donnés en temps SOURCE puis convertis
MOTION = [(src_to_out(0.15), 2.85, "titre"),      # lit : « MORNING RUN » marine sur le mur blanc
          (src_to_out(19.85), 1.10, "manga_go"),  # il se lève d'un bond → lignes manga + bulle « GO ! »
          (src_to_out(30.00), 3.00, "echo"),      # échauffement : « WARM UP » en écho derrière lui
          (src_to_out(38.20), 1.50, "sticker")]   # bras ouverts : contour sticker blanc (sans gribouillis)
MOTS = [(src_to_out(11.95), 1.70, "HYDRATATION", 560, fx.NAVY, 0.0),
        (src_to_out(44.15), 1.90, "C'EST PARTI", 520, fx.NAVY, 0.0)]


def habille(f, g):
    T = g / FPS
    act = [(T - t0, d, n) for t0, d, n in MOTION if 0 <= T - t0 <= d]
    mots = [(T - t0, d, txt, y, col, sh) for t0, d, txt, y, col, sh in MOTS if 0 <= T - t0 <= d]
    if not act and not mots:
        return f
    cv = fx.Canvas(f)
    for t, d, n in act:
        if n == "titre":
            fx.fx_derriere(cv, t, lignes=("MORNING", "RUN"), face=fx.NUM, y=900, interligne=1.04,
                           dur=d, step=0.22, color=fx.NAVY, max_size=360)
        elif n == "manga_go":
            fx.fx_manga_lignes(cv, t, cx=560, cy=820, vide=420, dur=d)
            fx.fx_manga_bulle(cv, t - 0.08, mot="GO !", cx=300, cy=1560, dur=d - 0.08)
        elif n == "echo":
            fx.fx_texte_echo(cv, cv.person(), t, mot="WARM UP", y=720, size=220, n=4, dur=d, color=fx.NAVY)
        elif n == "sticker":
            fx.fx_decoupe(cv, t, dur=d, note="", doodles=False, dim=0.30)
    for t, d, txt, y, col, sh in mots:
        mot(cv, t, txt, y, d, col, sh)
    return cv.out()


def render(only=None):
    half = int(round(TR / 2 * FPS))
    prev_last = None
    for i, (a, b, p, coupe) in enumerate(SEG):
        n = (b - a) // p
        nxt_coupe = i + 1 < len(SEG) and SEG[i + 1][3]
        nxt0 = one(SEG[i + 1][0]) if nxt_coupe else None
        if only is not None and not any(ST[i] / FPS - 0.5 <= x < (ST[i] + n) / FPS + 0.5 for x in only):
            prev_last = one(b - 1)
            continue
        last = None
        for k, f in enumerate(stream(a, b, p)):
            last = f
            g = ST[i] + k
            T = g / FPS
            if only is not None and not any(abs(T - x) < 0.5 / FPS for x in only):
                continue
            if coupe and i > 0 and k < half:
                u = (k + 0.5) / half
                f = neon(f, u) if i in NEON_AT else glisse(prev_last, f, u, 1 if i % 2 else -1)
            if nxt_coupe and k >= n - half:
                u = (k - n + 0.5) / half
                f = neon(f, u) if (i + 1) in NEON_AT else glisse(f, nxt0, u, 1 if (i + 1) % 2 else -1)
            yield T, habille(np.ascontiguousarray(f), g)
        prev_last = last if last is not None else one(b - 1)


def audio():
    SR = 48000
    buf = np.zeros(int((TOTAL / FPS + 0.5) * SR), np.float32)
    chain = f"pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65,afftdn=nr=6.4,aresample={SR}"
    full = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-af", chain, "-f", "f32le", "-"],
                                        capture_output=True, check=True).stdout, np.float32)
    # niveau de référence par PLAN de Bene (le ralenti garde le niveau de son plan)
    gain = {}
    for i, (a, b, p, coupe) in enumerate(SEG):
        if coupe or i == 0:
            j = i + 1
            while j < len(SEG) and not SEG[j][3]:
                j += 1
            x = full[int(a / SFPS * SR):int(SEG[j - 1][1] / SFPS * SR)]
            r = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
            g_ = min(0.06 / r, 4.0)
        gain[i] = g_
    for i, (a, b, p, _) in enumerate(SEG):
        x = full[int(a / SFPS * SR):int(b / SFPS * SR)].copy() * gain[i]
        if p == 1:  # ralenti : son étiré (plus grave, plus feutré) à la même durée que l'image
            m = len(x) * 2
            x = np.interp(np.arange(m) / 2, np.arange(len(x)), x).astype(np.float32) * 0.7
        f = int(0.012 * SR)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        j = int(ST[i] / FPS * SR)
        buf[j:j + len(x)] += x[:len(buf) - j]
    for i in range(1, len(SEG)):
        if not SEG[i][3]:
            continue
        c = ST[i] / FPS
        w = whoosh(SR, 0.45, seed=i) * (0.22 if i in NEON_AT else 0.16)
        j = int((c - 0.28) * SR)
        buf[j:j + len(w)] += w
        if i in NEON_AT:
            im = impact(SR) * 0.2
            j = int(c * SR)
            buf[j:j + len(im)] += im
    # petit whoosh à l'entrée du ralenti
    w = whoosh(SR, 0.45, seed=99) * 0.14
    j = int((ST[5] / FPS - 0.2) * SR)
    buf[j:j + len(w)] += w
    buf = buf[:int(TOTAL / FPS * SR)]
    tmp = os.path.join(WORK, "running_raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    m = subprocess.run(["ffmpeg", "-i", tmp, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
    out = os.path.join(WORK, "running_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    f"pan=stereo|c0=0.708*c0|c1=0.708*c0,volume={-14 - I + 3:.2f}dB,alimiter=limit=0.89:level=false",
                    out], check=True)
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    v = os.path.join(WORK, "running_v.mp4")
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
    final = os.path.join(WORK, "BENFIT_morning_run.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", audio(), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, TOTAL / FPS, "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for T, f in render(only=[float(x) for x in sys.argv[2:]]):
            Image.fromarray(f).resize((360, 640), Image.LANCZOS).save(os.path.join(WORK, f"vs_{T:06.3f}.png"))
    elif len(sys.argv) > 1 and sys.argv[1] == "plan":
        for i, (a, b, p, c) in enumerate(SEG):
            print(i, f"{ST[i] / FPS:6.2f}s", f"src {a / SFPS:6.2f}-{b / SFPS:6.2f}", "ralenti" if p == 1 else "",
                  "néon" if i in NEON_AT else ("glissé" if c and i else ""))
        print("motion", [(round(t, 2), n) for t, _, n in MOTION])
        print("total", TOTAL / FPS)
    else:
        video()
