"""Enceinte #25..#28 : repères du manifeste (matrices glTF, convention des autres repères : P_monde = P_local @ M[:3,:3] + M[3,:3]).
  enceinte.glb (déjà au monde) ; station_shell.glb tournée de 90° (auvent / pompes vers le boulevard à l'est, boutique contre
  le mur), dans #27 à 0,5 m du mur ; salle_sport.glb au centre de #25 (long côté nord-sud, fresques vers l'est et l'ouest) ;
  chateau_eau.glb au point #28. Anciennes entrées de ces fichiers retirées d'abord. -> placements.json + manifeste.
    python tools/enceinte_25_28/placer.py"""
import json, shutil
from pathlib import Path
J = Path('C:/dev/game'); F = J / 'export_unreal/manifeste.json'
A = {a['num']: a for a in json.load(open(J / 'comparaisons/annotations_carte_20261125.json', encoding='utf8'))}
def rect(k):
    (x0, y0), (x1, y1) = A[k]['points']; return min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
Y0 = 0.0
x0, x1, y0, y1 = rect(27)
st = dict(url='assets/station_shell/station_shell.glb', matrice=[0, 0, -1, 0, 0, 1, 0, 0, 1, 0, 0, 0, x0 + 0.5 + 16.3, Y0, (y0 + y1) / 2, 1])
x0, x1, y0, y1 = rect(25)
gy = dict(url='assets/salle_sport/salle_sport.glb', matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, (x0 + x1) / 2, Y0, (y0 + y1) / 2, 1])
pts = A[28]['points']; tx = sum(p[0] for p in pts) / len(pts); tz = sum(p[1] for p in pts) / len(pts)
to = dict(url='assets/chateau_eau/chateau_eau.glb', matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, tx, Y0, tz, 1])
en = dict(url='assets/enceinte_25_28/enceinte.glb', matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
E = [en, st, gy, to]
B = {'assets/enceinte_25_28/enceinte.glb': ((-617, -0.1, 318), (-565, 5.1, 393)), 'assets/station_shell/station_shell.glb': ((-594, 0, 318), (-565, 8, 393)),
     'assets/salle_sport/salle_sport.glb': ((-617, 0, 392), (-562, 15, 442)), 'assets/chateau_eau/chateau_eau.glb': ((tx - 4, 0, tz - 4), (tx + 4, 10, tz + 4))}
for e in E: e['bornes'] = [list(B[e['url']][0]), list(B[e['url']][1])]
sv = F.with_name(F.name + '.avant_enceinte25')
if not sv.exists(): shutil.copy2(F, sv)
man = json.loads(F.read_text()); urls = {e['url'] for e in E}
man['reperes'] = [r for r in man['reperes'] if r['url'] not in urls] + E
F.write_text(json.dumps(man)); json.dump(E, open(J / 'assets/enceinte_25_28/placements.json', 'w'), indent=1)
(J / 'tools/enceinte_25_28/urls.txt').write_text(','.join(e['url'] for e in E))
print('ENCEINTE : %d repères ; château d eau en (%.1f, %.1f)' % (len(E), tx, tz))
