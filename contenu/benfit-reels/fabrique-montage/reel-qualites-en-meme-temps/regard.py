"""Où regarde Bene ? Pour chaque instant (pas de 0,2 s) des plans retenus, on détecte son visage sur les DEUX caméras
(YuNet, OpenCV) et on mesure à quel point il est de face : décalage du nez par rapport au milieu des yeux,
divisé par l'écart des yeux (0 = regarde l'objectif). → regard.json : {plan: [[t_caméra, yaw_face, yaw_profil], …]}
Modèle : face_detection_yunet_2023mar.onnx (opencv_zoo, via media.githubusercontent.com, licence MIT).
  python regard.py"""
import os, json, subprocess, numpy as np, cv2
import plan

YUNET = os.environ.get("YUNET", "/home/claude/work/models/face/yunet.onnx")
STEP = 0.2
WS = 360                                      # largeur d'analyse


def yaws(path, s0, dur, w, h):
    hs = int(round(WS * h / w))
    det = cv2.FaceDetectorYN.create(YUNET, "", (WS, hs), 0.6)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{s0:.3f}", "-t", f"{dur:.3f}", "-i", path, "-vf",
                          f"fps={1 / STEP},scale={WS}:{hs}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE)
    out = []
    while True:
        b = p.stdout.read(WS * hs * 3)
        if len(b) < WS * hs * 3:
            break
        _, f = det.detect(np.frombuffer(b, np.uint8).reshape(hs, WS, 3))
        if f is None or len(f) == 0:
            out.append(None)
            continue
        f = max(f, key=lambda r: r[2] * r[3])          # plus grand visage
        re_, le_, no = f[4:6], f[6:8], f[8:10]
        d = abs(le_[0] - re_[0]) + 1e-6
        out.append(round(float((no[0] - (re_[0] + le_[0]) / 2) / d), 3))
    return out


def main():
    res = {}
    for i, (a, b, *_) in enumerate(plan.plans(os.environ.get("WAV", "/home/claude/work/a_070625_091.wav"))):
        yf = yaws(plan.CAM, a, b - a, 1440, 2560)
        yp = yaws(plan.TEL, a + plan.OFF_TEL, b - a, 1080, 1920)
        n = min(len(yf), len(yp))
        res[i] = [[round(a + k * STEP, 2), yf[k], yp[k]] for k in range(n)]
        line = "".join("F" if (yf[k] is not None and (yp[k] is None or abs(yf[k]) < abs(yp[k]))) else "p" for k in range(n))
        print(i, line, flush=True)
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regard.json"), "w"))


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- angle à suivre
SEUIL_FACE, SEUIL_PROFIL = -0.24, -0.30     # yaw caméra de face : > -0,24 → il regarde la face ; < -0,30 → le téléphone
MIN_RUN = 5                                  # 5 × 0,2 s = 1 s minimum sur un angle (pas de changement pour un coup d'œil)


def angles(i, energie=None):
    """[(instant caméra du début, 'F' ou 'P'), …] pour le plan i, d'après regard.json.
    Les changements sont recalés sur le point le plus calme du son à ±0,35 s (entre deux mots)."""
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regard.json")))[str(i)]
    cls, prev = [], None
    for t, yf, yp in d:
        if yf is not None and yf > SEUIL_FACE:
            c = "F"
        elif yf is None or yf < SEUIL_PROFIL:
            c = "P" if (yp is not None or yf is not None) else prev
        else:
            c = prev
        cls.append(c or "F")
        prev = cls[-1]
    runs = []                                # [classe, début, fin) en indices
    for k, c in enumerate(cls):
        if runs and runs[-1][0] == c:
            runs[-1][2] = k + 1
        else:
            runs.append([c, k, k + 1])
    changed = True
    while changed and len(runs) > 1:         # fusionne les passages trop courts dans le plus long voisin
        changed = False
        for j, (c, a, b) in enumerate(runs):
            if b - a < MIN_RUN:
                if j == 0:
                    runs[1][1] = a
                elif j == len(runs) - 1 or runs[j - 1][2] - runs[j - 1][1] >= runs[j + 1][2] - runs[j + 1][1]:
                    runs[j - 1][2] = b
                else:
                    runs[j + 1][1] = a
                runs.pop(j)
                changed = True
                break
        k = 1
        while k < len(runs):                 # recolle deux voisins devenus identiques
            if runs[k][0] == runs[k - 1][0]:
                runs[k - 1][2] = runs[k][2]
                runs.pop(k)
                changed = True
            else:
                k += 1
    out = []
    for c, a, b in runs:
        t = d[a][0] if not out else d[a][0] - 0.1
        if out and energie is not None:
            j0, j1 = int((t - 0.35) * 200), int((t + 0.35) * 200)
            t = (j0 + int(np.argmin(energie[j0:j1]))) / 200
        out.append((round(t, 3), c))
    out[0] = (d[0][0] - 1.0, out[0][1])
    return out
