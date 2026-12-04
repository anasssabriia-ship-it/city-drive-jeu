"""Villas of the villa quarters (Anfa, Californie, ...), after pictures of
real ones seen from the street (tools/reality/sources/villas/): from the
street a villa is mostly its wall and its garden, the house behind over
them. A kit makes them from a few choices:

- the plot's wall (white or beige render, a coping; a hedge on it or in
  front of it, bougainvillea, or low iron railings), always with a
  pedestrian door in a white portal and a car gate;
- the house: white or grey cubic volumes of 1-3 floors set back in the
  plot, windows with frames or shutters, roof parapets, a pergola on a
  terrace, balconies with railings, a chimney; weathered or clean;
- the garden: lawn strip on the street, round shrubs, hedges and climbing
  bougainvillea as lumpy leafy volumes; palms and big trees are the game's
  tree props (<out>.props.json).

    blender -b --python tools/build_villas.py -- assets/villas [names...]

Writes assets/villas/<name>.glb (meters; origin on the ground at the
plot's front left corner, the street along +x, the plot toward +y in
Blender = -z in the game) and <name>.props.json ([kind, x, 0, z, yaw] in
that frame, game axes).
"""
import sys, os, math, json
import numpy as np

# Textures cut out of the villas' picture (tools/reality/sources/villas/
# villas_sheet.jpeg), made tileable (their edges cross-faded), so that the
# foliage and the walls look like real ones:
#     python3 tools/build_villas.py --prep assets/villas/tex
CROPS = {'hedge': (1000, 400, 1200, 500), 'hedge2': (1248, 380, 1560, 480), 'hedgetop': (1632, 374, 1968, 420),
         'bougain': (72, 900, 408, 984), 'oleander': (48, 414, 360, 504), 'weathered': (1082, 800, 1150, 876),
         'beige': (1632, 455, 1968, 486), 'white': (1872, 206, 2000, 250)}
if sys.argv[1:2] == ['--prep']:
    from PIL import Image
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    pic = Image.open(os.path.abspath('tools/reality/sources/villas/villas_sheet.jpeg')).convert('RGB')
    for name, box in CROPS.items():
        a = np.asarray(pic.crop(box).resize((512, 512 if box[3] - box[1] > 60 else 256), Image.LANCZOS), np.float32)
        h, w, _ = a.shape
        for axis, n in ((1, w // 5), (0, h // 5)):            # wrap: blend each edge with the opposite one
            t = np.linspace(0, 1, n)[(None, slice(None), None) if axis == 1 else (slice(None), None, None)]
            if axis == 1:
                a[:, :n] = a[:, :n] * t + a[:, -n:] * (1 - t); a = a[:, :-n]
            else:
                a[:n] = a[:n] * t + a[-n:] * (1 - t); a = a[:-n]
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(f'{out}/{name}.jpg', quality=92)
    print('prepared', out)
    sys.exit()

import bpy, bmesh
from mathutils import Vector, noise as bnoise

MAIN = __name__ == '__main__'
args = sys.argv[sys.argv.index('--') + 1:] if MAIN else []
OUT = args[0] if MAIN else os.path.abspath('assets/villas')
ONLY = set(args[1:])
os.makedirs(OUT, exist_ok=True)
UP = Vector((0, 0, 1))


# --- Textures --------------------------------------------------------------------------------
def tex_noise(rng, n, m, cells):
    g = rng.random((cells, cells))
    def axis(k):
        x = np.arange(k) * cells / k
        i = x.astype(int); f = x - i
        return i, (i + 1) % cells, f * f * (3 - 2 * f)
    iy, jy, fy = axis(n); ix, jx, fx = axis(m)
    a = g[iy][:, ix] * (1 - fx)[None, :] + g[iy][:, jx] * fx[None, :]
    b = g[jy][:, ix] * (1 - fx)[None, :] + g[jy][:, jx] * fx[None, :]
    return a * (1 - fy)[:, None] + b * fy[:, None]


def image(name, rgb, alpha=None):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    px = np.ones((h, w, 4), np.float32)
    px[:, :, :3] = np.clip(rgb, 0, 1)
    if alpha is not None: px[:, :, 3] = alpha
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def render_tex(rng, color, n=256, streaks=0.05, stain=0.0):
    g = 0.5 * tex_noise(rng, n, n, 8) + 0.3 * tex_noise(rng, n, n, 32) + 0.2 * rng.random((n, n))
    run = np.clip(tex_noise(rng, 1, n, 24)[0][None, :] - 0.6, 0, 1) * 3 * tex_noise(rng, n, n, 3)
    v = 1.0 + 0.04 * (g - 0.5) - streaks * run
    rgb = np.stack([v * color[0], v * color[1], v * color[2]], -1)
    if stain:
        k = np.clip(stain * (np.clip(tex_noise(rng, n, n, 6) - 0.5, 0, 1) * 2.5 + run), 0, 0.75)[..., None]
        rgb = rgb * (1 - k) + np.array([0.42, 0.40, 0.34]) * k
    return rgb


def leaves_tex(rng, base, flowers=None, density=0.0, n=256):
    """Foliage seen from a few meters: clusters of leaves light and dark, and
    flowers (bougainvillea, oleander) in spots."""
    g = 0.45 * tex_noise(rng, n, n, 48) + 0.35 * tex_noise(rng, n, n, 16) + 0.2 * rng.random((n, n))
    rgb = np.array(base)[None, None, :] * (0.55 + 0.9 * g)[..., None]
    if flowers is not None and density:
        # flowers in clusters (big patches made of small spots), shaded
        patch = tex_noise(rng, n, n, 6) * 0.7 + tex_noise(rng, n, n, 14) * 0.3
        fine = tex_noise(rng, n, n, 64)
        spot = (patch > 1 - density * 1.3) & (fine > 0.45)
        shade = (0.55 + 0.6 * tex_noise(rng, n, n, 48))[..., None]
        rgb = np.where(spot[..., None], np.array(flowers)[None, None, :] * shade, rgb)
    return rgb


def lawn_tex(rng, n=512):
    """A watered lawn as on the pictures: muted green, fine blades, darker and
    yellower patches (shade, dry spots)."""
    blades = rng.random((n, n)) * 0.5 + tex_noise(rng, n, n, 128) * 0.5
    patch = tex_noise(rng, n, n, 6)
    dry = np.clip((tex_noise(rng, n, n, 10) - 0.62) * 3, 0, 1)
    base = np.array([0.22, 0.36, 0.13]) * (0.75 + 0.45 * blades)[..., None] * (0.85 + 0.3 * patch)[..., None]
    yellow = np.array([0.42, 0.42, 0.20]) * (0.8 + 0.3 * blades)[..., None]
    return base * (1 - dry[..., None] * 0.6) + yellow * dry[..., None] * 0.6


def window_tex(rng, kind):
    """Windows: 'glass' (dark, white frame), 'shutter' (rolled down), 'bars'
    (white grille over the glass), 'black' (black frame)."""
    w, h = 128, 160
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    rgb = np.array([0.12, 0.15, 0.19]) * (0.75 + 0.5 * yy[..., None]) + 0.03 * rng.random((h, w, 1))
    rgb += 0.08 * (np.sin(xx * 6 + yy * 5) > 0.7)[..., None]
    if kind == 'shutter':
        sh = yy > 0.25
        rgb[sh] = np.array([0.86, 0.85, 0.82]) * (0.9 + 0.1 * ((yy[sh] * 60) % 1 < 0.5))[..., None]
    if kind == 'bars':
        bar = ((xx * 7) % 1 < 0.12) | ((yy * 4) % 1 < 0.06)
        rgb[bar] = (0.93, 0.93, 0.92)
    frame = (xx < 0.05) | (xx > 0.95) | (yy < 0.05) | (yy > 0.95) | (np.abs(xx - 0.5) < 0.02)
    rgb[frame] = (0.08, 0.08, 0.08) if kind == 'black' else (0.94, 0.94, 0.93)
    return rgb


def gate_tex(rng, kind):
    """Car gates and doors: 'slats' (grey metal, horizontal slats, a frame),
    'wood' (brown boards), 'black' (black sheet metal), 'grey' (plain grey),
    'pattern' (grey with a white lattice)."""
    w, h = 256, 160
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    if kind == 'wood':
        b = (xx * 14) % 1
        rgb = np.array([0.33, 0.18, 0.12]) * (0.85 + 0.25 * tex_noise(rng, h, w, 30) + 0.1 * (b < 0.06))[..., None]
        rgb[(b < 0.04)] *= 0.6
    elif kind == 'slats':
        rgb = np.array([0.70, 0.71, 0.72]) * (0.92 + 0.12 * ((yy * 18) % 1 < 0.5))[..., None]
        rgb[(xx < 0.04) | (xx > 0.96) | (yy < 0.05) | (yy > 0.95) | (np.abs(xx - 0.5) < 0.02)] = (0.22, 0.22, 0.23)
    elif kind == 'black':
        rgb = np.zeros((h, w, 3)) + 0.06 + 0.03 * tex_noise(rng, h, w, 8)[..., None]
        rgb[(np.abs(yy - 0.5) < 0.01)] = 0.12
    elif kind == 'pattern':
        rgb = np.array([0.40, 0.41, 0.42]) * np.ones((h, w, 1))
        lat = (np.abs(((xx * 10 + yy * 6) % 1) - 0.5) < 0.06) | (np.abs(((xx * 10 - yy * 6) % 1) - 0.5) < 0.06)
        rgb[lat] = (0.9, 0.9, 0.88)
    else:
        rgb = np.array([0.48, 0.49, 0.50]) * (0.95 + 0.08 * tex_noise(rng, h, w, 12))[..., None]
    return rgb


def bars_tex():
    """Railings (balconies, low fences): thin bars, alpha cut-out."""
    w, h = 128, 128
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    a = (((xx * 10) % 1 < 0.14) | (yy > 0.92) | (yy < 0.05)).astype(np.float32)
    return np.zeros((h, w, 3)) + 0.1, a


SHARED = {}           # signature -> (material, size): materials shared by every villa


class Mats:
    """A villa's materials by key; the same look (sig) is one material for all villas."""
    def __init__(self, tag, rng):
        self.tag, self.rng, self.m, self.size = tag, rng, {}, {}

    def get(self, key, make, size=None, cull=True, cutout=False, rough=0.85, metal=0.0, sig=None):
        if key in self.m: return key
        sig = sig or key
        if sig in SHARED:
            self.m[key], sz = SHARED[sig]
            if sz: self.size[key] = sz
            return key
        mat = bpy.data.materials.new('villa_' + sig)
        mat.use_nodes = True
        mat.use_backface_culling = cull and not cutout
        nt = mat.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        res = make()
        rgb, alpha = res if isinstance(res, tuple) else (res, None)
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = image('villa_' + sig, rgb, alpha)
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if cutout:
            r = nt.nodes.new('ShaderNodeMath'); r.operation = 'ROUND'
            nt.links.new(t.outputs['Alpha'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Alpha'])
        self.m[key] = mat
        if size: self.size[key] = size
        SHARED[sig] = (mat, size)
        return key


# --- Geometry helpers ------------------------------------------------------------------------------
class Kit:
    def __init__(self, tag, seed):
        self.rng = np.random.default_rng(seed)
        self.mats = Mats(tag, self.rng)
        self.bm = {}
        self.props = []

    def mesh(self, key):
        if key not in self.bm: self.bm[key] = bmesh.new()
        return self.bm[key]

    def box(self, key, o, a, b, c):
        bm = self.mesh(key)
        vs = [bm.verts.new(o + a * i + b * j + c * k) for k in (0, 1) for j in (0, 1) for i in (0, 1)]
        for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            bm.faces.new([vs[i] for i in f])

    def abox(self, key, x0, y0, z0, x1, y1, z1):
        self.box(key, Vector((x0, y0, z0)), Vector((x1 - x0, 0, 0)), Vector((0, y1 - y0, 0)), Vector((0, 0, z1 - z0)))

    def quad(self, key, pts, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        bm = self.mesh(key)
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        lay = bm.loops.layers.uv.verify()
        for l, q in zip(f.loops, uv): l[lay].uv = q

    def front_pic(self, key, x0, x1, z0, z1, y):
        """A picture on a wall facing the street (-y), y its plane."""
        self.quad(key, [Vector((x0, y, z0)), Vector((x1, y, z0)), Vector((x1, y, z1)), Vector((x0, y, z1))])

    def side_pic(self, key, y0, y1, z0, z1, x, out):
        """On a wall facing +x (out=1) or -x (out=-1)."""
        a, b = (y0, y1) if out > 0 else (y1, y0)
        self.quad(key, [Vector((x, a, z0)), Vector((x, b, z0)), Vector((x, b, z1)), Vector((x, a, z1))])

    def lumpy(self, key, c, t, L, d, h, lump=0.22, cell=0.45, round_ends=True):
        """A leafy mass: a box L long (along t), d deep, h tall standing on c
        (its foot's middle), cut in cells, pushed out by noise, its top and
        ends rounded: hedges and shrubs."""
        bm = self.mesh(key)
        t = t.normalized(); n = Vector((-t.y, t.x, 0))
        nx, ny, nz = max(2, int(L / cell)), max(2, int(d / cell)), max(2, int(h / cell))
        seed = Vector(self.rng.random(3) * 100)
        lay = bm.loops.layers.uv.verify()
        idx = {}
        def vert(i, j, k):
            key_ = (i, j, k)
            if key_ in idx: return idx[key_]
            u, w, z = i / nx * 2 - 1, j / ny * 2 - 1, k / nz           # -1..1, -1..1, 0..1
            # rounded box: corners pulled in (superellipse), the top domed
            r = max(abs(u), abs(w))
            m = (abs(u) ** 4 + abs(w) ** 4) ** 0.25 / r if round_ends and r > 1e-6 else 1.0
            uu, ww = u / m if round_ends else u, w / m
            dome = 1.0 - 0.35 * (max(abs(uu), abs(ww)) ** 3) * z ** 2 if round_ends else 1.0
            p = c + t * (uu * L / 2) + n * (ww * d / 2 * dome) + UP * (z * h * (1 - 0.25 * (abs(uu) ** 6 if round_ends else 0)))
            out = (t * uu * (1 if abs(uu) > 0.99 else 0) + n * ww * (1 if abs(ww) > 0.99 else 0) + UP * (1 if k == nz else 0))
            if out.length < 1e-6: out = n * (1 if ww >= 0 else -1)
            k_ = bnoise.noise(p * 0.9 + seed) + 0.5 * bnoise.noise(p * 2.2 + seed)
            p = p + out.normalized() * lump * k_ * (0.3 if k == 0 else 1.0)
            idx[key_] = bm.verts.new(p)
            return idx[key_]
        quads = []
        for i in range(nx):
            for k in range(nz):
                quads.append([vert(i, 0, k), vert(i + 1, 0, k), vert(i + 1, 0, k + 1), vert(i, 0, k + 1)])
                quads.append([vert(i, ny, k), vert(i, ny, k + 1), vert(i + 1, ny, k + 1), vert(i + 1, ny, k)])
        for j in range(ny):
            for k in range(nz):
                quads.append([vert(0, j, k), vert(0, j, k + 1), vert(0, j + 1, k + 1), vert(0, j + 1, k)])
                quads.append([vert(nx, j, k), vert(nx, j + 1, k), vert(nx, j + 1, k + 1), vert(nx, j, k + 1)])
        for i in range(nx):
            for j in range(ny):
                quads.append([vert(i, j, nz), vert(i + 1, j, nz), vert(i + 1, j + 1, nz), vert(i, j + 1, nz)])
        for q in quads:
            try:
                f = bm.faces.new(q)
            except ValueError:
                continue
            f.smooth = True
            for l in f.loops:
                pp = l.vert.co
                l[lay].uv = ((pp.x + pp.y) / 1.6, pp.z / 1.6)

    def blob(self, key, c, rx, ry, rz, lumpy=0.25, sub=2):
        """A round shrub (a lumpy mass as wide as it is deep)."""
        self.lumpy(key, c, Vector((1, 0, 0)), rx * 2, ry * 2, rz, lump=lumpy * min(rx, ry) * 0.8, cell=max(0.25, min(rx, ry) / 3.0))

    def hedge(self, key, a, b, h, depth=1.0, base=0.0):
        """A hedge from a to b (ground points), h tall over base, its top uneven."""
        t = b - a; L = t.length
        if L < 0.3: return
        self.lumpy(key, a + t / 2 + UP * base, t, L + 0.3, depth, h, lump=0.28)

    def prop(self, kind, x, y, yaw=None):
        self.props.append([kind, round(x, 2), 0.0, round(-y, 2), round(float(self.rng.uniform(-3.14, 3.14)) if yaw is None else yaw, 2)])

    def finish(self):
        """Normals and planar UVs done: [(material, bmesh)] (the bmeshes are the kit's)."""
        out = []
        for key, bm in self.bm.items():
            if not bm.faces: continue
            if not key.startswith(('win_', 'gate_', 'door_')) and key != 'rail':
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.normal_update()
            su, sv = self.mats.size.get(key, (0, 0))
            if su:
                uv = bm.loops.layers.uv.verify()
                for f in bm.faces:
                    if any(l[uv].uv.length_squared > 0 for l in f.loops): continue
                    nn = f.normal
                    if abs(nn.z) > 0.7:
                        for l in f.loops: l[uv].uv = (l.vert.co.x / su, l.vert.co.y / sv)
                    else:
                        tt = Vector((-nn.y, nn.x, 0)).normalized()
                        for l in f.loops: l[uv].uv = (l.vert.co.dot(tt) / su, l.vert.co.z / sv)
            out.append((self.mats.m[key], bm))
        return out

    def export(self, path):
        for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
        coll = bpy.context.scene.collection
        for mat, bm in self.finish():
            me = bpy.data.meshes.new(mat.name)
            bm.to_mesh(me)
            me.materials.append(mat)
            coll.objects.link(bpy.data.objects.new(mat.name, me))
        for o in coll.objects: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='AUTO')
        json.dump(self.props, open(path.replace('.glb', '.props.json'), 'w'))
        return sum(len(o.data.polygons) for o in coll.objects)


# --- Villa parts --------------------------------------------------------------------------------------
TEX_DIR = os.path.join(OUT, 'tex')


def photo(name):
    """A tile cut out of the picture, as an RGB array 0..1 (row 0 at the top)."""
    img = bpy.data.images.load(os.path.join(TEX_DIR, name + '.jpg'))
    w, h = img.size
    a = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(img)
    return a


def tinted(name, color, keep=0.55):
    """A photo tile's grain and stains on a given color: its luminance relative
    to its mean, kept by keep, times the color."""
    a = photo(name)
    lum = a.mean(2, keepdims=True)
    rel = lum / max(1e-3, float(lum.mean()))
    return np.clip(np.array(color)[None, None, :] * (1 + keep * (rel - 1)), 0, 1)


def csig(c):
    return '%02x%02x%02x' % tuple(int(x * 255) for x in c)


def materials(k, v):
    r = np.random.default_rng(5)             # the same procedural textures for every villa (shared)
    M = k.mats
    wea = v.get('weathered', 0)
    M.get('house', lambda: tinted('weathered' if wea else 'white', v['house_color'], keep=0.9 if wea else 0.6)[::-1], (3, 3) if wea else (4, 4),
          sig='house_' + csig(v['house_color']) + ('w' if wea else ''))
    if v.get('accent'): M.get('accent', lambda: tinted('white', v['accent'])[::-1], (4, 4), sig='house_' + csig(v['accent']))
    M.get('slab', lambda: tinted('white', (0.93, 0.93, 0.92), keep=0.4)[::-1], (4, 4))
    wc = v.get('wall_color', (0.93, 0.93, 0.91))
    M.get('wall', lambda: tinted('beige' if wc[2] < 0.8 else 'white', wc, keep=0.8)[::-1], (5, 1.2) if wc[2] < 0.8 else (4, 4), sig='wall_' + csig(wc))
    M.get('coping', lambda: tinted('white', (0.92, 0.92, 0.90), keep=0.4)[::-1], (3, 3))
    M.get('lawn', lambda: lawn_tex(r), (6, 6))
    M.get('soil', lambda: render_tex(r, (0.40, 0.33, 0.25), streaks=0.0), (3, 3))
    M.get('kerb', lambda: render_tex(r, (0.68, 0.67, 0.64), streaks=0.02), (2, 2))
    M.get('paving', lambda: render_tex(r, (0.62, 0.60, 0.57), streaks=0.0), (2, 2))
    M.get('hedge', lambda: photo('hedge')[::-1], (1.6, 1.6))
    M.get('hedge2', lambda: photo('hedge2')[::-1], (2.4, 1.6))
    M.get('bougain', lambda: photo('bougain')[::-1], (2.6, 1.3))   # (its flowers from the photo: v['flowers'] unused)
    M.get('oleander', lambda: photo('oleander')[::-1], (2.4, 1.4))
    for kind in ('glass', 'shutter', 'bars', 'black'):
        M.get('win_' + kind, lambda kind=kind: window_tex(r, kind), cull=False, rough=0.3, metal=0.2)
    for kind in ('slats', 'wood', 'black', 'grey', 'pattern'):
        M.get('gate_' + kind, lambda kind=kind: gate_tex(r, kind), cull=False, rough=0.5, metal=0.4)
    M.get('rail', bars_tex, cull=False, cutout=True, rough=0.4, metal=0.6)
    M.get('dark', lambda: np.zeros((8, 8, 3)) + 0.05)


def wall_and_gates(k, v):
    """The plot's walls, the pedestrian door in its portal and the car gate on the street."""
    W, D, H = v['W'], v['D'], v.get('wall_h', 2.2)
    style = v.get('wall', 'render')
    dx, dw = v['door'], 1.1                         # pedestrian door: x of its middle
    gx, gw = v['gate'], v.get('gate_w', 3.6)          # car gate
    gaps = sorted([(dx - dw / 2 - 0.35, dx + dw / 2 + 0.35), (gx - gw / 2 - 0.3, gx + gw / 2 + 0.3)])
    y0, t = 2.0, 0.25                                # the wall stands 2 m back from the kerb (a lawn strip before it)
    # street side, in pieces between the openings
    xs = [0.0] + [e for g in gaps for e in g] + [W]
    for a, b in zip(xs[0::2], xs[1::2]):
        if b - a < 0.05: continue
        if style == 'railing':
            k.abox('wall', a, y0, 0, b, y0 + t, 0.7)
            k.abox('coping', a - 0.03, y0 - 0.03, 0.7, b + 0.03, y0 + t + 0.03, 0.78)
            k.front_pic('rail', a, b, 0.78, 1.9, y0 + t / 2)
            for x in np.arange(a, b + 0.01, 2.4): k.abox('dark', x - 0.04, y0 + 0.06, 0.78, x + 0.04, y0 + 0.14, 1.95)
        else:
            k.abox('wall', a, y0, 0, b, y0 + t, H)
            k.abox('coping', a - 0.04, y0 - 0.05, H, b + 0.04, y0 + t + 0.05, H + 0.1)
            if v.get('wall_band'):                       # the beige wall's white band at its foot
                k.abox('slab', a, y0 - 0.02, 0.35, b, y0 + t + 0.02, 0.45)
    # sides and back (plain, hidden by the neighbors and the garden)
    for a, b, c, d in ((0, y0, t, D), (W - t, y0, W, D), (0, D - t, W, D)):
        k.abox('wall', a, b, 0, c, d, H)
    # pedestrian door: a white portal (two pillars, a flat canopy), the door
    p0, p1 = dx - dw / 2, dx + dw / 2
    ph = v.get('portal_h', 2.7)
    for x0 in (p0 - 0.35, p1):
        k.abox('slab', x0, y0 - 0.15, 0, x0 + 0.35, y0 + t + 0.1, ph)
    k.abox('slab', p0 - 0.6, y0 - 0.55, ph, p1 + 0.6, y0 + t + 0.2, ph + 0.28)
    if v.get('portal_columns'):
        for x0 in (p0 - 0.3, p1 + 0.3):
            bm = k.mesh('slab')
            r_ = 0.12
            ring = [bm.verts.new(Vector((x0 + r_ * math.cos(i * math.pi / 6), y0 - 0.45 + r_ * math.sin(i * math.pi / 6), 0))) for i in range(12)]
            top = [bm.verts.new(q.co + UP * ph) for q in ring]
            for i in range(12):
                j = (i + 1) % 12
                bm.faces.new((ring[i], ring[j], top[j], top[i]))
    k.front_pic('gate_' + v.get('door_kind', 'grey'), p0, p1, 0.05, 2.25, y0 - 0.01)
    k.abox('dark', p0, y0 + 0.02, 0, p1, y0 + 0.05, 2.3)
    # car gate
    g0, g1 = gx - gw / 2, gx + gw / 2
    gh = v.get('gate_h', 2.4)
    for x0 in (g0 - 0.3, g1):
        k.abox('wall', x0, y0 - 0.05, 0, x0 + 0.3, y0 + t + 0.05, max(gh, H) + 0.15)
    k.front_pic('gate_' + v.get('gate_kind', 'slats'), g0, g1, 0.03, gh, y0 + t / 2)
    # the drive and the path, paving from the kerb to the openings
    k.abox('paving', g0 - 0.3, 0.3, 0, g1 + 0.3, y0 + 0.01, 0.03)
    k.abox('paving', p0 - 0.2, 0.3, 0, p1 + 0.2, y0 + 0.01, 0.03)
    # the lawn strip before the wall, its kerb
    for a, b in zip([0.0] + [g[1] for g in gaps], [g[0] for g in gaps] + [W]):
        if b - a > 0.3:
            k.abox('lawn', a, 0.3, 0, b, y0, 0.06)
    k.abox('kerb', 0, 0.15, 0, W, 0.3, 0.12)
    return y0, t, gaps


def house(k, v, y0):
    """The house's volumes: [x0, y0 (from the wall), w, d, floors, color 'house'|'accent']."""
    FL = 3.4
    for vol in v['volumes']:
        x0, yy, w, d, floors = vol[:5]
        key = vol[5] if len(vol) > 5 else 'house'
        y = y0 + yy
        top = floors * FL + 0.5
        k.abox(key, x0, y, 0, x0 + w, y + d, top)
        k.abox('slab', x0 - 0.15, y - 0.15, top, x0 + w + 0.15, y + d + 0.15, top + 0.25)    # roof slab / parapet
        if v.get('cornice'): k.abox('slab', x0 - 0.3, y - 0.3, top - 0.1, x0 + w + 0.3, y + d + 0.3, top + 0.05)
        # windows on the street face, per floor
        kinds = v.get('windows', ['glass', 'shutter'])
        n = max(1, int(w / v.get('bay', 3.0)))
        for f in range(floors):
            z = f * FL + 1.0
            for i in range(n):
                cx = x0 + w * (i + 0.5) / n
                kind = kinds[(i + f) % len(kinds)]
                ww = v.get('win_w', 1.4)
                if v.get('frames'):                                        # thick white frames standing out (grey house)
                    k.abox('slab', cx - ww / 2 - 0.2, y - 0.25, z - 0.25, cx + ww / 2 + 0.2, y, z + 1.65)
                    k.front_pic('win_' + kind, cx - ww / 2, cx + ww / 2, z, z + 1.4, y - 0.26)
                else:
                    k.front_pic('win_' + kind, cx - ww / 2, cx + ww / 2, z, z + 1.4, y - 0.01)
                    k.abox('slab', cx - ww / 2 - 0.08, y - 0.12, z - 0.12, cx + ww / 2 + 0.08, y, z)
            if v.get('ribbon') and f > 0:                                  # balcony slab with railing all along
                k.abox('slab', x0, y - 1.0, f * FL - 0.1, x0 + w, y, f * FL + 0.1)
                k.front_pic('rail', x0, x0 + w, f * FL + 0.1, f * FL + 1.1, y - 0.98)
        # side windows
        for f in range(floors):
            for s in np.arange(1.5, d - 1.0, 3.5):
                for xx, out in ((x0 - 0.01, -1), (x0 + w + 0.01, 1)):
                    k.side_pic('win_' + kinds[0], y + s - 0.6, y + s + 0.6, f * FL + 1.0, f * FL + 2.3, xx, out)
    for (x0, yy, w, d, z) in v.get('pergolas', []):                        # pergola on a terrace
        y = y0 + yy
        for px in (x0, x0 + w - 0.3):
            for py in (y, y + d - 0.3):
                k.abox('slab', px, py, z, px + 0.3, py + 0.3, z + 2.8)
        k.abox('slab', x0, y, z + 2.8, x0 + w, y + 0.3, z + 3.1)
        k.abox('slab', x0, y + d - 0.3, z + 2.8, x0 + w, y + d, z + 3.1)
        for s in np.arange(x0, x0 + w, 0.9):
            k.abox('slab', s, y, z + 3.1, s + 0.15, y + d, z + 3.3)
    for (x0, yy, w, z) in v.get('balconies', []):
        y = y0 + yy
        k.abox('slab', x0, y - 1.2, z - 0.15, x0 + w, y, z)
        k.front_pic('rail', x0, x0 + w, z, z + 1.05, y - 1.18)
    for (x0, yy, h) in v.get('chimneys', []):
        k.abox('house', x0, y0 + yy, 0, x0 + 1.2, y0 + yy + 0.9, h)
        k.abox('dark', x0 + 0.2, y0 + yy + 0.2, h, x0 + 1.0, y0 + yy + 0.7, h + 0.02)
    for (x0, yy, w, z0, z1, kind) in v.get('openings', []):                # garage doors, entrance doors
        k.front_pic('gate_' + kind, x0, x0 + w, z0, z1, y0 + yy - 0.02)


def garden(k, v, y0, t, gaps):
    W, D = v['W'], v['D']
    k.abox('lawn', t, y0 + t, 0, W - t, D - t, 0.04)                     # the garden inside
    hedge = v.get('hedge')                       # (key, height, where): 'front' covers the wall's street face,
    if hedge:                                    # 'top' grows over it from behind (its top showing)
        key, h = hedge[:2]
        where = hedge[2] if len(hedge) > 2 else 'front'
        xs = [0.0] + [e for g in gaps for e in g] + [W]
        for a, b in zip(xs[0::2], xs[1::2]):
            if b - a > 0.6:
                if where == 'front':
                    k.hedge(key, Vector((a + 0.15, y0 - 0.45, 0)), Vector((b - 0.15, y0 - 0.45, 0)), h, depth=1.1)
                else:
                    wh = v.get('wall_h', 2.2)
                    k.hedge(key, Vector((a + 0.1, y0 + t + 1.15, 0)), Vector((b - 0.1, y0 + t + 1.15, 0)), wh + h, depth=1.6)
    for (key, x, y, rx, ry, rz) in v.get('shrubs', []):
        k.blob(key, Vector((x, y, 0)), rx, ry, rz, lumpy=0.22)
    for (kind, x, y) in v.get('trees', []):
        k.prop(kind, x, y)


def make(name, v):
    """The villa's kit, built (not exported)."""
    k = Kit('v_' + name, v.get('seed', 1))
    materials(k, v)
    y0, t, gaps = wall_and_gates(k, v)
    house(k, v, y0)
    garden(k, v, y0, t, gaps)
    return k


def build(name, v):
    k = make(name, v)
    faces = k.export(os.path.join(OUT, name + '.glb'))
    print('VILLA', name, 'faces', faces, 'trees', len(k.props), flush=True)


# --- The villas (from the pictures, tools/reality/sources/villas/) ---------------------------------------------
VILLAS = {
    # 1: white modernist villa, stepped volumes, overhanging slabs; a flowering hedge (oleander) on the left,
    # grey door and a slatted car gate, a tall date palm in front, a big ficus on the right
    'villa_1': dict(W=26, D=30, seed=11, house_color=(0.94, 0.94, 0.93), wall='render', door=12.3, door_kind='grey',
                    gate=16.0, gate_kind='slats', gate_w=3.4,
                    volumes=[(5, 3, 13, 10, 2), (8, 4.5, 9, 7, 3)], windows=['shutter', 'glass', 'bars'], bay=3.4, cornice=True,
                    balconies=[(7, 6, 4, 3.2)],
                    hedge=('oleander', 2.5, 'front'), shrubs=[('hedge2', 10.5, 1.2, 1.2, 0.9, 1.0), ('hedge', 22.5, 4.0, 3.0, 3.0, 5.5)],
                    trees=[('palm_free', 11.0, 1.1), ('palm_small_free', 17.5, 5.0), ('ficus_free', 22.0, 6.0), ('ficus_free', 2.5, 5.0)]),
    # 2: low modern house, grey and white boxes, a tall dense ivy hedge with a white door gap, date palm on the lawn
    'villa_2': dict(W=28, D=28, seed=12, house_color=(0.92, 0.92, 0.91), accent=(0.45, 0.46, 0.47), wall='render', wall_h=2.4,
                    door=13.5, door_kind='grey', gate=22.0, gate_kind='grey', gate_w=3.8, portal_h=2.4,
                    volumes=[(4, 4, 9, 9, 1, 'accent'), (13, 3, 10, 10, 1), (9, 6, 5, 5, 2, 'accent')], windows=['black', 'glass'], bay=2.6, win_w=2.0,
                    hedge=('hedge', 2.9, 'front'),
                    trees=[('palm_free', 5.5, 1.0), ('palm_tall_free', 23.0, 9.0)]),
    # 3: big white villa with a cornice, a white portal with columns around a grey door, beige wall with a white
    # band and a hedge over it, red bougainvillea climbing by the portal, palms
    'villa_3': dict(W=30, D=32, seed=13, house_color=(0.95, 0.95, 0.94), wall_color=(0.78, 0.74, 0.66), wall='render', wall_band=True,
                    wall_h=1.8, door=15.0, door_kind='slats', portal_columns=True, portal_h=3.0, gate=24.5, gate_kind='grey',
                    volumes=[(4, 3.5, 20, 11, 2), (8, 2.0, 6, 3, 1)], windows=['shutter', 'glass'], bay=4.5, win_w=2.2, cornice=True,
                    pergolas=[(4, 1.5, 4, 3, 0)],
                    hedge=('hedge2', 1.2, 'top'), flowers=(0.70, 0.04, 0.10),
                    shrubs=[('bougain', 18.0, 2.9, 1.4, 1.0, 4.2), ('bougain', 20.0, 3.0, 1.2, 1.0, 2.6), ('hedge', 8.0, 1.0, 0.8, 0.6, 0.6)],
                    trees=[('palm_tall_free', 25.5, 3.5), ('palm_small_free', 19.0, 4.5)]),
    # 4: wall covered in red bougainvillea, a small white portal with a flat canopy and a black door, white villa with a
    # pergola on its roof terrace and balconies with railings, round shrubs, a date palm
    'villa_4': dict(W=30, D=30, seed=14, house_color=(0.95, 0.95, 0.94), wall='render', door=14.0, door_kind='black',
                    gate=3.5, gate_kind='black', gate_w=3.4, portal_h=2.6,
                    volumes=[(3, 3, 8, 9, 2), (11, 4, 15, 9, 2)], windows=['bars', 'glass', 'shutter'], bay=3.2,
                    pergolas=[(3, 3, 7, 5, 7.3)], balconies=[(18, 4, 4, 3.4), (22.5, 4, 3.5, 3.4)],
                    hedge=('bougain', 2.8, 'front'), flowers=(0.78, 0.08, 0.20),
                    shrubs=[('hedge', 7.0, 1.0, 1.2, 0.9, 1.4), ('hedge', 19.0, 1.0, 1.2, 0.9, 1.5), ('hedge2', 23.0, 1.1, 1.0, 0.8, 0.9)],
                    trees=[('palm_free', 27.0, 1.2), ('palm_small_free', 9.0, 5.0), ('palm_small_free', 24.0, 5.5)]),
    # 5: old villa, weathered white, a chimney, a garage door, a lush garden (palms, big trees), an iron car gate
    'villa_5': dict(W=26, D=30, seed=15, house_color=(0.86, 0.85, 0.80), weathered=0.6, wall='render', door=16.5, door_kind='grey',
                    gate=3.0, gate_kind='black', gate_w=3.2,
                    volumes=[(6, 4, 13, 10, 2)], windows=['shutter', 'shutter', 'glass'], bay=3.4,
                    chimneys=[(15, 9, 8.8)], openings=[(13.5, 4, 3.0, 0, 2.6, 'grey')],
                    hedge=('hedge', 1.6, 'top'),
                    shrubs=[('hedge2', 4.0, 1.0, 1.6, 0.8, 2.2), ('hedge', 20.5, 1.0, 1.8, 0.8, 2.4), ('hedge2', 9.0, 4.0, 2.2, 2.0, 3.0), ('hedge', 21.0, 4.0, 2.2, 2.0, 3.4), ('hedge2', 5.0, 3.0, 1.5, 1.5, 2.0)],
                    trees=[('palm_free', 1.5, 1.0), ('palm_free', 23.5, 1.0), ('palm_small_free', 14.0, 3.5), ('ficus_free', 20.0, 5.0), ('ficus_free', 6.0, 4.5)]),
    # 6: dark grey cubic villa with thick white window frames, low dark railings, a tropical garden, date palms
    'villa_6': dict(W=26, D=28, seed=16, house_color=(0.30, 0.31, 0.32), wall='railing', door=4.0, door_kind='black',
                    gate=8.5, gate_kind='pattern', gate_w=3.4, gate_h=2.0, portal_h=2.4,
                    volumes=[(3, 4, 15, 10, 2)], windows=['black', 'glass'], bay=3.0, frames=True,
                    shrubs=[('hedge2', 13.0, 3.5, 2.0, 1.6, 1.6), ('hedge', 17.0, 3.0, 1.6, 1.4, 1.3), ('hedge2', 21.0, 3.5, 1.8, 1.6, 1.8),
                            ('hedge', 24.0, 3.2, 1.5, 1.3, 1.2)],
                    trees=[('palm_free', 15.5, 4.0), ('palm_free', 20.5, 6.0), ('palm_small_free', 24.0, 7.0)]),
    # 7: white cubic villa, stepped parapets, small windows; a long hedge wall with bougainvillea, two brown
    # garage doors and the door in the white wall, queen palms
    'villa_7': dict(W=32, D=30, seed=17, house_color=(0.95, 0.95, 0.94), wall='render', wall_h=2.6, door=12.5, door_kind='wood',
                    gate=7.5, gate_kind='wood', gate_w=3.2, gate_h=2.3,
                    volumes=[(6, 3, 7, 9, 2), (13, 4, 9, 8, 2), (9, 6, 4, 4, 3)], windows=['black'], bay=2.6, win_w=1.0,
                    openings=[(1.0, -0.01, 3.0, 0, 2.3, 'wood')],
                    hedge=('hedge', 1.4, 'top'), flowers=(0.85, 0.30, 0.55),
                    shrubs=[('bougain', 2.0, 2.6, 2.0, 1.2, 3.4), ('oleander', 22.0, 1.2, 2.0, 1.0, 1.2), ('oleander', 25.0, 1.2, 1.6, 1.0, 1.0)],
                    trees=[('palm_small_free', 18.0, 4.0), ('palm_small_free', 21.5, 5.0), ('palm_small_free', 25.0, 4.5), ('palm_free', 28.0, 6.0)]),
}

if MAIN:
    for name, v in VILLAS.items():
        if ONLY and name not in ONLY: continue
        build(name, v)
