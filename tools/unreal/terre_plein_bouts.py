# Mesure, dans les tuiles exportées, le prolongement pavé (trottoir central de la carte) au-delà de chaque bout de
# terre-plein (2026-11-12) : terre_plein_arrondi.py prolonge le terre-plein jusqu'au bout de ce pavé et le ferme par
# un arc qui l'englobe (le pavé carré disparaît sous le terre-plein). Écrit export_unreal_systemes/bouts_terre_pleins.json :
# [{fichier, segment, bout (0 début / 1 fin), prolongement (m), demi_largeur_pave (m)}].
import json, os, struct
import numpy as np

JEU = r'C:\dev\game'
EXPORT = os.path.join(JEU, 'export_unreal')
PAVE = {'M_8i8j9i', 'M_ihuu3v'}     # pavé gris des trottoirs, bordures grises
man = json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))

def lire_glb(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); binr = b[20 + n + 8:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        typ = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
        k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0)
        if st and st != k * np.dtype(typ).itemsize:
            raw = np.frombuffer(binr, np.uint8, count=st * a['count'], offset=off).reshape(a['count'], st)
            return raw[:, :k * np.dtype(typ).itemsize].copy().view(typ).reshape(a['count'], k)
        return np.frombuffer(binr, typ, count=a['count'] * k, offset=off).reshape(a['count'], k)
    tris = []
    def noeud(i, M):
        nd = j['nodes'][i]
        L = np.array(nd['matrix'], float).reshape(4, 4).T if 'matrix' in nd else np.eye(4)
        if 'translation' in nd: L[:3, 3] = nd['translation']
        M = M @ L
        if 'mesh' in nd:
            for p in j['meshes'][nd['mesh']]['primitives']:
                nom = j['materials'][p['material']].get('name', '') if 'material' in p else ''
                if nom.split('.')[0] not in PAVE: continue
                P = acc(p['attributes']['POSITION']).astype(float); P = P @ M[:3, :3].T + M[:3, 3]
                I = acc(p['indices']).reshape(-1) if 'indices' in p else np.arange(len(P))
                tris.append(P[I.reshape(-1, 3)])
        for c in nd.get('children', []): noeud(c, M)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: noeud(r, np.eye(4))
    return np.concatenate(tris) if tris else np.zeros((0, 3, 3))

cache = {}
def pave_pres(x, z):
    out = []
    for t in man['tuiles']:
        x0, x1, z0, z1 = t['bornes']
        if x0 - 20 <= x <= x1 + 20 and z0 - 20 <= z <= z1 + 20:
            f = os.path.join(EXPORT, t['fichier'])
            if f not in cache: cache[f] = lire_glb(f) + np.array(t['origine'])   # glb des tuiles centrés sur leur origine
            out.append(cache[f])
    return np.concatenate(out) if out else np.zeros((0, 3, 3))

res = []
for f in ('median', 'sidi_mohammed', 'moulay_youssef'):
    d = json.load(open(os.path.join(JEU, 'assets', 'median', f + '.json')))
    segs = d.get('segments') or [{'line': d['line'], 'widths': [d['width']] * len(d['line'])}]
    for k, s in enumerate(segs):
        ligne = np.array(s['line'], float)
        for bout in (0, 1):
            p = ligne[0] if bout == 0 else ligne[-1]; q = ligne[1] if bout == 0 else ligne[-2]
            t = (p - q) / np.linalg.norm(p - q); n = np.array([-t[1], t[0]])
            h = (s['widths'][0] if bout == 0 else s['widths'][-1]) / 2
            T = pave_pres(*p)
            # triangles proches, en 2D (x, z)
            T2 = T[:, :, [0, 2]]
            proche = (np.abs(T2.mean(axis=1) - p) < 60).all(axis=1) & (T[:, :, 1].min(axis=1) > 0.1)   # pavé surélevé seulement
            T2, Ty = T2[proche], T[proche][:, :, 1]
            def pave(pt):
                """hauteur du pavé au point (ou None)."""
                a_, b_, c_ = T2[:, 0], T2[:, 1], T2[:, 2]
                v0, v1, v2 = c_ - a_, b_ - a_, pt - a_
                d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
                den = d00 * d11 - d01 * d01; den[den == 0] = 1e-12
                u = (d11 * d20 - d01 * d21) / den; v = (d00 * d21 - d01 * d20) / den
                ok = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1 + 1e-4) & (np.abs(d00 * d11 - d01 * d01) > 1e-8)   # (sans les triangles aplatis)
                return Ty[ok].max() if ok.any() else None
            # pavé de chaque côté (le bout du pavé peut être en biais) : rangées tous les 25 cm, pavées si 3 points sur 4
            fins = []
            for cote in (1, -1):
                fin = 0.0
                for a_ in np.arange(0.125, 14, 0.25):
                    hs = [pave(p + t * a_ + n * cote * h * f_) for f_ in (0.35, 0.55, 0.75, 0.9)]
                    if sum(x is not None for x in hs) < 3: break
                    fin = a_ + 0.125
                fins.append(fin)
            fin, lat, hauteur = max(fins), 0.0, 0.2
            res.append({'fichier': f, 'segment': k, 'bout': bout, 'prolongement': round(fin, 2), 'demi_largeur_pave': round(lat, 2), 'demi_largeur': h, 'hauteur': round(float(hauteur), 3), 'cotes': fins})
            print(f, k, bout, 'prolongement %.2f m' % fin, fins)
json.dump(res, open(os.path.join(JEU, 'export_unreal_systemes', 'bouts_terre_pleins.json'), 'w'), indent=0)
