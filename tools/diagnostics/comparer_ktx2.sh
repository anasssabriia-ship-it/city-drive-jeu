#!/bin/bash
# Trajets en alternance avec / sans textures KTX2 (index retiré le temps du trajet), CPU de Malwarebytes noté
# pour chacun (un trajet perturbé se voit). Résultats : render-backups/trajet_valanfa_20261102/ab_*.
#   tools/diagnostics/comparer_ktx2.sh [nombre de paires=2]
cd "$(dirname "$0")/../.." || exit 1
export PATH=$HOME/.local/node/bin:$PATH
N=${1:-2}; pid=$(pgrep -x mbdaemon | head -1); hz=$(getconf CLK_TCK)
ticks() { [ -n "$pid" ] && awk '{print $14+$15}' /proc/$pid/stat || echo 0; }
restore() { [ -f assets/ktx2_index.json.off ] && mv assets/ktx2_index.json.off assets/ktx2_index.json; }
trap restore EXIT
for i in $(seq 1 "$N"); do
  for mode in ktx2 jpeg; do
    [ $mode = jpeg ] && mv assets/ktx2_index.json assets/ktx2_index.json.off
    t0=$(ticks); s0=$(date +%s)
    ROUTE_STYLE=gta4 timeout 1500 node tools/diagnostics/drive_route.mjs ab_${mode}_$i > render-backups/ab_${mode}_${i}.log 2>&1
    t1=$(ticks); s1=$(date +%s)
    restore
    echo "ab_${mode}_$i : $(tail -1 render-backups/ab_${mode}_${i}.log | cut -c1-90) | mbdaemon moyen $(( (t1 - t0) * 100 / ((s1 - s0) * hz) ))%"
  done
done
