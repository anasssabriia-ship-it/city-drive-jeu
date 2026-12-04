#!/bin/bash
# Attend que Malwarebytes (mbdaemon) soit calme : moins de SEUIL % d'un cœur sur 5 relevés de 30 s d'affilée.
#   tools/diagnostics/attendre_calme.sh [seuil=10] [délai max en s=7200]
SEUIL=${1:-10}; MAX=${2:-7200}
pid=$(pgrep -x mbdaemon | head -1)
[ -z "$pid" ] && { echo "mbdaemon absent"; exit 0; }
hz=$(getconf CLK_TCK); calme=0; debut=$(date +%s)
ticks() { awk '{print $14+$15}' /proc/$pid/stat; }
prev=$(ticks)
while :; do
  sleep 30
  cur=$(ticks); pct=$(( (cur - prev) * 100 / (30 * hz) )); prev=$cur
  echo "$(date +%H:%M:%S) mbdaemon ${pct}%"
  if [ "$pct" -lt "$SEUIL" ]; then calme=$((calme + 1)); else calme=0; fi
  [ $calme -ge 5 ] && { echo "calme"; exit 0; }
  [ $(( $(date +%s) - debut )) -gt "$MAX" ] && { echo "toujours occupé après ${MAX}s"; exit 1; }
done
