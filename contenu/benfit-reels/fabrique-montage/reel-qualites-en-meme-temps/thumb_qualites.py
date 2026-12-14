"""Miniature « naturelle » du Reel #20 (tout développer en même temps), 1080×1920 — textes dans la zone 3:4 (y 240 → 1680).
Photo : caméra de face (VID_20261214_070625_091_bsl, 245 s, regard caméra — pas de vrai sourire dans les rushs :
  à remplacer par une photo de Bene souriant s'il en envoie une : $CAM=photo.jpg), étalonnage léger, rien d'inventé ; décor flouté.
Haut : étiquette papier « Tout développer en même temps ? » au feutre marine, « tout » souligné bleu.
Bas : « TU T'Y PERDS. » Anton blanc bord bleu + bloc bleu Coda « T'EN CHOISIS UN ET T'ES FOCUS » (ses mots).
  python thumb_qualites.py    ($CAM, $WORK, $T)
"""
import os, sys, math, subprocess
import numpy as np
import cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as fx  # noqa: E402

CAM = os.environ.get("CAM", "/mnt/user-data/uploads/VID_20261214_070625_091_bsl.mp4")
WORK = os.environ.get("WORK", "/home/claude/work/q")
T = float(os.environ.get("T", "245.0"))
W, H = 1080, 1920
INK = (0x0A / 255, 0x20 / 255, 0x6B / 255)

raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T), "-i", CAM, "-frames:v", "1", "-vf",
                      "crop=1260:2240:110:120,scale=1080:1920:flags=lanczos,"
                      "eq=contrast=1.04:saturation=1.04:brightness=0.03:gamma=1.08", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
img = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
cv = fx.Canvas(img)
# fond flouté comme un mode portrait (la figurine de manga derrière lui ne doit pas être reconnaissable)
import cv2
m = cv.person()
n, lab, st, _ = cv2.connectedComponentsWithStats((m > 0.5).astype(np.uint8))
garde = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))          # seulement la plus grande forme : Bene
m = m * (lab == garde)
# la figurine de l'étagère touche la casquette sur le masque : au-dessus de la tête, on ne garde net que le noir
# de la casquette (la figurine et le mur restent flous, la figurine ne doit pas être reconnaissable)
m[:555] = 0
zone = (slice(555, 680), slice(600, 860))
lum = img[zone].mean(axis=2) / 255
m[zone] = m[zone] * (lum < 0.28)
m[555:640, 655:860] = 0
m = m[..., None]
cv.f = cv.f * m + cv.blurred(30) * (1 - m)


def deco(c):
    # étiquette papier
    c.save()
    c.translate(540, 330)
    c.rotate(math.radians(-2.5))
    fx.rrect(c, -420, -78 + 10, 840, 156, 6)
    c.set_source_rgba(0, 0, 0, 0.22)
    c.fill()
    fx.rrect(c, -420, -78, 840, 156, 6)
    c.set_source_rgba(0.98, 0.97, 0.94, 0.97)
    c.fill()
    for x in (-370, 370):
        c.save()
        c.translate(x, -78)
        c.rotate(math.radians(-8 if x < 0 else 8))
        c.rectangle(-55, -16, 110, 32)
        c.set_source_rgba(0.93, 0.89, 0.78, 0.85)
        c.fill()
        c.restore()
    fx.font(c, "Permanent Marker", 56)
    t1, t2 = "", "Tout développer en même temps ?"
    w1, w2 = c.text_extents(t1).x_advance, c.text_extents(t2).x_advance
    wu = c.text_extents("Tout").x_advance
    x0 = -(w1 + w2) / 2
    c.move_to(x0, 26)
    c.text_path(t1 + t2)
    c.set_source_rgb(*INK)
    c.fill()
    # soulignement feutre sous « gras »
    c.set_source_rgb(*fx.BLUE)
    c.set_line_width(9)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0 + w1 + 4, 52)
    c.curve_to(x0 + w1 + wu * 0.35, 46, x0 + w1 + wu * 0.7, 58, x0 + w1 + wu * 0.95, 48)
    c.stroke()
    c.restore()
    # dégradé de lisibilité en bas
    g = cairo.LinearGradient(0, 1150, 0, 1920)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, *fx.NAVY, 0.6)
    c.rectangle(0, 1150, W, 770)
    c.set_source(g)
    c.fill()
    # mot-clé géant
    fx.font(c, fx.NUM, 270)
    tw = c.text_extents("TU T'Y PERDS.").x_advance
    s = min(1.0, 980 / tw)
    c.save()
    c.translate(540, 1450)
    c.scale(s, s)
    c.move_to(-tw / 2, 0)
    c.text_path("TU T'Y PERDS.")
    c.set_source_rgb(*fx.BLUE)
    c.set_line_width(16)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.stroke_preserve()
    c.set_source_rgb(1, 1, 1)
    c.fill()
    c.restore()
    # bloc bleu Coda
    fx.font(c, "Coda", 64)
    lab = "T'EN CHOISIS UN ET T'ES FOCUS"
    lw = c.text_extents(lab).x_advance
    s2 = min(1.0, 900 / (lw + 52))
    c.save()
    c.translate(540, 1590)
    c.scale(s2, s2)
    fx.rrect(c, -lw / 2 - 26, -62, lw + 52, 92, 10)
    c.set_source_rgb(*fx.BLUE)
    c.fill()
    c.move_to(-lw / 2, 4)
    c.text_path(lab)
    c.set_source_rgb(1, 1, 1)
    c.fill()
    c.restore()


cv.draw(deco)
out = Image.fromarray(cv.out())
os.makedirs(WORK, exist_ok=True)
p = os.path.join(WORK, "BENFIT_qualites_miniature.jpg")
out.save(p, quality=95)
out.crop((0, 240, 1080, 1680)).resize((540, 720)).save(os.path.join(WORK, "miniature_grille.jpg"))
print("ok", p)
