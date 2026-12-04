"""Zone #24 : recale les modules dont la façade n'est pas sur la ligne d'alignement (2026-11-26, trouvé en vérifiant les
captures : la caméra « au milieu de la rue » tombait contre une façade). Convention des modules : façade en z = 0 (glTF,
+z = rue), immeuble vers -z ; modules.json : largeur (x), profondeur, avance (saillies devant la façade).
  - base_* (modèle de base agentic, 131 poses) : façade à z = +4,5 m -> l'immeuble avançait de 4,5 m sur le trottoir / la
    chaussée ; profondeur réelle 9,6 m (modules.json disait 5,12) ;
  - appartement_urbain : corps en x 4,3..24,7, z -22,9..-5,8 (façade 6 m en retrait, largeur annoncée 29,7 m) -> trous dans
    les rangées.
On décale les nœuds racines du GLB (translation ajoutée, maillage inchangé) et on corrige modules.json.
Sauvegardes <module>.glb.avant_recalage et modules.json.avant_recalage. Mesures : tools/zone24/glb_monde.py (transformations
complètes des nœuds).
    python tools/zone24/recaler_modules.py"""
import json, struct, shutil
from pathlib import Path
import numpy as np
M = Path('C:/dev/game/assets/zone24/modules')
RECAL = {}
for c in ('beige', 'blanc', 'ocre'):
    for s in ('', '_angle_d', '_angle_g'):
        RECAL['base_%s%s' % (c, s)] = dict(d=(0, 0, -4.5), profondeur=9.62, avance=0.4)
RECAL['appartement_urbain'] = dict(d=(-4.3, 0, 6.0), largeur=20.42, profondeur=16.9, avance=0.25)

def decaler(f, d):
    sv = f.with_name(f.name + '.avant_recalage')
    if not sv.exists(): shutil.copy2(f, sv)
    b = sv.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); reste = b[20 + n:]
    for i in J['scenes'][J.get('scene', 0)]['nodes']:
        nd = J['nodes'][i]
        if 'matrix' in nd:
            for k in range(3): nd['matrix'][12 + k] += d[k]
        else: nd['translation'] = [a + b_ for a, b_ in zip(nd.get('translation', [0, 0, 0]), d)]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    out = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + len(reste)) + struct.pack('<I', len(js)) + b'JSON' + js + reste
    f.write_bytes(out)

MJ = M / 'modules.json'; sv = MJ.with_name('modules.json.avant_recalage')
if not sv.exists(): shutil.copy2(MJ, sv)
mods = json.load(open(sv))
for nom, r in RECAL.items():
    f = M / (nom + '.glb')
    if not f.exists() or nom not in mods: print('absent', nom); continue
    decaler(f, r['d'])
    for k in ('largeur', 'profondeur', 'avance'):
        if k in r: mods[nom][k] = r[k]
    print('recalé', nom, r)
json.dump(mods, open(MJ, 'w'), indent=1)
# contrôle
import sys; sys.path.insert(0, str(Path(__file__).parent)); from glb_monde import triangles
for nom in ('base_beige', 'appartement_urbain'):
    X = triangles(M / (nom + '.glb')).reshape(-1, 3); q = np.percentile(X, [0.5, 99.5], axis=0)
    print('CONTRÔLE', nom, 'x[%.2f, %.2f] z[%.2f, %.2f]' % (q[0, 0], q[1, 0], q[0, 2], q[1, 2]), mods[nom])
