"""Outils GLB du grand chantier (2026-11-24) : rendre dégénérés des triangles choisis (index réécrits, rien d'autre ne bouge).
    degenerer(fichier, choisir, sauvegarde='.avant_20261124')  choisir(node, W(sommets monde ou locaux), I) -> masque"""
import json, struct, shutil, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB

def degenerer(f, choisir, sauvegarde='.avant_20261124', source=None):
    f = Path(f); sv = f.with_name(f.name + sauvegarde)
    if not sv.exists(): shutil.copy2(f, sv)
    src = Path(source) if source else f
    d = bytearray(src.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8; total = 0
    for node, prim, P, ids in GLB(src).geometry((0, 0, 0)):
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        m = choisir(node, P, I)
        if m is None or not np.any(m): continue
        a = J['accessors'][prim['indices']]; v = J['bufferViews'][a['bufferView']]; off = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[a['componentType']]; sz = np.dtype(dt).itemsize
        Ix = np.frombuffer(bytes(d[off:off + a['count'] * sz]), dt).reshape(-1, 3).copy()
        kk = np.nonzero(m)[0]; Ix[kk, 1] = Ix[kk, 0]; Ix[kk, 2] = Ix[kk, 0]
        d[off:off + a['count'] * sz] = Ix.astype(dt).tobytes(); total += len(kk)
    f.write_bytes(d); return total

def abaisser(f, choisir, sauvegarde='.avant_20261124'):
    """Déplace verticalement des sommets (POSITION float32, coordonnées du tampon) : choisir(node, Praw) -> dy (m) par sommet."""
    f = Path(f); sv = f.with_name(f.name + sauvegarde)
    if not sv.exists(): shutil.copy2(f, sv)
    d = bytearray(f.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8; total = 0
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        for pr in J['meshes'][nd['mesh']]['primitives']:
            a = J['accessors'][pr['attributes']['POSITION']]
            if a['componentType'] != 5126 or a.get('normalized'): continue
            v = J['bufferViews'][a['bufferView']]; off = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 12)
            if st != 12: continue
            raw = np.frombuffer(bytes(d[off:off + a['count'] * 12]), '<f4').reshape(-1, 3).copy()
            dy = choisir(nd.get('name', ''), raw)
            if dy is None or not np.any(dy): continue
            raw[:, 1] += dy; d[off:off + a['count'] * 12] = raw.astype('<f4').tobytes(); total += int(np.count_nonzero(dy))
            a['min'] = raw.min(0).tolist(); a['max'] = raw.max(0).tolist()
    # (min / max de l'accesseur : JSON réécrit à la même taille si possible, sinon on garde l'ancien)
    js = json.dumps(J, separators=(',', ':')).encode()
    if len(js) <= n: d[20:20 + n] = js + b' ' * (n - len(js))
    f.write_bytes(d); return total
