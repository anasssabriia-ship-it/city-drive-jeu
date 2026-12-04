"""Quels maillages ont des triangles dans une zone ? tuiles de la carte, repères traités et repères posés (assets/...).
    python tools/grand_chantier/sonde.py 13 14     (numéros d'annotations, zone = tracé + 3 m)"""
import json, sys, glob
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
EX = Path('C:/dev/game/export_unreal'); J = Path('C:/dev/game')
A = json.loads((J / 'comparaisons/grand_chantier_20261124/annotations.json').read_text(encoding='utf8'))['annotations']
def zone(k, marge=3):
    a = A[str(k)]; p = a['pts']
    if a['type'] == 'rect': return shapely.box(p[0][0], p[0][1], p[1][0], p[1][1]).buffer(marge)
    if a['type'] in ('poly', 'line_fermee') and len(p) > 2: return Polygon(p).buffer(0).buffer(marge)
    return LineString(p).buffer(marge) if len(p) > 1 else shapely.Point(p[0]).buffer(marge)
def sonder(Z, extra_glbs=()):
    man = json.loads((EX / 'manifeste.json').read_text()); b = Z.bounds; res = []
    cand = [(EX / t['fichier'], t['origine']) for t in man['tuiles'] if shapely.box(t['bornes'][0], t['bornes'][2], t['bornes'][1], t['bornes'][3]).intersects(Z)]
    cand += [(EX / r['fichier'], r['origine']) for r in man['reperesTraites']]
    for r in man['reperes']:
        bb = r['bornes']
        if shapely.box(bb[0][0], bb[0][2], bb[1][0], bb[1][2]).intersects(Z): cand.append((J / r['url'], np.array(r['matrice']).reshape(4, 4)))
    cand += [(Path(f), (0, 0, 0)) for f in extra_glbs]
    for f, o in cand:
        if not f.exists(): continue
        try: geo = GLB(f).geometry((0, 0, 0))
        except Exception as e: print('!!', f, e); continue
        for node, prim, P, ids in geo:
            P = np.asarray(P, float)
            if isinstance(o, np.ndarray): P = P @ o[:3, :3] + o[3, :3]
            else: P = P + o
            I = np.asarray(ids).reshape(-1, 3)
            if not len(I): continue
            c = P[I].mean(1)
            if c[:, 0].max() < b[0] or c[:, 0].min() > b[2] or c[:, 2].max() < b[1] or c[:, 2].min() > b[3]: continue
            m = shapely.contains_xy(Z, c[:, 0], c[:, 2])
            if m.any(): res.append((f.relative_to(J) if J in f.parents else f, node, int(m.sum()), round(float(c[m, 1].min()), 2), round(float(c[m, 1].max()), 2)))
    return res
if __name__ == '__main__':
    ks = sys.argv[1:]; Z = shapely.union_all([zone(k) for k in ks])
    autres = [f for f in glob.glob(str(J / 'assets/**/*.glb'), recursive=True) if 'source' not in f and Path(f).stat().st_size < 60e6]
    # seulement les repères posés à l'identité dont la boîte touche la zone (lecture rapide des bornes via accessors)
    for r in sonder(Z):
        print(*r, sep=' | ')
