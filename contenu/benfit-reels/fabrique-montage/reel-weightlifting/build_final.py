"""Reel #12 — habillage de la VERSION FINALE DE BENE (30 nov. 2026, VID_20261130_083247_858_bsl.mp4, 73,9 s).

Demande : « ne touche à rien au niveau des cuts, juste embellis-la, rajoute des effets de transition entre chaque ».
Ses textes (titre, SNATCH, CLEAN & JERK) sont déjà dans sa vidéo → on n'y touche pas.
Aucune coupe déplacée : les transitions sont posées PAR-DESSUS chaque coupe (centrées dessus).
  - néon orange + whoosh + impact sur les 3 grands changements (Bene → Thomas, → épaulé-jeté, → squats) ;
  - glissé rapide (l'image pousse la suivante, ±0,2 s, sans flou ni flash) + whoosh sur les autres coupes,
    sens alterné. Pendant le glissé, la partie cachée du plan voisin est sa première / dernière image figée.
Couleurs d'origine BT.709, son d'origine de Bene + bruitages seulement. Export 1080×1920, CRF 12 slow, AAC 320k.

  python build_final.py [stills T…]   ($SRC = vidéo de Bene, $WORK = sortie)
"""
import os, sys, subprocess, math, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_weightlifting import neon, whoosh, impact  # noqa: E402  (même néon sans flou, mêmes bruitages)

SRC = os.environ.get("SRC", "/home/claude/run/fin/src.mp4")
WORK = os.environ.get("WORK", "/home/claude/run/fin/out")
W, H, FPS = 1080, 1920, 30

# Coupes de Bene (détection de plans, vérifiées image par image) : (temps, type)
CUTS = [(5.200, "neon"), (9.100, "glisse"), (15.000, "glisse"), (20.433, "glisse"), (25.300, "neon"),
        (36.867, "glisse"), (47.833, "glisse"), (54.600, "neon"), (59.667, "glisse")]
TR_NEON, TR_GL = 0.42, 0.40


def vf_scale():
    return f"scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int"


def frame_at(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", SRC, "-frames:v", "1", "-vf", vf_scale(),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)


def ease(x):
    x = min(1.0, max(0.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def glisse(out_f, in_f, u, sens):
    """u de -1 à 1 (0 = coupe). Le plan sortant part sur le côté, le plan entrant le pousse."""
    p = ease((u + 1) / 2)
    off = int(round(p * W))
    img = np.empty_like(out_f)
    if sens > 0:   # vers la gauche
        img[:, :W - off] = out_f[:, off:]
        img[:, W - off:] = in_f[:, :off]
    else:          # vers la droite
        img[:, off:] = out_f[:, :W - off]
        img[:, :off] = in_f[:, W - off:]
    return img


def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", vf_scale(), "-r", str(FPS),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    sz, k = W * H * 3, 0
    while True:
        x = p.stdout.read(sz)
        if len(x) < sz:
            break
        yield k / FPS, np.frombuffer(x, np.uint8).reshape(H, W, 3)
        k += 1
    p.wait()


def render(only=None):
    """Lecture image par image avec 8 images d'avance (pour avoir la 1re image du plan entrant avant la coupe)."""
    from collections import deque
    cut_idx = {int(round(c * FPS)): (c, kind) for c, kind in CUTS}
    gl = [c for c, k in CUTS if k == "glisse"]
    half = int(round(TR_GL / 2 * FPS))
    buf, last_out, src = deque(), {}, frames()
    done = False
    k = 0
    while True:
        while not done and len(buf) < half + 2:
            try:
                buf.append(next(src)[1])
            except StopIteration:
                done = True
        if not buf:
            break
        f = buf[0]
        T = k / FPS
        if k + 1 in cut_idx:
            last_out[k + 1] = f                       # dernière image du plan sortant
        if only is None or any(abs(T - x) < 0.5 / FPS for x in only):
            for ci, (c, kind) in cut_idx.items():
                d = k - ci
                if kind == "neon" and abs(T - c) < TR_NEON / 2:
                    f = neon(f, (T - c) / (TR_NEON / 2))
                elif kind == "glisse" and -half <= d < half:
                    u = (d + 0.5) / half              # -1 → 1, la coupe au milieu
                    sens = 1 if gl.index(c) % 2 == 0 else -1
                    if d < 0:
                        f = glisse(f, buf[-d], u, sens)          # buf[-d] = 1re image du plan entrant
                    else:
                        f = glisse(last_out[ci], f, u, sens)
            yield T, f
        buf.popleft()
        k += 1


def audio(total):
    SR = 48000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    st = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    mono = st.mean(1)
    ref = float(np.sqrt(np.mean(mono ** 2)) + 1e-9)
    fx = np.zeros(len(st), np.float32)
    for k, (c, kind) in enumerate(CUTS):
        w = whoosh(SR, 0.45 if kind == "glisse" else 0.5, seed=k) * ref * (3.0 if kind == "glisse" else 4.0)
        j = int((c - 0.28) * SR)
        fx[j:j + len(w)] += w[:max(0, len(fx) - j)]
        if kind == "neon":
            im = impact(SR) * ref * 3.2
            j = int(c * SR)
            fx[j:j + len(im)] += im[:max(0, len(fx) - j)]
    mix = st + fx[:, None] * 0.708
    peak = np.abs(mix).max()
    if peak > 0.98:
        mix *= 0.98 / peak
    out = os.path.join(WORK, "final_mix.wav")
    with wave.open(out, "w") as w_:
        w_.setnchannels(2)
        w_.setsampwidth(2)
        w_.setframerate(SR)
        w_.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    return out


def video():
    os.makedirs(WORK, exist_ok=True)
    vout = os.path.join(WORK, "final_v.mp4")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-vf",
                           "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
                           "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-profile:v", "high", "-tune", "film",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                           "-color_range", "tv", vout], stdin=subprocess.PIPE)
    n = 0
    for _, f in render():
        wr.stdin.write(np.ascontiguousarray(f).tobytes())
        n += 1
    wr.stdin.close()
    wr.wait()
    a = audio(n / FPS)
    final = os.path.join(WORK, "BENFIT_weightlifting_session_final.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vout, "-i", a, "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
                    "-shortest", "-movflags", "+faststart", final], check=True)
    print("ok", final, round(n / FPS, 2), "s")


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        from PIL import Image
        for T, f in render(only=[float(x) for x in sys.argv[2:]]):
            Image.fromarray(f).resize((270, 480), Image.LANCZOS).save(os.path.join(WORK, f"fs_{T:06.3f}.png"))
    else:
        video()
