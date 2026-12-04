"""Lightens the near level of detail of a kit (the "<kind>_lod0" meshes of
tools/prepare_median_kit.py, tools/prepare_lycee_ibn_abdellah_kit.py):
Blender's decimate on each, in a subprocess with a memory cap, keeping the
UVs; normals recomputed (smooth, sharp edges kept). The other levels,
materials and texture bytes are kept as they are.

    python3 tools/lighten_kit.py <kit.glb> <out.glb> <ratio> [<kind>=<ratio> ...]

ratio: share of the triangles kept (the default, then per kind).

Or, for built models (flat faces, text outlines finely cut): Blender's limited
dissolve on the meshes whose node name matches, merging only the nearly
aligned outline segments and coplanar faces (shapes kept), sharp edges over 30 degrees:

    python3 tools/lighten_kit.py <model.glb> <out.glb> --dissolve <degrees> --only <regex>

--jpeg <quality>: also stores the opaque PNG textures (no transparency used,
over 64 KB) as JPEG.
"""
import sys, os, re, subprocess, tempfile
import numpy as np

if '--blender-dissolve' in sys.argv:
    # In Blender: limited dissolve of one mesh (npz: verts, tris, uv per vertex)
    import bpy, bmesh, math
    src, dst, angle = sys.argv[sys.argv.index('--blender-dissolve') + 1:][:3]
    d = np.load(src)
    me = bpy.data.meshes.new('p')
    me.from_pydata(d['verts'].tolist(), [], d['tris'].tolist())
    uvl = me.uv_layers.new(name='uv')
    loops = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', loops)
    uvl.data.foreach_set('uv', d['uv'][loops].ravel())
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(float(angle)), use_dissolve_boundaries=False,
                             verts=bm.verts, edges=bm.edges, delimit={'UV'})
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(me)
    me.calc_loop_triangles()
    lt = np.zeros(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('loops', lt)
    vi = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', vi)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv)
    np.savez(dst, verts=co.reshape(-1, 3), loop_vert=vi, loop_uv=uv.reshape(-1, 2), tris=lt.reshape(-1, 3))
    sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_edit import Glb
from chemins import BLENDER

GAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECIMATE = os.path.join(GAME, 'tools', 'prepare_lycee_ibn_abdellah_kit.py')   # its --decimate step

args = sys.argv[1:]
dissolve = only = None
if '--dissolve' in args:
    i = args.index('--dissolve'); dissolve = float(args[i + 1]); del args[i:i + 2]
if '--only' in args:
    i = args.index('--only'); only = re.compile(args[i + 1]); del args[i:i + 2]
jpeg = None
if '--jpeg' in args:
    i = args.index('--jpeg'); jpeg = int(args[i + 1]); del args[i:i + 2]
src, out = args[:2]
default = float(args[2]) if len(args) > 2 else 1.0
ratios = dict((k, float(v)) for k, v in (a.split('=') for a in args[3:]))
g = Glb(src)
like_f = {'componentType': 5126}
tmp = tempfile.mkdtemp()


def corner_normals(pos, tri, angle=70):
    """Normals per triangle corner: the face normals (area-weighted) around the
    corner's point, from the faces less than angle degrees from its own (sharp
    edges stay sharp, as in the model)."""
    f = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    unit = f / np.maximum(np.linalg.norm(f, axis=1), 1e-12)[:, None]
    _, group = np.unique(np.round(pos * 1e5), axis=0, return_inverse=True)
    cg = group.ravel()[tri.reshape(-1)]                  # point of each corner
    cf = np.repeat(np.arange(len(tri)), 3)               # face of each corner
    order = np.argsort(cg, kind='stable')
    g_sorted, f_sorted = cg[order], cf[order]
    acc = f[f_sorted].copy()
    cos = np.cos(np.radians(angle))
    k = 1
    while True:
        same = g_sorted[k:] == g_sorted[:-k]
        if not same.any(): break
        a, b = np.nonzero(same)[0], np.nonzero(same)[0] + k
        near = (unit[f_sorted[a]] * unit[f_sorted[b]]).sum(1) > cos
        a, b = a[near], b[near]
        np.add.at(acc, a, f[f_sorted[b]])
        np.add.at(acc, b, f[f_sorted[a]])
        k += 1
    n = np.empty_like(acc)
    n[order] = acc
    return (n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]).reshape(-1, 3, 3)


nodes = g.json['nodes']
for node in nodes:
    if 'mesh' not in node: continue
    if only:
        name = node.get('name', '')
        if not only.search(name): continue
    else:
        # the node or its parent named "<kind>_lod0" (as src/median.js and src/kitLayout.js read them)
        parent = next((p for p in nodes if nodes.index(node) in p.get('children', [])), {})
        name = next((n for n in (node.get('name', ''), parent.get('name', '')) if n.endswith('_lod0')), None)
        if name is None: continue
        ratio = ratios.get(name[:-5], default)
        if ratio >= 1 and dissolve is None: continue
    mesh = g.json['meshes'][node['mesh']]
    for k, prim in enumerate(mesh['primitives']):
        pos = g.accessor(prim['attributes']['POSITION']).astype(np.float64)
        uv = g.accessor(prim['attributes']['TEXCOORD_0']).astype(np.float64)
        tri = g.indices(prim).reshape(-1, 3)
        np.savez(os.path.join(tmp, 'in.npz'), verts=pos, tris=tri, uv=uv)
        dst = os.path.join(tmp, 'out.npz')
        step = ['--python', os.path.abspath(__file__), '--', '--blender-dissolve', os.path.join(tmp, 'in.npz'), dst, str(dissolve)] \
            if dissolve is not None else ['--python', DECIMATE, '--', '--decimate', os.path.join(tmp, 'in.npz'), dst, str(ratio)]
        subprocess.run(['systemd-run', '--user', '--scope', '-q', '-p', 'MemoryMax=6G', BLENDER, '-b', *step],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        d = np.load(dst)
        # one vertex per (vertex, uv, normal)
        ltri = d['tris']                                       # loops of each triangle
        lnrm = np.zeros((len(d['loop_vert']), 3))
        lnrm[ltri.reshape(-1)] = corner_normals(d['verts'][d['loop_vert']], ltri, 30 if dissolve is not None else 70).reshape(-1, 3)
        key = np.c_[d['loop_vert'], np.round(d['loop_uv'] * 2 ** 20), np.round(lnrm * 50)]
        _, first, lt = np.unique(key, axis=0, return_index=True, return_inverse=True)
        lt = lt.ravel()
        vpos = d['verts'][d['loop_vert'][first]]
        vtri = lt[ltri]
        big = len(vpos) > 65535
        prim['attributes'] = {
            'POSITION': g.add_accessor(vpos.astype(np.float32), dict(like_f, type='VEC3'), True),
            'NORMAL': g.add_accessor(lnrm[first].astype(np.float32), dict(like_f, type='VEC3'), False),
            'TEXCOORD_0': g.add_accessor(d['loop_uv'][first].astype(np.float32), dict(like_f, type='VEC2'), False)}
        prim['indices'] = g.add_accessor(vtri.reshape(-1).astype(np.uint32 if big else np.uint16),
                                         {'componentType': 5125 if big else 5123, 'type': 'SCALAR'}, False, target=34963)
        print(name, len(tri), '->', len(vtri), 'triangles')
if jpeg:
    import io
    from PIL import Image
    for im in g.json.get('images', []):
        data = g.view_bytes(im['bufferView'])
        if im.get('mimeType') != 'image/png' or len(data) < 64000: continue
        pic = Image.open(io.BytesIO(data))
        if 'A' in pic.getbands() and pic.getchannel('A').getextrema()[0] < 255: continue
        buf = io.BytesIO()
        pic.convert('RGB').save(buf, 'JPEG', quality=jpeg, subsampling=0)
        g.views[im['bufferView']] = buf.getvalue()
        g.json['bufferViews'][im['bufferView']]['byteLength'] = len(buf.getvalue())
        im['mimeType'] = 'image/jpeg'
        print(im.get('name'), len(data) // 1000, '->', len(buf.getvalue()) // 1000, 'KB (JPEG)')
g.save(out)
print('->', out, os.path.getsize(out) // 1e6, 'MB')
