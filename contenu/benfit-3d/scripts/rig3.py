"""BEN&FIT athlète v3 : corps musclé clair, spot au-dessus, sol réfléchissant, flou de mouvement,
buste articulé (bassin / lombaires / poitrine), mouvement filmé (arraché) ou procédural (box jump, wall ball).
Usage : python3 rig3.py move=arrache|boxjump|wallball out=work/v3/arrache/f_ frames=1-115 [res=1080 samples=48 sub=0.5]"""
import sys, os, json, math, time, statistics
import bpy, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

args = dict(a.split("=", 1) for a in sys.argv[1:])
MOVE = args.get("move", "arrache")
MH = json.load(open(args.get("mesh", "/home/claude/work/mh_ath.json")))
OUT = args.get("out", f"/home/claude/work/v3/{MOVE}/f_")
RES = int(args.get("res", "1080")); SAMPLES = int(args.get("samples", "48"))
FRAMES = args.get("frames", "all"); SUB = float(args.get("sub", "0"))
BLUR = float(args.get("blur", "0.5"))
X = Vector((1, 0, 0)); Y = Vector((0, 1, 0)); Z = Vector((0, 0, 1))
J = {k: Vector(v) for k, v in MH["joints"].items()}
ARM_S = 1.10; PLATE_R = 0.225; GRIP_HW = 0.42; BALL = 0.13; ANK_H = 0.092
CAMS = {"arrache": (35, 5.9, 1.08, 55), "boxjump": (28, 5.7, 1.2, 50), "wallball": (8, 6.3, 1.75, 50)}
AZ, DIST, TZ, LENS = CAMS.get(MOVE, (35, 5.9, 1.08, 55))
AZ = float(args.get("az", AZ))

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def Fr(d, h):
    y = d.normalized(); x = (h - y * h.dot(y)).normalized(); z = x.cross(y)
    return Matrix((x, y, z)).transposed()
def TR(p): return Matrix.Translation(p)
def rigid(head, R, head0): return TR(head) @ R.to_4x4() @ TR(-head0)
def rot_about(p, axis, ang): return TR(p) @ Matrix.Rotation(ang, 4, axis) @ TR(-p)
def lerp(a, b, t): return a + (b - a) * t

# ------------------------------------------------------------------ rest data
REST = {}
for side, s in (("l", 1), ("r", -1)):
    g = lambda n: J[f"{side}-{n}"]
    S0, E0, W0 = g("shoulder"), g("elbow"), g("hand")
    k = [sum((g(f"finger-{j}-{i}") for j in range(2, 6)), Vector()) / 4 for i in range(1, 5)]
    dir0 = (k[0] - W0).normalized()
    a0 = g("finger-5-1") - g("finger-2-1"); a0 = (a0 - dir0 * a0.dot(dir0)).normalized()
    n0 = dir0.cross(a0) * (-s)
    third0 = dir0.cross(n0).normalized()
    C0 = k[0] + n0 * 0.026 + dir0 * 0.010
    REST[side] = dict(s=s, S0=S0, E0=E0, W0=W0, k=k, dir0=dir0, n0=n0, third0=third0, C0=C0,
                      hinge0=(E0 - S0).cross(W0 - E0).normalized(), l1=(E0 - S0).length * ARM_S, l2=(W0 - E0).length * ARM_S,
                      C0cl=g("clavicle"), H0=g("upper-leg"), K0=g("knee"), A0=g("ankle"))
HM0 = (REST["l"]["H0"] + REST["r"]["H0"]) / 2
L1 = (REST["l"]["K0"] - REST["l"]["H0"]).length; L2 = (REST["l"]["A0"] - REST["l"]["K0"]).length
N0, HD0, HT0 = J["neck"], J["head"], J["head-2"]
SP3, SP1 = J["spine-3"], J["spine-1"]
print("jambe", round(L1 + L2, 3), "bras", round(REST["l"]["l1"] + REST["l"]["l2"], 3))

def mk_foot(side, w, y, z, to, heel):
    s = 1 if side == "l" else -1
    fwd = Vector((s * math.sin(to), -math.cos(to), 0))
    ball = Vector((s * w, y, z)) + fwd * BALL
    M = TR(ball) @ Matrix.Rotation(math.pi + s * to, 4, "Z") @ Matrix.Rotation(-heel, 4, "X")
    return dict(M=M, A=M @ Vector((0, -BALL, ANK_H)), fwd=fwd)

def chain(p, a, d):
    """bassin a+d, lombaires a, poitrine a-d (d > 0 = poitrine plus droite que le bassin)."""
    Xp = rigid(p, Matrix.Rotation(a + d, 3, "X"), HM0)
    Xs = Xp @ rot_about(SP3, X, -d)
    Xc = Xs @ rot_about(SP1, X, -d)
    return Xp, Xs, Xc

def arm(side, S, G, palm="bar", pole=None, krack=0.0):
    r = REST[side]; f = (G - S).normalized(); fp_prev = Z; s = r["s"]
    for _ in range(3):
        if palm == "bar":
            fp = f - X * f.dot(X)
            fp = fp.normalized() if fp.length > 1e-4 else fp_prev
            e = math.radians(55) * smoothstep(0.0, 0.8, fp.z)
            hd = Matrix.Rotation(-e, 3, "X") @ fp
            pn = X.cross(hd)
        else:   # paume vers l'intérieur (balle, bras libres)
            hd = f; pn = -X * s
        R = Fr(hd, pn) @ Fr(r["dir0"], r["n0"]).transposed()
        if krack > 1e-3:   # barre en rack : doigts vers l'arrière, paume vers le haut
            # vraie position de rack : main cassée en arrière, doigts vers le bas sous la barre,
            # poignet au-dessus de l'épaule -> les coudes peuvent passer DEVANT la barre
            Rr = Fr((Y * 0.1 - Z * 0.98).normalized(), Y) @ Fr(r["dir0"], r["n0"]).transposed()
            R = R.to_quaternion().slerp(Rr.to_quaternion(), krack).to_matrix()
        Xh = rigid(G, R, r["C0"]); W = Xh @ r["W0"]; f = (W - S).normalized()
    d_full = (W - S).length; lmax = (r["l1"] + r["l2"]) * 0.9985
    d = min(d_full, lmax); n = (W - S).normalized()
    p = (X * s) if pole is None else pole.normalized()
    p = (p - n * p.dot(n)).normalized()
    a = (r["l1"] ** 2 - r["l2"] ** 2 + d * d) / (2 * d); h = math.sqrt(max(r["l1"] ** 2 - a * a, 0))
    E = S + n * a + p * h; hinge = p.cross(n)
    return dict(E=E, W=W, Xh=Xh, hinge=hinge, deficit=d_full - lmax, n=n)

def shoulder(side, Xc, ac, G):
    r = REST[side]; S_t = Xc @ r["S0"]
    v = Matrix.Rotation(ac, 3, "X").transposed() @ (G - S_t); elev = math.asin(max(-1, min(1, v.z / max(v.length, 1e-6))))
    ce = 0.4 * max(0.0, elev)
    Xcl = Xc @ rot_about(r["C0cl"], "Y", -r["s"] * ce)
    return Xcl, Xcl @ r["S0"]

# ------------------------------------------------------------------ motion: arraché (mocap)
if MOVE == "arrache":
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    SIG = json.load(open(args.get("sig", "/home/claude/work/sig.json")))
    # lissage supplémentaire (moins de tremblements), sauf la barre qui garde son explosivité
    for k, sg in (("hip", 1.3), ("trunk", 1.6), ("head", 2.0), ("heel", 1.0)):
        SIG[k] = gaussian_filter1d(np.array(SIG[k]), sg, axis=0, mode="nearest").tolist()
    SIG["bar"] = gaussian_filter1d(np.array(SIG["bar"]), 0.7, axis=0, mode="nearest").tolist()
    T = len(SIG["hip"])
    hipz_stand = statistics.median(h[1] for h in SIG["hip"][-15:])
    KZ = 0.985 * (L1 + L2) / hipz_stand
    ext_i = max(range(28, 52), key=lambda i: SIG["hip"][i][1])
    w0 = statistics.median(SIG["fw"][:30]); w1 = statistics.median(SIG["fw"][60:90])
    w0 = max(0.13, min(0.2, w0)); w1 = max(w0 + 0.05, min(0.3, w1))
    barz_raw = [ANK_H + b[1] for b in SIG["bar"]]
    z0 = statistics.median(barz_raw[:15]); y0 = statistics.median(b[0] for b in SIG["bar"][:15])

    def feet(i):
        u = smoothstep(ext_i + 2, ext_i + 9, i)
        w = w0 + (w1 - w0) * u; lift = 0.035 * math.sin(math.pi * u); to = math.radians(12 + 10 * u)
        heel = math.radians(24) * math.exp(-((i - ext_i - 0.5) / 3.2) ** 2)
        return {sd: mk_foot(sd, w, 0, lift, to, heel) for sd in "lr"}

    def bar_target(i):
        by, bz = SIG["bar"][i][0], barz_raw[i]
        w = 1 - smoothstep(z0 + 0.05, z0 + 0.6, bz)
        bz = bz + (PLATE_R - z0) * w; by = by + (-0.11 - y0) * w
        bz = PLATE_R if bz < PLATE_R + 0.012 else bz
        return by, bz, bz <= PLATE_R + 1e-6

    def solve_a(i, p_fixed=None):
        ft = feet(i)
        Am = (ft["l"]["A"] + ft["r"]["A"]) / 2
        hy = SIG["hip"][i][0]; hy = hy if hy > 0.02 else 0.02 - 0.05 * (1 - math.exp((hy - 0.02) / 0.05))
        p = Vector((0, Am.y + hy, Am.z + KZ * SIG["hip"][i][1])) if p_fixed is None else p_fixed.copy()
        a = SIG["trunk"][i]; Rt = Matrix.Rotation(a, 3, "X")
        by, bz, on_floor = bar_target(i)
        res = None
        for it in range(6):
            Xt = rigid(p, Rt, HM0)
            Sm = Xt @ ((REST["l"]["S0"] + REST["r"]["S0"]) / 2)
            Hm = Xt @ HM0; tz = max(0.0, min(1.0, (bz - Hm.z) / max(Sm.z - Hm.z, 1e-3)))
            y_body = Hm.y + (Sm.y - Hm.y) * tz - 0.125
            k2 = smoothstep(0.5, 0.8, bz) * (1 - smoothstep(1.25, 1.6, bz))
            byy = by + (max(by, y_body) - by) * k2 if bz >= Hm.z - 0.12 else by
            k = smoothstep(1.25, 1.6, bz); byy = byy + (Sm.y + 0.03 - byy) * k
            B = Vector((0, byy, bz))
            arms = {}; sh = {}
            for side in "lr":
                G = B + X * REST[side]["s"] * GRIP_HW
                sh[side] = shoulder(side, Xt, a, G); arms[side] = arm(side, sh[side][1], G)
            res = dict(ft=ft, p=p.copy(), Xp=Xt, Xs=Xt, Xc=Xt, ac=a, B=B, arms=arms, sh=sh, on_floor=on_floor,
                       b=SIG["head"][i], curl=1.6)
            moved = False
            dfc = max(arms[s]["deficit"] for s in "lr")
            if dfc > 1e-4 and p_fixed is None:
                if on_floor or bz < 0.9:
                    dirv = (B - Sm); dirv.x = 0; p += dirv.normalized() * dfc; moved = True
                else:
                    dirv = (B - Sm); dirv.x = 0; dirv.normalize(); by -= dirv.y * dfc; bz -= dirv.z * dfc; moved = True
            elif dfc > 1e-4 and not on_floor:
                dirv = (B - Sm); dirv.x = 0; dirv.normalize(); by -= dirv.y * dfc; bz -= dirv.z * dfc; moved = True
            if p_fixed is None:
                for side in "lr":
                    Hj = rigid(p, Rt, HM0) @ REST[side]["H0"]; A = ft[side]["A"]
                    hxy = math.hypot(Hj.x - A.x, Hj.y - A.y); lm = (L1 + L2) * 0.997
                    if (Hj - A).length > lm and hxy < lm:
                        p.z -= (Hj.z - A.z) - math.sqrt(lm * lm - hxy * hxy); moved = True
            if not moved: break
        return res

    P1 = [solve_a(i)["p"] for i in range(T)]
    for _ in range(3):
        P1 = [P1[i] if i in (0, T - 1) else (P1[i - 1] + 2 * P1[i] + P1[i + 1]) / 4 for i in range(T)]
    SOL = [solve_a(i, P1[i]) for i in range(T)]

# ------------------------------------------------------------------ motion: procedural
else:
    import moves, haltero
    BARBELL = MOVE in haltero.MOVES
    FRS = haltero.MOVES[MOVE]() if BARBELL else moves.boxjump() if MOVE == "boxjump" else moves.wallball()
    T = len(FRS)
    CHEST_BALL = Vector((0, -0.35, 1.33))   # balle tenue devant la poitrine (repère du buste au repos)

    def free_hand(side, Xc, th, elb):
        r = REST[side]; S = Xc @ r["S0"]
        dirv = Vector((0, -math.sin(th), -math.cos(th)))
        l1, l2 = r["l1"], r["l2"]
        dl = math.sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(elb)) + 0.07
        back = Vector((0, math.cos(th), -math.sin(th)))
        return S + dirv * dl + X * r["s"] * 0.05, back + X * r["s"] * 0.35

    def held_hand(side, Bc):
        s = REST[side]["s"]
        return Bc + X * s * (moves.BALL_R + 0.004) + Y * 0.035 - Z * 0.02, -Z * 0.55 + X * s * 0.7 + Y * 0.35

    def solve_p(i):
        f = FRS[i]
        ft = {sd: mk_foot(sd, f["w"], f["fy"], f["fz"], f["to"], f["heel"]) for sd in "lr"}
        Am = (ft["l"]["A"] + ft["r"]["A"]) / 2
        p = Vector((0, Am.y + f["hy"], Am.z + f["hz"]))
        a, d = float(f["a"]), float(f["d"])
        for _ in range(3):   # jambes jamais plus longues qu'elles ne sont
            Xp, Xs, Xc = chain(p, a, d); moved = False
            for side in "lr":
                Hj = Xp @ REST[side]["H0"]; A = ft[side]["A"]
                hxy = math.hypot(Hj.x - A.x, Hj.y - A.y); lm = (L1 + L2) * 0.995
                if (Hj - A).length > lm and hxy < lm:
                    p.z -= (Hj.z - A.z) - math.sqrt(lm * lm - hxy * hxy); moved = True
            if not moved: break
        Xp, Xs, Xc = chain(p, a, d); ac = a - d
        hands = {}; ball = None
        if f["hands"] == "free":
            for side in "lr": hands[side] = free_hand(side, Xc, float(f["arm"]), float(f["elb"]))
        else:
            chest = Xc @ CHEST_BALL; m = f["ball_mode"]; u = f["ball_u"]; e = u * u * (3 - 2 * u)
            free = Vector(f["ball_free"])
            if m == "chest": ball = chest
            elif m == "push": ball = lerp(chest, free, e)
            elif m == "catch": ball = lerp(free, chest, e)
            else: ball = free
            for side in "lr":
                Gh = held_hand(side, ball)
                if m == "flight":
                    th = lerp(2.6, 2.3, smoothstep(36, 48, i)); el = lerp(0.1, 0.55, smoothstep(36, 50, i))
                    Gf = free_hand(side, Xc, th, el)
                    wc = smoothstep(55, 63.5, i)
                    hands[side] = (lerp(Gf[0], Gh[0], wc), lerp(Gf[1], Gh[1], wc))
                else:
                    hands[side] = Gh
        arms = {}; sh = {}
        for side in "lr":
            G, pole = hands[side]
            sh[side] = shoulder(side, Xc, ac, G)
            arms[side] = arm(side, sh[side][1], G, palm="in", pole=pole)
        return dict(ft=ft, p=p, Xp=Xp, Xs=Xs, Xc=Xc, ac=ac, arms=arms, sh=sh, b=float(f["b"]) + ac * 0.0,
                    curl=float(f["curl"]), ball=ball, B=None)

    S0m = (REST["l"]["S0"] + REST["r"]["S0"]) / 2
    RFULL = REST["l"]["l1"] + REST["l"]["l2"] + (REST["l"]["C0"] - REST["l"]["W0"]).length

    def bar_anchors(f, Xp, Xc, Am):
        Sm = Xc @ S0m; Hm = Xp @ HM0; lat = max(0.0, f["grip"] - abs(REST["l"]["S0"].x))
        def vert(dy, k): return math.sqrt(max((RFULL * k) ** 2 - lat * lat - dy * dy, 0.0))
        yh = min(Sm.y - 0.02, Hm.y - 0.13); hang = Vector((0, yh, Sm.z - vert(yh - Sm.y, 0.975)))
        yo = (Am.y - 0.06) * 0.6 + (Sm.y + 0.03) * 0.4; yo = max(Sm.y - 0.12, min(Sm.y + 0.12, yo))
        over = Vector((0, yo, Sm.z + vert(yo - Sm.y, 0.975)))
        return dict(floor=Vector((0, Am.y - 0.07, PLATE_R)), hang=hang, hp=Xc @ Vector((0, -0.21, 1.30)), chp=Xc @ Vector((0, -0.20, 1.10)),
                    rack=Xc @ Vector((0, -0.10, 1.52)), back=Xc @ Vector((0, 0.09, 1.50)), over=over)

    def solve_b(i):
        f = FRS[i]
        ft = {sd: mk_foot(sd, f["w"], f["fy_" + sd], f["lift"], f["to"], f["heel_" + sd]) for sd in "lr"}
        Am = (ft["l"]["A"] + ft["r"]["A"]) / 2
        p = Vector((0, Am.y + f["hy"], Am.z + f["hz"])); a, d = float(f["a"]), float(f["d"]); W = f["anchors"]
        for it in range(8):
            Xp, Xs, Xc = chain(p, a, d); moved = False
            for side in "lr":
                Hj = Xp @ REST[side]["H0"]; A = ft[side]["A"]
                hxy = math.hypot(Hj.x - A.x, Hj.y - A.y); lm = (L1 + L2) * 0.995
                if (Hj - A).length > lm and hxy < lm:
                    p.z -= (Hj.z - A.z) - math.sqrt(lm * lm - hxy * hxy); moved = True
            AN = bar_anchors(f, Xp, Xc, Am)
            B = sum((AN[k] * w for k, w in W.items()), Vector()); B.z = max(B.z, PLATE_R)
            ac = a - d; kr = min(1.0, W["rack"] + 1.0 * W.get("chp", 0.0)); kb = W["back"]   # épaulé : les coudes passent devant tôt
            arms = {}; sh = {}
            for side in "lr":
                sg = REST[side]["s"]; G = B + X * sg * f["grip"]
                kc = W.get("chp", 0.0); pole = X * sg * (1 - kr - kb) + (-Y * 1.0 + Z * 0.05 + X * sg * 0.05) * (kr - kc) + (-Y * 1.0 + X * sg * 0.2 - Z * 0.3) * kc + (Y * 0.3 - Z * 0.8 + X * sg * 0.5) * kb
                sh[side] = shoulder(side, Xc, ac, G)
                arms[side] = arm(side, sh[side][1], G, pole=pole, krack=kr)
            dfc = max(arms[k]["deficit"] for k in "lr")
            if dfc > 1e-3 and W["floor"] > 0.3:     # bras trop courts pour la barre au sol : le bassin descend vers la barre
                Sm = Xc @ S0m; dv = B - Sm; dv.x = 0; p += dv.normalized() * dfc; moved = True
            if not moved: break
        if args.get("dbg_arm") and i == int(args["dbg_arm"]):
            ar = arms["l"]; S = sh["l"][1]; print("DBG S", tuple(round(v,3) for v in S), "E", tuple(round(v,3) for v in ar["E"]), "W", tuple(round(v,3) for v in ar["W"]), "B", tuple(round(v,3) for v in B))
        return dict(ft=ft, p=p, Xp=Xp, Xs=Xs, Xc=Xc, ac=ac, arms=arms, sh=sh, b=float(f["b"]), curl=1.6, ball=None, B=B)

    SOL = [solve_b(i) if BARBELL else solve_p(i) for i in range(T)]
    if BARBELL:   # léger lissage du bassin après correction (évite les à-coups)
        P = [s["p"] for s in SOL]
        for _ in range(2):
            P = [P[i] if i in (0, T - 1) else (P[i - 1] + 2 * P[i] + P[i + 1]) / 4 for i in range(T)]
print("images", T, "déficit bras max", round(max(max(s["arms"][k]["deficit"] for k in "lr") for s in SOL), 3))

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1,)
BLUE = srgb("2E6BFF"); NAVY = srgb("0A206B")
def mat(name, color, rough=0.5, coat=0.0, metal=0.0, sss=0.0, sheen=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color; b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (0.02, 0.012, 0.01)
        b.inputs["Subsurface Scale"].default_value = 0.4
    if sheen: b.inputs["Sheen Weight"].default_value = sheen
    return m
# peau « statue d'atelier » : gris clair satiné qui révèle chaque muscle
SKIN = mat("skin", (0.42, 0.42, 0.43, 1), 0.48, coat=0.08, sss=float(args.get("sss","0.05")), spec=0.5)
# occlusion : assombrit les creux entre les muscles (définition « statue »)
_n = SKIN.node_tree.nodes; _ao = _n.new("ShaderNodeAmbientOcclusion"); _ao.inputs["Distance"].default_value = 0.045
_ao.inputs["Color"].default_value = (0.42, 0.42, 0.43, 1); _mx = _n.new("ShaderNodeMix"); _mx.data_type = "RGBA"; _mx.blend_type = "MULTIPLY"
_mx.inputs["Factor"].default_value = 0.85; _mx.inputs[6].default_value = (0.42, 0.42, 0.43, 1)
SKIN.node_tree.links.new(_ao.outputs["AO"], _mx.inputs[7])
if args.get("ao","1") == "1": SKIN.node_tree.links.new(_mx.outputs[2], _n["Principled BSDF"].inputs["Base Color"])
SHORT = mat("short", (0.8, 0.02, 0.02, 1) if args.get("dbgred") else BLUE, 0.72, sheen=0.35)
# le short ne renvoie presque pas de lumière bleue sur la peau (sinon ventre bleuté en squat)
_t = SHORT.node_tree; _out = _t.nodes["Material Output"]; _pb = _t.nodes["Principled BSDF"]
_lp = _t.nodes.new("ShaderNodeLightPath"); _df = _t.nodes.new("ShaderNodeBsdfDiffuse"); _df.inputs["Color"].default_value = (0.03, 0.035, 0.05, 1)
_ms = _t.nodes.new("ShaderNodeMixShader"); _t.links.new(_lp.outputs["Is Diffuse Ray"], _ms.inputs[0])
_t.links.new(_pb.outputs[0], _ms.inputs[1]); _t.links.new(_df.outputs[0], _ms.inputs[2]); _t.links.new(_ms.outputs[0], _out.inputs["Surface"])
WHITE = mat("white", (0.82, 0.82, 0.84, 1), 0.5); SOLE = mat("sole", BLUE, 0.55)
BELT = WHITE if MOVE == "arrache" else SHORT
STEEL = mat("steel", (0.75, 0.76, 0.78, 1), 0.22, metal=1.0)
PLATE_B = mat("plateB", BLUE, 0.5); PLATE_W = mat("plateW", (0.85, 0.86, 0.88, 1), 0.5)
BOXM = mat("box", (0.014, 0.014, 0.016, 1), 0.62); BOXE = mat("boxedge", (0.03, 0.03, 0.034, 1), 0.45)
BALLM = mat("ball", (0.016, 0.016, 0.018, 1), 0.75); WALLM = mat("wall", (0.022, 0.023, 0.026, 1), 0.8)
# sol noir brillant, légère variation de rugosité pour un reflet réaliste
FLOOR = bpy.data.materials.new("floor"); FLOOR.use_nodes = True
nt = FLOOR.node_tree; bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.018, 0.018, 0.02, 1)
noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 1.6; noise.inputs["Detail"].default_value = 6
ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["To Min"].default_value = 0.14; ramp.inputs["To Max"].default_value = 0.38
nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"]); nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
BACK = mat("back", (0.03, 0.03, 0.033, 1), 0.95)

def link(o): sc.collection.objects.link(o); return o
def mesh_obj(name, build, mats, smooth=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); build(bm); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): o.data.materials.append(m)
    return link(o)
def box(name, m, size, loc, bevel=0.0):
    o = mesh_obj(name, lambda bm: bmesh.ops.create_cube(bm, size=1.0), m, False); o.scale = size; o.location = loc
    if bevel:
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bv = o.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 3
        for p in o.data.polygons: p.use_smooth = True
        o.data.shade_auto_smooth() if hasattr(o.data, "shade_auto_smooth") else None
    return o
def cyl(name, m, r, depth, seg=32, off=0.0):
    return mesh_obj(name, lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth,
                                                          matrix=Matrix.Translation((0, 0, off))), m)
box("floor", FLOOR, (60, 60, 0.02), (0, 0, -0.01))
# fond : grand mur derrière l'athlète (vu de la caméra), éclairé en tache par le haut
az = math.radians(AZ); back_dir = Vector((math.cos(az), math.sin(az), 0))
bw = box("backdrop", BACK, (40, 0.1, 30), back_dir * 9 + Vector((0, 0, 15)))
bw.rotation_euler = (0, 0, az - math.pi / 2)

# ---- corps
verts = [Vector(v) for v in MH["verts"]]
def region(c):
    ax = abs(c.x)
    if c.z < 0.075: return -1
    if 0.98 <= c.z <= 1.02 and ax < 0.3: return 3          # ceinture / élastique
    if 0.62 < c.z < 0.98 and ax < 0.3: return 2            # short
    return 0                                               # peau (torse nu)
me = bpy.data.meshes.new("body")
me.from_pydata([tuple(v) for v in verts], [], [f for f in MH["faces"]]); me.update()
bm = bmesh.new(); bm.from_mesh(me)
for zc in (0.075, 0.62, 0.98, 1.02):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zc), plane_no=(0, 0, 1))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if region(f.calc_center_median()) < 0], context="FACES")
bm.faces.ensure_lookup_table(); fmat = [region(f.calc_center_median()) for f in bm.faces]
bm.to_mesh(me); bm.free()
for p, m in zip(me.polygons, fmat): p.material_index = m; p.use_smooth = True
body = link(bpy.data.objects.new("body", me))
for m in (SKIN, SKIN, SHORT, BELT): me.materials.append(m)
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(me); bm.free()
# short légèrement gonflé (tissu par-dessus la peau)
sol = body.modifiers.new("short_vol", "DISPLACE"); vg = body.vertex_groups.new(name="shortvg")
vg.add([v.index for v in me.vertices if 0.63 < v.co.z < 1.015 and abs(v.co.x) < 0.3], 1.0, "REPLACE")
sol.vertex_group = "shortvg"; sol.strength = 0.012; sol.mid_level = 0.0; sol.direction = "NORMAL"

# ---- squelette (buste en 3 segments)
arm_d = bpy.data.armatures.new("rig"); rig = link(bpy.data.objects.new("rig", arm_d))
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
BONES = {"hips": (HM0, SP3), "spine": (SP3, SP1), "chest": (SP1, N0), "neck": (N0, HD0), "head": (HD0, HT0)}
for side in "lr":
    r = REST[side]
    BONES.update({f"clav_{side}": (r["C0cl"], r["S0"]), f"uparm_{side}": (r["S0"], r["E0"]), f"fore_{side}": (r["E0"], r["W0"]),
                  f"hand_{side}": (r["W0"], r["k"][0]), f"f1_{side}": (r["k"][0], r["k"][1]), f"f2_{side}": (r["k"][1], r["k"][2]),
                  f"f3_{side}": (r["k"][2], r["k"][3]), f"thigh_{side}": (r["H0"], r["K0"]), f"shin_{side}": (r["K0"], r["A0"])})
for n, (h, t) in BONES.items():
    b = arm_d.edit_bones.new(n); b.head = h; b.tail = t
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
# bassin : le haut du short suit le bassin, pas les cuisses (sinon il remonte sur le ventre en squat profond)
_vg = {g.name: g for g in body.vertex_groups}
for v in body.data.vertices:
    z = v.co.z
    if z < 0.84 or abs(v.co.x) > 0.24: continue
    keep = 1.0 - smoothstep(0.86, 0.99, z)
    moved = 0.0
    for gg in list(v.groups):
        nm = body.vertex_groups[gg.group].name
        if nm.startswith("thigh_"):
            nw = gg.weight * keep; moved += gg.weight - nw; _vg[nm].add([v.index], nw, "REPLACE")
    if moved > 0: _vg["hips"].add([v.index], moved, "ADD")
if args.get("debug"):
    cnt = {g.name: 0 for g in body.vertex_groups}
    for v in body.data.vertices:
        for gg in v.groups:
            if gg.weight > 0.3: cnt[body.vertex_groups[gg.group].name] += 1
    print("GROUPS", cnt); sys.exit(0)
# l'armature doit passer avant le gonflement du short
body.modifiers.move(body.modifiers.find("Armature"), 0)
sub = body.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = int(args.get("subd","2"))

# ---- chaussures
def build_shoe(bm):
    prof = [(0.0, 0.026, 0.085), (0.06, 0.036, 0.125), (0.2, 0.039, 0.135), (0.33, 0.041, 0.115), (0.45, 0.044, 0.088),
            (0.62, 0.051, 0.066), (0.8, 0.05, 0.054), (0.93, 0.04, 0.045), (1.0, 0.022, 0.032)]
    y_a, y_b = -BALL - 0.075, 0.105; n = 16; rings = []
    for u, hw, h in prof:
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n; cx, sz = math.cos(a), math.sin(a)
            x = hw * math.copysign(abs(cx) ** 0.7, cx)
            z = h * (0.5 + 0.5 * math.copysign(abs(sz) ** (0.45 if sz < 0 else 0.8), sz))
            ring.append(bm.verts.new((x, y_a + (y_b - y_a) * u, z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
shoes = {}
for side in "lr":
    o = mesh_obj("shoe_" + side, build_shoe, [WHITE, SOLE])
    for p in o.data.polygons:
        if p.center.z < 0.024: p.material_index = 1
    m = o.modifiers.new("sub", "SUBSURF"); m.levels = 2; m.render_levels = 2
    o.rotation_mode = "QUATERNION"; shoes[side] = o

# ---- accessoires
RY = Matrix.Rotation(math.pi / 2, 4, "Y")
bar = ball = None
if MOVE == "arrache" or MOVE not in ("boxjump", "wallball"):
    bar = cyl("bar", STEEL, 0.014, 2.2, 24); bar.data.transform(RY)
    for sgn in (-1, 1):
        acc = 0.0
        for i, (w, r, m) in enumerate([(0.065, PLATE_R, PLATE_B), (0.045, PLATE_R, PLATE_W), (0.03, 0.17, PLATE_B)]):
            p = cyl(f"plate{sgn}_{i}", m, r, w, 64, sgn * (0.82 + acc + w / 2)); p.data.transform(RY); p.parent = bar; acc += w
            p.visible_diffuse = args.get("pd", "0") == "1"; p.visible_glossy = args.get("pg", "1") == "1"
            hub = cyl(f"hub{sgn}_{i}", STEEL, 0.05, w + 0.004, 32, sgn * (0.82 + acc - w / 2)); hub.data.transform(RY); hub.parent = bar
        sl = cyl(f"sleeve{sgn}", STEEL, 0.025, 0.42, 24, sgn * 0.88); sl.data.transform(RY); sl.parent = bar
        c = cyl(f"collar{sgn}", STEEL, 0.04, 0.04, 24, sgn * 0.79); c.data.transform(RY); c.parent = bar
elif MOVE == "boxjump":
    box("plyo", BOXM, (0.75, 0.5, 0.6), (0, -0.72, 0.30), bevel=0.012)
else:
    import moves
    box("wall", WALLM, (1.2, 0.12, 4.0), (0, moves.WALL_Y - 0.06, 2.1), bevel=0.01)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.30, minor_radius=0.022, location=(0, moves.WALL_Y + 0.02, moves.TARGET_Z),
                                     rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.active_object; ring.data.materials.append(SOLE)
    box("target_band", SOLE, (1.22, 0.14, 0.04), (0, moves.WALL_Y - 0.06, moves.TARGET_Z))   # repère 3,05 m visible de profil
    bpy.ops.mesh.primitive_uv_sphere_add(radius=moves.BALL_R, segments=48, ring_count=24)
    ball = bpy.context.active_object; ball.data.materials.append(BALLM)
    for p in ball.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_torus_add(major_radius=moves.BALL_R * 0.995, minor_radius=0.011, location=(0, 0, 0))
    band = bpy.context.active_object; band.data.materials.append(SOLE); band.parent = ball
    for p in band.data.polygons: p.use_smooth = True
    ball.rotation_mode = "XYZ"

# ------------------------------------------------------------------ animation
prevq = {}
def key_pb(name, Xf, fr):
    pb = rig.pose.bones[name]; pb.matrix = Xf @ rig.data.bones[name].matrix_local
    q = pb.rotation_quaternion.copy(); pq = prevq.get(name)
    if pq is not None and pq.dot(q) < 0: q.negate(); pb.rotation_quaternion = q
    prevq[name] = q
    for dp in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(dp, frame=fr)
CURL = [math.radians(a) for a in (62, 78, 50)]
for i, s in enumerate(SOL):
    fr = i + 1; Xp, Xs, Xc, ac = s["Xp"], s["Xs"], s["Xc"], s["ac"]
    key_pb("hips", Xp, fr); key_pb("spine", Xs, fr); key_pb("chest", Xc, fr)
    if MOVE == "arrache":
        b = s["b"]; b = max(ac - math.radians(35), min(ac + math.radians(15), b))
    else:
        b = ac + s["b"]
    Xn = rigid(Xc @ N0, Matrix.Rotation((ac + b) / 2, 3, "X"), N0); key_pb("neck", Xn, fr)
    key_pb("head", rigid(Xn @ HD0, Matrix.Rotation(b, 3, "X"), HD0), fr)
    for side in "lr":
        r = REST[side]; ar = s["arms"][side]; Xcl, S = s["sh"][side]
        key_pb(f"clav_{side}", Xcl, fr)
        key_pb(f"uparm_{side}", rigid(S, Fr(ar["E"] - S, ar["hinge"]) @ Fr(r["E0"] - r["S0"], r["hinge0"]).transposed(), r["S0"]) @ TR(r["S0"]) @ Matrix.Scale(ARM_S, 4, (r["E0"] - r["S0"]).normalized()) @ TR(-r["S0"]), fr)
        key_pb(f"fore_{side}", rigid(ar["E"], Fr(ar["W"] - ar["E"], ar["hinge"]) @ Fr(r["W0"] - r["E0"], r["hinge0"]).transposed(), r["E0"]) @ TR(r["E0"]) @ Matrix.Scale(ARM_S, 4, (r["W0"] - r["E0"]).normalized()) @ TR(-r["E0"]), fr)
        Xh = ar["Xh"]; key_pb(f"hand_{side}", Xh, fr)
        Xf = Xh
        for j in range(3):
            Xf = Xf @ rot_about(r["k"][j], r["third0"], CURL[j] * s["curl"] * float(args.get("curlmul", "1"))); key_pb(f"f{j + 1}_{side}", Xf, fr)
        Hj = Xp @ r["H0"]; A = s["ft"][side]["A"]; v = A - Hj; d = min(v.length, (L1 + L2) * 0.9995); n = v.normalized()
        pole = s["ft"][side]["fwd"].copy(); pole = (pole - n * pole.dot(n)).normalized()
        aa = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - aa * aa, 0)); K = Hj + n * aa + pole * h
        hinge = pole.cross(n)
        key_pb(f"thigh_{side}", rigid(Hj, Fr(K - Hj, hinge) @ Fr(r["K0"] - r["H0"], X).transposed(), r["H0"]), fr)
        key_pb(f"shin_{side}", rigid(K, Fr(A - K, hinge) @ Fr(r["A0"] - r["K0"], X).transposed(), r["K0"]), fr)
        o = shoes[side]; M = s["ft"][side]["M"]; o.location = M.to_translation(); q = M.to_quaternion()
        pq = prevq.get(o.name)
        if pq is not None and pq.dot(q) < 0: q.negate()
        prevq[o.name] = q; o.rotation_quaternion = q
        o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_quaternion", frame=fr)
    if bar is not None: bar.location = s["B"]; bar.keyframe_insert("location", frame=fr)
    if ball is not None:
        ball.location = s["ball"]; ball.keyframe_insert("location", frame=fr)
        ball.rotation_euler = (-0.18 * max(0, i - 33) if i < 64 else -0.18 * 30, 0, 0.3); ball.keyframe_insert("rotation_euler", frame=fr)

# ------------------------------------------------------------------ lumière : spot au-dessus + contre-jours
def light(kind, name, loc, target, power, size=1.0, color=(1, 1, 1), spot=None, blend=0.5):
    l = bpy.data.lights.new(name, kind); l.energy = power; l.color = color
    if kind == "AREA": l.size = size
    if kind == "SPOT": l.spot_size = math.radians(spot); l.spot_blend = blend; l.shadow_soft_size = size
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
    if name != "key": o.visible_glossy = False   # pas de reflet des lampes dans le sol
cam_dir = Vector((-math.cos(az), -math.sin(az), 0))        # de l'athlète vers la caméra
side_dir = Vector((-cam_dir.y, cam_dir.x, 0))
ctr = Vector((0, -0.3 if MOVE in ("boxjump", "wallball") else 0, 0))
light("SPOT", "key", ctr + Vector((0, 0, 6.2)) + cam_dir * 1.1, ctr + Vector((0, 0, 0.9)), float(args.get("key","5200")), size=0.22, spot=40, blend=0.8, color=(1, 0.98, 0.95))
light("AREA", "rimL", ctr - cam_dir * 3.0 + side_dir * 2.6 + Vector((0, 0, 2.6)), ctr + Vector((0, 0, 1.2)), float(args.get("rim","380")), 1.0, (0.85, 0.9, 1.0))
light("AREA", "rimR", ctr - cam_dir * 3.0 - side_dir * 2.6 + Vector((0, 0, 2.4)), ctr + Vector((0, 0, 1.2)), float(args.get("rim","380"))*0.7, 1.0, (0.85, 0.9, 1.0))
light("AREA", "fill", ctr + cam_dir * 4.0 - side_dir * 1.5 + Vector((0, 0, 1.4)), ctr + Vector((0, 0, 1.2)), float(args.get("fill","10")), 3.0)
light("SPOT", "pool", back_dir * 6.0 + Vector((0, 0, 8.0)), back_dir * 9 + Vector((0, 0, 3.2)), float(args.get("pool","2200")), size=1.0, spot=60, blend=1.0)
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

# ------------------------------------------------------------------ caméra et rendu
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = LENS
cam = link(bpy.data.objects.new("cam", cam_d)); sc.camera = cam
tgt = Vector((0, ctr.y, TZ))
cam.location = (-DIST * math.cos(az), -DIST * math.sin(az) + ctr.y, float(args.get("cz", "0.95")))
if "tgt" in args:   # gros plan de contrôle
    tgt = Vector(map(float, args["tgt"].split(","))); cam.location = Vector(map(float, args["camloc"].split(","))); cam_d.lens = float(args.get("lens", "85"))
cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (tgt - cam.location).to_track_quat("-Z", "Y")
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 0
sc.render.use_persistent_data = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(args.get("thr","0.035"))
sc.render.use_motion_blur = BLUR > 0; sc.render.motion_blur_shutter = max(BLUR, 0.01)
sc.render.resolution_x = int(RES * 9 / 16) // 2 * 2; sc.render.resolution_y = RES; sc.render.fps = 30
sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = float(args.get("exp", "0"))
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"; sc.frame_start, sc.frame_end = 1, T
os.makedirs(os.path.dirname(OUT), exist_ok=True)
frames = range(1, T + 1) if FRAMES == "all" else [int(x) for x in FRAMES.split(",")] if "," in FRAMES or "-" not in FRAMES else range(int(FRAMES.split("-")[0]), int(FRAMES.split("-")[1]) + 1)
for f in frames:
    if args.get("skip", "1") == "1" and os.path.exists(f"{OUT}{f:04d}.png"): continue   # reprise après coupure
    t = time.time(); sc.frame_set(f, subframe=SUB); sc.render.filepath = f"{OUT}{f:04d}.png"
    bpy.ops.render.render(write_still=True); print("frame", f, round(time.time() - t, 1), "s", flush=True)
