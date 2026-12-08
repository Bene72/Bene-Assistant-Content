"""Reel #16 (Anton n'a pas le signe « ≠ » : ne pas l'utiliser dans les cartes)
 — « Mon physique va-t-il changer selon le sport ? » (HYROX / CrossFit), face caméra canapé, 7 déc. 2026.

Même fabrique que le Reel #15 (reel-metabolisme/) : 2 angles selon le regard, coupes sur les pauses, zooms,
1 carte toutes les 20–30 s, sous-titres + 3 animations sur la version courte.
  Téléphone (profil, SON) : VID_20261207_150409.mp4 (Release rushs, 200,5 s, 60 i/s)
  Caméra (face, muette)  : VID_20261208_005502_659_bsl.mp4 (envoyée dans le chat, 200,7 s, 1440×2560, 30 i/s,
                           bandes noires sur les bords) → caméra = téléphone − 3,1 s (synchro par le mouvement).
  Attention : VID_..._134134_131_bsl (face) est une AUTRE prise (finit par un « V ») et VID_..._003546 = caméra du #15.

  python build_physique.py gaze | plan long|court | long | court
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
META = os.path.join(HERE, "..", "reel-metabolisme")
sys.path.insert(0, META)
import build_metabolisme as B  # noqa: E402
import build_multicam as M  # noqa: E402

WORK = os.environ.get("WORK", "/home/claude/work/reel16/out")
TEL = os.environ.get("TEL", "/home/claude/work/reel16/b.mp4")
CAM = os.environ.get("CAM", "/home/claude/work/reel16/e.mp4")

# Phrases du téléphone (silencedetect -38 dB + Parakeet). Retirés : « Yeah » (8,5 / 196,0), « Um » (85,5 / 120,6 /
# 142,5), « It's » (155,7), « Donc. » (160,9), « Euh donc Jine, pardon » (49,3 : il se reprend → « long… et fin »).
PHRASES = [(9.99, 18.12), (18.55, 23.13), (24.10, 28.94), (29.35, 32.55), (34.27, 37.56), (39.05, 47.28),
           (47.64, 48.81), (51.10, 56.29), (56.67, 58.66), (59.16, 61.22), (61.84, 64.35), (65.23, 69.58),
           (70.20, 76.49), (77.00, 82.01), (82.38, 83.51), (86.90, 89.98), (90.75, 92.47), (93.12, 97.22),
           (97.72, 99.21), (99.95, 104.06), (104.69, 107.29), (107.64, 113.28), (113.63, 117.26), (117.70, 119.96),
           (122.67, 124.32), (124.72, 126.08), (126.40, 136.66), (137.49, 139.12), (139.44, 142.19), (143.68, 144.49),
           (145.47, 151.26), (151.71, 152.23), (152.74, 155.33), (156.24, 160.47), (162.30, 171.50), (172.72, 176.90),
           (177.54, 178.56), (179.44, 180.09), (180.42, 183.81), (184.53, 185.29), (185.94, 187.47), (187.80, 189.09),
           (189.53, 192.79), (193.28, 193.72)]
TROUS = [(24.55, 25.70)]           # « Moi… euh… en faisant ce sport »
# Version courte (≤ 80 s) : plages gardées, recoupées phrase par phrase (les pauses internes sont retirées)
PLAGES_COURT = [(24.10, 37.56),   # en faisant ce sport (CrossFit, cross training, HYROX)… ceci / cela → possible à conditions
                (39.05, 48.81),   # garder fessiers, cuisses, pecs, gros bras… plus tu es bon en HYROX, plus tu es long
                (51.10, 64.35),   # et fin, pas une brindille… pas le même physique qu'un crossfitter / haltérophile
                (70.45, 82.01),   # ton corps se dessine selon ce que tu lui donnes / ce à quoi tu le stresses
                (99.95, 117.26),  # exemple : 2 séances HYROX + 2 renfo → garder fessiers ou pecs
                (172.72, 193.72)]  # oui et non… attention à la surfatigue
CHAPITRES = {24.10, 39.05, 51.10, 70.20, 99.95, 145.47, 162.30, 172.72}

CARTES = {"long": [(17.0, "HYROX · CROSSFIT", "QUEL PHYSIQUE ?", 2.4),
                   (46.4, "HYROX", "LONG & FIN", 2.4),
                   (71.5, "TON CORPS SE DESSINE", "SELON CE QUE TU LUI DONNES", 2.6),
                   (105.0, "2 HYROX + 2 RENFO", None, 2.4),
                   (126.5, "HARMONIEUX", "UN PHYSIQUE QUI TE PLAÎT", 2.4),
                   (149.0, "ZONE 2", None, 2.2),
                   (188.0, "SURFATIGUE", None, 2.2)],
          "court": [(34.4, "POSSIBLE", "À CERTAINES CONDITIONS", 2.4),
                    (61.9, "PAS LE MÊME PHYSIQUE", "QU'UN CROSSFITTER OU UN HALTÉROPHILE", 2.6),
                    (105.0, "2 HYROX + 2 RENFO", None, 2.4),
                    (188.0, "SURFATIGUE", None, 2.2)]}


def court_spans():
    out = []
    for a, b in PLAGES_COURT:
        for p, q in PHRASES:
            x, y = max(a, p), min(b, q)
            if y - x > 0.2:
                out.append((x, y))
    return out


def configure():
    B.PHRASES = PHRASES
    B.COURT = court_spans()
    B.CHAPITRES = CHAPITRES
    B.coupe.__defaults__ = (TROUS, 0.08, 0.12)
    B.SRC = TEL
    B.WORK = WORK
    B.FACE = (555, 735)            # visage dans le plan profil (téléphone)
    M.TEL, M.CAM, M.WORK = TEL, CAM, WORK
    M.GAZE = os.path.join(WORK, "gaze.json")
    M.OFF = -3.1
    M.CAM_VF = ""
    M.CAM_CROP = (984, 1750, 168, 0)   # sans les bandes noires ni l'ordinateur
    M.FACE_CAM = (540, 724)
    M.FACE_TEL = B.FACE
    M.CARTES = CARTES


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    configure()
    sys.argv = [sys.argv[0]] + sys.argv[1:]
    cmd = sys.argv[1]
    if cmd == "gaze":
        M.gaze()
    elif cmd == "plan":
        cl = M.plan(sys.argv[2])
        print("".join(c[2] for c in cl))
        base = B.clips(sys.argv[2])
        print(len(cl), "plans, durée", round(sum(b - a for a, b, *_ in base) / B.SPEED, 1), "s")
        print("cartes", [(m, round(B.edit_time(base, t), 1) if B.edit_time(base, t) is not None else None)
                         for t, m, *_ in CARTES[sys.argv[2]]])
    else:
        M.render(cmd)
        nom = {"long": "BENFIT_metabolisme_bloc_complet.mp4", "court": "BENFIT_metabolisme_80s.mp4"}[cmd]
        neuf = {"long": "BENFIT_physique_long.mp4", "court": "BENFIT_physique_court_sans_st.mp4"}[cmd]
        os.replace(os.path.join(WORK, nom), os.path.join(WORK, neuf))
        print("ok", neuf)
