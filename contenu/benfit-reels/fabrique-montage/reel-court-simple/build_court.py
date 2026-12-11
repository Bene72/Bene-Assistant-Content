"""Reel court « simple et efficace » (11 déc. 2026) — version 18 s de la séance du 10 déc. (Reel #18 Training).
Style des modèles CapCut aimés par Bene (@Hạ Nguyễn, @XARN) : salle sombre façon cinéma, plans courts calés sur une
grille de 0,5 s (son tendance ≈ 120 BPM ajouté par Bene), mots blancs un par un sur fond noir, écran partagé haut/bas
à l'ouverture, fondus au noir, une seule transition floue, aucun motion design.
Sound design discret : sons du rush (barre, haltères) baissés, « tic » sur chaque mot, whoosh doux sur le flou.
  python build_court.py [stills T…]        ($SRC = rush du 10 déc., $WORK)
Pour un autre rush : changer PLAN (temps source en s) et les mots (ses mots à lui, jamais des paroles de chanson)."""
import os, sys, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "reel-weightlifting"))
from build_weightlifting import whoosh  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
from floutage import FloutageTetes  # noqa: E402

# têtes des inconnus au fond floutées (v3, 11 déc.) ; le partenaire assis derrière aux élévations reste net
FLOU = FloutageTetes(garde_hauteur=0.33)
GARDER = {115.80: [(100, 900, 450, 1700)]}       # zone du partenaire assis (élévations latérales), par plan

SRC = os.environ.get("SRC", "/home/claude/reel/src.mp4")
WORK = os.environ.get("WORK", "/home/claude/reel/court")
FONT = os.path.join(HERE, "..", "..", "..", "polices", "Anton-Regular.ttf")
W, H, FPS = 1080, 1920, 30

# (type, durée s, contenu) — grille de 0,5 s
PLAN = [("split", 2.5, (13.25, 78.70)),        # arraché (haut) + arraché lourd (bas)
        ("mots", 1.5, ["ONE", "MORE", "REP"]),
        ("clip", 4.0, 96.30),                   # développé debout haltères, 3 reps (v2 : demandé par Bene)
        ("clip", 4.0, 115.80),                  # élévations latérales, 3 reps (v2)
        ("mots", 1.5, ["EVERY", "SINGLE", "DAY"]),
        ("clip", 2.0, 158.80),                  # curls du pote
        ("clip", 2.0, 37.40),                   # tirages du pote
        ("clip", 2.0, 91.90, "flou"),           # le raté (entrée en flou)
        ("clip", 2.5, 23.90)]                   # squat bras tendus, fondu au noir
# v2 (11 déc.) : 22 s ; un arraché retiré (2e angle) pour laisser la place au développé et aux élévations


def lire(t0, dur, h=H, crop=None):
    """Plan lu en pleine image, têtes des inconnus floutées, puis recadré si besoin (écran partagé)."""
    fr = _lire(t0, dur)
    FLOU.garder = GARDER.get(t0, [])
    fr = FLOU.appliquer(list(fr))
    if crop is not None:
        fr = [f[crop:crop + h] for f in fr]
    return fr


def _lire(t0, dur, h=H, crop=None):
    vf = f"fps={FPS},scale={W}:{H}:in_color_matrix=bt709"
    if crop:
        vf += f",crop={W}:{h}:0:{crop}"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{dur + 0.1:.3f}", "-i", SRC, "-vf", vf,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (W * h * 3)
    return np.frombuffer(raw[:n * W * h * 3], np.uint8).reshape(n, h, W, 3)[:int(round(dur * FPS))]


_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = (1 - 0.35 * np.clip((((_xx - W / 2) / (W * 0.75)) ** 2 + ((_yy - H / 2) / (H * 0.7)) ** 2), 0, 1))[..., None]


def cinema(f):
    """Étalonnage « salle sombre » : ombres et milieux baissés, couleurs ternies, coins assombris. Rien de saturé."""
    x = f.astype(np.float32) / 255
    x = x ** 1.5
    l = x.mean(axis=2, keepdims=True)
    x = l + (x - l) * 0.72
    x = x * 0.95 * VIGNETTE[:x.shape[0]]
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)


def carte_mots(mots, k, n):
    """Fond noir, un mot à la fois (grille de 0,5 s), Anton blanc ; le dernier mot avec 2 échos pâles à gauche/droite."""
    per = n // len(mots)
    i = min(k // per, len(mots) - 1)
    mot = mots[i]
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    size = 250
    ft = ImageFont.truetype(FONT, size)
    while d.textlength(mot, font=ft) > W * 0.8:
        size -= 6
        ft = ImageFont.truetype(FONT, size)
    w_ = d.textlength(mot, font=ft)
    x, y = (W - w_) / 2, H * 0.5 - size * 0.62
    if i == len(mots) - 1:
        u = min(1, (k - i * per) / 6)
        for s in (-1, 1):
            d.text((x + s * w_ * 1.08 * u, y), mot, font=ft, fill=(45, 45, 45))
    d.text((x, y), mot, font=ft, fill=(242, 242, 242))
    return np.asarray(im)


def frames():
    for p in PLAN:
        kind, dur = p[0], p[1]
        n = int(round(dur * FPS))
        if kind == "split":
            hh = H // 2
            a = lire(p[2][0], dur, hh, crop=(H - hh) // 2)
            b = lire(p[2][1], dur, hh, crop=(H - hh) // 2 + 120)
            for k in range(n):
                f = np.concatenate([a[min(k, len(a) - 1)], b[min(k, len(b) - 1)]], 0)
                f[hh - 3:hh + 3] = 0                                   # fine ligne noire entre les deux
                f = cinema(f)
                if k < 12:                                             # fondu d'entrée depuis le noir
                    f = (f * (k / 12)).astype(np.uint8)
                yield f
        elif kind == "mots":
            for k in range(n):
                yield carte_mots(p[2], k, n)
        else:
            c = lire(p[2], dur)
            last = p is PLAN[-1]
            for k in range(n):
                f = cinema(c[min(k, len(c) - 1)])
                if len(p) > 3 and p[3] == "flou" and k < 8:            # la seule transition floue
                    r = (8 - k) * 3
                    f = np.asarray(Image.fromarray(f).filter(ImageFilter.GaussianBlur(r)))
                if last and k >= n - 18:                               # fondu au noir final
                    f = (f * ((n - k) / 18)).astype(np.uint8)
                yield f


def total():
    return sum(int(round(p[1] * FPS)) for p in PLAN)


def audio():
    SR = 48000
    buf = np.zeros(int(total() / FPS * SR) + SR, np.float32)
    t = 0.0

    def put(sig, at, g):
        j = int(at * SR)
        buf[j:j + len(sig)] += sig[:len(buf) - j] * g
    tic = (np.random.default_rng(3).standard_normal(int(0.03 * SR)) * np.exp(-np.arange(int(0.03 * SR)) / SR * 160)).astype(np.float32)
    tic = np.diff(np.concatenate([[0], tic])) * 0.6
    for p in PLAN:
        kind, dur = p[0], p[1]
        if kind == "mots":
            for i in range(len(p[2])):
                put(tic, t + i * dur / len(p[2]), 0.25)
        else:
            srcs = p[2] if kind == "split" else (p[2],)
            for s in srcs:
                x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-t", f"{dur:.3f}", "-i", SRC,
                                                  "-ac", "1", "-ar", str(SR), "-af", "highpass=f=80", "-f", "f32le", "-"],
                                                 capture_output=True).stdout, np.float32).copy()
                f_ = int(0.02 * SR)
                x[:f_] *= np.linspace(0, 1, f_)
                x[-f_:] *= np.linspace(1, 0, f_)
                put(x, t, 0.5 / len(srcs))
            if len(p) > 3 and p[3] == "flou":
                put(whoosh(SR, 0.4, seed=5), t - 0.2, 0.18)
        t += dur
    buf = buf[:int(total() / FPS * SR)]
    tmp = os.path.join(WORK, "court_raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    out = os.path.join(WORK, "court_mix.wav")
    # sons du rush en fond (-20 LUFS) : Bene ajoute un son tendance par-dessus sur Instagram
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    "loudnorm=I=-20:TP=-2:LRA=11,pan=stereo|c0=0.708*c0|c1=0.708*c0", "-ar", str(SR), out], check=True)
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    v = os.path.join(WORK, "court_v.mp4")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264",
                           "-preset", "slow", "-crf", "12", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", v], stdin=subprocess.PIPE)
    for f in frames():
        wr.stdin.write(np.ascontiguousarray(f).tobytes())
    wr.stdin.close()
    wr.wait()
    final = os.path.join(WORK, "BENFIT_training_court.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", audio(), "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, total() / FPS)


if __name__ == "__main__":
    video()
