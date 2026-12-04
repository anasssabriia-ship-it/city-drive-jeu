"""Inventaire de netteté des modèles posés dans Godot (assets/godot/edits.json 'added') : pour chaque glb, surface au
monde (matrice de Godot appliquée), densité de texels (px par mètre, pondérée par la surface) et « détail réel » des
textures (énergie des hautes fréquences : une image agrandie floue a beau faire 8192 px, elle n'a rien en haut).
Netteté effective = densité x détail. Les plus bas sont les plus flous à l'écran.
    python3 tools/affiner_flous/inventaire.py  -> tools/affiner_flous/inventaire.json + tableau"""
import json, struct, io, sys, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def lire(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    return J, bin_
def acc(J, bin_, i):
    a = J['accessors'][i]; bv = J['bufferViews'][a['bufferView']]; dt = CT[a['componentType']]; nc = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0); cnt = a['count']; sz = np.dtype(dt).itemsize * nc
    if st and st != sz:
        raw = np.frombuffer(bin_, np.uint8, count=st * (cnt - 1) + sz, offset=off).copy()
        out = np.lib.stride_tricks.as_strided(raw, (cnt, sz), (st, 1)).copy().view(dt).reshape(cnt, nc)
    else: out = np.frombuffer(bin_, dt, count=cnt * nc, offset=off).reshape(cnt, nc).astype(float)
    if a.get('normalized'): out = out / np.iinfo(dt).max
    return out.astype(float)
def mats(node):
    from numpy import eye
    M = eye(4)
    if 'matrix' in node: return np.array(node['matrix']).reshape(4, 4).T
    t = node.get('translation', [0, 0, 0]); r = node.get('rotation', [0, 0, 0, 1]); s = node.get('scale', [1, 1, 1])
    x, y, z, w = r; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * s; M[:3, 3] = t; return M
def detail(img):
    """part de l'énergie au-dessus de la moitié de Nyquist (image ramenée à 1024 max) : ~0 = flou, ~0.1+ = net."""
    im = img.convert('L'); w, h = im.size; k = min(1, 1024 / max(w, h)); im = im.resize((max(8, int(w * k)), max(8, int(h * k))))
    a = np.asarray(im, float); b = np.asarray(im.resize((im.size[0] // 2, im.size[1] // 2), Image.BILINEAR).resize(im.size, Image.BILINEAR), float)
    return float(((a - b) ** 2).mean() / (a.var() + 1e-6)), (w, h)
def analyse(path, G=np.eye(4)):
    J, bin_ = lire(path); imgs = {}
    def image(ti):
        if ti in imgs: return imgs[ti]
        src = J['textures'][ti].get('source')
        if src is None:
            ext = J['textures'][ti].get('extensions', {}); src = next(iter(ext.values()))['source'] if ext else None
        im = J['images'][src]; bv = J['bufferViews'][im['bufferView']]
        data = bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        try: imgs[ti] = (detail(Image.open(io.BytesIO(data))), im.get('name', str(src)))
        except Exception as e: imgs[ti] = ((0.0, (1, 1)), 'illisible')
        return imgs[ti]
    tot = {'aire': 0., 'px': 0., 'det': 0., 'aire_tex': 0.}; parts = []
    def walk(ni, M):
        nd = J['nodes'][ni]; M2 = M @ mats(nd)
        if 'mesh' in nd:
            for p in J['meshes'][nd['mesh']]['primitives']:
                if 'TEXCOORD_0' not in p['attributes']: continue
                P = acc(J, bin_, p['attributes']['POSITION']); UV = acc(J, bin_, p['attributes']['TEXCOORD_0'])
                I = acc(J, bin_, p['indices']).astype(int).reshape(-1, 3) if 'indices' in p else np.arange(len(P)).reshape(-1, 3)
                Pw = (np.c_[P, np.ones(len(P))] @ M2.T)[:, :3]
                a = .5 * np.linalg.norm(np.cross(Pw[I[:, 1]] - Pw[I[:, 0]], Pw[I[:, 2]] - Pw[I[:, 0]]), axis=1)
                u = .5 * np.abs(np.cross(UV[I[:, 1]] - UV[I[:, 0]], UV[I[:, 2]] - UV[I[:, 0]]))
                m = J['materials'][p['material']] if 'material' in p else {}
                bt = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
                A = a.sum(); tot['aire'] += A
                if not bt or A <= 0: continue
                (d, (w, h)), nom = image(bt['index'])
                dens = np.sqrt(w * h * u.sum() / A)                    # px par mètre moyen de ce morceau
                tot['aire_tex'] += A; tot['px'] += A * dens; tot['det'] += A * d
                parts.append((m.get('name', '?'), round(A), round(dens), round(d, 3), f'{w}x{h}'))
        for c in nd.get('children', []): walk(c, M2)
    for r in J['scenes'][J.get('scene', 0)]['nodes']: walk(r, G)
    if not tot['aire_tex']: return None
    dens = tot['px'] / tot['aire_tex']; det = tot['det'] / tot['aire_tex']
    return {'aire_m2': round(tot['aire']), 'px_par_m': round(dens, 1), 'detail': round(det, 3), 'nette': round(dens * min(det / .08, 1.5), 1),
            'Mo': round(os.path.getsize(path) / 1e6, 1), 'parties': sorted(parts, key=lambda x: -x[1])[:6]}
if __name__ == '__main__':
    E = json.load(open('assets/godot/edits.json'))['added']; out = {}; vus = {}
    for e in E:
        u = e['url']
        if not u.endswith('.glb') or not os.path.exists(u): continue
        G = np.array(e['matrix']).reshape(4, 4).T                          # (Godot : colonnes)
        try: r = analyse(u, G)
        except Exception as ex: print('ERR', u, ex); continue
        if not r: continue
        k = u
        if k in out: out[k]['copies'] += 1; continue
        r['copies'] = 1; r['nom_godot'] = e.get('name'); out[k] = r
    json.dump(out, open('tools/affiner_flous/inventaire.json', 'w'), indent=1, ensure_ascii=False)
    L = sorted(out.items(), key=lambda kv: kv[1]['nette'])
    print(f"{'nette':>6} {'px/m':>6} {'détail':>6} {'aire':>7} {'Mo':>5}  modèle")
    for k, r in L: print(f"{r['nette']:6.1f} {r['px_par_m']:6.1f} {r['detail']:6.3f} {r['aire_m2']:7d} {r['Mo']:5.1f}  {os.path.basename(k)[:90]}")
