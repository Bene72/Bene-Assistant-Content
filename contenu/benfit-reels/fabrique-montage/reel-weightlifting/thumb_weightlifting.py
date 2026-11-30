"""Miniature « WEIGHT LIFTING SESSION » (Reel #12, 30 nov. 2026).
Photo réelle : Bene en fente de jeté, barre au-dessus de la tête (rush à 133,0 s), couleurs d'origine BT.709, rien d'inventé.
Titre Anton blanc bord marine EN BAS, sur le plateau en bois (le haut est occupé par la barre), dans la zone 3:4 (y ≤ 1680).
  python thumb_weightlifting.py      ($SRC = rush, $WORK = sortie)
"""
import os, sys, subprocess
import numpy as np
import cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as E  # noqa: E402

SRC = os.environ.get("SRC", "/home/claude/run/src/rush.mp4")
WORK = os.environ.get("WORK", "/home/claude/run/out")
T = float(os.environ.get("T", "133.0"))
W, H = 1080, 1920

raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T), "-i", SRC, "-frames:v", "1", "-vf",
                      f"scale={W}:{H}:in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
img = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
# léger assombrissement du bas (lisibilité du titre), dégradé doux
g = np.ones(H, np.float32)
g[1200:] = 1 - 0.35 * np.clip((np.arange(1200, H) - 1200) / 400, 0, 1)
img = (img * g[:, None, None]).astype(np.uint8)
cv = E.Canvas(img)


def deco(c):
    for txt, y, size in (("WEIGHT LIFTING", 1480, 170), ("SESSION", 1660, 190)):
        E.font(c, E.NUM, size)
        tw = c.text_extents(txt).x_advance
        s = min(1.0, 980 / tw)
        c.save()
        c.translate(W / 2, y)
        c.scale(s, s)
        c.move_to(-tw / 2, 0)
        c.text_path(txt)
        c.set_source_rgba(0x0A / 255, 0x20 / 255, 0x6B / 255, 1)
        c.set_line_width(16)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
        c.set_source_rgba(1, 1, 1, 1)
        c.fill()
        c.restore()


LOGO = os.environ.get("LOGO", "0") == "1"   # variante avec le logo BEN&FIT (à gauche, sur le mur)


def logo(c):
    import cairo as C
    im = Image.open(os.path.join(HERE, "..", "..", "..", "logos", "benfit.png")).convert("RGBA")
    h = 230
    w = int(im.width * h / im.height)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= a[..., 3:4] / 255
    a = a[..., [2, 1, 0, 3]].astype(np.uint8)
    surf = C.ImageSurface.create_for_data(bytearray(a.tobytes()), C.FORMAT_ARGB32, w, h, w * 4)
    c.set_source_surface(surf, 70, 930)
    c.paint()


cv.draw(deco)
if LOGO:
    cv.draw(logo)
os.makedirs(WORK, exist_ok=True)
out = os.path.join(WORK, "BENFIT_weightlifting_session_miniature" + ("_logo" if LOGO else "") + ".png")
Image.fromarray(cv.out()).save(out, optimize=True)
print("ok", out)
