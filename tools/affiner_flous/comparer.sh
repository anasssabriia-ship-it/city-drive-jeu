#!/bin/sh
# Planche avant/après aux conditions du jeu : avant = assets/godot/<nom> (déjà 2048), après = <dossier>/<nom> réduit à 2048.
# Usage : comparer.sh <dossier_recuit> <dossier_images> <nom.glb>...
R="$1"; D="$2"; shift 2; mkdir -p "$D" "$D/tmp"
G="$(cd "$(dirname "$0")/../.." && pwd)"; B="$G/blender-5.0.0-linux-x64/blender"
for n in "$@"; do
  a=$(python3 -c "import re,sys;print(re.sub(r'[^A-Za-z0-9_-]+','_',sys.argv[1][:-4])+'.glb')" "$n")
  cp "$R/$n" "$D/tmp/apres.glb"; python3 -I "$G/tools/shrink_glb_textures.py" "$D/tmp/apres.glb" >/dev/null
  "$B" -b --python "$G/tools/affiner_flous/rendu.py" -- "$G/assets/godot/$a" "$D/tmp/avant" >/dev/null 2>&1
  "$B" -b --python "$G/tools/affiner_flous/rendu.py" -- "$D/tmp/apres.glb" "$D/tmp/apres" >/dev/null 2>&1
  python3 - "$D" "${a%.glb}" <<'PY'
import sys
from PIL import Image, ImageDraw
d, nom = sys.argv[1:3]; s = Image.new('RGB', (1200, 1380), 'white'); dr = ImageDraw.Draw(s)
dr.text((10, 8), nom + '   AVANT (jeu, 2048)  |  APRÈS (recuit + défloutage, ramené à 2048 comme dans le jeu)', fill='black')
for i, v in enumerate(['ensemble', 'proche_a', 'proche_b']):
    for j, k in enumerate(['avant', 'apres']): s.paste(Image.open(f'{d}/tmp/{k}_{v}.png').convert('RGB').resize((600, 450)), (j * 600, 30 + i * 450))
s.save(f'{d}/{nom[:60]}.jpg', quality=88); print('planche', nom[:60])
PY
done
rm -rf "$D/tmp"
