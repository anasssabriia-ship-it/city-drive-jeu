"""Découpe des très grands ensembles en coordonnées monde (2026-11-09, etude_blocages_codex.md P2 « découpage spatial ») :
zerktouni_buildings (3,4 km), cafes (3,4 km), centre_buildings (2 km). Chargés en entier dès qu'une petite partie est à
900 m, et leur version de loin ne prenait le relais qu'à 180 m + la moitié de leur diagonale (~2 km) : en pratique jamais.
Chaque nœud racine (un bâtiment) va dans la case de CELL m de son centre ; une case = un GLB autonome (nœuds, maillages,
accesseurs, vues et images utilisés recopiés octet pour octet, matériaux inchangés), et de même pour la version de loin
(assets/building_lods, mêmes nœuds dans le même ordre). Écrit assets/<nom>_parts/<nom>_<i>.glb, index.json, et les entrées
de assets/building_lods/index.json (les entrées des fichiers entiers restent, inutilisées).
    python3 tools/decoupe_ensembles.py"""
import json, struct, hashlib, os
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; os.chdir(ROOT)
CELL = 700.0
NAMES = ['zerktouni_buildings', 'cafes', 'centre_buildings']


def read(path):
    b = Path(path).read_bytes(); n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n]); m = struct.unpack('<I', b[20 + n:24 + n])[0]
    return j, b[28 + n:28 + n + m]


def node_matrix(nd):
    if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
    M = np.eye(4); t = nd.get('translation', [0, 0, 0]); s = nd.get('scale', [1, 1, 1]); q = nd.get('rotation', [0, 0, 0, 1])
    x, y, z, w = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(s); M[:3, 3] = t
    return M


def centre(j, i, T=np.eye(4)):
    nd = j['nodes'][i]; W = T @ node_matrix(nd); pts = []
    if 'mesh' in nd:
        for pr in j['meshes'][nd['mesh']]['primitives']:
            a = j['accessors'][pr['attributes']['POSITION']]
            if 'min' in a: pts += [(W @ np.array(a['min'] + [1]))[:3], (W @ np.array(a['max'] + [1]))[:3]]
    for ch in nd.get('children', []):
        c = centre(j, ch, W)
        if c is not None: pts.append(c)
    return np.mean(pts, 0) if pts else None


def subset(j, blob, roots):
    """un GLB autonome avec les seuls nœuds racines donnés (et leurs descendants)"""
    out = {k: v for k, v in j.items() if k not in ('nodes', 'meshes', 'accessors', 'bufferViews', 'buffers', 'materials',
                                                     'textures', 'images', 'samplers', 'scenes', 'scene', 'skins', 'animations')}
    maps = {k: {} for k in ('nodes', 'meshes', 'accessors', 'bufferViews', 'materials', 'textures', 'images', 'samplers')}
    lists = {k: [] for k in maps}
    data = bytearray()

    def take(kind, i, build):
        if i in maps[kind]: return maps[kind][i]
        maps[kind][i] = len(lists[kind]); lists[kind].append(None)
        lists[kind][maps[kind][i]] = build(j[kind][i]); return maps[kind][i]

    def view(i):
        def b(v):
            nonlocal data
            data += b'\0' * (-len(data) % 4); off = len(data)
            data += blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
            nv = dict(v); nv['buffer'] = 0; nv['byteOffset'] = off; return nv
        return take('bufferViews', i, b)

    def acc(i):
        def b(a):
            na = dict(a)
            if 'bufferView' in a: na['bufferView'] = view(a['bufferView'])
            if 'sparse' in a:
                sp = json.loads(json.dumps(a['sparse'])); sp['indices']['bufferView'] = view(sp['indices']['bufferView'])
                sp['values']['bufferView'] = view(sp['values']['bufferView']); na['sparse'] = sp
            return na
        return take('accessors', i, b)

    def image(i):
        def b(im):
            ni = dict(im)
            if 'bufferView' in im: ni['bufferView'] = view(im['bufferView'])
            return ni
        return take('images', i, b)

    def texture(i):
        def b(t):
            nt = json.loads(json.dumps(t))
            if 'source' in t: nt['source'] = image(t['source'])
            if 'sampler' in t: nt['sampler'] = take('samplers', t['sampler'], lambda s: dict(s))
            for ext in nt.get('extensions', {}).values():
                if 'source' in ext: ext['source'] = image(ext['source'])
            return nt
        return take('textures', i, b)

    def material(i):
        def b(m):
            nm = json.loads(json.dumps(m))
            def fix(o):
                if isinstance(o, dict):
                    for k, v in o.items():
                        if k.endswith('Texture') and isinstance(v, dict) and 'index' in v: v['index'] = texture(v['index'])
                        else: fix(v)
                elif isinstance(o, list):
                    for v in o: fix(v)
            fix(nm); return nm
        return take('materials', i, b)

    def mesh(i):
        def b(me):
            nm = json.loads(json.dumps(me))
            for p in nm['primitives']:
                p['attributes'] = {k: acc(v) for k, v in p['attributes'].items()}
                if 'indices' in p: p['indices'] = acc(p['indices'])
                if 'material' in p: p['material'] = material(p['material'])
                if 'targets' in p: p['targets'] = [{k: acc(v) for k, v in t.items()} for t in p['targets']]
            return nm
        return take('meshes', i, b)

    def node(i):
        def b(nd):
            nn = json.loads(json.dumps(nd))
            if 'mesh' in nd: nn['mesh'] = mesh(nd['mesh'])
            if 'children' in nd: nn['children'] = [node(c) for c in nd['children']]
            return nn
        return take('nodes', i, b)

    top = [node(r) for r in roots]
    for k in lists: out[k] = lists[k]
    for k in list(out):
        if isinstance(out[k], list) and not out[k]: del out[k]
    data += b'\0' * (-len(data) % 4)
    out['buffers'] = [{'byteLength': len(data)}]; out['scenes'] = [{'nodes': top}]; out['scene'] = 0
    doc = json.dumps(out, separators=(',', ':')).encode(); doc += b' ' * (-len(doc) % 4)
    return struct.pack('<III', 0x46546C67, 2, 28 + len(doc) + len(data)) + struct.pack('<II', len(doc), 0x4E4F534A) + doc + \
        struct.pack('<II', len(data), 0x004E4942) + bytes(data)


def tris(j):
    t = 0
    for me in j.get('meshes', []):
        for p in me['primitives']:
            t += (j['accessors'][p['indices']]['count'] if 'indices' in p else j['accessors'][p['attributes']['POSITION']]['count']) // 3
    return t


lods = json.loads(Path('assets/building_lods/index.json').read_text())
for name in NAMES:
    j, blob = read(f'assets/{name}.glb'); jl, bl = read(f'assets/building_lods/{name}.glb')
    roots = j['scenes'][j.get('scene', 0)]['nodes']; roots_l = jl['scenes'][jl.get('scene', 0)]['nodes']
    assert len(roots) == len(roots_l), name
    cells = {}
    for k, r in enumerate(roots):
        c = centre(j, r)
        key = (int(np.floor(c[0] / CELL)), int(np.floor(c[2] / CELL))) if c is not None else (0, 0)
        cells.setdefault(key, []).append(k)
    d = Path(f'assets/{name}_parts'); d.mkdir(exist_ok=True)
    urls = []
    for i, (key, ks) in enumerate(sorted(cells.items())):
        part = subset(j, blob, [roots[k] for k in ks]); far = subset(jl, bl, [roots_l[k] for k in ks])
        u = f'assets/{name}_parts/{name}_{i}.glb'; fu = f'assets/building_lods/{name}_{i}.glb'
        Path(u).write_bytes(part); Path(fu).write_bytes(far)
        lods[u] = {'url': fu, 'before': tris(read(u)[0]), 'after': tris(read(fu)[0]), 'sourceSha256': hashlib.sha256(part).hexdigest()}
        urls.append(u)
    (d / 'index.json').write_text(json.dumps({'_doc': f'tools/decoupe_ensembles.py : assets/{name}.glb en cases de {CELL:.0f} m', 'parts': urls}, indent=1))
    print(name, len(roots), 'bâtiments ->', len(urls), 'morceaux', [len(v) for _, v in sorted(cells.items())])
Path('assets/building_lods/index.json').write_text(json.dumps(lods, indent=2) + '\n')
