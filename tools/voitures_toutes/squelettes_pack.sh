#!/bin/sh
# (2026-11-30) squelette + portière des voitures du pack de la circulation qui n'avaient pas de fiche
B="/c/Program Files/Blender Foundation/Blender 5.0/blender.exe"
cd /c/dev/game
for n in car_lite bmw_m8 mercedes_a45 honda_civic ford_fusion mercedes_cls55 lada_jigouli alfa_romeo_sz; do
  if [ "$n" = car_lite ]; then f=assets/car_lite.glb; else f=assets/traffic_pack/$n.glb; fi
  echo "== $n"
  "$B" -b -P tools/unreal/voiture_squelette.py -- "$f" export_unreal/voitures/$n.glb --porte --porte-plans 2>&1 | grep -i "portière\|squelette ->\|error\|Traceback" 
done
echo FINI
