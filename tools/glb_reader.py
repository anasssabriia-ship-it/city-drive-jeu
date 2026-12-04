"""Minimal .glb reader (no Blender): meshes as world-space triangle arrays.

read_meshes(path) -> {mesh node name: [(material name, positions (n, 3), triangles (m, 3))]}
Node transforms are applied (translation, rotation, scale, nested).
"""
import json, struct
import numpy as np

_TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_SIZES = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def _accessor(gltf, binary, i):
    acc = gltf['accessors'][i]
    view = gltf['bufferViews'][acc['bufferView']]
    dtype = np.dtype(_TYPES[acc['componentType']])
    n = _SIZES[acc['type']]
    start = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
    stride = view.get('byteStride', 0) or dtype.itemsize * n
    raw = np.frombuffer(binary, np.uint8, count=stride * (acc['count'] - 1) + dtype.itemsize * n, offset=start)
    rows = np.lib.stride_tricks.as_strided(raw, (acc['count'], dtype.itemsize * n), (stride, 1))
    return np.ascontiguousarray(rows).view(dtype).reshape(acc['count'], n)


def _matrix(node):
    if 'matrix' in node: return np.array(node['matrix'], float).reshape(4, 4).T
    t = np.array(node.get('translation', [0, 0, 0]), float)
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * np.array(node.get('scale', [1, 1, 1]), float)
    m[:3, 3] = t
    return m


def read_meshes(path):
    data = open(path, 'rb').read()
    n = struct.unpack('<I', data[12:16])[0]
    gltf = json.loads(data[20:20 + n])
    binary = data[20 + n + 8:]
    out = {}

    def visit(i, parent):
        node = gltf['nodes'][i]
        m = parent @ _matrix(node)
        if 'mesh' in node:
            parts = []
            for prim in gltf['meshes'][node['mesh']]['primitives']:
                pos = _accessor(gltf, binary, prim['attributes']['POSITION']).astype(float)
                pos = pos @ m[:3, :3].T + m[:3, 3]
                idx = _accessor(gltf, binary, prim['indices']).ravel() if 'indices' in prim else np.arange(len(pos))
                mat = gltf['materials'][prim['material']]['name'] if 'material' in prim else ''
                parts.append((mat, pos, idx.reshape(-1, 3).astype(np.int64)))
            out[node.get('name', f'node{i}')] = parts
        for c in node.get('children', []): visit(c, m)

    for s in gltf['scenes'][gltf.get('scene', 0)]['nodes']: visit(s, np.eye(4))
    return out
