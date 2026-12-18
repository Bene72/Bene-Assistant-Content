#!/usr/bin/env bash
# Lance tous les tests de l'agent avec leurs faux serveurs (aucune vraie clé, aucun vrai service).
# Usage : bash tests/run_all.sh   (depuis agent-telegram/, avec les dépendances de requirements.txt)
cd "$(dirname "$0")"
python3 fake_ha.py >/dev/null 2>&1 & H=$!
python3 fake_box.py >/dev/null 2>&1 & B=$!
python3 fake_supa3.py >/dev/null 2>&1 & S=$!
sleep 2
ok=0; ko=0
run() { if timeout 120 python3 "$@" >/tmp/agent-test.log 2>&1; then echo "OK   $1"; ok=$((ok+1)); else echo "ÉCHEC $1 (voir /tmp/agent-test.log)"; ko=$((ko+1)); cat /tmp/agent-test.log | tail -5; fi; }
for t in sim.py sec_test.py voice_test.py jarvis_voice_test.py jarvis_home_test.py jarvis_mail_test.py \
         bourse_test.py chronique_test.py session_test.py box_test.py creation_test.py edit_test.py box_edit_test.py; do run "$t"; done
run cycle_test.py 8770
kill $H $B $S 2>/dev/null
echo "$ok OK, $ko échec(s)"; [ "$ko" -eq 0 ]
