"""Miniature « A DAY IN MY LIFE » v2 (3 déc. 2026) : selfie casque à la salle envoyé par Bene (t-shirt kawaii).
Demande : « un peu de fun dans le style d'écriture » + « un élément de la culture jap ».
  - Photo réelle, couleurs d'origine, rien d'inventé ; 1080×1920 (photo agrandie en hauteur, recadrée au centre).
  - Titre penché : « A DAY IN » Anton blanc bord marine + « MY LIFE » blanc sur sticker ROSE (#F24F9A, le rose du t-shirt).
  - Petites étoiles ✦ dessinées (blanc / rose clair) + traits de vitesse. Pas d'orange, pas de perso dessiné.
  - ❌ Étiquette japonaise retirée : Bene la trouve « cliché » → ne pas mettre d'écriture japonaise.
  python thumb_selfie.py  (LOGO=1 = avec logo ; $PHOTO = image, $WORK = sortie)
"""
import os, sys, math
import numpy as np
import cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as E  # noqa: E402

PHOTO = os.environ.get("PHOTO", "/mnt/user-data/uploads/307f3eb3-image.png")
WORK = os.environ.get("WORK", "/home/claude/rush/out")
LOGO = os.environ.get("LOGO", "0") == "1"
W, H = 1080, 1920
NAVY, BLUE, BLUE_L, DEEP = E.NAVY, E.BLUE, E.BLUE_L, E.DEEP
PINK = (0xF2 / 255, 0x4F / 255, 0x9A / 255)      # rose du t-shirt kawaii (demande de Bene, 3 déc.)
PINK_L = (0xFF / 255, 0xB3 / 255, 0xD4 / 255)

im = Image.open(PHOTO).convert("RGB")
s = H / im.height
im = im.resize((round(im.width * s), H), Image.LANCZOS)
x0 = (im.width - W) // 2
img = np.asarray(im)[:, x0:x0 + W].copy()
# léger assombrissement du bas seulement (lisibilité du titre), dégradé doux
g = np.ones(H, np.float32)
g[1150:] = 1 - 0.30 * np.clip((np.arange(1150, H) - 1150) / 450, 0, 1)
img = (img * g[:, None, None]).astype(np.uint8)
cv = E.Canvas(img)


def outlined(c, txt, face, size, fill, stroke, lw):
    E.font(c, face, size)
    c.text_path(txt)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(*stroke)
    c.set_line_width(lw)
    c.stroke_preserve()
    c.set_source_rgb(*fill)
    c.fill()


def star(c, x, y, r, col, a=1.0):
    """Étoile à 4 branches (scintillement kawaii), tracé simple."""
    c.save()
    c.translate(x, y)
    pts = []
    for k in range(8):
        ang = -math.pi / 2 + k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.26
        pts.append((rr * math.cos(ang), rr * math.sin(ang)))
    c.move_to(*pts[0])
    for k in range(1, 9):                  # côtés incurvés vers le centre
        px, py = pts[k % 8]
        c.line_to(px, py)
    c.close_path()
    c.set_source_rgba(*col, a)
    c.fill()
    c.restore()


def deco(c):
    # --- traits de vitesse façon manga, en haut à droite (sur le plafond sombre)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, (y, l) in enumerate(((330, 150), (370, 95), (410, 130))):
        c.set_source_rgba(1, 1, 1, 0.85)
        c.set_line_width(7 - i)
        c.move_to(1010 - l, y)
        c.line_to(1010, y - 40)
        c.stroke()

    # --- titre penché
    c.save()
    c.translate(W / 2, 1420)
    c.rotate(math.radians(-5))
    E.font(c, E.NUM, 210)
    t1 = "A DAY IN"
    w1 = c.text_extents(t1).x_advance
    c.move_to(-w1 / 2 - 40, -40)
    outlined(c, t1, E.NUM, 210, (1, 1, 1), NAVY, 20)
    # sticker bleu « MY LIFE »
    E.font(c, E.NUM, 200)
    t2 = "MY LIFE"
    w2 = c.text_extents(t2).x_advance
    c.save()
    c.translate(70, 150)
    c.rotate(math.radians(3))
    pad = 34
    E.rrect(c, -w2 / 2 - pad + 6, -170 + 8, w2 + 2 * pad, 215, 26)      # ombre portée nette (marine profond)
    c.set_source_rgba(*DEEP, 0.55)
    c.fill()
    E.rrect(c, -w2 / 2 - pad, -170, w2 + 2 * pad, 215, 26)
    c.set_source_rgb(*PINK)
    c.fill_preserve()
    c.set_source_rgb(1, 1, 1)
    c.set_line_width(6)
    c.stroke()
    c.move_to(-w2 / 2, 18)
    c.set_source_rgb(1, 1, 1)
    c.show_text(t2)
    c.restore()
    c.restore()

    # --- étoiles kawaii
    for x, y, r, col in ((875, 1215, 46, (1, 1, 1)), (948, 1290, 24, PINK_L), (150, 1700, 34, (1, 1, 1)),
                         (230, 1185, 20, PINK_L), (1000, 480, 22, (1, 1, 1))):
        star(c, x, y, r, col)


def logo(c):
    lim = Image.open(os.path.join(HERE, "..", "..", "..", "logos", "benfit.png")).convert("RGBA")
    h = 160
    w = int(lim.width * h / lim.height)
    lim = lim.resize((w, h), Image.LANCZOS)
    a = np.asarray(lim).astype(np.float32)
    a[..., :3] *= a[..., 3:4] / 255
    a = a[..., [2, 1, 0, 3]].astype(np.uint8)
    surf = cairo.ImageSurface.create_for_data(bytearray(a.tobytes()), cairo.FORMAT_ARGB32, w, h, w * 4)
    c.set_source_surface(surf, W - w - 40, 560)
    c.paint()


cv.draw(deco)
if LOGO:
    cv.draw(logo)
os.makedirs(WORK, exist_ok=True)
out = os.path.join(WORK, "BENFIT_a_day_in_my_life_miniature_v2" + ("_logo" if LOGO else "") + ".png")
Image.fromarray(cv.out()).save(out, optimize=True)
print("ok", out)
