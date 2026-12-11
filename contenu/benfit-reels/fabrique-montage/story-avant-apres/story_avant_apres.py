"""Story Instagram « avant / après » (réf. @zain_en5, 11 déc. 2026 — Bene : « j'aime beaucoup ces effets »).
Une photo de Bene en deux : à gauche la photo brute (« Before »), à droite la même photo transformée (« After ») :
  - étalonnage sombre « salle de nuit », lumière teintée bleu BEN&FIT ;
  - chiffres binaires 0/1 qui flottent dans le décor, en profondeur (nets devant, flous derrière), DERRIÈRE Bene ;
  - 2 grands chiffres flous en fond (« 1 », « 0 ») ;
  - titre de séance en lettres empilées verticalement sur le bord droit, lumineuses, avec traînée de vitesse vers la gauche ;
  - étiquettes « Before » / « After » en police machine à écrire sur pavé sombre, en escalier sur la ligne de séparation.
Couleur d'accent = bleu vif BEN&FIT #2E6BFF (le néon lumineux est l'exception validée pour ce format).
  python story_avant_apres.py PHOTO_OU_VIDEO [--t SECONDES] [--titre "SHOULDER DAY"] [--split 0.40] [--out fichier.png]
"""
import os, sys, argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
POL = os.path.join(HERE, "..", "..", "..", "polices")
ANTON = os.path.join(POL, "Anton-Regular.ttf")
MONO = os.path.join(POL, "LMMonoLt10-Bold.otf")
W, H = 1080, 1920
BLEU = np.array([46, 107, 255], np.float32)          # #2E6BFF
MARINE = np.array([10, 32, 107], np.float32)         # #0A206B


def charger(src, t):
    if src.lower().endswith((".mp4", ".mov", ".m4v")):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", src, "-frames:v", "1", "-vf",
                              f"scale={W}:{H}:force_original_aspect_ratio=increase:in_color_matrix=bt709,crop={W}:{H}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
    im = Image.open(src).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return np.asarray(im.crop((x, y, x + W, y + H))).copy()


def nuit_bleue(f, person):
    """Étalonnage « After » : sombre, contrasté, ombres tirées vers le marine, peau gardée naturelle (sur Bene, moins fort)."""
    x = f.astype(np.float32) / 255
    l = x.mean(axis=2, keepdims=True)
    fond = l + (x - l) * 0.45                                  # décor désaturé
    fond = fond ** 1.8 * 0.80
    fond = fond * (1 - 0.35 * (1 - l)) + (MARINE / 255) * 0.22 * (1 - fond)   # ombres marine
    bene = np.clip((x - 0.5) * 1.12 + 0.5, 0, 1) ** 1.12    # Bene : juste plus de relief
    pm = person[..., None]
    return np.clip(fond * (1 - pm) + bene * pm, 0, 1)


def calque_texte(draw_fn):
    im = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(im))
    return np.asarray(im).astype(np.float32) / 255


def lueur(m, rayons=((6, 0.9), (22, 0.6), (60, 0.35))):
    out = np.zeros_like(m)
    for r, g in rayons:
        out += np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255 * g
    return out


def poser(img, m, couleur, a=1.0):
    k = np.clip(m * a, 0, 1)[..., None]
    return img * (1 - k) + (couleur / 255) * k


def construire(f, titre="SHOULDER DAY", split=0.40, seed=7):
    import segmentation
    person = segmentation.mask(f).astype(np.float32)
    rng = np.random.default_rng(seed)
    after = nuit_bleue(f, person)
    behind = 1 - person

    # 1. grands chiffres flous en fond
    def gros(d):
        ft = ImageFont.truetype(ANTON, 620)
        d.text((W * 0.50, 120), "1", font=ft, fill=255)
        d.text((W * 0.66, 760), "0", font=ft, fill=170)
    m = calque_texte(gros)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))).astype(np.float32) / 255
    after = poser(after, m * behind, np.array([150, 175, 235], np.float32), 0.35)

    # 2. chiffres binaires en profondeur (taille + netteté = distance), derrière Bene
    for couche, (n, taille, flou, alpha) in enumerate([(14, 26, 3, 0.45), (9, 40, 1.5, 0.7), (5, 62, 0, 0.95)]):
        def binaires(d):
            ft = ImageFont.truetype(MONO, taille)
            for _ in range(n):
                x = rng.uniform(split * W + 20, W * 0.86)
                y = rng.uniform(260, H - 380)
                s = "".join(rng.choice(["0", "1"], rng.integers(3, 9)))
                if rng.random() < 0.4:                            # colonne verticale
                    for j, ch in enumerate(s):
                        d.text((x, y + j * taille * 1.05), ch, font=ft, fill=255)
                else:
                    d.text((x, y), s, font=ft, fill=255)
        m = calque_texte(binaires)
        if flou:
            m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(flou))).astype(np.float32) / 255
        after = poser(after, lueur(m, ((4, 0.5), (14, 0.3))) * behind, BLEU, 0.55 * alpha)
        after = poser(after, m * behind, np.array([150, 185, 255], np.float32), alpha)

    # 3. titre vertical à droite : lettres empilées, traînée vers la gauche, lueur bleue
    lettres = [c for c in titre.upper()]
    nl = len(lettres)
    pas = min(150, (H - 560) / max(nl, 1))
    size = int(pas * 1.02)

    def lettres_fn(dx):
        def fn(d):
            ft = ImageFont.truetype(ANTON, size)
            y = 300 + (H - 640 - pas * nl) / 2
            for c in lettres:
                if c != " ":
                    w_ = d.textlength(c, font=ft)
                    d.text((W - 70 - w_ / 2 - dx - size * 0.32, y - size * 0.22), c, font=ft, fill=255)
                y += pas if c != " " else pas * 0.5
        return fn
    trainee = sum(calque_texte(lettres_fn(dx)) * (0.55 * (1 - k / 7)) for k, dx in enumerate(range(6, 90, 12)))
    after = poser(after, np.clip(trainee, 0, 1), BLEU, 0.55)
    net = calque_texte(lettres_fn(0))
    after = poser(after, np.clip(lueur(net), 0, 1), BLEU, 0.85)
    after = poser(after, net, np.array([240, 246, 255], np.float32), 1.0)

    # 4. assemblage avant | après
    x0 = int(W * split)
    out = after.copy()
    out[:, :x0] = f[:, :x0].astype(np.float32) / 255
    out[:, x0 - 2:x0 + 2] *= 0.25
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

    # 5. étiquettes machine à écrire en escalier sur la séparation
    d = ImageDraw.Draw(img, "RGBA")
    ft = ImageFont.truetype(MONO, 64)
    ys = np.where(person.max(axis=1) > 0.5)[0]
    tete = int(ys.min()) if len(ys) else 700                 # haut de la tête : les étiquettes restent au-dessus
    yA = max(270, tete - 200)
    for mot, (cx, cy) in (("After", (x0 + 10, yA)), ("Before", (x0 - 250, yA + 82))):
        w_ = d.textlength(mot, font=ft)
        d.rectangle((cx - 18, cy - 8, cx + w_ + 22, cy + 74), fill=(18, 18, 20, 215))
        d.text((cx, cy), mot, font=ft, fill=(245, 245, 245))
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--t", type=float, default=0.0)
    ap.add_argument("--titre", default="SHOULDER DAY")
    ap.add_argument("--split", type=float, default=0.40)
    ap.add_argument("--out", default="story_avant_apres.png")
    a = ap.parse_args()
    construire(charger(a.src, a.t), a.titre, a.split).save(a.out)
    print("ok", a.out)
