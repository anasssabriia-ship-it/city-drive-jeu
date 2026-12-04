"""Ancien marquage retiré sur les chaussées du boulevard de la promenade (zone_marquage.json), 2026-11-21 :
  - couches assets/marquages_arrondis/m_*.glb (coordonnées du monde) : triangles dont le centre tombe dans la zone retirés
    (originaux sauvegardés dans tools/promenade_hassan2/sauvegarde_marquages/) ;
  - tile_-1_0 (son marquage venait de la tuile, non masquée) : ses triangles de marquage hors zone recopiés dans
    assets/marquages_arrondis/m_prom_-1_0.glb et la tuile ajoutée à tuiles.json (masquée par tools/unreal/marquages_lisses.py).
Rejouable (repart des sauvegardes).    python tools/promenade_hassan2/retirer_marquage.py"""
from pathlib import Path
import json, struct, shutil, sys
import numpy as np, shapely
from shapely.geometry import shape
ICI = Path(__file__).resolve().parent; MA = Path(r'C:\dev\game\assets\marquages_arrondis'); SV = ICI / 'sauvegarde_marquages'
# (écrivain GLB copié de tools/marquages_lisses/extraire.py : l'importer relance tout ce script)
def ecrire(path, morceaux):
    V = []; I = []; o = 0
    for P, T in morceaux: V.append(P); I.append(T + o); o += len(P)
    V = np.concatenate(V).astype(np.float32); I = np.concatenate(I).astype(np.uint32)
    N = np.tile(np.array([0, 1, 0], np.float32), (len(V), 1))
    bv = V.tobytes() + N.tobytes() + I.tobytes(); bv += b'\0' * (-len(bv) % 4)
    J = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'marquages_lisses', 'mesh': 0}],
         'materials': [{'name': 'M_r8jhh8', 'pbrMetallicRoughness': {'baseColorFactor': [.87, .87, .82, 1], 'metallicFactor': 0, 'roughnessFactor': .7}}],
         'meshes': [{'name': 'marquages_lisses', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1}, 'indices': 2, 'material': 0}]}],
         'buffers': [{'byteLength': len(bv)}],
         'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': V.nbytes, 'target': 34962}, {'buffer': 0, 'byteOffset': V.nbytes, 'byteLength': N.nbytes, 'target': 34962},
                         {'buffer': 0, 'byteOffset': V.nbytes + N.nbytes, 'byteLength': I.nbytes, 'target': 34963}],
         'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(V), 'type': 'VEC3', 'min': V.min(0).tolist(), 'max': V.max(0).tolist()},
                       {'bufferView': 1, 'componentType': 5126, 'count': len(N), 'type': 'VEC3'},
                       {'bufferView': 2, 'componentType': 5125, 'count': I.size, 'type': 'SCALAR'}]}
    js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bv)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bv), 0x004E4942) + bv
    open(path, 'wb').write(out)
# (2026-11-21) zones : promenade Hassan II + routes d'El Hank (tools/el_hank/zone_marquage.json), traitées ensemble
ZONES = [ICI / 'zone_marquage.json', Path('C:/dev/game/tools/el_hank/zone_marquage.json'), Path('C:/dev/game/tools/anfa_cote/zone_marquage.json')] + sorted(Path('C:/dev/game/tools/anfa_routes').glob('*/zone_marquage.json')) + [Path('C:/dev/game/tools/corniche_ouest/zone_marquage.json')]   # (2026-11-24 corniche ouest)   # (2026-11-23 secteurs A, B, C)
Z = shapely.union_all([shape(json.loads(z.read_text())) for z in ZONES if z.exists()]); shapely.prepare(Z)

def lire(f):
    d = Path(f).read_bytes(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8; out = []
    def acc(i, dt, k):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(d[o:o + a['count'] * k * np.dtype(dt).itemsize], dt).reshape(-1, k)
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        for p in J['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION'], '<f4', 3).astype(np.float32)
            ia = J['accessors'][p['indices']]; I = acc(p['indices'], '<u2' if ia['componentType'] == 5123 else '<u4', 1).reshape(-1, 3).astype(np.uint32)
            out.append((nd.get('name', ''), P, I))
    return out

def garder(P, I):
    c = P[I].mean(1); dedans = shapely.contains_xy(Z, c[:, 0], c[:, 2]); I2 = I[~dedans]
    u, inv = np.unique(I2, return_inverse=True); return P[u], inv.reshape(-1, 3).astype(np.uint32), int(dedans.sum())

SV.mkdir(exist_ok=True); stats = {}
for f in sorted(MA.glob('m_*.glb')):
    if f.name.startswith('m_prom'): continue
    s = SV / f.name
    if not s.exists(): shutil.copy2(f, s)
    morceaux, retires = [], 0
    for nom, P, I in lire(s):
        P2, I2, r = garder(P, I); retires += r
        if len(I2): morceaux.append((P2, I2))
    if retires: ecrire(str(f), morceaux); stats[f.name] = retires
# tuiles non masquées touchées par la zone (tile_-1_0 pour la promenade, d'autres à El Hank) : leur marquage hors zone
# -> couche m_prom_<tuile>.glb, et la tuile masquée (sommets du marquage des tuiles déjà en coordonnées du monde)
man = json.loads(Path(r'C:\dev\game\export_unreal\manifeste.json').read_text())
T0 = json.loads(((SV / 'tuiles.json') if (SV / 'tuiles.json').exists() else (MA / 'tuiles.json')).read_text())
nouvelles = []
for t_ in man['tuiles']:
    nom_t = Path(t_['fichier']).stem; b = t_['bornes']
    if nom_t in T0['tuiles'] or not Z.intersects(shapely.box(b[0], b[2], b[1], b[3])): continue
    morceaux, retires = [], 0
    for nom, P, I in lire(Path(r'C:\dev\game\export_unreal') / t_['fichier']):
        if not nom.startswith('markings'): continue
        P2, I2, r = garder(P, I); retires += r
        if len(I2): morceaux.append((P2, I2))
    if not retires: continue
    if morceaux: ecrire(str(MA / ('m_prom_%s.glb' % nom_t.replace('tile_', ''))), morceaux)
    stats[nom_t + ' (retirés)'] = retires; nouvelles.append(nom_t)
T = json.loads(json.dumps(T0))
if not (SV / 'tuiles.json').exists(): shutil.copy2(MA / 'tuiles.json', SV / 'tuiles.json')
for nom_t in nouvelles:
    T['tuiles'].append(nom_t); g_ = 'assets/marquages_arrondis/m_prom_%s.glb' % nom_t.replace('tile_', '')
    if (MA / Path(g_).name).exists(): T['glb'].append(g_)
(MA / 'tuiles.json').write_text(json.dumps(T))
print('triangles de marquage retirés :', stats)

