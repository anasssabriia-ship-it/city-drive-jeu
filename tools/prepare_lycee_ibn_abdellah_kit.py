"""Cuts the kit of the école Mohamed Ibn Abdellah (boulevard Sidi Mohammed
Ben Abdellah, by the corniche) out of the generated model of a part of the
school (Hi3D: a long white classroom building with its stone planters and
trees, and at one end a blue and pink stair; one fused mesh, one 8192 atlas).
The pieces keep the model's mesh, UVs, material and textures (the texture
bytes are copied as they are); they are only cut out, moved to their own
origin (on the ground) and scaled uniformly (SCALE):

    body      the building with its planters, less the stair at its end
    stairs    the stair (shown with one body, see src/kitLayout.js)
    fence_a   the planter along the building's -x side: stone wall, shrubs
    fence_b   and trees; the one along +x (turned around). Both have their
              outer face toward -x, their length along z, origin at the
              middle of the outer face

Two lighter levels of detail are added for the distance (Blender's decimate,
run on each piece in a subprocess with a memory cap):

    python3 tools/prepare_lycee_ibn_abdellah_kit.py <Hi3D model>.glb assets/lycee_ibn_abdellah/kit.glb

Writes nodes "<kind>_lod0" (as in the model), "<kind>_lod1", "<kind>_lod2".
"""
import sys, os, subprocess, tempfile

if '--decimate' in sys.argv:
    # In Blender: decimate one piece (npz: verts, tris, uv per vertex)
    import numpy as np
    import bpy, bmesh
    src, dst, ratio = sys.argv[sys.argv.index('--decimate') + 1:][:3]
    d = np.load(src)
    me = bpy.data.meshes.new('p')
    me.from_pydata(d['verts'].tolist(), [], d['tris'].tolist())
    uvl = me.uv_layers.new(name='uv')
    loops = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', loops)
    uvl.data.foreach_set('uv', d['uv'][loops].ravel())
    o = bpy.data.objects.new('p', me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = float(ratio)
    bpy.ops.object.modifier_apply(modifier='d')
    me = o.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    lt = np.zeros(n * 3, np.int64); me.loop_triangles.foreach_get('loops', lt)
    vi = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', vi)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv)
    np.savez(dst, verts=co.reshape(-1, 3), loop_vert=vi, loop_uv=uv.reshape(-1, 2), tris=lt.reshape(-1, 3))
    sys.exit(0)

import io
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_edit import Glb

GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.path.join(GAME, 'blender-5.0.0-linux-x64', 'blender')
Image.MAX_IMAGE_PIXELS = None

SCALE = 40.0          # model units -> m: floors 3.3 m apart, the building 12.4 m high
GABLE_Z = 0.258       # the planters end at the building's gable (model z)
GABLE_WALL = 0.2601   # the gable wall's plane (0.258 to 0.260) stays with the body
STRIP_X = 0.165       # the planters stand beyond |x| (the walls at 0.16)
SIDE_X = 0.235        # outer face of the planters
LOD_RATIOS = {'body': (0.15, 0.03), 'stairs': (0.15, 0.03), 'fence_a': (0.1, 0.02), 'fence_b': (0.1, 0.02)}

src, out = sys.argv[1:3]
g = Glb(src)
prim = g.json['meshes'][0]['primitives'][0]
mat_world = g.world_matrices()[0][0]
P = g.accessor(prim['attributes']['POSITION']).astype(np.float64) @ mat_world[:3, :3].T + mat_world[:3, 3]
N = g.accessor(prim['attributes']['NORMAL']).astype(np.float64) @ mat_world[:3, :3].T
UV = g.accessor(prim['attributes']['TEXCOORD_0']).astype(np.float64)
T = g.indices(prim).reshape(-1, 3)
C = P[T].mean(1)
Y0 = P[:, 1].min()

# Blue bits of the stair's railing on the gable's top (cut on the body's side)
mat = g.json['materials'][0]
img = g.json['images'][g.json['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]
tex = Image.open(io.BytesIO(g.view_bytes(img['bufferView'])))
tex.draft('RGB', (1024, 1024))
tex = np.asarray(tex.convert('RGB').resize((1024, 1024))).astype(int)
uvc = UV[T].mean(1)
col = tex[(np.clip(uvc[:, 1], 0, 0.999) * 1024).astype(int), (np.clip(uvc[:, 0], 0, 0.999) * 1024).astype(int)]
blue = (col[:, 2] - col[:, 0] > 50) & (C[:, 2] > 0.2)
stairs = (C[:, 2] >= GABLE_WALL) | blue

ROT180 = np.diag([-1.0, 1.0, -1.0])
PIECES = {   # kind: (triangles, origin, rotation)
    'body': (~stairs, (0, Y0, 0), np.eye(3)),
    'stairs': (stairs, (0, Y0, 0), np.eye(3)),
    'fence_a': ((C[:, 0] < -STRIP_X) & (C[:, 2] < GABLE_Z), (-SIDE_X, Y0, (GABLE_Z - 0.5) / 2), np.eye(3)),
    'fence_b': ((C[:, 0] > STRIP_X) & (C[:, 2] < GABLE_Z), (SIDE_X, Y0, (GABLE_Z - 0.5) / 2), ROT180),
}

like_f = {'componentType': 5126}
nodes, meshes = [], []


def add_mesh(name, pos, nrm, uv, tri):
    attrs = {'POSITION': g.add_accessor(pos.astype(np.float32), dict(like_f, type='VEC3'), True),
             'TEXCOORD_0': g.add_accessor(uv.astype(np.float32), dict(like_f, type='VEC2'), False)}
    if nrm is not None:
        attrs['NORMAL'] = g.add_accessor(nrm.astype(np.float32), dict(like_f, type='VEC3'), False)
    big = len(pos) > 65535
    idx = g.add_accessor(tri.reshape(-1).astype(np.uint32 if big else np.uint16),
                         {'componentType': 5125 if big else 5123, 'type': 'SCALAR'}, False, target=34963)
    meshes.append({'name': name, 'primitives': [{'attributes': attrs, 'indices': idx, 'material': 0}]})
    nodes.append({'name': name, 'mesh': len(meshes) - 1})
    print(name, len(tri), 'triangles')


tmp = tempfile.mkdtemp()
for kind, (sel, origin, rot) in PIECES.items():
    tri = T[sel]
    used, inv = np.unique(tri, return_inverse=True)
    tri = inv.reshape(-1, 3)
    pos = (P[used] - origin) @ rot.T * SCALE
    nrm = N[used] @ rot.T
    add_mesh(f'{kind}_lod0', pos, nrm, UV[used], tri)
    np.savez(os.path.join(tmp, kind + '.npz'), verts=pos, tris=tri, uv=UV[used])
    for lod, ratio in enumerate(LOD_RATIOS[kind], 1):
        dst = os.path.join(tmp, f'{kind}_{lod}.npz')
        subprocess.run(['systemd-run', '--user', '--scope', '-q', '-p', 'MemoryMax=6G', BLENDER, '-b',
                        '--python', os.path.abspath(__file__), '--', '--decimate',
                        os.path.join(tmp, kind + '.npz'), dst, str(ratio)],
                       check=True, stdout=subprocess.DEVNULL)
        d = np.load(dst)
        # one vertex per (vertex, uv) pair
        key = np.c_[d['loop_vert'], np.round(d['loop_uv'] * 2 ** 20)]
        _, first, lt = np.unique(key, axis=0, return_index=True, return_inverse=True)
        lt = lt.ravel()
        vpos = d['verts'][d['loop_vert'][first]]
        add_mesh(f'{kind}_lod{lod}', vpos, None, d['loop_uv'][first], lt[d['tris']])

g.json['meshes'] = meshes
g.json['nodes'] = nodes
g.json['scenes'] = [{'nodes': list(range(len(nodes)))}]
g.json['scene'] = 0
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
g.save(out)
print('->', out, os.path.getsize(out) // 1e6, 'MB')
