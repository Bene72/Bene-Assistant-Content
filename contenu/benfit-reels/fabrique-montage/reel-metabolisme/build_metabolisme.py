"""Reel #15 — PERTE DE GRAS / MÉTABOLISME (7 déc. 2026, face caméra sur le canapé).

Rush : VID_20261207_145409.mp4 (Release « rushs », téléphone, 178 s, 60 i/s, rotation -90°).
2ᵉ angle prévu : P1011456 (caméra, archive .rar en 5 parties) — partie 1 manquante le 7 déc. → v1 avec le téléphone seul.

Deux versions :
  LONG  : le bloc entier (~2 min 40) — pauses et hésitations coupées, mots gardés en entier.
  COURT : ≤ 80 s — accroche « avant de perdre du gras… », muscle, macros, NEAT, cardio basse intensité,
          sommeil, stress, conclusion.
Montage : coupes calées sur les pauses (silencedetect -38 dB + trous entre les mots), punch-ins alternés
(1,00 / 1,12 / 1,06 / 1,18) centrés sur le visage, poussée douce de 0,3 s à chaque nouvelle notion (« transition
fluide »), étalonnage naturel léger, ×1,05. Motion design simple : cartes mots-clés marine + Anton blanc
(montée en masque, sans rebond). Pas de sous-titres dans cette v1 (texte à valider par Bene : passages douteux).
Son : chaîne voix validée le 21 nov., -14 LUFS, pas de musique.

  python build_metabolisme.py long|court        ($SRC, $WORK)
  python build_metabolisme.py plan long|court
"""
import os, sys, subprocess, math, re, shutil
import numpy as np
import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as fx  # noqa: E402

SRC = os.environ.get("SRC", "/home/claude/work/reel15/vid.mp4")
WORK = os.environ.get("WORK", "/home/claude/work/reel15/out")
W, H, FPS, SPEED = 1080, 1920, 30, 1.05
FACE = (500, 640)          # visage dans l'image plein cadre (1080×1920)
ZOOMS = [1.00, 1.12, 1.06, 1.18]

# Phrases (début, fin) en secondes source — issues de silencedetect -38 dB + transcription Parakeet.
PHRASES = [(4.78, 13.25), (13.81, 16.38), (17.34, 18.74), (19.23, 23.84), (24.30, 26.90), (27.28, 29.58),
           (29.98, 32.70), (33.10, 35.86), (36.32, 36.72), (37.05, 37.67), (38.36, 48.50), (48.85, 50.33),
           (50.64, 55.63), (56.91, 58.09), (59.02, 61.66), (62.11, 64.17), (64.71, 67.18), (67.48, 70.69),
           (71.34, 74.19), (74.71, 84.25), (84.76, 88.36), (88.83, 90.74), (91.11, 92.72), (93.06, 94.16),
           (94.64, 98.77), (99.13, 100.75), (101.09, 104.32), (104.66, 106.09), (106.40, 108.14),
           (109.72, 114.20), (114.64, 117.06), (117.55, 120.31), (120.64, 124.12), (124.49, 128.55),
           (129.18, 131.97), (132.56, 133.18), (133.68, 135.18), (135.52, 138.20), (138.55, 140.50),
           (140.82, 142.69), (143.28, 145.84), (146.21, 147.69), (148.12, 151.61), (152.14, 152.61),
           (154.82, 155.78), (157.28, 158.46), (159.07, 160.93), (161.70, 166.87), (167.39, 168.76),
           (169.12, 170.61), (171.07, 171.55)]
# hésitations « euh » au milieu d'une phrase (trous entre deux mots) → coupées
TROUS = [(9.36, 10.04), (64.62, 65.25), (75.44, 75.97), (76.63, 77.33), (78.57, 79.17), (129.47, 130.76)]
# retirés partout : répétition « se rendre compte de » (55,96–56,58), « Ah » (108,9), « Um » (156,2), « sur la durée » (153,5)

# Version courte : (début, fin) source, dans l'ordre
COURT = [(24.30, 37.67),                 # avant de perdre du gras → base de muscles → calories, ressources
         (38.36, 50.33), (50.64, 55.63), (56.91, 58.09),   # bien manger, macros, 1 à 2 semaines, ajuster
         (59.02, 61.66), (64.71, 74.19),  # NEAT (définition anglaise laissée à la carte), 10 000 pas
         (75.97, 84.25),                 # cardio basse intensité, ne rentre pas dans la NEAT
         (99.13, 102.70), (106.88, 108.14),  # « ça va vous aider… mais ça crée de la fatigue, donc très très attention »
         (109.72, 128.55),               # au-dessus : sommeil pilier n°1, stress
         (143.28, 145.84), (157.28, 158.46), (159.07, 160.93)]  # tous les piliers → résultat qui nous plaît

# Cartes : (temps source où le mot est dit, mot, sous-titre ou None, durée)
CARTES = [(8.70, "PERTE DE POIDS", "& MÉTABOLISME", 2.6),
          (24.40, "PERDRE DU GRAS", None, 2.0, "court"),
          (27.55, "MUSCLE", "LA BASE", 2.2),
          (42.20, "MACROS", "BIEN MANGER", 2.2),
          (61.00, "NEAT", "NON EXERCISE ACTIVITY THERMOGENESIS", 2.6),
          (71.40, "10 000 PAS", None, 2.0),
          (80.40, "CARDIO", "BASSE INTENSITÉ", 2.4),
          (101.30, "FATIGUE", "RÉCUPÉRATION · BLESSURE", 2.4, "long"),
          (101.30, "FATIGUE", None, 2.0, "court"),
          (117.60, "SOMMEIL", "PILIER N°1", 2.4),
          (120.70, "STRESS", None, 2.2),
          (130.90, "BILAN HORMONAL", None, 2.2),
          (148.40, "PLAISIR", "POUR DURER", 2.2)]
CHAPITRES = {24.30, 38.36, 59.02, 74.71, 75.97, 99.13, 109.72, 117.55, 120.64, 129.18, 143.28}


def coupe(spans, trous=TROUS, pad_a=0.08, pad_b=0.12):
    """Ajoute un peu d'air autour des phrases, retire les « euh » internes, fusionne les morceaux qui se touchent."""
    out = []
    for a, b in spans:
        parts = [(a - pad_a, b + pad_b)]
        for ta, tb in trous:
            nxt = []
            for x, y in parts:
                if x < ta < tb < y:
                    nxt += [(x, ta), (tb, y)]
                else:
                    nxt.append((x, y))
            parts = nxt
        out += parts
    out.sort()
    m = []
    for a, b in out:
        if m and a - m[-1][1] < 0.06:
            m[-1] = (m[-1][0], max(b, m[-1][1]))
        else:
            m.append((a, b))
    # images entières (60 i/s source)
    return [(round(a * 60) / 60, round(b * 60) / 60) for a, b in m if b - a > 0.2]


def clips(version):
    spans = PHRASES if version == "long" else COURT
    cl = coupe(spans)
    res, zi = [], 0
    for i, (a, b) in enumerate(cl):
        chap = any(abs(a + 0.08 - c) < 0.05 or abs(a - c) < 0.15 for c in CHAPITRES)
        z = ZOOMS[zi % len(ZOOMS)]
        zi += 1
        res.append((a, b, z, chap))
    return res


def edit_time(cl, s):
    """Temps source → temps du montage final (après ×1,05). None si coupé."""
    t = 0.0
    for a, b, _, _ in cl:
        if a - 0.05 <= s <= b:
            return (t + max(0.0, s - a)) / SPEED
        t += b - a
    return None


# ------------------------------------------------------------------ cartes
def carte_frames(folder, mot, sous, dur):
    os.makedirs(folder, exist_ok=True)
    n = int(round(dur * FPS))
    for k in range(n):
        t = k / FPS
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, 520)
        c = cairo.Context(s)
        p = fx.eo(t / 0.30)
        q = fx.eio((t - (dur - 0.25)) / 0.25)
        fx.font(c, fx.NUM, 150)
        tw = c.text_extents(mot).x_advance
        sc = min(1.0, 860 / tw)
        bw, bh = tw * sc + 80, 150 * sc + 50
        x0, y0 = (W - bw) / 2, 120
        al = 1 - q
        # bloc marine qui s'ouvre de gauche à droite
        c.rectangle(x0, y0, bw * fx.eo(t / 0.22), bh)
        c.set_source_rgba(*fx.NAVY, 0.94 * al)
        c.fill()
        c.rectangle(x0, y0 + bh - 10, bw * fx.eo((t - 0.08) / 0.25), 10)
        c.set_source_rgba(*fx.BLUE, al)
        c.fill()
        # mot qui monte dans le bloc
        c.save()
        c.rectangle(x0, y0, bw, bh)
        c.clip()
        c.translate(W / 2, y0 + bh - 32 + (1 - p) * bh)
        c.scale(sc, sc)
        c.move_to(-tw / 2, 0)
        c.text_path(mot)
        c.set_source_rgba(1, 1, 1, al)
        c.fill()
        c.restore()
        if sous:
            # sous-titre dans une bande marine (lisible sur le mur clair comme sur le sweat marine)
            r = fx.eo((t - 0.25) / 0.3)
            fx.font(c, "Coda", 40)
            sw = c.text_extents(sous).x_advance
            s2 = min(1.0, 860 / sw)
            c.save()
            c.translate(W / 2, y0 + bh + 58)
            c.scale(s2, s2)
            c.rectangle(-sw / 2 - 18, -40, (sw + 36) * r, 54)
            c.set_source_rgba(*fx.NAVY, 0.92 * al)
            c.fill()
            c.move_to(-sw / 2, 0)
            c.text_path(sous)
            c.set_source_rgba(1, 1, 1, r * al)
            c.fill()
            c.restore()
        s.write_to_png(os.path.join(folder, f"{k:03d}.png"))
    return n


def video(version, remux=False):
    cl = clips(version)
    out_dir = os.path.join(WORK, version)
    if remux:
        return finish(version, os.path.join(out_dir, "v.mov"))
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir)
    # --- passe 1 : chaque morceau rendu à part (lecture ciblée, peu de mémoire), puis assemblés
    au = "pan=mono|c0=0.5*c0+0.5*c1,highpass=f=65,afftdn=nr=6.4,equalizer=f=3000:t=q:w=1.2:g=1.2," \
         "acompressor=ratio=2:threshold=-24dB:attack=10:release=150"
    cx, cy = FACE
    liste = []
    for i, (a, b, z, chap) in enumerate(cl):
        z0 = ZOOMS[(i - 1) % len(ZOOMS)] if (chap and i) else z
        if chap and i and abs(z0 - z) > 1e-3:
            ze = f"({z0}+({z}-{z0})*(0.5-0.5*cos(PI*min(1,in/18))))"   # poussée douce de 0,3 s à 60 i/s
        else:
            ze = f"{z}"
        d = b - a
        f = os.path.join(out_dir, f"clip{i:03d}.mov")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.4f}", "-i", SRC, "-t", f"{d:.4f}",
                        "-vf", f"zoompan=z='{ze}':x='{cx}*(1-1/zoom)':y='{cy}*(1-1/zoom)':d=1:s={W}x{H}:fps=60,setsar=1",
                        "-af", f"{au},afade=t=in:d=0.012,afade=t=out:st={d - 0.015:.4f}:d=0.015",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-r", "60",
                        "-c:a", "pcm_s16le", "-ar", "48000", f], check=True)
        liste.append(f"file '{f}'")
    open(os.path.join(out_dir, "liste.txt"), "w").write("\n".join(liste) + "\n")
    cuts = os.path.join(out_dir, "cuts.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(out_dir, "liste.txt"),
                    "-c", "copy", cuts], check=True)
    # --- cartes (temps du montage final)
    cartes, oc = [], [f"[0:v]setpts=PTS/{SPEED},fps={FPS},eq=contrast=1.04:saturation=1.05:gamma=1.02[base]"]
    last, k = "base", 0
    for ts, mot, sous, dur, *ver in CARTES:
        if ver and ver[0] != version:
            continue
        te = edit_time(cl, ts)
        if te is None:
            continue
        folder = os.path.join(out_dir, f"carte{k}")
        carte_frames(folder, mot, sous, dur)
        cartes += ["-itsoffset", f"{te:.3f}", "-framerate", str(FPS), "-i", os.path.join(folder, "%03d.png")]
        oc.append(f"[{last}][{k + 1}:v]overlay=0:150:eof_action=pass[o{k}]")
        last, k = f"o{k}", k + 1
    oc.append(f"[0:a]atempo={SPEED}[aout]")
    v = os.path.join(out_dir, "v.mov")
    tmp2 = os.path.join(out_dir, "graph2.txt")
    oc.append(f"[{last}]format=yuv420p[vout]")
    open(tmp2, "w").write(";\n".join(oc))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cuts, *cartes, "-filter_complex_script", tmp2,
                    "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                    "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-colorspace", "bt709", "-c:a", "pcm_s16le", v], check=True)
    finish(version, v)


def finish(version, v):
    """Son à -14 LUFS (mesuré en stéréo) et fichier final."""
    m = subprocess.run(["ffmpeg", "-i", v, "-map", "0:a", "-af", "pan=stereo|c0=c0|c1=c0,ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
    name = "BENFIT_metabolisme_bloc_complet.mp4" if version == "long" else "BENFIT_metabolisme_80s.mp4"
    final = os.path.join(WORK, name)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-c:v", "copy",
                    "-af", f"pan=stereo|c0=c0|c1=c0,volume={-14 - I:.2f}dB,alimiter=limit=0.89:level=false",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", final], check=True)
    print("ok", final)


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if sys.argv[1] == "plan":
        cl = clips(sys.argv[2])
        tot = sum(b - a for a, b, _, _ in cl) / SPEED
        for a, b, z, ch in cl:
            print(f"{a:7.2f}-{b:7.2f} z={z} {'CHAP' if ch else ''}")
        print("cartes", [(m, round(edit_time(cl, t), 2)) for t, m, _, _, *v in CARTES
                         if edit_time(cl, t) is not None and (not v or v[0] == sys.argv[2])])
        print("durée", round(tot, 1), "s")
    else:
        video(sys.argv[1], remux=len(sys.argv) > 2 and sys.argv[2] == "son")
