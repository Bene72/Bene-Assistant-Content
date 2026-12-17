"""Reel #23 — séance du 17 déc. 2026 (VID_20261217_020849_069_bsl.mp4, 55,8 s, 60 i/s) : épaulés-jetés.
Demande de Bene : « cut, transitions et 2 effets max ». ~21,7 s, style « simple et efficace » (salle sombre, reps entières,
vitesse réelle, coupes franches) — base : reel-jour-2026-12-11/build_jour.py.
  - effet 1 : « TRAINING » gravé sur le mur derrière lui (1re rep) ;
  - effet 2 : compte-tours RPE 9/10 après le jeté du 2e plan ;
  - transitions : 2 néons orange (+ whoosh / impact), fondu au noir à la fin.
  python build_seance17.py [stills T…]      DRAFT=1 → brouillon 720p      ($SRC, $WORK)"""
import os, sys, subprocess, wave
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FAB = os.path.join(HERE, "..")
for d in ("reel-court-simple", "effets", "reel-weightlifting", "reel-jour-2026-12-11"):
    sys.path.insert(0, os.path.join(FAB, d))
os.environ.setdefault("SRC", "/home/claude/work/r23/src.mp4")
os.environ.setdefault("WORK", "/home/claude/work/r23/out")
import build_court as bc  # noqa: E402
bc.SRC = os.environ["SRC"]
import effets as fx  # noqa: E402
from build_weightlifting import neon, whoosh, impact  # noqa: E402
from build_jour import moteur, clic  # noqa: E402

W, H, FPS = bc.W, bc.H, bc.FPS
SRC, WORK = os.environ["SRC"], os.environ["WORK"]
DRAFT = os.environ.get("DRAFT") == "1"

# (durée, début dans le rush, entrée)
PLAN = [(3.8, 6.60, None),      # épaulé 1 — TRAINING gravé sur le mur
        (4.1, 19.20, "neon"),   # épaulé 2 (squat)
        (5.7, 26.90, None),     # jeté de l'épaulé 2 + lâcher de barre (coupe franche)
        (5.8, 47.60, "neon"),   # 2e plan : épaulé + jeté, puis compte-tours RPE
        (2.4, 53.40, None)]     # il marche vers la caméra, fondu au noir
TR = 9
ST, TOTAL = [], 0.0
for p in PLAN:
    ST.append(TOTAL)
    TOTAL += p[0]
RPE_T = 4.15                    # dans le plan 3 : juste après le verrouillage au-dessus de la tête


def habille(i, k, f):
    t = k / FPS
    if i == 0 and t < 1.5:
        cv = fx.Canvas(f)
        fx.fx_titre_mur(cv, t, lignes=("TRAINING",), y=470, dur=1.5)
        return cv.out()
    if i == 3 and t >= RPE_T:
        cv = fx.Canvas(f)
        fx.fx_compteur(cv, t - RPE_T, valeur=9, affiche="9/10", label="RPE", dur=1.6, cx=250, cy=1330, R=200)
        return cv.out()
    return f


def plan_frames(i):
    dur, s0, _ = PLAN[i]
    n = int(round(dur * FPS))
    c = bc.lire(s0, dur)
    out = []
    for k in range(n):
        f = habille(i, k, bc.cinema(c[min(k, len(c) - 1)]))
        if i == len(PLAN) - 1 and k >= n - 18:
            f = (f * ((n - k) / 18)).astype(np.uint8)
        out.append(f)
    return out


def frames(only=None):
    for i in range(len(PLAN)):
        if only is not None and not any(ST[i] <= x < ST[i] + PLAN[i][0] for x in only):
            continue
        fr = plan_frames(i)
        if PLAN[i][2] == "neon":
            for k in range(TR // 2):
                fr[k] = neon(fr[k], (k + 0.5) / (TR // 2))
        if i + 1 < len(PLAN) and PLAN[i + 1][2] == "neon":
            for k in range(TR // 2):
                j = len(fr) - TR // 2 + k
                fr[j] = neon(fr[j], (k + 0.5) / (TR // 2))
        for k, f in enumerate(fr):
            yield ST[i] + k / FPS, f


def audio():
    SR = 48000
    buf = np.zeros(int(TOTAL * SR) + SR, np.float32)

    def put(sig, at, g):
        j = int(at * SR)
        if j < 0:
            sig, j = sig[-j:], 0
        buf[j:j + len(sig)] += sig[:len(buf) - j] * g
    for i, (dur, s0, entree) in enumerate(PLAN):
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s0:.3f}", "-t", f"{dur:.3f}", "-i", SRC, "-ac", "1",
                                          "-ar", str(SR), "-af", "highpass=f=60", "-f", "f32le", "-"],
                                         capture_output=True).stdout, np.float32).copy()
        f_ = int(0.015 * SR)
        x[:f_] *= np.linspace(0, 1, f_)
        x[-f_:] *= np.linspace(1, 0, f_)
        put(x, ST[i], 0.5)
        if entree == "neon":
            put(whoosh(SR, 0.4, seed=i), ST[i] - 0.25, 0.18)
            put(impact(SR), ST[i], 0.2)
    put(impact(SR), ST[0] + 0.05, 0.15)                 # titre sur le mur
    put(clic(SR), ST[3] + RPE_T, 0.25)                  # compte-tours
    put(moteur(SR), ST[3] + RPE_T + 0.05, 0.10)
    buf = buf[:int(TOTAL * SR)]
    tmp = os.path.join(WORK, "raw.wav")
    with wave.open(tmp, "w") as w_:
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR)
        w_.writeframes((np.clip(buf / max(1.0, np.abs(buf).max()), -1, 1) * 32767).astype(np.int16).tobytes())
    out = os.path.join(WORK, "mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,pan=stereo|c0=0.708*c0|c1=0.708*c0",
                    "-ar", str(SR), out], check=True)
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    final = os.path.join(WORK, "BROUILLON_seance_17dec_720p.mp4" if DRAFT else "BENFIT_seance_2026-12-17.mp4")
    vf = ("scale=720:1280:flags=lanczos," if DRAFT else "") + "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", audio(), "-map", "0:v", "-map", "1:a", "-vf", vf, "-c:v", "libx264",
                           "-preset", "veryfast" if DRAFT else "slow", "-crf", "23" if DRAFT else "12",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                           "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", final], stdin=subprocess.PIPE)
    n = 0
    for _, f in frames():
        wr.stdin.write(np.ascontiguousarray(f).tobytes())
        n += 1
    wr.stdin.close()
    wr.wait()
    print("ok", final, n / FPS, "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        ts = [float(x) for x in sys.argv[2:]]
        imgs = [Image.fromarray(f).resize((270, 480)) for T, f in frames(only=ts) if any(abs(T - x) < 0.5 / FPS for x in ts)]
        o = Image.new("RGB", (270 * len(imgs), 480))
        for j, im in enumerate(imgs):
            o.paste(im, (270 * j, 0))
        o.save(os.path.join(WORK, "stills.png"))
        print(len(imgs))
    else:
        video()
