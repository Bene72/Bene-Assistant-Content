"""Filet d'eau infini : on recopie le VRAI filet d'eau de la prise où Bene verse (v2), en boucle, sous le goulot de la
bouteille vide qu'il tient pendant l'attente (v3). Le verre ne bouge pas entre les prises (trépied) → le bas du filet
reste posé dans le verre ; le haut suit le goulot (suivi par corrélation d'image).
Repères (image verticale 1080×1920) : sortie du filet v2 (386, 1300) · goulot v3 réf. (400, 1325) · bord du verre y ≈ 1376.
"""
import subprocess
import numpy as np
import cv2

W, H = 1080, 1920
SX0, SX1, SY0, SY1 = 300, 480, 1290, 1400      # zone source (v2) autour du filet
LIP2 = (386, 1300)        # sortie réelle du filet dans v2
LIP3 = (400, 1325)
BAS = 1394                                      # le filet s'arrête un peu sous le bord (dans l'eau du verre)
REF_T3 = 6.0                                    # image de référence de v3 pour le suivi du goulot
TPL = (345, 470, 1245, 1335)                    # gabarit du goulot (x0, x1, y0, y1) dans v3


def lire(src, ss, dur, fps=60, crop=None):
    vf = f"fps={fps}"
    if crop:
        x0, x1, y0, y1 = crop
        vf += f",crop={x1 - x0}:{y1 - y0}:{x0}:{y0}"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", src, "-t", f"{dur:.3f}", "-vf", vf,
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    w, h = (crop[1] - crop[0], crop[3] - crop[2]) if crop else (W, H)
    return np.frombuffer(r, np.uint8).reshape(-1, h, w, 3)


class Filet:
    def __init__(self, v2, v3, boucle=(8.6, 12.2), fondu=18):
        self.S = lire(v2, boucle[0], boucle[1] - boucle[0], crop=(SX0, SX1, SY0, SY1)).astype(np.float32)
        self.L = fondu
        ref = lire(v3, REF_T3, 1 / 60)[0]
        x0, x1, y0, y1 = TPL
        self.tpl = cv2.cvtColor(np.ascontiguousarray(ref[y0:y1, x0:x1]), cv2.COLOR_RGB2GRAY)

    def goulot(self, f):
        x0, x1, y0, y1 = TPL
        m = 70
        zone = cv2.cvtColor(np.ascontiguousarray(f[y0 - m:y1 + m, x0 - m:x1 + m]), cv2.COLOR_RGB2GRAY)
        r = cv2.matchTemplate(zone, self.tpl, cv2.TM_CCOEFF_NORMED)
        _, score, _, (px, py) = cv2.minMaxLoc(r)
        return LIP3[0] + px - m, LIP3[1] + py - m, score

    def source(self, i):
        N, L = len(self.S), self.L
        k = i % (N - L)
        if k < L:
            w = k / L
            return self.S[k] * w + self.S[N - L + k] * (1 - w)
        return self.S[k]

    def poser(self, f, i, force=1.0, lip=None):
        """Ajoute le filet sur l'image f (uint8 RGB). force 0→1 (pour faire apparaître / disparaître le filet)."""
        if force <= 0:
            return f
        lx, ly, score = self.goulot(f) if lip is None else (*lip, 1.0)
        S = self.source(i)
        out = f.astype(np.float32)
        lum_s = S.mean(axis=2)
        for y in range(int(ly) - 2, BAS):
            fr = (y - ly) / (BAS - ly)
            fr = min(1.0, max(0.0, fr))
            ys = LIP2[1] + fr * (BAS - LIP2[1]) - SY0
            r0 = int(ys)
            if r0 < 0 or r0 >= S.shape[0] - 1:
                continue
            a = ys - r0
            row = S[r0] * (1 - a) + S[r0 + 1] * a
            lum = lum_s[r0] * (1 - a) + lum_s[r0 + 1] * a
            dx = (lx - LIP2[0]) * (1 - fr)
            xs = np.arange(SX0, SX1)
            # fenêtre autour du filet source (centré ~372) ; plus étroite dans le verre
            cx = 386 + (372 - 386) * fr          # centre du filet source à cette hauteur
            larg = 34 if y < 1376 else 20
            win = np.clip(1 - (np.abs(xs - cx) - larg) / 10, 0, 1)
            al = np.clip((lum - 78) / 42, 0, 1) * win * force * (0.8 if y >= 1376 else 1.0)
            xd = np.round(xs + dx).astype(int)
            ok = (xd >= 0) & (xd < W)
            xd, al2, rr = xd[ok], al[ok][:, None], row[ok]
            out[y, xd] = out[y, xd] * (1 - al2) + np.maximum(out[y, xd], rr) * al2
        return np.clip(out, 0, 255).astype(np.uint8)
