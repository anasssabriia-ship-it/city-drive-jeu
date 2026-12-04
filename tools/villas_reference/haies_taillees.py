"""Clôtures des villas comme la planche de référence (villa côtière) : murets sable à piliers surmontés d'une haie TAILLÉE.
Sur C:/dev/Casa/Donnees/instances.bin (sauvegarde *.bak-20261120-haies) :
  - verdure touffue posée sur les murets (SM_ClotureJardin_Couronne au-dessus de 1 m) -> SM_ClotureJardin_HaieTaillee,
    même place / orientation / longueur, hauteur 1,6-2,0 ;
  - retombées de lierre sur la face rue (SM_ClotureJardin_Retombee) et bande de briques (SM_ClotureJardin_MurBrique) retirées.
Appelé aussi en fin de tools/villas_zones_vides/installer.py.
    python tools/villas_reference/haies_taillees.py"""
from pathlib import Path
import struct, shutil, collections
import numpy as np
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin')
RETIRES = {'SM_ClotureJardin_Retombee', 'SM_ClotureJardin_MurBrique', 'SM_ClotureJardin_FleursRetombee', 'SM_ClotureJardin_FleursRetombeeRose'}

def lire(b):
    n = struct.unpack_from('<I', b, 8)[0]; o = 12; out = []
    for _ in range(n):
        noms = []
        for _ in range(2): l = struct.unpack_from('<H', b, o)[0]; o += 2; noms.append(b[o:o + l].decode()); o += l
        c = struct.unpack_from('<I', b, o)[0]; o += 4; out.append((noms, np.frombuffer(b, '<f4', c * 12, o).reshape(c, 12).copy())); o += c * 48
    assert o == len(b); return b[:12], out

def appliquer(chemin=BIN):
    sv = chemin.with_name(chemin.name + '.bak-20261120-haies')
    if not sv.exists(): shutil.copy2(chemin, sv)
    tete, groupes = lire(chemin.read_bytes()); st = collections.Counter(); nouveaux = collections.defaultdict(list)
    rng = np.random.default_rng(1120); garde = []
    for noms, m in groupes:
        if noms[0] in RETIRES: st['retire ' + noms[0]] += len(m); continue
        if noms[0] == 'SM_ClotureJardin_Couronne':
            haut = m[:, 11] > 100
            if haut.any():
                h = m[haut].copy()
                sx = np.hypot(h[:, 0], h[:, 1]) / 1.15; yaw = np.arctan2(h[:, 1], h[:, 0])
                L = sx * 2.2 / 1.08 / 2 * 1.04; c, s = np.cos(yaw), np.sin(yaw)
                H = np.zeros_like(h)
                H[:, 0] = L * c; H[:, 1] = L * s; H[:, 3] = -1.15 * s; H[:, 4] = 1.15 * c; H[:, 8] = rng.uniform(1.6, 2.0, len(h))
                H[:, 9:11] = h[:, 9:11]; H[:, 11] = h[:, 11] - 40
                nouveaux[('SM_ClotureJardin_HaieTaillee', noms[1])].append(H); st['couronne -> haie taillée'] += len(h)
                m = m[~haut]
            if not len(m): continue
        garde.append((noms, m))
    for (nm, so), l in nouveaux.items():
        a = np.concatenate(l); exist = [g for g in garde if g[0] == [nm, so]]
        if exist: i = garde.index(exist[0]); garde[i] = (garde[i][0], np.concatenate([garde[i][1], a]))
        else: garde.append(([nm, so], a))
    out = bytearray(tete); struct.pack_into('<I', out, 8, len(garde))
    for noms, m in garde:
        for t in noms: b = t.encode(); out += struct.pack('<H', len(b)) + b
        out += struct.pack('<I', len(m)) + m.astype('<f4').tobytes()
    chemin.write_bytes(out); print('haies taillées :', dict(st)); return st

if __name__ == '__main__': appliquer()
