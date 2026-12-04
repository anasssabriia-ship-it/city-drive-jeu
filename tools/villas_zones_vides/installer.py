"""Après combler.py + amenager.py + recaler_portails.py + adapter_claude.py + import Unreal des jardins :
écrit villas_cotieres_implantation.json (cellules hors zones de Codex + nouvelles cellules) et fusionne les instances
avec fusionner_claude.py de Codex (garde mes modifications hors zones). Copie dans C:\\dev\\Casa\\Donnees.
    python tools/villas_zones_vides/installer.py"""
from pathlib import Path
import json, shutil, subprocess, sys
R = Path(r'C:\dev\game\resultats_codex\villas_zones_rouges_20261119'); D = Path(r'C:\dev\Casa\Donnees')
assert json.loads((R / 'integration_complement.json').read_text())['passed'], 'import Unreal des jardins incomplet'
doc = json.loads((R / 'base_villas_nettoyee.json').read_text()); add = json.loads((R / 'nouvelles_cellules.json').read_text())
doc['cells'] = [c for c in doc['cells'] if not c['key'].startswith('ZonesRouges_')] + add
import pickle                                                                   # orientations après recaler_portails.py
cap = {(round(v['center_game_m'][0], 3), round(v['center_game_m'][1], 3)): v['yaw_degrees'] for v in pickle.loads((R / 'plan_parcelles.pkl').read_bytes())['placed']}
for c in add:
    for h in c['houses']: h[4] = cap.get((round(h[1] / 100, 3), round(h[2] / 100, 3)), h[4])
for c in add: assert Path(r'C:\dev\Casa\Content' + c['garden_mesh'].removeprefix('/Game').replace('/', '\\') + '.uasset').exists(), c['garden_mesh']
t = json.dumps(doc, separators=(',', ':')); (R / 'villas_cotieres_implantation.json').write_text(t); (D / 'villas_cotieres_implantation.json').write_text(t)
print('maisons', sum(len(c['houses']) for c in doc['cells']), 'dont zones', sum(len(c['houses']) for c in add), flush=True)
subprocess.run([sys.executable, str(R / 'fusionner_claude.py')], check=True, cwd=R)

# Constructions remises (constructions.py) : on remet les instances d'origine de la ville sous leur emprise
# (arbres, lampadaires, bancs...) et on retire toute instance de villa qui y tomberait.
import struct, numpy as np, shapely, hashlib
sys.path.insert(0, str(Path(__file__).parent)); from constructions import emprise
fp = emprise(); shapely.prepare(fp)
def lire(b):
    n = struct.unpack_from('<I', b, 8)[0]; o = 12; out = []
    for _ in range(n):
        names = []
        for k in range(2): l = struct.unpack_from('<H', b, o)[0]; o += 2; names.append(b[o:o + l].decode()); o += l
        c = struct.unpack_from('<I', b, o)[0]; o += 4; out.append((names, np.frombuffer(b, '<f4', c * 12, o).reshape(c, 12).copy())); o += c * 48
    assert o == len(b); return b[:12], out
orig = {tuple(nm): a for nm, a in lire((R / 'sauvegarde/donnees/instances.bin').read_bytes())[1]}
tete, groupes = lire((D / 'instances.bin').read_bytes()); out = bytearray(tete); remis = retires = 0
NOUVEAUX = {'kit_zones_rouges', 'tree_zones_rouges', 'median_cloture_jardin', 'median_agave_jardin'}
for nm, a in groupes:
    dedans = shapely.contains_xy(fp, a[:, 9] / 100, a[:, 10] / 100)
    if nm[1] in NOUVEAUX and tuple(nm) not in orig: retires += int(dedans.sum()); a = a[~dedans]
    elif tuple(nm) in orig:
        o = orig[tuple(nm)]; o = o[shapely.contains_xy(fp, o[:, 9] / 100, o[:, 10] / 100)]
        a = np.concatenate([a[~dedans], o]); remis += len(o) - int(dedans.sum())
    for t in nm: b = t.encode(); out += struct.pack('<H', len(b)) + b
    out += struct.pack('<I', len(a)) + a.astype('<f4').tobytes()
(D / 'instances.bin').write_bytes(out); (R / 'instances.bin').write_bytes(out)
print('constructions remises : instances d origine remises', remis, 'instances de villas retirees', retires, hashlib.sha256(out).hexdigest()[:12], flush=True)

# (2026-11-20) plus de toits de tuiles (tools/villas_reference/sans_tuiles.py)
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); import sans_tuiles; sans_tuiles.appliquer(D / 'villas_cotieres_implantation.json')
import haies_taillees; haies_taillees.appliquer(D / 'instances.bin'); shutil.copy2(D / 'instances.bin', R / 'instances.bin')
import jardins_zones; jardins_zones.appliquer(D / 'instances.bin'); shutil.copy2(D / 'instances.bin', R / 'instances.bin')
import murs_hauts; murs_hauts.appliquer(D / 'instances.bin', nouvelle_base=True); shutil.copy2(D / 'instances.bin', R / 'instances.bin')
