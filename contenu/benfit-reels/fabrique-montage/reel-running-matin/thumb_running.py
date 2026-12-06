"""Miniature « MORNING RUN » (Reel #14, 6 déc. 2026).
Photo réelle : selfie de Bene en courant, casque sur les oreilles (vidéo de Bene à 51,6 s), couleurs d'origine BT.709,
rien d'inventé. Titre Anton blanc bord marine en bas, sur sa veste sombre, dans la zone 3:4 (y ≤ 1680).
  python thumb_running.py   ($SRC = vidéo de Bene, $WORK = sortie, $T = instant de la photo)
"""
import os, sys, subprocess
import numpy as np
import cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as E  # noqa: E402

SRC = os.environ.get("SRC", "/home/claude/work/running/src.mp4")
WORK = os.environ.get("WORK", "/home/claude/work/running/out")
T = float(os.environ.get("T", "51.6"))
W, H = 1080, 1920

raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T), "-i", SRC, "-frames:v", "1", "-vf",
                      f"scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
img = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
g = np.ones(H, np.float32)
g[1150:] = 1 - 0.30 * np.clip((np.arange(1150, H) - 1150) / 450, 0, 1)
img = (img * g[:, None, None]).astype(np.uint8)
cv = E.Canvas(img)


def deco(c):
    for txt, y, size in (("MORNING", 1520, 170), ("RUN", 1680, 170)):
        E.font(c, E.NUM, size)
        tw = c.text_extents(txt).x_advance
        s = min(1.0, 980 / tw)
        c.save()
        c.translate(W / 2, y)
        c.scale(s, s)
        c.move_to(-tw / 2, 0)
        c.text_path(txt)
        c.set_source_rgba(*E.NAVY, 1)
        c.set_line_width(16)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
        c.set_source_rgba(1, 1, 1, 1)
        c.fill()
        c.restore()


cv.draw(deco)
os.makedirs(WORK, exist_ok=True)
out = os.path.join(WORK, "BENFIT_morning_run_miniature.png")
Image.fromarray(cv.out()).save(out, optimize=True)
print("ok", out)
