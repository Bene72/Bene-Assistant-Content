"""Démo des effets « PUSH DAY » (10 déc. 2026) sur le rush de la séance arraché (Reel #18) :
titre gravé sur le mur derrière Bene (2,5 s) → passage devant l'objectif → développé haltères avec « PUSH DAY ».
  python demo_pushday.py      ($SRC = rush du 10 déc., $OUT = vidéo de sortie)"""
import os, sys, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "reel-weightlifting"))
import effets as fx  # noqa: E402
from build_weightlifting import whoosh  # noqa: E402

SRC = os.environ.get("SRC", "/home/claude/reel/src.mp4")
OUT = os.environ.get("OUT", "/home/claude/fx_test/demo_pushday.mp4")
W, H, FPS = 1080, 1920, 30


def clip(t0, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(dur), "-i", SRC, "-vf",
                          f"fps={FPS},scale={W}:{H}:in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return list(np.frombuffer(raw[:n * W * H * 3], np.uint8).reshape(n, H, W, 3))


A = clip(11.4, 3.0)     # mise en place de l'arraché
B = clip(96.4, 3.0)     # développé haltères
NT = 9                  # 0,3 s de passage
frames = []
for i, f in enumerate(A[:-NT // 2]):
    cv = fx.Canvas(f)
    fx.fx_titre_mur(cv, i / FPS, lignes=("SNATCH", "DAY"), y=620, dur=10)
    frames.append(cv.out())
for k in range(NT):
    frames.append(fx.tr_passage(A[len(A) - NT // 2 - 1], B[0], (k + 0.5) / NT))
for i, f in enumerate(B):
    cv = fx.Canvas(f)
    fx.fx_titre_mur(cv, i / FPS, lignes=("PUSH", "DAY"), y=520, dur=10)
    frames.append(cv.out())

SR = 48000
n = int(len(frames) / FPS * SR)
aud = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", "11.4", "-t", str(len(frames) / FPS), "-i", SRC,
                                    "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout,
                    np.float32).copy()[:n]
aud = np.pad(aud, (0, n - len(aud))) * 0.5
j = int((len(A) - NT // 2 - 4) / FPS * SR)
w = whoosh(SR, 0.4, seed=3) * 0.3
aud[j:j + len(w)] += w[:n - j]
wav = OUT + ".wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", wav],
               input=aud.astype(np.float32).tobytes(), check=True)
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                      "-i", "-", "-i", wav, "-vf", "scale=out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264",
                      "-crf", "16", "-c:a", "aac", "-b:a", "256k", "-ac", "2", "-shortest", "-colorspace", "bt709",
                      "-color_primaries", "bt709", "-color_trc", "bt709", OUT], stdin=subprocess.PIPE)
for f in frames:
    p.stdin.write(np.ascontiguousarray(f).tobytes())
p.stdin.close()
p.wait()
print("ok", OUT, len(frames) / FPS)
