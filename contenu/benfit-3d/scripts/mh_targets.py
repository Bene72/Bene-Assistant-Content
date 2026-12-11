"""Applique des cibles MakeHuman (CC0) au corps de base -> athlète musclé.
Usage : python3 mh_targets.py base.obj sortie.obj dossier_targets cible1=poids cible2=poids ..."""
import sys, os
src, out, tdir = sys.argv[1:4]
W = [(a.split("=")[0], float(a.split("=")[1])) for a in sys.argv[4:]]
lines = open(src).read().split("\n")
vidx = [i for i, l in enumerate(lines) if l.startswith("v ")]
V = [list(map(float, lines[i].split()[1:4])) for i in vidx]
for name, w in W:
    p = os.path.join(tdir, name if name.endswith(".target") else name + ".target")
    n = 0
    for l in open(p):
        if not l.strip() or l[0] == "#": continue
        k, dx, dy, dz = l.split()[:4]; k = int(k)
        V[k][0] += w * float(dx); V[k][1] += w * float(dy); V[k][2] += w * float(dz); n += 1
    print(name, w, n, "sommets")
for j, i in enumerate(vidx): lines[i] = "v %.6f %.6f %.6f" % tuple(V[j])
open(out, "w").write("\n".join(lines))
