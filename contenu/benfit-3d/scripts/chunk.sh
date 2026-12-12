#!/bin/bash
# rend les 17 prochaines images manquantes (un mouvement à la fois), monte le clip quand il est complet
cd /home/claude
N=${1:-17}
for m in tall_snatch snatch_balance muscle_snatch hang_power_snatch muscle_clean hang_power_clean push_jerk split_jerk clean_and_jerk; do
  [ -f work/v3/out/${m}_v3.mp4 ] && continue
  T=$(python3 -c "import sys;sys.path.insert(0,'scripts');import haltero;print(len(haltero.MOVES['$m']()))")
  MISS=$(python3 -c "import os;print(','.join([str(f) for f in range(1,$T+1) if not os.path.exists('work/v3/$m/f_%04d.png'%f)][:$N]))")
  if [ -n "$MISS" ]; then python3 scripts/rig3.py move=$m res=1080 samples=16 frames=$MISS out=work/v3/$m/f_ >> work/v3/$m.log 2>&1; fi
  LEFT=$(python3 -c "import os;print(sum(not os.path.exists('work/v3/$m/f_%04d.png'%f) for f in range(1,$T+1)))")
  [ "$LEFT" = "0" ] && nice bash scripts/compose_test.sh work/v3/$m work/v3/out/${m}_v3.mp4 1 >> work/v3/$m.log 2>&1
  echo "$m reste $LEFT"; exit 0
done
echo ALL_DONE
