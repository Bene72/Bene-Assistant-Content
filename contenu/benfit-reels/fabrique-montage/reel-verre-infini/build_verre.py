"""Reel #17 « Verre d'eau infini » (format effets gestes, 9 déc. 2026).
Prises (téléphone fixe, 60 i/s) : v1 plan vide · v2 vrai versement jusqu'à ras bord · v3 attente bouteille vide (montre,
main sur le visage) puis il pose tout et boit cul sec · v4 autre prise de la boisson (non utilisée).
Montage : vrai versement → 3 sauts dans le temps (« 5 minutes / 1 heure / 3 jours plus tard ») où le filet d'eau
(filet.py) coule sans fin dans le verre plein qui ne déborde jamais → il abandonne, pose la bouteille et boit cul sec.
Couleurs d'origine (DA effets gestes). Sound design : bruit d'eau en boucle (vrai son de v2), whoosh à chaque texte,
tic-tac discret pendant les sauts dans le temps, petit « pop » sur la chute ; -14 LUFS, pas de musique.
  python build_verre.py [stills T…]     ($V2, $V3, $WORK)
"""
import os, sys, subprocess, math, re, wave
import numpy as np
import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
sys.path.insert(0, os.path.join(HERE, "..", "reel-weightlifting"))
import effets as E  # noqa: E402
from filet import Filet  # noqa: E402
from build_weightlifting import whoosh  # noqa: E402

V2 = os.environ.get("V2", "/home/claude/work/verre/v2.mp4")
V3 = os.environ.get("V3", "/home/claude/work/verre/v3.mp4")
WORK = os.environ.get("WORK", "/home/claude/work/verre/out")
W, H, FPS, SR = 1080, 1920, 30, 48000

# (fichier, début, fin, filet ?) — temps source en s
SEG = [("v2", 8.00, 12.80, False),   # vrai versement jusqu'à ras bord
       ("v3", 5.00, 8.00, True),     # 5 minutes plus tard
       ("v3", 11.30, 13.90, True),   # 1 heure plus tard (il regarde sa montre)
       ("v3", 15.00, 17.80, True),   # 3 jours plus tard (main sur le visage)
       ("v3", 19.60, 21.30, True),   # il abandonne : redresse la bouteille (le filet s'arrête)
       ("v3", 22.60, 29.20, False)]  # il pose tout et boit le verre cul sec
FIN_FILET = 20.62                    # temps source (v3) où il redresse la bouteille
SRC = {"v2": V2, "v3": V3}


def starts():
    st, t = [], 0.0
    for _, a, b, _ in SEG:
        st.append(t)
        t += b - a
    return st, t


ST, TOTAL = starts()
TEXTES = [(0.00, 3.0, ["POV : ton coach t'a dit de", "*boire plus d'eau*"]),
          (ST[1], ST[2], ["*5 minutes* plus tard"]),
          (ST[2], ST[3], ["*1 heure* plus tard"]),
          (ST[3], ST[4], ["*3 jours* plus tard"]),
          (ST[5] + 2.2, TOTAL, ["Message *reçu*, coach."])]
Y0, SIZE, INTER = 215, 70, 88   # au-dessus de sa tête (il se penche pour verser)
STROKE = (0.08, 0.30, 0.92)


def draw(c, T):
    for a, b, lignes in TEXTES:
        if a <= T < b:
            break
    else:
        return
    sc = 0.92 + 0.08 * E.eo((T - a) / 0.1)
    c.save()
    c.translate(W / 2, Y0)
    c.scale(sc, sc)
    c.translate(-W / 2, -Y0)
    E.font(c, "Coda", SIZE)
    for k, ligne in enumerate(lignes):
        y = Y0 + k * INTER
        morceaux = [(m, j % 2 == 1) for j, m in enumerate(ligne.split("*")) if m]
        pad = SIZE * 0.18
        larg = [c.text_extents(m).x_advance + (2 * pad if key else 0) for m, key in morceaux]
        s = min(1.0, 960 / sum(larg))
        c.save()
        c.translate(W / 2, y)
        c.scale(s, s)
        x = -sum(larg) / 2
        for (m, key), w in zip(morceaux, larg):
            if key:
                E.rrect(c, x, -SIZE * 0.80, w, SIZE * 1.05, 10)
                c.set_source_rgba(*E.BLUE, 1)
                c.fill()
            c.move_to(x + (pad if key else 0), 0)
            c.text_path(m)
            if not key:
                c.set_source_rgba(*STROKE, 1)
                c.set_line_width(10)
                c.set_line_join(cairo.LINE_JOIN_ROUND)
                c.stroke_preserve()
            c.set_source_rgba(1, 1, 1, 1)
            c.fill()
            x += w
        c.restore()
    c.restore()


def frames(src, a, b):
    """Images à 30 i/s (une sur deux du rush 60 i/s), lues au fil de l'eau."""
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}",
                           "-vf", "fps=30,scale=in_color_matrix=bt709:in_range=tv", "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = int(round((b - a) * FPS))
    for _ in range(n):
        buf = pr.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    pr.stdout.close()
    pr.wait()


def render(only=None):
    F = Filet(V2, V3)
    gi = 0
    for i, (nom, a, b, filet) in enumerate(SEG):
        if only is not None and not any(ST[i] <= x < ST[i] + (b - a) for x in only):
            gi += int(round((b - a) * FPS))
            continue
        for k, f in enumerate(frames(SRC[nom], a, b)):
            T = ST[i] + k / FPS
            if only is not None and not any(abs(T - x) < 0.5 / FPS for x in only):
                gi += 1
                continue
            if filet:
                ts = a + k / FPS
                force = 1.0 if ts < FIN_FILET else max(0.0, 1 - (ts - FIN_FILET) / 0.12)
                f = F.poser(f, gi * 2, force)      # *2 : la boucle source est en 60 i/s
            cv = E.Canvas(f)
            cv.draw(lambda c: draw(c, T))
            yield T, cv.out()
            gi += 1


def tictac(dur):
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros_like(t)
    for k in range(int(dur * 2)):
        j = int(k * 0.5 * SR)
        n = int(0.025 * SR)
        tt = np.arange(n) / SR
        clic = np.sin(2 * np.pi * (2400 if k % 2 == 0 else 1900) * tt) * np.exp(-tt * 260)
        y[j:j + n] += clic[:len(y) - j]
    return y.astype(np.float32)


def pop():
    t = np.arange(int(0.12 * SR)) / SR
    f = 900 * np.exp(-t * 30) + 300
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 40)).astype(np.float32)


def audio():
    def lire(src, a, b):
        return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}",
                                             "-af", "pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65", "-ar", str(SR),
                                             "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
    buf = np.zeros(int((TOTAL + 0.5) * SR), np.float32)
    boucle = lire(V2, 8.6, 12.2)
    boucle = boucle / (np.sqrt(np.mean(boucle ** 2)) + 1e-9) * 0.05
    for i, (nom, a, b, filet) in enumerate(SEG):
        x = lire(SRC[nom], a, b)
        r = np.sqrt(np.mean(x ** 2)) + 1e-9
        x = x * min(0.05 / r, 6.0) * (0.35 if filet else 1.0)   # pendant l'attente, l'eau en boucle prend le dessus
        if filet:
            n = len(x)
            rep = np.tile(boucle, n // len(boucle) + 2)
            off = (i * 37731) % len(boucle)
            eau = rep[off:off + n].copy()
            ts = a + np.arange(n) / SR
            eau *= np.clip(1 - (ts - FIN_FILET) / 0.12, 0, 1)
            x = x + eau
        f = int(0.01 * SR)
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        j = int(ST[i] * SR)
        buf[j:j + len(x)] += x[:len(buf) - j]
    # sound design
    for a, b, _ in TEXTES:
        w = whoosh(SR, 0.35, seed=int(a * 10)) * 0.10
        j = max(0, int((a - 0.12) * SR))
        buf[j:j + len(w)] += w[:len(buf) - j]
    for i in (2, 3):
        tk = tictac(SEG[i][2] - SEG[i][1]) * 0.05
        j = int(ST[i] * SR)
        buf[j:j + len(tk)] += tk[:len(buf) - j]
    p = pop() * 0.12
    j = int(TEXTES[-1][0] * SR)
    buf[j:j + len(p)] += p[:len(buf) - j]
    buf = buf[:int(TOTAL * SR)]
    tmp = os.path.join(WORK, "verre_raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    m = subprocess.run(["ffmpeg", "-i", tmp, "-af", "pan=stereo|c0=c0|c1=c0,ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
    out = os.path.join(WORK, "verre_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    f"pan=stereo|c0=c0|c1=c0,volume={-14 - I:.2f}dB,alimiter=limit=0.89:level=false", out], check=True)
    return out


def video():
    v = os.path.join(WORK, "verre_v.mp4")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-vf",
                           "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-profile:v", "high",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                           v], stdin=subprocess.PIPE)
    for _, f in render():
        wr.stdin.write(np.ascontiguousarray(f).tobytes())
    wr.stdin.close()
    wr.wait()
    final = os.path.join(WORK, "BENFIT_verre_infini.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", audio(), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, round(TOTAL, 2), "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        from PIL import Image
        for T, f in render(only=[float(x) for x in sys.argv[2:]]):
            Image.fromarray(f).resize((360, 640)).save(os.path.join(WORK, f"vs_{T:05.2f}.png"))
    else:
        video()
