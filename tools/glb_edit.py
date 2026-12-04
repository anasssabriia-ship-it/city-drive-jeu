"""Reading and editing GLB files without Blender: triangles of a primitive in
model space, removal of triangles (and of the vertices left unused), writing
back with a compacted buffer.

    g = Glb('model.glb')
    for mi, pi, tris in g.triangles(lambda name: 'buildings' in name): ...
    g.keep_triangles({(mi, pi): mask, ...})
    g.save('model.glb')
"""
import json, struct
import numpy as np

COMPONENTS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def trs(node):
    if 'matrix' in node:
        return np.array(node['matrix'], dtype=np.float64).reshape(4, 4).T
    m = np.eye(4)
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                 [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    m[:3, :3] *= np.array(node.get('scale', [1, 1, 1]))[None, :]
    m[:3, 3] = node.get('translation', [0, 0, 0])
    return m


class Glb:
    def __init__(self, path):
        data = open(path, 'rb').read()
        n = struct.unpack('<I', data[12:16])[0]
        self.json = json.loads(data[20:20 + n])
        rest = data[20 + n:]
        self.bin = rest[8:8 + struct.unpack('<I', rest[:4])[0]] if rest else b''
        self.views = {}   # bufferView -> new bytes

    def view_bytes(self, i):
        if i in self.views: return self.views[i]
        v = self.json['bufferViews'][i]
        o = v.get('byteOffset', 0)
        return self.bin[o:o + v['byteLength']]

    def accessor(self, i):
        a = self.json['accessors'][i]
        comp = COMPONENTS[a['type']]
        dt = np.dtype(DTYPES[a['componentType']])
        raw = self.view_bytes(a['bufferView'])
        stride = self.json['bufferViews'][a['bufferView']].get('byteStride')
        off = a.get('byteOffset', 0)
        if stride and stride != comp * dt.itemsize:
            rows = np.frombuffer(raw, np.uint8, a['count'] * stride - (stride - comp * dt.itemsize), off)
            rows = np.lib.stride_tricks.as_strided(rows, (a['count'], comp * dt.itemsize), (stride, 1))
            return rows.copy().view(dt).reshape(a['count'], comp)
        arr = np.frombuffer(raw, dt, a['count'] * comp, off)
        return arr.reshape(a['count'], comp) if comp > 1 else arr

    def world_matrices(self):
        """mesh index -> list of world matrices of the nodes using it"""
        nodes = self.json.get('nodes', [])
        out = {}
        def walk(i, parent):
            m = parent @ trs(nodes[i])
            if 'mesh' in nodes[i]: out.setdefault(nodes[i]['mesh'], []).append(m)
            for c in nodes[i].get('children', []): walk(c, m)
        for s in self.json.get('scenes', [{'nodes': list(range(len(nodes)))}]):
            for i in s['nodes']: walk(i, np.eye(4))
        return out

    def node_names(self):
        """mesh index -> names of the nodes using it and of their ancestors"""
        nodes = self.json.get('nodes', [])
        out = {}
        def walk(i, names):
            names = names + [nodes[i].get('name', '')]
            if 'mesh' in nodes[i]: out.setdefault(nodes[i]['mesh'], []).extend(names)
            for c in nodes[i].get('children', []): walk(c, names)
        for s in self.json.get('scenes', [{'nodes': list(range(len(nodes)))}]):
            for i in s['nodes']: walk(i, [])
        return out

    def indices(self, prim):
        if 'indices' in prim: return self.accessor(prim['indices']).astype(np.int64)
        return np.arange(self.json['accessors'][prim['attributes']['POSITION']]['count'])

    def triangles(self, select=lambda name: True, world=True):
        """(mesh index, primitive index, triangles (n, 3, 3)) of the meshes
        whose name is selected, in world space (first node using the mesh)"""
        mats = self.world_matrices()
        for mi, mesh in enumerate(self.json['meshes']):
            if not select(mesh.get('name', '')) or mi not in mats: continue
            m = mats[mi][0] if world else np.eye(4)
            for pi, prim in enumerate(mesh['primitives']):
                if prim.get('mode', 4) != 4: continue
                p = self.accessor(prim['attributes']['POSITION']).astype(np.float64)
                p = p @ m[:3, :3].T + m[:3, 3]
                yield mi, pi, p[self.indices(prim).reshape(-1, 3)]

    def keep_triangles(self, masks, compact=True):
        """masks: {(mesh, primitive): bool per triangle}. Drops the other
        triangles and (compact) the vertices no triangle uses any more; a
        primitive left empty is removed (a mesh left empty keeps a degenerate
        triangle). Without compact, the vertices keep their numbers (the game
        numbers the buildings by their vertices to pick their looks)."""
        acc = self.json['accessors']
        for (mi, pi), keep in masks.items():
            prim = self.json['meshes'][mi]['primitives'][pi]
            tri = self.indices(prim).reshape(-1, 3)[np.asarray(keep, bool)]
            if len(tri) == 0:
                prim['_empty'] = True
                tri = np.zeros((1, 3), np.int64)
            if not compact:
                count = acc[prim['attributes']['POSITION']]['count']
                itype = 5125 if count > 65535 else 5123
                idx = tri.reshape(-1).astype(np.uint32 if itype == 5125 else np.uint16)
                prim['indices'] = self.add_accessor(idx, {'componentType': itype, 'type': 'SCALAR'}, False, target=34963)
                continue
            used, inverse = np.unique(tri, return_inverse=True)
            for name, ai in list(prim['attributes'].items()):
                data = self.accessor(ai)[used]
                prim['attributes'][name] = self.add_accessor(data, acc[ai], name == 'POSITION')
            itype = 5125 if len(used) > 65535 else 5123
            idx = inverse.reshape(-1).astype(np.uint32 if itype == 5125 else np.uint16)
            prim['indices'] = self.add_accessor(idx, {'componentType': itype, 'type': 'SCALAR'}, False, target=34963)
        for mesh in self.json['meshes']:
            kept = [p for p in mesh['primitives'] if not p.get('_empty')]
            for p in mesh['primitives']: p.pop('_empty', None)
            mesh['primitives'] = kept or mesh['primitives'][:1]

    def add_accessor(self, data, like, minmax, target=34962):
        data = np.ascontiguousarray(data)
        bv = len(self.json['bufferViews'])
        self.json['bufferViews'].append({'buffer': 0, 'byteLength': data.nbytes, 'target': target})
        self.views[bv] = data.tobytes()
        a = {k: v for k, v in like.items() if k in ('componentType', 'type', 'normalized')}
        a.update(bufferView=bv, count=len(data))
        if minmax:
            a['min'] = data.min(0).tolist(); a['max'] = data.max(0).tolist()
        self.json['accessors'].append(a)
        return len(self.json['accessors']) - 1

    def save(self, path):
        """Writes the GLB with only the accessors, buffer views and bytes in use"""
        j = self.json
        used_acc = set()
        for mesh in j['meshes']:
            for p in mesh['primitives']:
                used_acc.update(p['attributes'].values())
                if 'indices' in p: used_acc.add(p['indices'])
                for t in p.get('targets', []): used_acc.update(t.values())
        for s in j.get('skins', []):
            if 'inverseBindMatrices' in s: used_acc.add(s['inverseBindMatrices'])
        for an in j.get('animations', []):
            for smp in an['samplers']: used_acc.update((smp['input'], smp['output']))
        acc_map = {old: new for new, old in enumerate(sorted(used_acc))}
        used_views = {j['accessors'][a]['bufferView'] for a in used_acc if 'bufferView' in j['accessors'][a]}
        used_views |= {im['bufferView'] for im in j.get('images', []) if 'bufferView' in im}
        view_map, blob = {}, bytearray()
        views = []
        for old in sorted(used_views):
            v = dict(j['bufferViews'][old])
            data = self.view_bytes(old)
            blob += b'\0' * (-len(blob) % 4)
            v['byteOffset'] = len(blob); v['byteLength'] = len(data); v['buffer'] = 0
            blob += data
            view_map[old] = len(views); views.append(v)
        accessors = []
        for old in sorted(used_acc):
            a = dict(j['accessors'][old])
            if 'bufferView' in a: a['bufferView'] = view_map[a['bufferView']]
            accessors.append(a)
        for mesh in j['meshes']:
            for p in mesh['primitives']:
                p['attributes'] = {k: acc_map[v] for k, v in p['attributes'].items()}
                if 'indices' in p: p['indices'] = acc_map[p['indices']]
                if 'targets' in p: p['targets'] = [{k: acc_map[v] for k, v in t.items()} for t in p['targets']]
        for s in j.get('skins', []):
            if 'inverseBindMatrices' in s: s['inverseBindMatrices'] = acc_map[s['inverseBindMatrices']]
        for an in j.get('animations', []):
            for smp in an['samplers']: smp['input'] = acc_map[smp['input']]; smp['output'] = acc_map[smp['output']]
        for im in j.get('images', []):
            if 'bufferView' in im: im['bufferView'] = view_map[im['bufferView']]
        j['accessors'], j['bufferViews'] = accessors, views
        blob += b'\0' * (-len(blob) % 4)
        j['buffers'] = [{'byteLength': len(blob)}]
        text = json.dumps(j, separators=(',', ':')).encode()
        text += b' ' * (-len(text) % 4)
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(blob))
        out += struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
        open(path, 'wb').write(out)
        self.bin, self.views = bytes(blob), {}
