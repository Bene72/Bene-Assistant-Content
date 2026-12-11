"""Floutage des têtes des inconnus au fond (demande de Bene, 11 déc. 2026 : « flouter la tête des gens derrière nous »).
Détecteur de personnes YOLOX (opencv_zoo, COCO, licence Apache-2.0) + visages YuNet (opencv_zoo, MIT) :
  - personnes détectées sur 2 tuiles carrées (haut / bas de l'image 9:16) pour voir les petits au fond ;
  - on garde nets Bene et ses partenaires : les grandes silhouettes (hauteur ≥ `garde_hauteur` × H) et celles dont le
    centre tombe dans une zone `garder` ; les autres → tête floutée (visage YuNet s'il est trouvé, sinon haut de la silhouette) ;
  - détection toutes les `pas` images, boîtes gardées ±`pas` images (pas de clignotement), flou fort + bord adouci.
Modèles (à télécharger une fois dans ~/.cache/benfit/, depuis media.githubusercontent.com) :
  object_detection_yolox_2022nov.onnx, face_detection_yunet_2023mar.onnx — voir `telecharger()`."""
import os, subprocess
import numpy as np
import cv2

CACHE = os.path.expanduser("~/.cache/benfit")
URLS = {"yolox.onnx": "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/object_detection_yolox/object_detection_yolox_2022nov.onnx",
        "yunet.onnx": "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"}


def telecharger():
    os.makedirs(CACHE, exist_ok=True)
    for n, u in URLS.items():
        p = os.path.join(CACHE, n)
        if not os.path.exists(p) or os.path.getsize(p) < 100000:
            subprocess.run(["curl", "-sfL", "-o", p, u], check=True)
    return os.path.join(CACHE, "yolox.onnx"), os.path.join(CACHE, "yunet.onnx")


class _Yolox:
    def __init__(self, path):
        self.net = cv2.dnn.readNet(path)
        g, s = [], []
        for st in (8, 16, 32):
            n = 640 // st
            xv, yv = np.meshgrid(np.arange(n), np.arange(n))
            g.append(np.stack((xv, yv), 2).reshape(1, -1, 2))
            s.append(np.full((1, n * n, 1), st))
        self.grids, self.strides = np.concatenate(g, 1), np.concatenate(s, 1)

    def personnes(self, rgb, conf=0.25):
        h, w = rgb.shape[:2]
        r = min(640 / h, 640 / w)
        pad = np.full((640, 640, 3), 114, np.float32)
        pad[:int(h * r), :int(w * r)] = cv2.resize(rgb[:, :, ::-1], (int(w * r), int(h * r))).astype(np.float32)
        self.net.setInput(np.transpose(pad, (2, 0, 1))[None])
        d = self.net.forward(self.net.getUnconnectedOutLayersNames())[0][0]
        d[:, :2] = (d[:, :2] + self.grids[0]) * self.strides[0]
        d[:, 2:4] = np.exp(d[:, 2:4]) * self.strides[0]
        sc = d[:, 4] * d[:, 5]                                  # classe 0 = personne
        m = sc > conf
        b = d[m, :4]
        xywh = np.stack([b[:, 0] - b[:, 2] / 2, b[:, 1] - b[:, 3] / 2, b[:, 2], b[:, 3]], 1) / r
        keep = cv2.dnn.NMSBoxes(xywh.tolist(), sc[m].tolist(), conf, 0.5)
        return [tuple(xywh[i]) for i in np.array(keep).flatten()]


class FloutageTetes:
    def __init__(self, W=1080, H=1920, garde_hauteur=0.42, garder=(), pas=3, force=16):
        py, pf = telecharger()
        self.det = _Yolox(py)
        self.face = cv2.FaceDetectorYN.create(pf, "", (W, W), 0.6, 0.3, 5000)
        self.W, self.H, self.gh, self.garder, self.pas, self.force = W, H, garde_hauteur, garder, pas, force

    def _gardee(self, x, y, w, h):
        if h >= self.gh * self.H:
            return True
        cx, cy = x + w / 2, y + h / 2
        return any(x0 <= cx <= x1 and y0 <= cy <= y1 for x0, y0, x1, y1 in self.garder)

    def tetes(self, f):
        """Ellipses (cx, cy, rx, ry) des têtes à flouter sur une image."""
        W, H = self.W, self.H
        # 1) image entière : repérer les sujets à garder nets (grandes silhouettes / zones `garder`)
        toutes = self.det.personnes(f)
        gardes = [b for b in toutes if self._gardee(*b)]
        if toutes:                                              # le plus grand = le sujet principal, toujours net
            gardes.append(max(toutes, key=lambda b: b[2] * b[3]))
        # 2) deux tuiles carrées : voir les petits au fond
        boxes = list(toutes)                                    # l'image entière d'abord (boîtes jamais coupées)
        for y0 in (0, H - W):
            for x, y, w, h in self.det.personnes(f[y0:y0 + W]):
                if y0 > 0 and y < 6:                             # coupée par le haut de la tuile : tête absente
                    continue
                boxes.append((x, y + y0, w, h))
        boxes = [b for b in boxes if b[2] > 12 and b[3] > 24]
        uniq = []
        for b in boxes:                                         # garde la 1re version de chaque personne
            if all(_iou(b, u) < 0.3 and abs(b[0] + b[2] / 2 - u[0] - u[2] / 2) + abs(b[1] - u[1]) > 40 for u in uniq):
                uniq.append(b)
        out, sujet = [], None
        for x, y, w, h in uniq:
            if any(_dans((x, y, w, h), g) for g in gardes):
                continue
            if h < 1.3 * w:                                     # pas une silhouette (haltère, main, objet)
                continue
            x0, y0 = int(max(0, x)), int(max(0, y))
            crop = f[y0:int(min(H, y + h * 0.30)), x0:int(min(W, x + w))]
            fc, visage = None, False
            if crop.shape[0] > 20 and crop.shape[1] > 20:
                s = 3
                big = cv2.resize(crop[:, :, ::-1], (crop.shape[1] * s, crop.shape[0] * s))
                self.face.setInputSize((big.shape[1], big.shape[0]))
                _, fa = self.face.detect(big)
                if fa is not None and len(fa):
                    fx_, fy_, fw, fh = fa[0][:4] / s
                    if fa[0][-1] > 0.75 and fy_ + fh / 2 < h * 0.22:   # vrai visage, en haut de la silhouette
                        fc = (x0 + fx_ + fw / 2, y0 + fy_ + fh / 2, fw * 0.85, fh * 0.95)
                        visage = True
            if fc is None:                                      # tête = haut de la silhouette
                r = max(20, min(w * 0.30, h * 0.075))
                fc = (x + w / 2, y + r * 1.1, r * 1.15, r * 1.35)
            if any(_tete_du_sujet(fc, g) for g in gardes):
                continue
            if not visage and any(_tete_du_sujet(fc, g, large=True) for g in gardes):
                continue                                        # près des bras / haltères du sujet : seulement si vrai visage
            out.append(fc)
        return out

    def appliquer(self, frames):
        """Floute les têtes sur une liste d'images (RGB uint8) d'UN plan ; renvoie la nouvelle liste."""
        n = len(frames)
        dets = {k: self.tetes(frames[k]) for k in range(0, n, self.pas)}
        res = []
        for k, f in enumerate(frames):
            ells = []
            for j in range(max(0, k - self.pas), min(n, k + self.pas + 1)):
                ells += dets.get(j, [])
            res.append(flouter(f, ells, self.force) if ells else f)
        return res


def _dans(b, g):
    """La boîte b est (presque) la même personne que g (sujet gardé) : grande intersection relative à b."""
    ax, ay, aw, ah = b
    gx, gy, gw, gh = g
    ix = max(0, min(ax + aw, gx + gw) - max(ax, gx))
    iy = max(0, min(ay + ah, gy + gh) - max(ay, gy))
    return ix * iy > 0.6 * aw * ah and aw > 0.45 * gw


def _tete_du_sujet(e, g, large=False):
    """La tête e est celle du sujet gardé g (haut de sa boîte, au centre ; large = zone des bras levés)."""
    cx, cy = e[:2]
    gx, gy, gw, gh = g
    a = 0.05 if large else 0.2
    return gx + gw * a <= cx <= gx + gw * (1 - a) and gy - 20 <= cy <= gy + gh * 0.3


def _iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    i = ix * iy
    return i / (aw * ah + bw * bh - i + 1e-6)


def flouter(f, ellipses, force=16):
    m = np.zeros(f.shape[:2], np.uint8)
    for cx, cy, rx, ry in ellipses:
        cv2.ellipse(m, (int(cx), int(cy)), (int(rx * 1.25), int(ry * 1.25)), 0, 0, 360, 255, -1)
    if not m.any():
        return f
    m = cv2.GaussianBlur(m, (0, 0), 6).astype(np.float32)[..., None] / 255
    fl = cv2.GaussianBlur(f, (0, 0), force)
    return (f * (1 - m) + fl * m).astype(np.uint8)
