"""Reel #15 v2 — 2 angles (face = caméra P1011456 4K, profil = téléphone VID_20261207_145409), son du téléphone.

Demande de Bene (7 déc.) : changer d'angle selon la caméra qu'il regarde (face / profil), des zooms et petites
animations, AUCUN effet de transition, une carte de motion design toutes les 20–30 s.
Le micro de la caméra n'a rien enregistré (-75 dB) → son du téléphone sur les deux angles (même prise).

Synchro : par le mouvement (différence d'images, corrélation) → caméra = téléphone + 2,49 s.
Choix de l'angle : détecteur de visage DE FACE (OpenCV) sur la caméra, 4 fois par seconde, lissé sur 1,25 s :
visage de face → angle FACE ; sinon (il tourne la tête vers le téléphone) → angle PROFIL. Une phrase longue est
coupée en deux quand son regard change pendant ≥ 1 s.
Animations : poussée lente 1,00 → 1,06 sur un plan sur deux, punch-ins fixes sur les autres. Coupes franches.

  python build_multicam.py gaze            → calcule le regard (gaze.json)
  python build_multicam.py plan long|court
  python build_multicam.py long|court      ($TEL, $CAM, $WORK)
"""
import os, sys, json, subprocess, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_metabolisme as B  # noqa: E402

TEL = os.environ.get("TEL", "/home/claude/work/reel15/vid.mp4")
CAM = os.environ.get("CAM", "/home/claude/work/reel15/cam/P1011456.MP4")
WORK = os.environ.get("WORK", "/home/claude/work/reel15/out2")
GAZE = os.environ.get("GAZE", "/home/claude/work/reel15/cam/gaze.json")
OFF = 2.49
W, H, FPS, SPEED = B.W, B.H, B.FPS, B.SPEED
# caméra 3840×2160 filmée couchée → rotation 90° horaire (2160×3840), fenêtre 9:16 qui exclut l'ordinateur en bas
CAM_CROP = (1500, 2667, 222, 0)
CAM_VF = "transpose=1,"   # "" si la vidéo caméra est déjà verticale
FACE_CAM = (540, 580)
FACE_TEL = B.FACE
# une carte toutes les 20–30 s (temps source, mot, sous-titre, durée, version)
CARTES = {"long": [(8.70, "PERTE DE POIDS", "& MÉTABOLISME", 2.6), (42.20, "MACROS", "BIEN MANGER", 2.4),
                   (71.40, "10 000 PAS", None, 2.2), (101.30, "FATIGUE", "RÉCUPÉRATION · BLESSURE", 2.4),
                   (130.90, "BILAN HORMONAL", None, 2.4)],
          "court": [(24.40, "PERDRE DU GRAS", None, 2.0), (42.20, "MACROS", "BIEN MANGER", 2.4),
                    (71.40, "10 000 PAS", None, 2.2), (117.60, "SOMMEIL", "PILIER N°1", 2.4)]}
CARD_Y = 1180   # cartes dans le bas de l'image (le visage de face est haut dans le cadre)


def gaze():
    import cv2
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(max(0.0, OFF)), "-i", CAM, "-vf",
                        f"{CAM_VF}fps=4,scale=360:640,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    C = np.frombuffer(r, np.uint8).reshape(-1, 640, 360)
    sc = [1] * int(round(max(0.0, -OFF) * 4))      # caméra lancée après le téléphone
    sc += [int(len(casc.detectMultiScale(f, 1.1, 6, minSize=(30, 30))) > 0) for f in C]
    json.dump(sc, open(GAZE, "w"))


def face_at():
    g = np.array(json.load(open(GAZE)), np.float32)
    g = np.convolve(g, np.ones(5) / 5, "same")     # lissé 1,25 s
    return lambda t: g[min(len(g) - 1, max(0, int(t * 4)))] >= 0.5


def plan(version):
    base = B.clips(version)
    isf = face_at()
    out, k = [], 0
    for a, b, _, chap in base:
        # découpe par changement de regard (≥ 1 s)
        ts = np.arange(a, b, 0.25)
        st = [isf(t) for t in ts]
        segs, s0 = [], a
        cur = st[0]
        run = 0
        for t, v in zip(ts, st):
            if v != cur:
                run += 1
                if run >= 4 and t - 1.0 - s0 >= 1.2 and b - (t - 1.0) >= 1.2:
                    cut = round((t - 1.0 + 0.25) * 60) / 60
                    segs.append((s0, cut, cur))
                    s0, cur, run = cut, v, 0
            else:
                run = 0
        segs.append((s0, b, cur))
        for x, y, f in segs:
            out.append([x, y, "F" if f else "P", k])
            k += 1
    # même angle deux fois de suite → on varie le cadrage
    res = []
    for i, (x, y, ang, k) in enumerate(out):
        anim = "pousse" if k % 2 == 0 else "fixe"
        z = [1.00, 1.15, 1.08, 1.22][k % 4]
        res.append((x, y, ang, z, anim))
    return res


def render(version):
    cl = plan(version)
    od = os.path.join(WORK, version)
    shutil.rmtree(od, ignore_errors=True)
    os.makedirs(od)
    au = "pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65,afftdn=nr=6.4,equalizer=f=3000:t=q:w=1.2:g=1.2," \
         "acompressor=ratio=2:threshold=-24dB:attack=10:release=150"
    liste = []
    for i, (a, b, ang, z, anim) in enumerate(cl):
        d = b - a
        if anim == "pousse":
            ze = f"({z}+0.06*min(1,in/({d:.3f}*60)))"
        else:
            ze = f"{z}"
        if ang == "F":
            cw, ch, cx0, cy0 = CAM_CROP
            pre = f"{CAM_VF}crop={cw}:{ch}:{cx0}:{cy0},scale={W}:{H}:flags=lanczos,fps=60,"
            src, ss, (fx, fy) = CAM, a + OFF, FACE_CAM
        else:
            pre, src, ss, (fx, fy) = "", TEL, a, FACE_TEL
        f = os.path.join(od, f"clip{i:03d}.mov")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.4f}", "-i", src, "-ss", f"{a:.4f}", "-i", TEL,
                        "-t", f"{d:.4f}", "-map", "0:v", "-map", "1:a",
                        "-vf", f"{pre}zoompan=z='{ze}':x='{fx}*(1-1/zoom)':y='{fy}*(1-1/zoom)':d=1:s={W}x{H}:fps=60,setsar=1",
                        "-af", f"{au},afade=t=in:d=0.010,afade=t=out:st={d - 0.012:.4f}:d=0.012",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-r", "60",
                        "-c:a", "pcm_s16le", "-ar", "48000", f], check=True)
        liste.append(f"file '{f}'")
    open(os.path.join(od, "liste.txt"), "w").write("\n".join(liste) + "\n")
    cuts = os.path.join(od, "cuts.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(od, "liste.txt"),
                    "-c", "copy", cuts], check=True)
    base = B.clips(version)
    cartes, oc = [], [f"[0:v]setpts=PTS/{SPEED},fps={FPS},eq=contrast=1.04:saturation=1.05:gamma=1.02[base]"]
    last = "base"
    for k, (ts, mot, sous, dur) in enumerate(CARTES[version]):
        te = B.edit_time(base, ts)
        folder = os.path.join(od, f"carte{k}")
        B.carte_frames(folder, mot, sous, dur)
        cartes += ["-itsoffset", f"{te:.3f}", "-framerate", str(FPS), "-i", os.path.join(folder, "%03d.png")]
        oc.append(f"[{last}][{k + 1}:v]overlay=0:{CARD_Y}:eof_action=pass[o{k}]")
        last = f"o{k}"
    oc += [f"[{last}]format=yuv420p[vout]", f"[0:a]atempo={SPEED}[aout]"]
    g2 = os.path.join(od, "graph2.txt")
    open(g2, "w").write(";\n".join(oc))
    v = os.path.join(od, "v.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cuts, *cartes, "-filter_complex_script", g2,
                    "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                    "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                    "-c:a", "pcm_s16le", v], check=True)
    B.WORK = WORK
    B.finish(version, v)


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if sys.argv[1] == "gaze":
        gaze()
    elif sys.argv[1] == "plan":
        cl = plan(sys.argv[2])
        print("".join(c[2] for c in cl))
        print(len(cl), "plans ; face", round(sum(b - a for a, b, g, *_ in cl if g == "F") / SPEED, 1), "s ; profil",
              round(sum(b - a for a, b, g, *_ in cl if g == "P") / SPEED, 1), "s")
        base = B.clips(sys.argv[2])
        print("cartes", [(m, round(B.edit_time(base, t), 1)) for t, m, *_ in CARTES[sys.argv[2]]])
    else:
        render(sys.argv[1])
