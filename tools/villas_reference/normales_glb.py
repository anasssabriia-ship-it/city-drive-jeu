"""« Reset Hard Normals » (tuto Pitchfork Academy) sur les GLB sources des plantes des clôtures de villas : chaque sommet
reçoit la moyenne des normales des sommets à la même position QUI REGARDENT DU MÊME CÔTÉ (produit scalaire > 0), pour ne
pas annuler les feuilles à double face. Géométrie, UV et nombre de sommets inchangés (seul l'accessoire NORMAL est réécrit).
Palmier / pin : seulement le tronc (matériaux *tronc* / *ecorce*). Originaux : tools/villas_reference/sauvegarde_normales/.
    python tools/villas_reference/normales_glb.py   puis réimport : tools/clotures_villas/importer_unreal.py (CASA_SEULS)"""
from pathlib import Path
import json, struct, shutil, collections
import numpy as np
M = Path(r'C:\dev\game\tools\clotures_villas\modeles'); SV = Path(r'C:\dev\game\tools\villas_reference\sauvegarde_normales'); SV.mkdir(exist_ok=True)
FICHIERS = {'CrotonA': None, 'CrotonB': None, 'CrotonC': None, 'Agave': None, 'BuissonDore': None,
            'PalmierCanaries': ('tronc',), 'PinNorfolk': ('tronc', 'ecorce')}
for nom, seuls in FICHIERS.items():
    f = M / (nom + '.glb'); s = SV / f.name
    if not s.exists(): shutil.copy2(f, s)
    b = bytearray(s.read_bytes()); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = 20 + n + 8
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = B + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        assert a['componentType'] == 5126 and v.get('byteStride', 12) == 12, (nom, a); return o, a['count']
    prims = []
    for me in j['meshes']:
        for p in me['primitives']:
            mat = j['materials'][p['material']]['name'].lower() if 'material' in p else ''
            if seuls and not any(k in mat for k in seuls): continue
            if 'NORMAL' not in p['attributes']: continue
            op, c = acc(p['attributes']['POSITION']); on, _ = acc(p['attributes']['NORMAL'])
            prims.append((op, on, c))
    if not prims: print(nom, 'rien'); continue
    P = np.concatenate([np.frombuffer(b, '<f4', c * 3, op).reshape(c, 3) for op, on, c in prims])
    N = np.concatenate([np.frombuffer(b, '<f4', c * 3, on).reshape(c, 3) for op, on, c in prims]).astype(np.float64)
    cle = np.round(P / 1e-4).astype(np.int64); _, grp = np.unique(cle, axis=0, return_inverse=True); grp = grp.ravel()
    ordre = np.argsort(grp); g = grp[ordre]; debut = np.r_[0, np.flatnonzero(np.diff(g)) + 1, len(g)]
    nouv = N.copy(); fusion = 0
    for a, z in zip(debut[:-1], debut[1:]):
        if z - a < 2: continue
        idx = ordre[a:z]; n_ = N[idx]; d = n_ @ n_.T
        nouv[idx] = (d > 0) @ n_; fusion += z - a
    nouv /= np.linalg.norm(nouv, axis=1, keepdims=True) + 1e-12
    if not seuls:                       # buissons : normales en partie radiales (ombrage doux de touffe, sans facettes)
        lo, hi = P.min(0), P.max(0); c0 = (lo + hi) / 2; c0[1] = lo[1] + (hi[1] - lo[1]) * .35
        r = P - c0; r /= np.linalg.norm(r, axis=1, keepdims=True) + 1e-9
        w = .45 if nom == 'Agave' else .65
        nouv = w * r + (1 - w) * nouv * np.sign((nouv * r).sum(1, keepdims=True) + 1e-6)
        nouv /= np.linalg.norm(nouv, axis=1, keepdims=True) + 1e-12
    k = 0
    for op, on, c in prims:
        b[on:on + c * 12] = nouv[k:k + c].astype('<f4').tobytes(); k += c
    f.write_bytes(bytes(b)); print(nom, len(P), 'sommets,', fusion, 'lissés')
