"""Backup current assets/marquages_arrondis/m_*.glb and remove old triangles strictly inside
gemini_results/lignes_routes/zone_marquage.json (preserving 100% of ilots_ville & coastal markings!).
Also copies marquages_quartiers_modifies.glb to assets/marquages_gemini/."""
import json, struct, shutil
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import shape

ROOT = Path(r'C:\dev\game')
MA = ROOT / 'assets/marquages_arrondis'
DST_DIR = ROOT / 'assets/marquages_gemini'
DST_DIR.mkdir(parents=True, exist_ok=True)

# 1. Copy candidate GLB to assets/marquages_gemini/marquages_quartiers_modifies.glb
src_glb = ROOT / 'gemini_results/lignes_routes/marquages_quartiers_modifies.glb'
dst_glb = DST_DIR / 'marquages_quartiers_modifies.glb'
shutil.copy2(src_glb, dst_glb)
print(f"Copied new markings GLB -> {dst_glb} ({dst_glb.stat().st_size/1024:.1f} KB)")

# 2. Load exact target zone polygon
Z = shape(json.loads((ROOT / 'gemini_results/lignes_routes/zone_marquage.json').read_text(encoding='utf8')))
shapely.prepare(Z)

def lire(f):
    d = Path(f).read_bytes()
    n = struct.unpack('<I', d[12:16])[0]
    J = json.loads(d[20:20 + n])
    B0 = 20 + n + 8
    out = []
    def acc(i, dt, k):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
        o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(d[o:o + a['count'] * k * np.dtype(dt).itemsize], dt).reshape(-1, k)
    for nd in J.get('nodes', []):
        if 'mesh' not in nd: continue
        t_off = np.array(nd.get('translation', [0, 0, 0]), dtype=np.float32)
        for p in J['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION'], '<f4', 3).astype(np.float32) + t_off
            ia = J['accessors'][p['indices']]
            I = acc(p['indices'], '<u2' if ia['componentType'] == 5123 else '<u4', 1).reshape(-1, 3).astype(np.uint32)
            out.append((nd.get('name', ''), P, I))
    return out

def ecrire(path, morceaux):
    V, I, o = [], [], 0
    for P, T in morceaux:
        V.append(P); I.append(T + o); o += len(P)
    V = np.concatenate(V).astype(np.float32)
    I = np.concatenate(I).astype(np.uint32)
    N = np.tile(np.array([0, 1, 0], np.float32), (len(V), 1))
    bv = V.tobytes() + N.tobytes() + I.tobytes()
    bv += b'\0' * (-len(bv) % 4)
    J = {
        'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
        'nodes': [{'name': 'marquages_lisses', 'mesh': 0}],
        'materials': [{'name': 'M_r8jhh8', 'pbrMetallicRoughness': {'baseColorFactor': [0.87, 0.87, 0.82, 1], 'metallicFactor': 0, 'roughnessFactor': 0.7}}],
        'meshes': [{'name': 'marquages_lisses', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1}, 'indices': 2, 'material': 0}]}],
        'buffers': [{'byteLength': len(bv)}],
        'bufferViews': [
            {'buffer': 0, 'byteOffset': 0, 'byteLength': V.nbytes, 'target': 34962},
            {'buffer': 0, 'byteOffset': V.nbytes, 'byteLength': N.nbytes, 'target': 34962},
            {'buffer': 0, 'byteOffset': V.nbytes + N.nbytes, 'byteLength': I.nbytes, 'target': 34963},
        ],
        'accessors': [
            {'bufferView': 0, 'componentType': 5126, 'count': len(V), 'type': 'VEC3', 'min': V.min(0).tolist(), 'max': V.max(0).tolist()},
            {'bufferView': 1, 'componentType': 5126, 'count': len(N), 'type': 'VEC3'},
            {'bufferView': 2, 'componentType': 5125, 'count': I.size, 'type': 'SCALAR'},
        ]
    }
    js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bv)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bv), 0x004E4942) + bv
    Path(path).write_bytes(out)

modified_urls = ['assets/marquages_gemini/marquages_quartiers_modifies.glb']
for f in sorted(MA.glob('m_*.glb')):
    if '.avant' in f.name: continue
    bak = Path(str(f) + '.avant_gemini_lignes_20261128')
    src = bak if bak.exists() else f
    morceaux, retires, total = [], 0, 0
    for nom, P, I in lire(src):
        total += len(I)
        c = P[I].mean(axis=1)
        dedans = shapely.contains_xy(Z, c[:, 0], c[:, 2])
        r = int(dedans.sum())
        retires += r
        I2 = I[~dedans]
        if len(I2):
            u, inv = np.unique(I2, return_inverse=True)
            morceaux.append((P[u], inv.reshape(-1, 3).astype(np.uint32)))
    if retires > 0:
        if not bak.exists():
            shutil.copy2(f, bak)
        if morceaux:
            ecrire(f, morceaux)
            print(f"Trimmed {f.name}: removed {retires}/{total} old tris inside zone (kept {total-retires})")
        else:
            print(f"WARNING: {f.name} had ALL {retires} tris inside zone — writing tiny empty placeholder or keeping 0")
            # Keep a tiny degenerate triangle far underground so Unreal asset stays valid
            P0 = np.array([[0, -50, 0], [0.01, -50, 0], [0, -50, 0.01]], dtype=np.float32)
            I0 = np.array([[0, 1, 2]], dtype=np.uint32)
            ecrire(f, [(P0, I0)])
        modified_urls.append(f"assets/marquages_arrondis/{f.name}")

(ROOT / 'gemini_results/lignes_routes/urls_import.txt').write_text(','.join(modified_urls), encoding='utf8')
print("URLS to import:", ','.join(modified_urls))
