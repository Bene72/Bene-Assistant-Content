"""Reel #16 — version courte : sous-titres + 3 animations (1re moitié). Même style que reel-metabolisme/build_soustitres.py.
  A. CROSSFIT / CROSS TRAINING / HYROX : liste qui se remplit pendant qu'il les cite
  B. « HYROX » en texte écho marine derrière lui (« plus tu vas être bon dans l'HYROX, plus tu vas être long et fin »)
  C. « TON CORPS / SE DESSINE » derrière lui (la personne repasse par-dessus)
Mots douteux : « garder ton renfo pour… fessiers ou pectos » (Parakeet : « ton info pour P. Fessier ou Pecto »).
  python build_st_physique.py [stills T…]      ($WORK)
"""
import os, sys, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "reel-metabolisme"))
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as fx  # noqa: E402
import build_soustitres as S  # noqa: E402
import build_metabolisme as B  # noqa: E402

WORK = os.environ.get("WORK", "/home/claude/work/reel16/out")
SRC = os.path.join(WORK, "court", "v.mov")
W, H, FPS = 1080, 1920, 30

MOTS = [("Moi,", 0.21), ("en", 0.57), ("faisant", 0.87), ("ce", 1.25), ("sport,", 1.40), ("soit", 1.86), ("le", 2.09),
        ("*CrossFit,", 2.17), ("le", 2.62), ("cross", 2.70), ("training", 2.85), ("ou", 3.08), ("*l'HYROX,", 3.16),
        ("je", 3.71), ("veux", 3.93), ("éviter", 4.08), ("de", 4.38), ("ressembler", 4.54), ("à", 4.99), ("ceci,", 5.07),
        ("mais", 5.53), ("je", 5.68), ("voudrais", 5.76), ("développer", 6.14), ("cela.", 6.52), ("C'est", 6.95),
        ("*possible", 7.24), ("à", 7.55), ("certaines", 7.70), ("conditions,", 8.08), ("d'accord ?", 8.69),
        ("Donc", 9.23), ("par", 9.53), ("exemple…", 9.76), ("Je", 10.35), ("veux", 10.50), ("garder", 10.65),
        ("mes", 10.88), ("*fessiers,", 11.03), ("je", 11.57), ("veux", 11.64), ("garder", 11.72), ("mes", 11.87),
        ("*cuisses,", 12.02), ("moi", 12.40), ("je", 12.56), ("veux", 12.63), ("garder", 12.71), ("mes", 12.94),
        ("*pecs,", 13.09), ("j'ai", 13.55), ("travaillé", 13.77), ("dur", 14.16), ("pour", 14.38), ("avoir", 14.46),
        ("des", 14.69), ("gros", 14.77), ("*bras,", 14.99), ("etc.", 15.30), ("Mais", 16.29), ("du", 16.44),
        ("coup,", 16.52), ("plus", 16.75), ("tu", 16.97), ("vas", 17.05), ("être", 17.20), ("bon", 17.28), ("dans", 17.43),
        ("*l'HYROX,", 17.51), ("plus", 18.37), ("tu", 18.60), ("vas", 18.75), ("être", 18.90), ("*long", 19.05),
        ("et", 19.68), ("*fin,", 19.83), ("d'accord ?", 20.21), ("Alors", 20.52), ("tu", 20.75), ("vas", 20.82),
        ("pas", 20.97), ("être", 21.13), ("une", 21.28), ("brindille,", 21.43), ("parce", 22.04), ("qu'il", 22.19),
        ("faut", 22.35), ("quand", 22.50), ("même", 22.57), ("une", 23.34), ("certaine", 23.41), ("*masse", 23.72),
        ("*musculaire", 23.95), ("pour", 24.40), ("assumer", 24.90), ("les", 25.59), ("charges,", 25.74),
        ("d'accord ?", 26.35), ("Mais", 26.86), ("c'est", 27.14), ("sûr", 27.29), ("que", 27.44), ("tu", 27.60),
        ("vas", 27.67), ("pas", 27.83), ("du", 27.90), ("tout", 27.98), ("avoir", 28.13), ("le", 28.36), ("même", 28.43),
        ("physique", 28.59), ("qu'un", 29.00), ("*crossfitter", 29.20), ("ou", 30.12), ("qu'un", 30.27),
        ("*haltérophile.", 30.73), ("Que", 31.57), ("ton", 31.70), ("*corps", 31.93), ("va", 32.31), ("se", 32.54),
        ("dessiner", 32.69), ("selon", 33.53), ("ce", 34.21), ("que", 34.44), ("tu", 34.67), ("lui", 34.90),
        ("donnes.", 35.13), ("Donc", 35.51), ("selon", 35.81), ("ce", 36.19), ("que", 36.35), ("tu…", 36.50),
        ("selon", 37.52), ("ce", 37.97), ("à", 38.27), ("quoi", 38.42), ("tu", 38.65), ("le", 38.80),
        ("*stresses.", 38.96), ("Puisque", 39.79), ("le", 40.02), ("corps", 40.10), ("crée", 40.33), ("des", 40.63),
        ("adaptations", 40.71), ("tissulaires,", 41.17), ("tendineuses,", 41.70), ("etc.", 42.23), ("Par", 42.49),
        ("contre,", 42.78), ("si", 43.31), ("tu", 44.00), ("t'entraînes,", 44.23), ("je", 44.91), ("dis", 45.14),
        ("n'importe", 45.30), ("quoi,", 45.60), ("je", 45.83), ("prends", 45.98), ("un", 46.13), ("exemple :", 46.21),
        ("*deux", 46.60), ("séances", 46.81), ("*d'HYROX,", 47.12), ("puis", 47.88), ("*deux", 48.03),
        ("séances", 48.18), ("de", 48.48), ("*renfo.", 48.63), ("Là,", 49.27), ("tu", 49.62), ("peux", 49.78),
        ("du", 50.00), ("coup", 50.07), ("t'améliorer", 50.23), ("en", 50.83), ("HYROX", 50.99), ("et", 51.75),
        ("effectivement", 52.13), ("garder", 52.66), ("ton", 53.27), ("renfo", 53.51), ("pour…", 53.97),
        ("fessiers", 54.88), ("ou", 55.42), ("pectos,", 55.57), ("si", 56.33), ("c'est", 56.40), ("un", 56.48),
        ("mec,", 56.56), ("je", 56.79), ("prends", 56.94), ("vraiment", 57.09), ("les", 57.32), ("clichés", 57.47),
        ("extrêmes.", 57.93), ("*Oui", 58.62), ("et", 59.00), ("*non.", 59.23), ("En", 59.53), ("fait,", 59.68),
        ("tu", 59.91), ("auras", 60.14), ("le", 60.60), ("*résultat", 60.75), ("que", 61.51), ("procure", 61.82),
        ("cette", 62.65), ("stimulation,", 63.01), ("ce", 63.94), ("stress", 64.09), ("sur", 64.68), ("ton", 64.91),
        ("corps,", 65.14), ("et", 65.44), ("derrière", 65.67), ("effectivement", 66.05), ("tu", 66.43), ("peux", 66.59),
        ("te", 66.74), ("faire", 66.89), ("un", 67.04), ("peu", 67.12), ("de", 67.27), ("*renfo.", 67.43),
        ("*Attention", 68.18), ("à", 68.97), ("ça,", 69.25), ("puisque", 69.55), ("du", 69.86), ("coup", 69.93),
        ("tu", 70.09), ("peux…", 70.24), ("créer", 70.60), ("de", 70.97), ("la", 71.04), ("*surfatigue,", 71.20),
        ("créer", 72.03), ("du", 72.47), ("coup", 72.55), ("des", 72.70), ("adaptations", 72.85), ("qui", 73.38),
        ("ne", 73.54), ("te", 73.61), ("seront", 73.77), ("pas", 74.15), ("vraiment", 74.30), ("utiles", 74.68),
        ("dans", 75.33), ("ta", 75.47), ("discipline.", 75.62)]
FIN = 76.0
S.MOTS, S.FIN = MOTS, FIN
S.LIGNES = S.lignes()


def liste(c, t, items, fin, y0=960, pas=90, size=70, plus=False):
    if t < items[0][1] - 0.1 or t > fin:
        return
    out = fx.eio((t - (fin - 0.3)) / 0.3)
    for k, (m, t0) in enumerate(items):
        p = fx.eo((t - t0 + 0.05) / 0.28)
        if p <= 0:
            continue
        y = y0 + k * pas
        txt = ("+ " if plus else "") + m
        fx.font(c, fx.NUM, size)
        tw = c.text_extents(txt).x_advance
        x0 = 70 - (1 - p) * 60
        c.rectangle(x0 - 18, y - size, (tw + 36) * p, size * 1.3)
        c.set_source_rgba(*fx.NAVY, 0.92 * (1 - out))
        c.fill()
        c.move_to(x0, y)
        c.text_path(txt)
        c.set_source_rgba(1, 1, 1, p * (1 - out))
        c.fill()
    # trait bleu vif sous le dernier élément quand il est cité (HYROX)
    k = len(items) - 1
    q = fx.eo((t - items[k][1] - 0.2) / 0.3)
    if q > 0:
        fx.font(c, fx.NUM, size)
        tw = c.text_extents(items[k][0]).x_advance
        c.rectangle(70 - 18, y0 + k * pas + size * 0.3 - 8, (tw + 36) * q, 8)
        c.set_source_rgba(*fx.BLUE, 1 - out)
        c.fill()


def titre_derriere(c, t, t0, fin, lignes, y0, size=190):
    if t < t0 or t > fin:
        return
    u = t - t0
    out = fx.eio((t - (fin - 0.3)) / 0.3)
    for k, txt in enumerate(lignes):
        p = fx.eo((u - 0.12 * k) / 0.32)
        y = y0 + k * size * 0.95
        fx.font(c, fx.NUM, size)
        tw = c.text_extents(txt).x_advance
        sc = min(1.0, 1000 / tw)
        c.save()
        c.rectangle(0, y - size * sc * 1.02, W, size * sc * 1.1)
        c.clip()
        c.translate(W / 2, y + (1 - p) * size * sc)
        c.scale(sc, sc)
        c.move_to(-tw / 2, 0)
        c.text_path(txt)
        c.set_source_rgba(*fx.NAVY, 1 - out)
        c.fill()
        c.restore()


A = ([("CROSSFIT", 2.17), ("CROSS TRAINING", 2.70), ("HYROX", 3.16)], 5.3)
ECHO = (17.35, 2.9)          # B
C = (31.55, 35.6)            # C


def habille(f, t):
    cv = fx.Canvas(f)
    te = t - ECHO[0]
    if 0 <= te <= ECHO[1]:
        fx.fx_texte_echo(cv, cv.person(), te, mot="HYROX", y=560, size=250, n=4, dur=ECHO[1], color=fx.NAVY)
    if C[0] <= t <= C[1]:
        m = cv.person()[..., None]
        avant = cv.f.copy()
        cv.draw(lambda c: titre_derriere(c, t, C[0], C[1], ["TON CORPS", "SE DESSINE"], 430))
        cv.f = avant * m + cv.f * (1 - m)
    cv.draw(lambda c: (liste(c, t, A[0], A[1]), S.draw_sub(c, t)))
    return cv.out()


def main():
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    tmp = os.path.join(WORK, "court", "v_st.mov")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", SRC, "-map", "0:v", "-map", "1:a",
                           "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                           "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", "-c:a", "copy", "-shortest", tmp], stdin=subprocess.PIPE)
    sz, k = W * H * 3, 0
    while True:
        buf = rd.stdout.read(sz)
        if len(buf) < sz:
            break
        wr.stdin.write(np.ascontiguousarray(habille(np.frombuffer(buf, np.uint8).reshape(H, W, 3), k / FPS)).tobytes())
        k += 1
    wr.stdin.close()
    wr.wait()
    B.WORK = WORK
    B.finish("court", tmp)
    os.replace(os.path.join(WORK, "BENFIT_metabolisme_80s.mp4"), os.path.join(WORK, "BENFIT_physique_court.mp4"))
    print("ok BENFIT_physique_court.mp4")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        from PIL import Image
        for T in [float(x) for x in sys.argv[2:]]:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T), "-i", SRC, "-frames:v", "1", "-f", "rawvideo",
                                  "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            Image.fromarray(habille(np.frombuffer(raw, np.uint8).reshape(H, W, 3), T)).resize((360, 640)).save(
                os.path.join(WORK, f"st_{T:05.2f}.png"))
    else:
        main()
