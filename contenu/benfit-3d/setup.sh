#!/bin/bash
# Prépare l'environnement de Claude pour les animations 3D BEN&FIT.
# À lancer depuis la racine du dépôt : bash contenu/benfit-3d/setup.sh
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
cd /home/claude
mkdir -p work fonts assets/mh scripts
cp "$SRC"/scripts/*.py scripts/

# Blender (moteur de rendu) en module Python
python3 -c "import bpy" 2>/dev/null || pip install --break-system-packages -q bpy scipy

# Détection du mouvement : MediaPipe 0.10.14 a besoin de Python 3.11
if [ ! -x mp311/bin/python ]; then
  command -v uv >/dev/null || pip install --break-system-packages -q uv
  uv venv -q -p 3.11 mp311
  uv pip install -q -p mp311/bin/python "mediapipe==0.10.14" opencv-python-headless "numpy<2" scipy \
    || uv pip install -q -p mp311/bin/python "mediapipe<0.11" opencv-python-headless "numpy<2" scipy \
    || echo "ATTENTION : MediaPipe non installé (détection du mouvement indisponible, le rendu marche quand même)."
fi

# Corps humain de base (MakeHuman, licence CC0) et police Coda
[ -f assets/mh/base.obj ] || curl -sSL -o assets/mh/base.obj \
  https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/3dobjs/base.obj
for f in Coda-Regular Coda-ExtraBold; do
  [ -f fonts/$f.ttf ] || curl -sSL -o fonts/$f.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/coda/$f.ttf
done
[ -f work/mh.json ] || python3 scripts/parse_mh.py assets/mh/base.obj work/mh.json >/dev/null

# v3 : corps d'athlète musclé (cibles MakeHuman CC0 appliquées au corps de base)
MHT=https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/targets
mkdir -p assets/mh/targets
TGT="macrodetails/universal-male-young-maxmuscle-minweight=0.55 macrodetails/universal-male-young-maxmuscle-averageweight=0.45
macrodetails/caucasian-male-young=1 torso/torso-vshape-incr=0.8 torso/torso-muscle-pectoral-incr=0.7 torso/torso-muscle-dorsi-incr=0.8
measure/measure-upperarm-circ-incr=0.5 measure/measure-thigh-circ-incr=0.35 measure/measure-calf-circ-incr=0.3
measure/measure-neck-circ-incr=0.6 measure/measure-bust-circ-incr=0.35 measure/measure-waist-circ-decr=0.4 measure/measure-shoulder-dist-incr=0.35"
for sd in l r; do TGT="$TGT armslegs/$sd-upperarm-muscle-incr=0.9 armslegs/$sd-upperarm-shoulder-muscle-incr=1 armslegs/$sd-lowerarm-muscle-incr=0.7 armslegs/$sd-upperleg-muscle-incr=0.8 armslegs/$sd-lowerleg-muscle-incr=0.7"; done
for t in $TGT; do f=${t%%=*}; mkdir -p assets/mh/targets/$(dirname $f)
  [ -f assets/mh/targets/$f.target ] || curl -sSL -o assets/mh/targets/$f.target $MHT/$f.target; done
[ -f work/mh_ath.json ] || { python3 scripts/mh_targets.py assets/mh/base.obj assets/mh/athlete.obj assets/mh/targets $TGT >/dev/null \
  && python3 scripts/parse_mh.py assets/mh/athlete.obj work/mh_ath.json >/dev/null; }
echo "Environnement prêt."
