"""Compresse un GLB sorti de Blender (2026-11-10, S600 légère) avec KHR_mesh_quantization, que le jeu sait lire
(src/carGltf.js dequantize) : positions en int16 normalisés (l'échelle et le décalage vont sur le nœud), normales en
int8 normalisés, UV en uint16 normalisés (UV entre 0 et 1). 32 -> 16 octets par sommet. Les nœuds peuvent avoir position et
rotation, pas d'échelle (cas de build.py, roues partagées). Met aussi les nœuds transparents en premier dans la scène (traffic.js farModel).

    python3 tools/s600_lite/quantize.py <entrée.glb> <sortie.glb>
"""
import json, struct, sys
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read()
jl = struct.unpack_from('<I', b, 12)[0]
j = json.loads(b[20:20 + jl])
bin_off = 20 + jl
bl = struct.unpack_from('<I', b, bin_off)[0]
binary = b[bin_off + 8: bin_off + 8 + bl]

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def read(ai):
    a = j['accessors'][ai]
    v = j['bufferViews'][a['bufferView']]
    dt = CT[a['componentType']]
    n = N[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = v.get('byteStride', 0) or n * np.dtype(dt).itemsize
    raw = np.frombuffer(binary, dtype=np.uint8, count=stride * (a['count'] - 1) + n * np.dtype(dt).itemsize, offset=off)
    out = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], n * np.dtype(dt).itemsize), strides=(stride, 1))
    return np.ascontiguousarray(out).view(dt).reshape(a['count'], n)


out = bytearray()
views, accessors = [], []


def add(arr, ctype, typ, normalized=False, target=None, minmax=False, pad_to=None):
    arr = np.ascontiguousarray(arr)
    count, n = arr.shape
    if pad_to and pad_to > n:  # vertex attributes: each element 4-byte aligned
        p = np.zeros((count, pad_to), dtype=arr.dtype)
        p[:, :n] = arr
        data, stride = p.tobytes(), p.itemsize * pad_to
    else:
        data, stride = arr.tobytes(), None
    while len(out) % 4:
        out.append(0)
    view = {'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data)}
    if stride and stride != arr.itemsize * n:
        view['byteStride'] = stride
    elif target == 34962 and stride:
        view['byteStride'] = stride
    if target:
        view['target'] = target
    out.extend(data)
    views.append(view)
    acc = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': count, 'type': typ}
    if normalized:
        acc['normalized'] = True
    if minmax:
        acc['min'] = arr.min(0).tolist()
        acc['max'] = arr.max(0).tolist()
    accessors.append(acc)
    return len(accessors) - 1


def rotate(q, v):
    x, y, z, w = q
    u = np.array([x, y, z])
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


for mi, mesh in enumerate(j['meshes']):
    users = [n for n in j['nodes'] if n.get('mesh') == mi]
    prims = mesh['primitives']
    pos_all = np.concatenate([read(p['attributes']['POSITION']) for p in prims])
    lo, hi = pos_all.min(0), pos_all.max(0)
    c = (lo + hi) / 2
    h = np.maximum((hi - lo) / 2, 1e-6)
    for node in users:  # node matrix x translate(c) x scale(h); nodes have no scale/matrix of their own
        assert 'matrix' not in node and 'scale' not in node, node
        t = np.array(node.get('translation', [0, 0, 0]))
        node['translation'] = (t + rotate(node.get('rotation', [0, 0, 0, 1]), c)).tolist()
        node['scale'] = h.tolist()
    for p in prims:
        at = p['attributes']
        q = np.round((read(at['POSITION']) - c) / h * 32767).clip(-32767, 32767).astype(np.int16)
        new = {'POSITION': add(q, 5122, 'VEC3', True, 34962, minmax=True, pad_to=4)}
        if 'NORMAL' in at:
            # the node scale h is applied to the normals too (inverse transpose: divided by h): stored multiplied by
            # h so they come back right (without this they leaned toward the short axes: the sides reflected the sky)
            nr = read(at['NORMAL']) * h
            nr = nr / np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
            new['NORMAL'] = add(np.round(nr * 127).astype(np.int8), 5120, 'VEC3', True, 34962, pad_to=4)
        if 'TEXCOORD_0' in at:
            uv = read(at['TEXCOORD_0'])
            if uv.min() > -0.001 and uv.max() < 1.001:
                new['TEXCOORD_0'] = add(np.round(uv.clip(0, 1) * 65535).astype(np.uint16), 5123, 'VEC2', True, 34962)
            else:  # UVs outside 0..1 (a kept original texture that repeats): left as floats
                new['TEXCOORD_0'] = add(uv.astype(np.float32), 5126, 'VEC2', False, 34962)
        idx = read(p['indices'])
        it = 5123 if idx.max() < 65535 else 5125
        p['indices'] = add(idx.astype(np.uint16 if it == 5123 else np.uint32), it, 'SCALAR', target=34963)
        p['attributes'] = new

for im in j.get('images', []):
    v = j['bufferViews'][im['bufferView']]
    data = binary[v.get('byteOffset', 0): v.get('byteOffset', 0) + v['byteLength']]
    while len(out) % 4:
        out.append(0)
    views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data)})
    out.extend(data)
    im['bufferView'] = len(views) - 1

j['bufferViews'], j['accessors'] = views, accessors
j['buffers'] = [{'byteLength': len(out)}]
j['extensionsUsed'] = sorted(set(j.get('extensionsUsed', [])) | {'KHR_mesh_quantization'})
j['extensionsRequired'] = sorted(set(j.get('extensionsRequired', [])) | {'KHR_mesh_quantization'})


def transparent(node):
    if 'mesh' not in node:
        return False
    return any(j['materials'][p['material']].get('alphaMode') == 'BLEND' for p in j['meshes'][node['mesh']]['primitives'])


for s in j['scenes']:
    s['nodes'].sort(key=lambda i: not transparent(j['nodes'][i]))

js = json.dumps(j, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
while len(out) % 4:
    out.append(0)
glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out))
glb += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
open(dst, 'wb').write(glb)
print(src, len(b), '->', dst, len(glb))
