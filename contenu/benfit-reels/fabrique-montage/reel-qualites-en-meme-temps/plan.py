"""Reel #20 « Vouloir tout développer en même temps » — plan de coupe (temps du fichier CAMÉRA, face).
Caméra (face, son) : VID_20261214_070625_091_bsl.mp4 · Téléphone (profil, muet ici) : VID_20261214_071037_757_bsl.mp4
Synchro par le son : téléphone = caméra + 2,214 s.
Chaque plan : (début, fin, angle, zoom, entrée, texte exact) — entrée = transition sur la coupe d'arrivée.
Les bornes sont recalées au point le plus calme (snap) : python plan.py
"""
import os, wave, numpy as np

CAM = os.environ.get("CAM", "/mnt/user-data/uploads/VID_20261214_070625_091_bsl.mp4")
TEL = os.environ.get("TEL", "/mnt/user-data/uploads/VID_20261214_071037_757_bsl.mp4")
OFF_TEL = 2.214
SPEED = 1.05

PLANS = [
    (31.79, 37.30, "F", 1.00, None,      "comment devenir plus fort, plus rapide, plus endurant et plus explosif durant ta prépa physique."),
    (37.30, 40.05, "F", 1.14, None,      "Ça c'est ce que je t'aurais dit si je voulais te vendre du rêve,"),
    (41.03, 43.00, "F", 1.14, None,      "et que tu signes chez moi."),
    (43.00, 48.72, "P", 1.00, "neon",    "Mais non, il faut que t'arrêtes de courir après tous les lapins. T'en choisis un et t'es focus."),
    (52.70, 56.85, "F", 1.10, None,      "à tout vouloir en même temps, tu t'y perds, tu es mauvais."),
    (56.85, 61.46, "F", 1.00, None,      "Si on prend par exemple l'exemple du crossfit ou un exemple du MMA"),
    (73.00, 79.94, "P", 1.08, None,      "il va falloir du coup prioriser et cycler ce que tu veux sans tout autant oublier tes acquis."),
    (105.70, 113.72, "F", 1.00, "glisse", "si tu montes l'un pour baisser l'autre et ainsi de suite tu ne vas jamais monter. Donc le corps possède des ressources limitées."),
    (121.29, 128.55, "P", 1.00, None,    "Il y a des systèmes d'entraînement qui nécessitent 24, 48 heures, des fois 72 heures de repos selon l'intensité"),
    (130.80, 133.05, "F", 1.18, None,    "il faut programmer intelligemment,"),
    (133.80, 139.45, "F", 1.00, None,    "Si tu fais une grosse session très intense, derrière, la prochaine, elle va être très light ou au repos."),
    (163.55, 170.85, "F", 1.08, "passage", "Ensuite il faut bien identifier les priorités et les objectifs selon la compétition ou l'échéance."),
    (174.56, 177.50, "P", 1.12, None,    "on avance au pifomètre, au doigt mouillé."),
    (200.95, 207.45, "P", 1.00, None,    "Donc tout développer ne signifie pas tout maximiser, mais mieux s'organiser, avoir une meilleure gestion."),
    (226.70, 232.65, "F", 1.00, None,    "Donc un athlète complet, ça ne se construit pas en deux mois, trois mois, six mois. Ça prend des années."),
    (248.40, 250.40, "F", 1.20, None,    "Trois mois, tu vas faire quoi avec ça\u00a0?"),
    (261.33, 263.50, "P", 1.00, None,    "il faut minimum un an, un an et demi, deux ans."),
    (263.80, 268.80, "F", 1.08, None,    "Donc il faut du temps, il faut se donner les moyens et puis du coup il ne faut surtout pas lâcher."),
]
FIN_CARTE = 1.9   # carte de fin (image figée floutée + question), en secondes de sortie


def energie(wav):
    w = wave.open(wav)
    sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if w.getnchannels() == 2:
        a = a.reshape(-1, 2).mean(1)
    hop = sr // 200                              # 5 ms
    n = len(a) // hop
    e = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    e = np.convolve(e, np.ones(4) / 4, "same")   # 20 ms
    return 20 * np.log10(e)


def snap(e, t, r=0.03):
    """Point le plus calme à ±r autour de t (pas de 5 ms)."""
    i0, i1 = int((t - r) * 200), int((t + r) * 200)
    k = i0 + int(np.argmin(e[i0:i1 + 1]))
    return k / 200, float(e[k])


def plans(wav):
    e = energie(wav)
    out = []
    for a, b, *rest in PLANS:
        (sa, da), (sb, db) = snap(e, a), snap(e, b)
        out.append((sa, sb, *rest, da, db))
    return out


if __name__ == "__main__":
    import sys
    P = plans(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/a_070625_091.wav")
    tot = 0
    for a, b, ang, z, tr, txt, da, db in P:
        tot += (b - a) / SPEED
        print(f"{a:7.3f} {b:7.3f} {da:5.0f}dB {db:5.0f}dB {ang} z{z:.2f} {tr or '':8s} {txt[:60]}")
    print("durée", round(tot, 1), "+ carte", FIN_CARTE, "=", round(tot + FIN_CARTE, 1))
