"""Mouvements d'haltérophilie construits image par image (pas de vidéo source).
La barre n'a pas de trajectoire « dessinée » : elle est accrochée au corps par des points d'ancrage
(au sol, bras tendus, haut de la poitrine, épaules (rack), trapèzes, bras tendus au-dessus de la tête)
dont on fait varier le poids dans le temps. Elle reste donc toujours à portée de mains et près du corps.
Toutes les courbes sont interpolées sans dépassement (PCHIP). 30 images/s, athlète tourné vers -Y."""
import numpy as np
from moves import track

SNATCH, CLEAN = 0.42, 0.25          # demi-largeur de prise (m)
ANCH = ("floor", "hang", "hp", "chp", "rack", "back", "over")   # chp = passage de la barre au ventre (épaulé : coudes vers l'avant, pas de tirage menton)

# positions de corps réutilisables : (hz, hy, a, d)
STAND = (.86, .02, .04, .04)
HANG = (.74, .17, .55, .02)          # barre au-dessus des genoux
FLOOR = (.47, .16, .95, .0)          # départ au sol
KNEE = (.62, .20, .78, .0)           # barre aux genoux (1er tirage)
EXT = (.90, .0, -.10, .10)           # triple extension
POWER = (.66, .15, .24, .10)         # réception en quart de squat
SQUAT = (.41, .13, .30, .16)         # squat complet barre au-dessus de la tête
FSQUAT = (.40, .12, .22, .20)        # front squat bas
DIP = (.78, .06, .02, .04)
DRIVE = (.90, .02, -.02, .06)
SPLIT = (.60, .06, .02, .06)


def body_keys(seq):
    """seq = [(image, pose)] -> dict de pistes hz, hy, a, d"""
    return {k: [(t, p[j]) for t, p in seq] for j, k in enumerate(("hz", "hy", "a", "d"))}


def build(n, body, bar, grip, extra):
    """bar = [(image, ancrage)] : changement d'ancrage en fondu entre deux images-clés."""
    T = {k: track(v, n) for k, v in body.items()}
    W = {a: track([(t, 1.0 if an == a else 0.0) for t, an in bar], n) for a in ANCH}
    E = {k: track(v, n) for k, v in extra.items()}
    def g(k, i, dflt):
        return float(E[k][i]) if k in E else dflt
    fr = []
    for i in range(n):
        w = np.array([max(0.0, W[a][i]) for a in ANCH]); w = w / max(w.sum(), 1e-6)
        fr.append(dict(hz=T["hz"][i], hy=T["hy"][i], a=T["a"][i], d=T["d"][i], b=g("head", i, 0.0),
                       anchors=dict(zip(ANCH, w)), grip=grip, w=g("w", i, .15), to=np.radians(g("to", i, 12)),
                       heel_l=g("heel_l", i, g("heel", i, 0.0)), heel_r=g("heel_r", i, g("heel", i, 0.0)),
                       fy_l=g("fy_l", i, 0.0), fy_r=g("fy_r", i, 0.0), lift=g("lift", i, 0.0),
                       hands="bar", curl=1.6))
    return fr


def tall_snatch():
    body = body_keys([(0, STAND), (10, STAND), (16, (.88, .01, .0, .06)), (20, (.84, .04, .06, .08)), (29, SQUAT),
                      (32, (.40, .13, .30, .16)), (42, SQUAT), (64, STAND), (80, STAND)])
    bar = [(0, "hang"), (13, "hang"), (21, "hp"), (28, "over"), (80, "over")]
    ex = dict(heel=[(0, 0), (11, 0), (16, .35), (19, .1), (21, 0)], lift=[(0, 0), (19, 0), (23, .05), (27, 0)],
              w=[(0, .14), (19, .14), (26, .21), (64, .21), (80, .21)], to=[(0, 10), (20, 10), (26, 20)],
              head=[(0, .0), (28, -.10), (42, -.05), (64, .0)])
    return build(81, body, bar, SNATCH, ex)


def snatch_balance():
    body = body_keys([(0, STAND), (10, STAND), (16, (.79, .05, .03, .04)), (19, (.87, .02, .0, .05)), (28, SQUAT),
                      (31, (.40, .13, .30, .16)), (42, SQUAT), (64, STAND), (80, STAND)])
    bar = [(0, "back"), (19, "back"), (27, "over"), (80, "over")]
    ex = dict(heel=[(0, 0), (17, 0), (19, .18), (21, 0)], lift=[(0, 0), (19, 0), (22, .05), (26, 0)],
              w=[(0, .14), (19, .14), (25, .21), (80, .21)], to=[(0, 10), (20, 10), (25, 20)],
              head=[(0, .0), (28, -.08), (64, .0)])
    return build(81, body, bar, SNATCH, ex)


def _pull_to_hang(t0=8):
    return [(0, STAND), (t0, STAND), (t0 + 12, HANG), (t0 + 15, HANG)]


def muscle_snatch():
    body = body_keys(_pull_to_hang() + [(30, EXT), (34, (.89, .02, .0, .08)), (40, STAND), (70, STAND)])
    bar = [(0, "hang"), (30, "hang"), (35, "hp"), (42, "over"), (70, "over")]
    ex = dict(heel=[(0, 0), (24, 0), (30, .5), (35, .1), (38, 0)], head=[(0, 0), (20, .25), (30, -.15), (42, -.05), (55, 0)])
    return build(71, body, bar, SNATCH, ex)


def hang_power_snatch():
    body = body_keys(_pull_to_hang() + [(29, EXT), (36, POWER), (46, POWER), (60, STAND), (74, STAND)])
    bar = [(0, "hang"), (29, "hang"), (32, "hp"), (36, "over"), (74, "over")]
    ex = dict(heel=[(0, 0), (23, 0), (29, .5), (32, .1), (34, 0)], lift=[(0, 0), (30, 0), (32, .05), (35, 0)],
              w=[(0, .14), (30, .14), (35, .2), (74, .2)], to=[(0, 10), (30, 10), (35, 18)],
              head=[(0, 0), (20, .25), (29, -.15), (36, -.05), (60, 0)])
    return build(75, body, bar, SNATCH, ex)


def muscle_clean():
    body = body_keys(_pull_to_hang() + [(30, EXT), (34, (.89, .02, .0, .08)), (40, STAND), (66, STAND)])
    bar = [(0, "hang"), (30, "hang"), (34, "chp"), (39, "rack"), (66, "rack")]
    ex = dict(heel=[(0, 0), (24, 0), (30, .5), (35, .1), (38, 0)], head=[(0, 0), (20, .25), (30, -.15), (42, 0)])
    return build(67, body, bar, CLEAN, ex)


def hang_power_clean():
    body = body_keys(_pull_to_hang() + [(29, EXT), (35, POWER), (45, POWER), (58, STAND), (72, STAND)])
    bar = [(0, "hang"), (29, "hang"), (31, "chp"), (35, "rack"), (72, "rack")]
    ex = dict(heel=[(0, 0), (23, 0), (29, .5), (32, .1), (34, 0)], lift=[(0, 0), (30, 0), (32, .05), (35, 0)],
              w=[(0, .14), (30, .14), (35, .19), (72, .19)], to=[(0, 10), (30, 10), (35, 17)],
              head=[(0, 0), (20, .25), (29, -.15), (36, 0)])
    return build(73, body, bar, CLEAN, ex)


def _jerk_body(t0, kind):
    """t0 = début du dip ; kind = push | split"""
    if kind == "push":
        return [(t0, STAND), (t0 + 8, DIP), (t0 + 10, DIP), (t0 + 15, DRIVE), (t0 + 21, POWER[:2] + (.04, .06)),
                (t0 + 32, (.68, .1, .04, .06)), (t0 + 46, STAND)]
    return [(t0, STAND), (t0 + 8, DIP), (t0 + 10, DIP), (t0 + 15, DRIVE), (t0 + 22, SPLIT), (t0 + 34, SPLIT),
            (t0 + 42, (.70, .05, .03, .05)), (t0 + 52, STAND)]


def _jerk_extra(t0, kind, ex):
    ex.setdefault("heel_l", []); ex.setdefault("heel_r", [])
    ex["head"] = ex.get("head", []) + [(t0, 0), (t0 + 10, 0), (t0 + 20, -.08), (t0 + 40, 0)]
    if kind == "push":
        for k in ("heel_l", "heel_r"):
            ex[k] += [(t0, 0), (t0 + 12, 0), (t0 + 15, .45), (t0 + 18, .1), (t0 + 21, 0)]
        ex["lift"] = ex.get("lift", []) + [(t0, 0), (t0 + 16, 0), (t0 + 18, .04), (t0 + 21, 0)]
        ex["w"] = ex.get("w", []) + [(t0, .15), (t0 + 16, .15), (t0 + 21, .19), (t0 + 45, .19)]
    else:
        ex["heel_l"] += [(t0, 0), (t0 + 12, 0), (t0 + 15, .45), (t0 + 18, .1), (t0 + 22, 0)]
        ex["heel_r"] += [(t0, 0), (t0 + 12, 0), (t0 + 15, .45), (t0 + 18, .5), (t0 + 22, .95), (t0 + 48, .95), (t0 + 54, 0)]
        ex["fy_l"] = ex.get("fy_l", []) + [(t0, 0), (t0 + 16, 0), (t0 + 22, -.33), (t0 + 38, -.33), (t0 + 44, -.12), (t0 + 52, -.12)]
        ex["fy_r"] = ex.get("fy_r", []) + [(t0, 0), (t0 + 16, 0), (t0 + 22, .44), (t0 + 44, .44), (t0 + 52, -.12)]
        ex["lift"] = ex.get("lift", []) + [(t0, 0), (t0 + 16, 0), (t0 + 19, .04), (t0 + 22, 0)]
        ex["w"] = ex.get("w", []) + [(t0, .15), (t0 + 52, .15)]
    return ex


def push_jerk():
    body = body_keys([(0, STAND)] + _jerk_body(8, "push") + [(66, STAND)])
    bar = [(0, "rack"), (21, "rack"), (29, "over"), (66, "over")]
    return build(67, body, bar, CLEAN, _jerk_extra(8, "push", {}))


def split_jerk():
    body = body_keys([(0, STAND)] + _jerk_body(8, "split") + [(76, STAND)])
    bar = [(0, "rack"), (21, "rack"), (30, "over"), (76, "over")]
    return build(77, body, bar, CLEAN, _jerk_extra(8, "split", {}))


def clean_and_jerk():
    # épaulé (du sol, réception en squat complet) puis jeté fendu
    body = body_keys([(0, FLOOR), (10, FLOOR), (24, KNEE), (32, HANG), (38, EXT), (46, FSQUAT), (52, FSQUAT),
                      (76, STAND)] + _jerk_body(92, "split") + [(162, STAND)])
    bar = [(0, "floor"), (10, "floor"), (16, "hang"), (38, "hang"), (40, "chp"), (45, "rack"), (113, "rack"), (122, "over"), (162, "over")]
    ex = dict(heel_l=[(0, 0), (32, 0), (38, .5), (41, .1), (44, 0)], heel_r=[(0, 0), (32, 0), (38, .5), (41, .1), (44, 0)],
              lift=[(0, 0), (39, 0), (41, .04), (44, 0)], w=[(0, .15), (39, .15), (44, .19), (80, .19), (90, .15)],
              to=[(0, 12), (39, 12), (44, 18), (80, 18), (90, 12)], head=[(0, .2), (30, .25), (38, -.15), (46, 0)])
    ex = _jerk_extra(92, "split", ex)
    return build(163, body, bar, CLEAN, ex)


MOVES = dict(tall_snatch=tall_snatch, snatch_balance=snatch_balance, muscle_snatch=muscle_snatch,
             hang_power_snatch=hang_power_snatch, muscle_clean=muscle_clean, hang_power_clean=hang_power_clean,
             push_jerk=push_jerk, split_jerk=split_jerk, clean_and_jerk=clean_and_jerk)
