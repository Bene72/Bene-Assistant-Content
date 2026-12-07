"""Reel #15 — version courte (78,6 s, 2 angles) + SOUS-TITRES + 3 animations sur la 1re moitié (7 déc. 2026).

Part de court/v.mov de build_multicam.py (images + cartes + son, avant réglage du volume).
  - Sous-titres : ses mots exacts (orthographe corrigée), Coda blanc bord bleu, mots-clés dans un bloc bleu #2E6BFF,
    3–4 mots par ligne, ligne de base à y = 1245 (sous le menton, au-dessus des cartes du bas).
    Passage douteux : « psycho de full control » (Parakeet entend « free / flick control ») → à faire valider par Bene.
  - Animations (1re moitié) :
      A. « MUSCLE » en texte écho marine derrière lui (« une base de muscles solide »)
      B. liste qui se remplit au rythme de sa phrase : + MUSCLE / + CALORIES / + RESSOURCES
      C. « 1 À 2 SEMAINES » en grand (« au moins pendant une à deux semaines »), trait bleu qui se dessine
  python build_soustitres.py    ($WORK)
"""
import os, sys, subprocess
import numpy as np
import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "effets"))
import effets as fx  # noqa: E402
import build_metabolisme as B  # noqa: E402

WORK = os.environ.get("WORK", "/home/claude/work/reel15/out2")
SRC = os.path.join(WORK, "court", "v.mov")
W, H, FPS = 1080, 1920, 30
SUB_Y = 1245

# (mot affiché, début en s dans la version courte) — '*' = mot-clé en bloc bleu
MOTS = [("Mais", 0.06), ("avant", 0.44), ("de", 0.82), ("perdre", 1.05), ("du", 1.74), ("gras,", 2.04),
        ("je", 2.82), ("pense", 2.90), ("que", 3.05), ("le", 3.20), ("plus", 3.28), ("important,", 3.43),
        ("c'est", 3.74), ("de", 3.89), ("se", 3.97), ("construire", 4.12), ("une", 4.42), ("base", 4.50),
        ("de", 4.65), ("*muscles", 4.80), ("solide.", 5.55), ("Ça", 6.08), ("c'est", 6.31), ("le", 6.54),
        ("plus", 6.69), ("important", 6.99), ("parce", 7.45), ("que", 7.60), ("plus", 7.76), ("tu", 8.37),
        ("as", 8.52), ("de", 8.67), ("*masse", 8.82), ("*musculaire,", 9.13), ("plus", 9.66), ("tu", 9.81),
        ("consommes", 9.97), ("de", 10.27), ("*calories,", 10.35), ("plus", 10.73), ("tu", 10.88),
        ("consommes", 11.43), ("de", 11.90), ("*ressources.", 12.36),
        ("Deuxième", 13.20), ("point", 13.66), ("qui", 14.12), ("va", 14.42), ("de", 14.96), ("pair", 15.18),
        ("avec", 15.57), ("celui-ci,", 15.72), ("c'est", 16.25), ("bien", 16.48), ("manger,", 16.71),
        ("donc", 17.17), ("calculer,", 17.47), ("forcément,", 18.00), ("ses", 18.38), ("*macros.", 18.61),
        ("Je", 19.07), ("sais", 19.22), ("que", 19.37), ("c'est", 19.45), ("pas", 19.60), ("toujours", 19.76),
        ("fun,", 19.98), ("qu'on", 20.44), ("peut", 20.67), ("rentrer", 20.82), ("dans", 21.13), ("une", 21.28),
        ("phase", 21.36), ("un", 21.66), ("peu", 21.81), ("psycho", 22.04), ("de", 23.04), ("full", 23.35),
        ("control,", 23.96), ("mais", 24.63), ("il", 25.02), ("le", 25.47), ("faut", 25.63), ("au", 26.01),
        ("moins", 26.16), ("pendant", 26.39), ("une", 26.62), ("à", 26.77), ("deux", 26.92), ("semaines", 27.07),
        ("pour", 27.38), ("faire", 27.53), ("une", 27.68), ("moyenne,", 27.83), ("se", 28.29), ("rendre", 28.44),
        ("compte", 28.67), ("de…", 28.98), ("et", 29.44), ("puis", 29.57), ("du", 29.73), ("coup", 29.80),
        ("ajuster.", 30.11), ("Il", 30.83), ("y", 30.98), ("a", 31.10), ("également", 31.13), ("du", 31.36),
        ("coup", 31.43), ("la", 31.66), ("dépense,", 31.82), ("donc", 32.50), ("le", 32.81), ("*NEAT.", 32.96),
        ("C'est", 34.14), ("toutes", 34.37), ("les", 34.52), ("activités", 34.75), ("qui", 36.24), ("ne", 36.40),
        ("provoquent", 36.55), ("pas", 37.01), ("une", 37.23), ("augmentation", 37.46), ("de", 37.84), ("la", 38.00),
        ("thermogenèse,", 38.15), ("donc", 38.91), ("c'est", 39.06), ("les", 40.07), ("fameux", 40.23),
        ("*10 000", 40.61), ("*pas,", 41.06), ("alors", 41.44), ("bien,", 41.67), ("pas", 42.05), ("bien.", 42.21),
        ("Et", 42.86), ("puis", 43.09), ("il", 43.49), ("y", 43.71), ("a", 43.87), ("également", 44.02), ("le", 44.67),
        ("fait", 44.97), ("de", 45.20), ("faire", 45.35), ("du", 45.66), ("*cardio", 45.81), ("à", 46.34),
        ("basse", 46.42), ("intensité.", 46.65), ("Donc", 47.18), ("ça,", 47.41), ("attention,", 47.64),
        ("ça", 48.02), ("ne", 48.17), ("rentre", 48.40), ("pas", 48.63), ("dans", 48.70), ("la", 48.78),
        ("NEAT.", 48.86), ("Oui,", 49.54), ("ça", 49.83), ("va", 49.98), ("vous", 50.05), ("aider", 50.21),
        ("à", 50.43), ("perdre", 50.51), ("du", 50.74), ("poids,", 50.89), ("mais", 51.39), ("ça", 51.77),
        ("crée", 52.00), ("de", 52.30), ("la", 52.45), ("*fatigue,", 52.61), ("donc", 53.26), ("très", 53.49),
        ("très", 53.72), ("attention.", 53.95), ("Et", 54.66), ("au-dessus", 54.97), ("de", 55.50), ("tout", 55.65),
        ("ça,", 55.88), ("donc", 56.19), ("le", 56.42), ("sport,", 56.64), ("l'alimentation,", 57.10),
        ("l'hydratation.", 57.94), ("Au-dessus", 59.20), ("de", 59.73), ("tout", 59.81), ("ça,", 59.96),
        ("il", 60.19), ("y", 60.34), ("a", 60.49), ("bien", 60.57), ("évidemment", 60.72), ("le", 61.18),
        ("*sommeil,", 62.27), ("d'accord,", 62.96), ("pilier", 63.42), ("numéro", 63.95), ("un.", 64.33),
        ("Le", 64.91), ("*stress", 65.14), ("si", 65.52), ("on", 65.67), ("est", 65.75), ("soumis", 65.83),
        ("au", 66.13), ("stress,", 66.28), ("c'est", 66.51), ("foutu,", 66.66), ("je", 67.12), ("vous", 67.20),
        ("le", 67.27), ("dis", 67.43), ("comme", 67.50), ("ça,", 67.65), ("cash.", 67.88), ("C'est-à-dire", 68.58),
        ("c'est", 68.88), ("beaucoup", 69.26), ("plus", 69.57), ("lent,", 69.72), ("beaucoup", 70.41),
        ("plus", 70.63), ("long,", 70.79), ("c'est", 71.40), ("pas", 71.55), ("foutu", 71.70), ("non", 72.23),
        ("plus.", 72.39), ("Quand", 72.78), ("on", 73.01), ("a", 73.09), ("tous", 73.17), ("ces", 73.24),
        ("piliers", 73.39), ("là", 73.77), ("optimisés", 74.00), ("au", 74.61), ("maximum,", 74.69), ("eh", 75.34),
        ("bien", 75.42), ("là", 75.57), ("on", 75.80), ("va", 75.88), ("avoir", 76.03), ("un", 76.74),
        ("*résultat", 77.43), ("qui", 77.89), ("nous", 78.11), ("plaît.", 78.27)]
FIN = 78.55


def lignes():
    """Groupe les mots en lignes de 3–4 mots (coupure sur la ponctuation ou une pause)."""
    out, cur = [], []
    for i, (m, t) in enumerate(MOTS):
        cur.append((m, t))
        nxt = MOTS[i + 1][1] if i + 1 < len(MOTS) else FIN
        n = sum(len(x[0]) for x in cur)
        if len(cur) >= 4 or n > 20 or m[-1] in ".,…" and len(cur) >= 2 or nxt - t > 0.7:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    res = []
    for k, L in enumerate(out):
        s = L[0][1] - 0.05
        e = out[k + 1][0][1] - 0.05 if k + 1 < len(out) else FIN
        e = min(e, L[-1][1] + 1.2)
        res.append((s, e, L))
    return res


LIGNES = lignes()


def draw_sub(c, t):
    for s, e, L in LIGNES:
        if s <= t < e:
            break
    else:
        return
    size = 62
    fx.font(c, "Coda", size)
    sp = c.text_extents(" ").x_advance
    parts = [(m.lstrip("*"), m.startswith("*")) for m, _ in L]
    widths = [c.text_extents(p).x_advance + (28 if kw else 0) for p, kw in parts]
    tot = sum(widths) + sp * (len(parts) - 1)
    sc = min(1.0, 920 / tot)
    a = min(1.0, (t - s) / 0.08)
    c.save()
    c.translate(W / 2, SUB_Y)
    c.scale(sc, sc)
    x = -tot / 2
    for (p, kw), w_ in zip(parts, widths):
        if kw:
            fx.rrect(c, x, -size * 0.92, w_, size * 1.22, 10)
            c.set_source_rgba(*fx.BLUE, a)
            c.fill()
            tx = x + 14
        else:
            tx = x
        c.move_to(tx, 0)
        c.text_path(p)
        if not kw:
            c.set_source_rgba(*fx.BLUE, a)
            c.set_line_width(9)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.stroke_preserve()
        c.set_source_rgba(1, 1, 1, a)
        c.fill()
        x += w_ + sp
    c.restore()


def anim_liste(c, t):
    """B : + MUSCLE / + CALORIES / + RESSOURCES, chaque ligne quand il la dit."""
    items = [("MUSCLE", 8.82), ("CALORIES", 10.35), ("RESSOURCES", 12.36)]
    fin = 13.6
    if t < items[0][1] - 0.1 or t > fin:
        return
    out = fx.eio((t - (fin - 0.3)) / 0.3)
    for k, (m, t0) in enumerate(items):
        p = fx.eo((t - t0 + 0.05) / 0.28)
        if p <= 0:
            continue
        y = 760 + k * 100
        fx.font(c, fx.NUM, 74)
        tw = c.text_extents("+ " + m).x_advance
        x0 = 70 - (1 - p) * 60
        c.save()
        c.rectangle(x0 - 18, y - 74, (tw + 36) * p, 96)
        c.set_source_rgba(*fx.NAVY, 0.92 * (1 - out))
        c.fill()
        c.move_to(x0, y)
        c.text_path("+ ")
        c.set_source_rgba(*fx.BLUE_L, p * (1 - out))
        c.fill()
        c.move_to(x0 + c.text_extents("+ ").x_advance, y)
        c.text_path(m)
        c.set_source_rgba(1, 1, 1, p * (1 - out))
        c.fill()
        c.restore()


def anim_semaines(c, t):
    """C : « 1 À 2 » géant + SEMAINES DERRIÈRE lui (sur le mur), trait bleu qui se dessine."""
    t0, fin = 26.55, 29.4
    if t < t0 or t > fin:
        return
    u = t - t0
    p = fx.eo(u / 0.3)
    out = fx.eio((t - (fin - 0.3)) / 0.3)
    al = 1 - out
    y = 560
    c.save()
    fx.font(c, fx.NUM, 230)
    big = "1 À 2"
    tw = c.text_extents(big).x_advance
    c.rectangle(0, y - 240, W, 260)
    c.clip()
    c.move_to(W / 2 - tw / 2, y + (1 - p) * 240)
    c.text_path(big)
    c.set_source_rgba(1, 1, 1, al)
    c.fill_preserve()
    c.set_source_rgba(*fx.NAVY, al)
    c.set_line_width(6)
    c.stroke()
    c.restore()
    q = fx.eo((u - 0.25) / 0.3)
    fx.font(c, fx.NUM, 86)
    sw = c.text_extents("SEMAINES").x_advance
    c.rectangle(W / 2 - sw / 2 - 20, y + 20, (sw + 40) * q, 104)
    c.set_source_rgba(*fx.NAVY, 0.94 * al)
    c.fill()
    c.move_to(W / 2 - sw / 2, y + 106)
    c.text_path("SEMAINES")
    c.set_source_rgba(1, 1, 1, q * al)
    c.fill()
    r = fx.eo((u - 0.45) / 0.4)
    c.rectangle(W / 2 - sw / 2 - 20, y + 124, (sw + 40) * r, 10)
    c.set_source_rgba(*fx.BLUE, al)
    c.fill()


ECHO = (4.55, 2.6)   # A : « MUSCLE » derrière lui


def habille(f, t):
    cv = fx.Canvas(f)
    te = t - ECHO[0]
    if 0 <= te <= ECHO[1]:
        fx.fx_texte_echo(cv, cv.person(), te, mot="MUSCLE", y=590, size=250, n=4, dur=ECHO[1], color=fx.NAVY)
    if 26.55 <= t <= 29.4:   # C derrière lui : on remet la personne par-dessus
        m = cv.person()[..., None]
        avant = cv.f.copy()
        cv.draw(lambda c: anim_semaines(c, t))
        cv.f = avant * m + cv.f * (1 - m)
    cv.draw(lambda c: (anim_liste(c, t), draw_sub(c, t)))
    return cv.out()


def main():
    n = int(round(FIN * FPS))
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    tmp = os.path.join(WORK, "court", "v_st.mov")
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", SRC, "-map", "0:v", "-map", "1:a",
                           "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "12",
                           "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-colorspace", "bt709", "-c:a", "copy", "-shortest", tmp], stdin=subprocess.PIPE)
    sz = W * H * 3
    k = 0
    while True:
        buf = rd.stdout.read(sz)
        if len(buf) < sz:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        t = k / FPS
        cv = fx.Canvas(f)
        te = t - ECHO[0]
        if 0 <= te <= ECHO[1]:
            fx.fx_texte_echo(cv, cv.person(), te, mot="MUSCLE", y=590, size=250, n=4, dur=ECHO[1], color=fx.NAVY)
        cv.draw(lambda c: (anim_liste(c, t), anim_semaines(c, t), draw_sub(c, t)))
        wr.stdin.write(np.ascontiguousarray(cv.out()).tobytes())
        k += 1
    wr.stdin.close()
    wr.wait()
    B.WORK = WORK
    B.finish("court", tmp)   # → BENFIT_metabolisme_80s.mp4 à -14 LUFS


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for T in [float(x) for x in sys.argv[2:]]:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(T), "-i", SRC, "-frames:v", "1", "-f", "rawvideo",
                                  "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            f = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
            cv = fx.Canvas(f)
            te = T - ECHO[0]
            if 0 <= te <= ECHO[1]:
                fx.fx_texte_echo(cv, cv.person(), te, mot="MUSCLE", y=590, size=250, n=4, dur=ECHO[1], color=fx.NAVY)
            cv.draw(lambda c: (anim_liste(c, T), anim_semaines(c, T), draw_sub(c, T)))
            from PIL import Image
            Image.fromarray(cv.out()).resize((360, 640)).save(os.path.join(WORK, f"st_{T:05.2f}.png"))
    else:
        main()
