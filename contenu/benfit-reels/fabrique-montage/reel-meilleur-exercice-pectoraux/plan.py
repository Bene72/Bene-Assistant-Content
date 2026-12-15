"""Reel #21 « Le meilleur exercice pour les pectoraux » — plan de coupe (temps du fichier CAMÉRA, face).
Caméra (face, son, 1440x2560) : VID_20261214_131008_390_bsl_1.mp4 · Téléphone (profil, 1440x2560) : VID_20261214_131505_352_bsl.mp4
Synchro par le son : téléphone = caméra + OFF_TEL.
Chaque plan : (début, fin, angle, zoom, entrée, texte exact). Bornes recalées au point le plus calme : python plan.py
Demande du 15 déc. : seulement les coupes, le sound design, 2 animations max et les sous-titres (Bene gère le reste).
"""
import os, wave, numpy as np

CAM = os.environ.get("CAM", "/mnt/user-data/uploads/VID_20261214_131008_390_bsl_1.mp4")
TEL = os.environ.get("TEL", "/mnt/user-data/uploads/VID_20261214_131505_352_bsl.mp4")
OFF_TEL = 7.22
SPEED = 1.05

PLANS = [
    (6.65, 12.65, "F", 1.00, None, "Aujourd'hui on va parler pectoraux. Du coup, le meilleur des exercices, c'est le développé couché décliné."),
    (13.00, 25.45, "F", 1.00, None, "C'est ce que j'aurais probablement dit si vraiment je voulais créer un débat, mais on va voir aujourd'hui qu'il n'y a pas de meilleur exercice pour les pectoraux. Tout simplement parce que le meilleur exercice"),
    (25.70, 29.50, "F", 1.10, None, "doit être choisi en fonction de ton objectif."),
    (32.55, 38.35, "F", 1.00, None, "Il y a également à prendre en considération la morphologie de chacun. Effectivement, un bras de levier."),
    (38.90, 43.10, "F", 1.10, None, "Donc j'entends bras plus avant-bras de 55 cm"),
    (43.42, 45.42, "F", 1.10, None, "ou un de 70 cm"),
    (45.75, 52.38, "F", 1.00, None, "c'est pas le même rapport sur un développé couché barre ou sur un développé couché haltères."),
    (83.60, 92.75, "F", 1.00, None, "Qu'est-ce qu'un bon exercice ? Un bon exercice est un exercice efficace qui doit permettre une stimulation, une progression et une exécution maîtrisée"),
    (93.45, 94.00, "F", 1.00, None, "et propre"),
    (95.10, 101.34, "F", 1.10, None, "pour qu'on puisse derrière charger un peu plus et créer de plus en plus d'adaptation."),
    (125.05, 139.25, "F", 1.00, None, "Le meilleur exercice dépend forcément de toi, de comment t'es foutu principalement, de ton ressenti, puisque par exemple il y a des exercices qui vont être décriés, mais toi tu vas te dire : « Ah mais moi, lui, tout le monde dit que je l'aime pas, et moi j'adore. »"),
    (139.56, 143.78, "F", 1.10, None, "J'ai des super sensations, je me sens complètement pumpé."),
    (146.85, 152.26, "F", 1.00, None, "En fait le meilleur exercice c'est celui qui te fait du bien à toi et dont tu sens les résultats et que tu vois les résultats."),
    (238.10, 244.20, "F", 1.08, None, "Tout est OK selon le profil que vous avez et le pourquoi vous le faites."),
]
FIN_CARTE = 0.0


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
    P = plans(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/f/cam16.wav")
    tot = 0
    for a, b, ang, z, tr, txt, da, db in P:
        tot += (b - a) / SPEED
        print(f"{a:7.3f} {b:7.3f} {da:5.0f}dB {db:5.0f}dB {ang} z{z:.2f} {txt[:60]}")
    print("durée", round(tot, 1))
