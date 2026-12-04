# Points de vue du tour des bâtiments (2026-11-12) : un par repère du manifeste (posés + traités), caméra en
# hauteur à 45° (sud-est), distance selon la taille. Écrit tour.txt : nom;cam x y z;cible x y z (cm, repère Unreal).
import json, os, re, sys
EXPORT = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\game\export_unreal'
m = json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))
def ue(x, y, z): return (x * 100, z * 100, y * 100)        # étalonnage : Unreal = 100 * (x, z, y)
lignes = []
for r in m['reperes'] + m.get('reperesTraites', []):
    b = r.get('bornes')
    if not b: continue
    nom = re.sub(r'[^A-Za-z0-9_]+', '_', os.path.splitext(os.path.basename(r.get('url') or r.get('fichier') or r.get('nom') or 'x'))[0])
    (x0, y0, z0), (x1, y1, z1) = b
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    taille = max(x1 - x0, z1 - z0, (y1 - y0) * 1.5)
    d = min(max(taille * 1.1, 25), 450)
    cam = (cx + d * 0.6, max(y1, 0) * 0.5 + d * 0.55, cz + d * 0.6)
    cible = (cx, y0 + (y1 - y0) * 0.35, cz)
    lignes.append('%s;%.0f;%.0f;%.0f;%.0f;%.0f;%.0f' % ((nom,) + ue(*cam) + ue(*cible)))
open(os.path.join(EXPORT, 'tour.txt'), 'w', encoding='utf8').write('\n'.join(lignes) + '\n')
print(len(lignes), 'points ->', os.path.join(EXPORT, 'tour.txt'))
