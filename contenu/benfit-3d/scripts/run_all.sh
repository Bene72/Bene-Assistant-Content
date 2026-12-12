#!/bin/bash
# rend tous les mouvements d'haltéro (reprend là où il s'était arrêté) et monte chaque clip fini
cd /home/claude
for m in tall_snatch snatch_balance muscle_snatch hang_power_snatch muscle_clean hang_power_clean push_jerk split_jerk clean_and_jerk; do
  [ -f work/v3/out/${m}_v3.mp4 ] && continue
  python3 scripts/rig3.py move=$m res=1080 samples=16 out=work/v3/$m/f_ >> work/v3/$m.log 2>&1
  nice bash scripts/compose_test.sh work/v3/$m work/v3/out/${m}_v3.mp4 1 >> work/v3/$m.log 2>&1
done
touch work/v3/ALL_DONE
