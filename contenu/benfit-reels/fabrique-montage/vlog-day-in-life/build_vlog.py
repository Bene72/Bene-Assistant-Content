"""Reel #13 — VLOG « A DAY IN MY LIFE » (3 déc. 2026, VID_20261203_074639_175_bsl.mp4, 48,6 s, déjà monté par Bene).

On garde ses moments et ses coupes (repérées image par image). Seul changement : le début est remis dans l'ordre de la
journée (cuisine → café → pont → quai → salle) au lieu de cuisine → pont → cuisine → café → quai.
  - Titre « A DAY IN / MY LIFE » (2 lignes larges : Bene ne cache qu.une partie des lettres) derrière Bene (fx_derriere, Anton blanc + ombre douce car le mur est blanc).
  - Mots-clés animés (Anton blanc, ombre douce, jamais d'orange) : CAFÉ · EN ROUTE · MA SÉANCE · DÉBRIEF · COACHING
    (COACHING passe derrière Bene, son bras levé passe devant).
  - Transitions entre CHAQUE plan : néon orange + whoosh + impact sur les 3 gros changements
    (maison → dehors, dehors → salle, salle → bureau), glissé rapide + whoosh ailleurs. Pas de flou, pas de flash.
  - Couleurs d'origine BT.709, aucun zoom, vitesse réelle, son d'origine (plans ramenés au même volume) + bruitages,
    pas de musique. Export 1080×1920, 30 i/s, CRF 12 preset slow, AAC 320k.

  python build_vlog.py            → vidéo
  python build_vlog.py stills T…  → images de contrôle (temps du montage)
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
from build_weightlifting import neon, whoosh, impact  # noqa: E402  (néon sans flou, mêmes bruitages)

SRC = os.environ.get("SRC", "/home/claude/rush/src.mp4")
WORK = os.environ.get("WORK", "/home/claude/rush/out")
W, H, FPS = 1080, 1920, 30
TR = 0.40          # durée d'un glissé / néon (centré sur la coupe)

# Plans de Bene en numéros d'image source (30 i/s) : (début, fin), dans l'ordre du montage final
SEG = [(0, 44),        # cuisine 1
       (88, 131),      # cuisine 2
       (131, 186),     # cafetière italienne
       (44, 88),       # pont
       (186, 232),     # quai
       (232, 275),     # selfie salle, casque
       (275, 353), (353, 411), (411, 508), (508, 591), (591, 696), (696, 768), (768, 840), (840, 900),  # arrachés
       (900, 1010),    # rowing haltère (« qu'est-ce que tu penses de la séance, Thomas ? »)
       (1010, 1064), (1064, 1156),   # Thomas répond
       (1156, 1181), (1181, 1247), (1247, 1312),   # lombaires
       (1312, 1378), (1378, 1456)]   # bureau : coaching en visio
# type de transition à l'entrée du plan i (i ≥ 1)
NEON_AT = {3, 5, 20}

TITLE_END = 2.25   # titre de 0 à 2,25 s (sur le 2e plan cuisine, Bene cache « LIFE » : on ne s'y attarde pas)


def starts():
    st, t = [], 0
    for a, b in SEG:
        st.append(t)
        t += b - a
    return st, t


ST, TOTAL = starts()


def decode(a, b):
    n = b - a
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf",
                          f"select='between(n\\,{a}\\,{b - 1})',"
                          f"scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int",
                          "-vsync", "0", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    sz = W * H * 3
    fr = [np.frombuffer(raw[i * sz:(i + 1) * sz], np.uint8).reshape(H, W, 3) for i in range(len(raw) // sz)]
    while len(fr) < n:
        fr.append(fr[-1])
    return fr


def ease(x):
    x = min(1.0, max(0.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def glisse(out_f, in_f, u, sens):
    """u de -1 à 1 (0 = coupe) : l'image entrante pousse la sortante sur le côté."""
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
def _shadowed(cv, draw_fn, mask=None, shadow=0.45):
    """Calque blanc + ombre douce (marine profond), éventuellement derrière la personne (mask)."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    draw_fn(c)
    s.flush()
    a = np.ndarray((H, W, 4), np.uint8, s.get_data()).astype(np.float32) / 255.0
    al = a[..., 3]
    sh = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)))
    sh = np.roll(sh.astype(np.float32) / 255.0, 8, axis=0) * shadow
    keep = np.ones((H, W), np.float32) if mask is None else (1 - mask)
    deep = np.array([0x03, 0x0A, 0x1A], np.float32) / 255
    f = cv.f
    f = f * (1 - (sh * keep)[..., None]) + deep * (sh * keep)[..., None]
    f = f * (1 - (al * keep)[..., None]) + a[..., [2, 1, 0]] * (al * keep)[..., None]
    cv.f = f


def mot(cv, t, txt, y, size=190, dur=1.6, mask=None):
    """Mot-clé Anton blanc : monte depuis une ligne invisible (révélation), puis s'efface. Pas de rebond."""
    if t < 0 or t > dur:
        return
    p = fx.eo(t / 0.32)
    out = fx.eio((t - (dur - 0.22)) / 0.22)

    def draw(c):
        fx.font(c, fx.NUM, size)
        tw = c.text_extents(txt).x_advance
        s = min(1.0, 980 / tw)
        c.save()
        c.rectangle(0, y - size * s * 1.05, W, size * s * 1.25)     # fenêtre de révélation
        c.clip()
        c.translate(W / 2, y + (1 - p) * size * s * 1.05 - out * size * 0.25)
        c.scale(s, s)
        c.move_to(-tw / 2, 0)
        c.text_path(txt)
        c.set_source_rgba(1, 1, 1, 1 - out)
        c.fill()
        c.restore()
    _shadowed(cv, draw, mask)


def titre(cv, t, dur):
    """« A DAY IN MY LIFE » derrière Bene : fx_derriere + ombre douce (le mur de la cuisine est blanc)."""
    orig = fx._behind

    def behind(cv_, draw_fn, alpha=1.0):
        _shadowed(cv_, draw_fn, cv_.person())
    fx._behind = behind
    try:
        fx.fx_derriere(cv, t, lignes=("A DAY IN", "MY LIFE"), face=fx.NUM, y=1060, interligne=0.9,
                       dur=dur, step=0.16, color=fx.WHITE, max_size=400)
    finally:
        fx._behind = orig


# (plan, décalage après le début du plan en s, durée, texte, y, derrière la personne ?)
MOTS = [(2, 0.25, 1.45, "CAFÉ", 1660, False),
        (3, 0.25, 2.60, "EN ROUTE", 1620, False),
        (20, 0.30, 1.90, "COACHING", 560, True)]


# Motion design (v2, 4 déc.) : (début dans le montage en s, durée, nom)
MOTION = [(7.85, 1.30, "police"),     # selfie : « MA SÉANCE » change de police à chaque temps
          (10.30, 1.38, "decoupe"),   # 1er arraché de Bene : contour sticker + gribouillis + « arraché » au feutre
          (34.15, 4.25, "cadran"),    # Thomas : « RPE de dureté ? … 8-9 » → cadran RPE (aiguille au moment du « 8-9 »)
          (46.05, 1.75, "note")]      # coaching visio : « pronosupination » (ses mots) au feutre + flèche vers son poing


def note_feutre(cv, t, dur=1.75):
    a = fx.env(t, dur, 0.1, 0.25)
    if a <= 0:
        return

    def d(c):
        c.save()
        c.translate(690, 330)
        c.rotate(math.radians(-5))
        fx.text(c, "pronosupination", 0, 0, fx.HAND, 58, fx.NAVY, a * fx.eo(t / 0.25), "c")
        c.restore()
        fx.marker_arrow(c, 560, 390, 360, 740, fx.eo((t - 0.15) / 0.45), a, color=fx.NAVY, width=7)
    cv.draw(d)


def motion(cv, T):
    for t0, dur, nom in MOTION:
        t = T - t0
        if not (0 <= t <= dur):
            continue
        if nom == "police":
            fx.fx_police(cv, t, mot="MA SÉANCE", step=0.30, y=1640, derriere=False, dur=dur, max_size=230)
        elif nom == "decoupe":
            fx.fx_decoupe(cv, t, dur=dur, note="arraché")
        elif nom == "cadran":
            fx.fx_cadran(cv, t, label="RPE", valeur=8.5, affiche="8-9/10", gauche="FACILE", droite="MAX",
                         dur=dur, cy=1250)
        elif nom == "note":
            note_feutre(cv, t, dur)


def habille(f, g):
    """Textes au temps du montage (image g)."""
    T = g / FPS
    t_title_end = TITLE_END
    todo = []
    if T <= t_title_end:
        todo.append(("titre", T - 0.05, t_title_end - 0.05))
    for i, d, dur, txt, y, behind in MOTS:
        t = T - (ST[i] / FPS + d)
        if 0 <= t <= dur:
            todo.append(("mot", t, (txt, y, dur, behind)))
    if not todo and not any(0 <= T - t0 <= d for t0, d, _ in MOTION):
        return f
    cv = fx.Canvas(f)
    motion(cv, T)
    for kind, t, arg in todo:
        if kind == "titre":
            titre(cv, t, arg)
        else:
            txt, y, dur, behind = arg
            mot(cv, t, txt, y, dur=dur, mask=cv.person() if behind else None)
    return cv.out()


def render(only=None):
    half = int(round(TR / 2 * FPS))
    prev_last = None
    nxt = decode(*SEG[0])
    for i in range(len(SEG)):
        cur = nxt
        nxt = decode(*SEG[i + 1]) if i + 1 < len(SEG) else None
        for k, f in enumerate(cur):
            g = ST[i] + k
            T = g / FPS
            if only is not None and not any(abs(T - x) < 0.5 / FPS for x in only):
                continue
            # entrée du plan i (coupe à ST[i])
            if i > 0 and k < half:
                u = (k + 0.5) / half
                if i in NEON_AT:
                    f = neon(f, u)
                else:
                    f = glisse(prev_last, f, u, 1 if i % 2 else -1)
            # sortie vers le plan i+1
            n = len(cur)
            if nxt is not None and k >= n - half:
                u = (k - n + 0.5) / half
                if (i + 1) in NEON_AT:
                    f = neon(f, u)
                else:
                    f = glisse(f, nxt[0], u, 1 if (i + 1) % 2 else -1)
            yield T, habille(np.ascontiguousarray(f), g)
        prev_last = cur[-1]


def audio():
    SR = 48000
    buf = np.zeros(int((TOTAL / FPS + 0.5) * SR), np.float32)
    chain = f"pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65,afftdn=nr=6.4,aresample={SR}"
    full = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-af", chain, "-f", "f32le", "-"],
                                        capture_output=True, check=True).stdout, np.float32)
    for i, (a, b) in enumerate(SEG):
        x = full[int(a / FPS * SR):int(b / FPS * SR)].copy()
        # chaque plan ramené au même niveau, sans remonter le souffle des plans presque muets (+12 dB max)
        r = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
        x *= min(0.06 / r, 4.0)
        f = int(0.012 * SR)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        j = int(ST[i] / FPS * SR)
        buf[j:j + len(x)] += x[:len(buf) - j]
    for i in range(1, len(SEG)):
        c = ST[i] / FPS
        w = whoosh(SR, 0.45, seed=i) * (0.22 if i in NEON_AT else 0.16)
        j = int((c - 0.28) * SR)
        buf[j:j + len(w)] += w
        if i in NEON_AT:
            im = impact(SR) * 0.2
            j = int(c * SR)
            buf[j:j + len(im)] += im
    buf = buf[:int(TOTAL / FPS * SR)]
    tmp = os.path.join(WORK, "vlog_raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    m = subprocess.run(["ffmpeg", "-i", tmp, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
    out = os.path.join(WORK, "vlog_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    f"pan=stereo|c0=0.708*c0|c1=0.708*c0,volume={-14 - I + 3:.2f}dB,alimiter=limit=0.89:level=false",
                    out], check=True)
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    v = os.path.join(WORK, "vlog_v.mp4")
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
    final = os.path.join(WORK, "BENFIT_a_day_in_my_life.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", audio(), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, TOTAL / FPS, "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for T, f in render(only=[float(x) for x in sys.argv[2:]]):
            Image.fromarray(f).resize((270, 480), Image.LANCZOS).save(os.path.join(WORK, f"vs_{T:06.3f}.png"))
    elif len(sys.argv) > 1 and sys.argv[1] == "plan":
        for i, (a, b) in enumerate(SEG):
            print(i, f"{ST[i] / FPS:6.2f}s", f"src {a / FPS:6.2f}-{b / FPS:6.2f}", "néon" if i in NEON_AT else "")
    else:
        video()
