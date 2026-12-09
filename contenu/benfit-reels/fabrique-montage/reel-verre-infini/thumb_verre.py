"""Miniature du Reel #17 « Verre d'eau infini » : la main sur le visage pendant que l'eau coule sans fin (v3, 16 s,
filet ajouté comme dans la vidéo), couleurs d'origine. Hook Anton « BOIS PLUS D'EAU » + bloc bleu Coda « …qu'il disait », en haut sur le mur (le verre et le filet restent visibles).
  python thumb_verre.py   ($V2, $V3, $WORK)"""
import os, sys
import cairo
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as E  # noqa: E402
from filet import Filet, lire  # noqa: E402

V2 = os.environ.get("V2", "/home/claude/work/verre/v2.mp4")
V3 = os.environ.get("V3", "/home/claude/work/verre/v3.mp4")
WORK = os.environ.get("WORK", "/home/claude/work/verre/out")
W, H = 1080, 1920
F = Filet(V2, V3)
img = F.poser(lire(V3, 16.0, 1 / 60)[0], 40)
cv = E.Canvas(img)


def deco(c):
    # titre sur le mur à droite de sa tête (dans la zone visible de la grille 3:4, rien sur le visage ni le verre)
    E.font(c, E.NUM, 175)
    for txt, y in (("BOIS PLUS", 560), ("D'EAU", 735)):
        tw = c.text_extents(txt).x_advance
        c.move_to(1030 - tw, y)
        c.text_path(txt)
        c.set_source_rgb(*E.BLUE)
        c.set_line_width(14)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
        c.set_source_rgb(1, 1, 1)
        c.fill()
    E.font(c, "Coda", 60)
    lab = "…qu'il disait"
    lw = c.text_extents(lab).x_advance
    E.rrect(c, 1030 - lw - 52, 775, lw + 52, 88, 10)
    c.set_source_rgb(*E.BLUE)
    c.fill()
    c.move_to(1030 - lw - 26, 838)
    c.text_path(lab)
    c.set_source_rgb(1, 1, 1)
    c.fill()


cv.draw(deco)
os.makedirs(WORK, exist_ok=True)
Image.fromarray(cv.out()).save(os.path.join(WORK, "BENFIT_verre_infini_miniature.jpg"), quality=95)
print("ok")
