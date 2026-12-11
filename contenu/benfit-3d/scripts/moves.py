"""Mouvements procéduraux (pas de vidéo source) : box jump et wall ball.
Chaque mouvement = des images-clés posées à la main, interpolées sans dépassement (PCHIP),
pour une trajectoire fluide par construction. Unités : mètres, radians, 30 images/s.
L'athlète regarde vers -Y. Valeurs du bassin relatives au milieu des chevilles."""
import numpy as np
from scipy.interpolate import PchipInterpolator


def track(keys, n):
    t = np.array([k[0] for k in keys], float); v = np.array([k[1] for k in keys], float)
    f = PchipInterpolator(t, v, axis=0, extrapolate=False)
    out = f(np.arange(n, dtype=float))
    out[np.arange(n) < t[0]] = v[0]; out[np.arange(n) > t[-1]] = v[-1]
    return out


def boxjump(n=64):
    # caisse : 60 cm, face avant à y = -0.47, profondeur 0.5
    K = {}
    K["hz"] = [(0, .86), (8, .86), (17, .60), (21, .62), (25, .87), (28, .80), (32, .55), (35, .48), (38, .50), (42, .50), (56, .85), (75, .86)]
    K["hy"] = [(0, .02), (8, .03), (17, .22), (21, .18), (25, .0), (29, .05), (33, .12), (38, .16), (42, .20), (56, .04), (75, .03)]
    K["a"] = [(0, .05), (8, .08), (17, .78), (21, .72), (25, .02), (29, .22), (33, .50), (38, .55), (42, .62), (56, .10), (75, .06)]
    K["d"] = [(0, .05), (17, .10), (25, .16), (33, .0), (42, .02), (56, .06), (75, .05)]
    K["arm"] = [(0, .08), (8, .25), (17, -0.95), (20, -1.05), (25, 1.75), (28, 1.95), (33, 1.25), (38, .95), (42, .85), (56, .15), (75, .08)]
    K["elb"] = [(0, .25), (17, .12), (25, .35), (33, .85), (42, 1.25), (56, .45), (75, .25)]
    K["fy"] = [(0, 0), (24, 0), (27, -.07), (30, -.24), (33, -.48), (36, -.68), (38, -.74), (75, -.74)]
    K["fz"] = [(0, 0), (25, 0), (27, .05), (30, .38), (33, .70), (35, .73), (37, .66), (38, .60), (75, .60)]
    K["heel"] = [(0, 0), (23, 0), (25, .45), (27, .85), (29, .55), (32, .05), (37, 0), (38, .12), (40, 0), (75, 0)]
    K["w"] = [(0, .14), (75, .16)]
    K["head"] = [(0, .10), (17, .25), (25, .05), (33, .35), (42, .35), (56, .08), (75, .05)]
    T = {k: track(v, n) for k, v in K.items()}
    frames = []
    for i in range(n):
        frames.append(dict(hz=T["hz"][i], hy=T["hy"][i], a=T["a"][i], d=T["d"][i], b=T["head"][i],
                           arm=T["arm"][i], elb=T["elb"][i], fy=T["fy"][i], fz=T["fz"][i], heel=T["heel"][i],
                           w=T["w"][i], to=np.radians(10), hands="free", curl=.85))
    return frames


BALL_R = 0.175
WALL_Y = -1.05           # face du mur
TARGET_Z = 3.05          # cible à 3,05 m


def wallball(n=86):
    K = {}
    K["hz"] = [(0, .86), (6, .86), (23, .40), (26, .42), (33, .90), (36, .88), (44, .86), (60, .86), (66, .78), (82, .41), (85, .41)]
    K["hy"] = [(0, .02), (6, .02), (23, .19), (26, .17), (33, .0), (44, .02), (62, .02), (82, .19), (85, .19)]
    K["a"] = [(0, .04), (6, .05), (23, .36), (26, .32), (33, -.04), (38, -.02), (50, .0), (62, .02), (82, .36), (85, .36)]
    K["d"] = [(0, .08), (23, .18), (33, .06), (62, .06), (82, .18), (85, .18)]
    K["heel"] = [(0, 0), (31, 0), (33, .38), (36, .30), (40, 0), (85, 0)]
    K["head"] = [(0, -.05), (23, .05), (33, -.45), (42, -.60), (52, -.55), (62, -.35), (70, -.05), (85, .05)]
    T = {k: track(v, n) for k, v in K.items()}
    # balle : tenue devant la poitrine (repère du buste) puis trajectoire libre
    BF = [(33, (0, -.40, 2.08)), (40, (0, -.70, 2.82)), (45, (0, -.85, 3.05)), (47, (0, -.87, 3.07)),
          (52, (0, -.78, 2.95)), (57, (0, -.66, 2.62)), (62, (0, -.55, 2.18)), (64, (0, -.52, 2.02))]
    bt = track(BF, n)
    frames = []
    for i in range(n):
        if i <= 27: mode, u = "chest", 0.0
        elif i <= 33: mode, u = "push", (i - 27) / 6.0
        elif i < 64: mode, u = "flight", 0.0
        elif i < 72: mode, u = "catch", (i - 64) / 8.0
        else: mode, u = "chest", 0.0
        frames.append(dict(hz=T["hz"][i], hy=T["hy"][i], a=T["a"][i], d=T["d"][i], b=T["head"][i],
                           heel=T["heel"][i], fy=0.0, fz=0.0, w=.19, to=np.radians(17),
                           ball_mode=mode, ball_u=u, ball_free=tuple(bt[min(max(i, 33), 64)]), hands="ball", curl=.25))
    return frames
