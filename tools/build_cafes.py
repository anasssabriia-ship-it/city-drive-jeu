"""Cafés and restaurants of the rebuilt boulevard (tools/build_zone_buildings.py),
from OpenStreetMap, in the style of the cafés of boulevard Zerktouni (photo
of café Amistad): each one on the ground floor of the nearest rebuilt
building on a street, with
  - its name in lit white letters on a dark band above the ground floor,
  - a glazed front in white aluminium frames,
  - on the sidewalk, as space allows: a glazed veranda (lit ceiling), or an
    open terrace with big square white parasols; white chairs, round tables
    with cups and glasses, and customers sitting there (various clothes,
    skin tones, hair, headscarves).
The other shops get some variety: colored awnings, a few pharmacy crosses.

Writes a .glb (game coordinates), placed as a landmark in src/main.js.

Usage: python3 tools/build_cafes.py <tiles_dir> <zerktouni_buildings.json> <out.glb> <map.osm>...
"""
import sys, os, io, json, math
import xml.etree.ElementTree as ET
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_writer import GLB

tiles_dir, zones_json, out, osm_files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
rng = np.random.default_rng(21)
# Latitude / longitude -> game, and the offset of the map around the boulevard
# (as in tools/build_boulevard_zones.py)
G = lambda la, lo: (43.5 + (lo + 7.63247) * 92700 + 27.0, -409.5 + (33.60822 - la) * 110950 - 13.0)
KINDS = {'cafe': 'CAFÉ', 'restaurant': 'RESTAURANT', 'bar': 'CAFÉ', 'fast_food': 'SNACK', 'ice_cream': 'GLACIER'}

# --- Places from OpenStreetMap ------------------------------------------------------------------
places = {}
for f in osm_files:
    r = ET.parse(f).getroot()
    nodes = {n.get('id'): n for n in r.iter('node')}
    for el in list(r.iter('node')) + list(r.iter('way')):
        t = {x.get('k'): x.get('v') for x in el.findall('tag')}
        if t.get('amenity') not in KINDS: continue
        if el.tag == 'node':
            la, lo = float(el.get('lat')), float(el.get('lon'))
        else:
            pts = [nodes[nd.get('ref')] for nd in el.findall('nd') if nd.get('ref') in nodes]
            if not pts: continue
            la = sum(float(p.get('lat')) for p in pts) / len(pts)
            lo = sum(float(p.get('lon')) for p in pts) / len(pts)
        name = (t.get('name:fr') or t.get('name') or '').strip()
        places[el.tag + el.get('id')] = {'kind': t['amenity'], 'name': name or KINDS[t['amenity']], 'pos': np.array(G(la, lo))}
fronts = np.array(json.load(open(zones_json))['shopfronts'], float)   # ax az bx bz nx nz
print('places', len(places), 'shop fronts', len(fronts))

# --- Roads (free sidewalk depth in front of a shop) -----------------------------------------------
X0, Z0 = fronts[:, [0, 2]].min() - 30, fronts[:, [1, 3]].min() - 30
X1, Z1 = fronts[:, [0, 2]].max() + 30, fronts[:, [1, 3]].max() + 30
RES = 0.5
roads = np.zeros((int((Z1 - Z0) / RES), int((X1 - X0) / RES)), np.uint8)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'place_buildings.py')).read()
ns = {'json': json, 'struct': __import__('struct'), 'np': np}
exec(src[src.index('def read_glb'):src.index('def piece_in_zone')], ns)
for t in json.load(open(os.path.join(tiles_dir, 'tiles.json')))['tiles']:
    if t['maxX'] < X0 or t['minX'] > X1 or t['maxZ'] < Z0 or t['minZ'] > Z1: continue
    for name, tris in ns['read_glb'](os.path.join(tiles_dir, t['file'])):
        if 'roads_' not in name: continue
        for tri in tris:
            cv2.fillConvexPoly(roads, np.round((tri[:, [0, 2]] - [X0, Z0]) / RES * 4).astype(np.int32), 1, shift=2)


def road_at(p):
    i, j = int((p[1] - Z0) / RES), int((p[0] - X0) / RES)
    return 0 <= i < roads.shape[0] and 0 <= j < roads.shape[1] and roads[i, j]


def free_depth(a, d, n, s0, s1):
    """Sidewalk depth (m) in front of the facade between s0 and s1."""
    best = 9.0
    for s in np.linspace(s0, s1, 4):
        p = a + d * s
        t = 0.3
        while t < 9 and not road_at(p + n * t): t += 0.25
        best = min(best, t)
    return best - 0.7


# --- Assign places to shop fronts -------------------------------------------------------------------
A, Bp, N = fronts[:, 0:2], fronts[:, 2:4], fronts[:, 4:6]
D = Bp - A
Ls = np.linalg.norm(D, axis=1)
Ds = D / Ls[:, None]
used = {}   # front index -> [(s0, s1)]
cafes = []
for key, pl in sorted(places.items()):
    p = pl['pos']
    t = np.clip(((p - A) * Ds).sum(1), 0, Ls)
    dist = np.linalg.norm(A + Ds * t[:, None] - p, axis=1)
    for i in np.argsort(dist)[:6]:
        if dist[i] > 30: break
        L = Ls[i]
        W = min(L - 1.0, 9.0 + (4.0 if pl['kind'] == 'restaurant' else 2.0) * rng.random())
        if W < 4.5: continue
        s0 = float(np.clip(t[i] - W / 2, 0.5, L - 0.5 - W))
        if any(s0 < b and s0 + W > a for a, b in used.get(i, [])): continue
        used.setdefault(i, []).append((s0, s0 + W))
        cafes.append({**pl, 'front': int(i), 's0': s0, 'W': W})
        break
print('cafés placed', len(cafes), 'of', len(places))
if os.environ.get('CAFES_DEBUG'):
    for c in cafes:
        f = A[c['front']] + Ds[c['front']] * (c['s0'] + c['W'] / 2)
        print(f"  {c['kind']:10s} {c['name'][:28]:28s} at {c['pos'].round(0)} front {f.round(1)} out {N[c['front']].round(2)}")

# --- Materials ---------------------------------------------------------------------------------------
PALETTE = {
    'white': (238, 238, 232), 'offwhite': (226, 222, 210), 'alu': (215, 218, 220), 'dark': (40, 40, 42),
    'black': (22, 22, 24), 'wood': (110, 72, 44), 'concrete': (150, 148, 142), 'shoe': (35, 30, 28),
    'skin1': (232, 196, 160), 'skin2': (198, 150, 110), 'skin3': (140, 98, 70), 'hair_black': (25, 22, 20),
    'hair_brown': (80, 55, 35), 'hair_grey': (160, 158, 152), 'jeans': (55, 75, 110), 'trousers': (50, 50, 55),
    'beige': (190, 170, 135), 'coffee': (90, 55, 30), 'juice': (240, 150, 40), 'tea': (180, 120, 40),
    'red': (190, 40, 40), 'green': (40, 130, 70), 'blue': (40, 80, 160), 'orange': (225, 120, 30),
    'yellow': (235, 190, 40), 'teal': (30, 140, 140), 'bordeaux': (120, 30, 45), 'navy': (30, 40, 80),
    'pink': (220, 140, 160), 'lilac': (150, 120, 180), 'olive': (110, 120, 60), 'grey': (120, 122, 126),
}
SHIRTS = ['white', 'blue', 'red', 'green', 'navy', 'grey', 'beige', 'bordeaux', 'teal', 'black', 'olive', 'orange']
SCARVES = ['black', 'navy', 'pink', 'lilac', 'beige', 'bordeaux', 'teal', 'grey']
AWNINGS = ['red', 'green', 'blue', 'orange', 'bordeaux', 'navy', 'teal', 'yellow']
names = list(PALETTE)
pal = np.zeros((256, 256, 3), np.uint8)
for k, nm in enumerate(names):
    r, c = divmod(k, 16)
    pal[r * 16:(r + 1) * 16, c * 16:(c + 1) * 16] = PALETTE[nm]


def png(arr):
    b = io.BytesIO(); Image.fromarray(arr).save(b, 'PNG'); return b.getvalue()


def cell(nm):
    r, c = divmod(names.index(nm), 16)
    return ((c + 0.5) / 16, (r + 0.5) / 16)


# Signs: one row per café, 1024 x 64 px
ROWH = 64
sign = Image.new('RGB', (1024, ROWH * len(cafes) or ROWH), (24, 24, 26))
draw = ImageDraw.Draw(sign)
font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
for k, c in enumerate(cafes):
    text = c['name'].upper()
    size = 46
    while size > 14:
        font = ImageFont.truetype(font_path, size)
        w = draw.textlength(text, font=font)
        if w < 960: break
        size -= 2
    draw.text(((1024 - w) / 2, k * ROWH + (ROWH - size) / 2 - 4), text, font=font, fill=(250, 248, 240))
    draw.rectangle((0, k * ROWH, 1023, k * ROWH + 2), fill=(70, 70, 72))

glb = GLB()
glb.material('cafe_palette', texture=png(pal), roughness=0.7, nearest=True)
glb.material('cafe_glass', color=(0.55, 0.65, 0.68), alpha=0.12, roughness=0.05)
glb.material('cafe_window', color=(0.2, 0.17, 0.14), emissive=(0.22, 0.15, 0.08), roughness=0.15, metallic=0.3)
glb.material('cafe_sign', texture=png(np.asarray(sign)), emissive=(1, 1, 1), emissive_texture=True, roughness=0.5)
glb.material('cafe_light', color=(1, 0.95, 0.85), emissive=(1.0, 0.85, 0.6))
glb.material('cafe_neon', color=(0.2, 0.9, 0.3), emissive=(0.1, 0.9, 0.25))

# --- Geometry helpers (local frame: s along the facade, t out of it, y up) -----------------------------


class Frame:
    def __init__(self, o, u, n):
        self.o, self.u, self.n = np.asarray(o, float), np.asarray(u, float), np.asarray(n, float)

    def __call__(self, s, t, y):
        p = self.o + self.u * s + self.n * t
        return (p[0], y, p[1])


CELL = 250.0
here = [0, 0]   # cell of what is being built: one mesh per material and cell


def tris(mat, quads, uvs):
    pos, uv = [], []
    for q, w in zip(quads, uvs):
        pos += [q[0], q[1], q[2], q[0], q[2], q[3]]
        uv += [w[0], w[1], w[2], w[0], w[2], w[3]]
    glb.triangles(mat, pos, uv, mesh=f'{mat}_{here[0]}_{here[1]}')


def rbox(F, cx, ct, ang, w, d, y0, y1, color, mat='cafe_palette'):
    """Box centered at (cx, ct) of the frame, turned by ang, w across, d deep."""
    ca, sa = math.cos(ang), math.sin(ang)
    corner = lambda x, z: (cx + x * ca - z * sa, ct + x * sa + z * ca)
    c = [corner(-w / 2, -d / 2), corner(w / 2, -d / 2), corner(w / 2, d / 2), corner(-w / 2, d / 2)]
    lo = [F(*p, y0) for p in c]
    hi = [F(*p, y1) for p in c]
    quads = [hi, lo[::-1]] + [[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)]
    uv = [cell(color)] * 4 if mat == 'cafe_palette' else [(0, 0), (1, 0), (1, 1), (0, 1)]
    tris(mat, quads, [uv] * 6)


def cyl(F, cx, ct, r, y0, y1, color, seg=8):
    quads = []
    ring = [(cx + r * math.cos(2 * math.pi * k / seg), ct + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    for k in range(seg):
        a, b = ring[k], ring[(k + 1) % seg]
        quads.append([F(*a, y0), F(*b, y0), F(*b, y1), F(*a, y1)])
        quads.append([F(cx, ct, y1), F(*a, y1), F(*b, y1), F(cx, ct, y1)])
    tris('cafe_palette', quads, [[cell(color)] * 4] * len(quads))


def chair(F, cx, ct, ang):
    """White plastic chair, seat at (cx, ct), facing ang (0: +t)."""
    L = lambda x, z: (cx + x * math.cos(ang) - z * math.sin(ang), ct + x * math.sin(ang) + z * math.cos(ang))
    rbox(F, cx, ct, ang, 0.44, 0.42, 0.42, 0.47, 'white')
    bx, bt = L(0, -0.19)
    rbox(F, bx, bt, ang, 0.44, 0.05, 0.47, 0.88, 'white')
    for x, z in ((-0.19, -0.18), (0.19, -0.18), (-0.19, 0.18), (0.19, 0.18)):
        px, pt = L(x, z)
        rbox(F, px, pt, ang, 0.04, 0.04, 0, 0.42, 'white')


def person(F, cx, ct, ang):
    """Someone sitting on the chair at (cx, ct), facing ang."""
    L = lambda x, z: (cx + x * math.cos(ang) - z * math.sin(ang), ct + x * math.sin(ang) + z * math.cos(ang))
    skin = ['skin1', 'skin2', 'skin3'][rng.choice(3, p=[0.45, 0.4, 0.15])]
    shirt = SHIRTS[rng.integers(len(SHIRTS))]
    legs = ['jeans', 'trousers', 'beige', 'black'][rng.integers(4)]
    woman = rng.random() < 0.4
    scarf = woman and rng.random() < 0.55
    hair = ['hair_black', 'hair_brown', 'hair_grey'][rng.choice(3, p=[0.6, 0.3, 0.1])]
    rbox(F, *L(0, 0.17), ang, 0.36, 0.45, 0.47, 0.6, legs)                    # thighs
    for x in (-0.1, 0.1):
        rbox(F, *L(x, 0.42), ang, 0.12, 0.12, 0.06, 0.55, legs)               # shins
        rbox(F, *L(x, 0.47), ang, 0.11, 0.22, 0.0, 0.07, 'shoe')              # feet
    rbox(F, *L(0, -0.06), ang, 0.38, 0.22, 0.6, 1.13, shirt)                  # torso
    for x in (-0.24, 0.24):
        rbox(F, *L(x, -0.04), ang, 0.1, 0.12, 0.82, 1.1, shirt)               # upper arms
        rbox(F, *L(x * 0.85, 0.16), ang, 0.09, 0.32, 0.8, 0.88, skin if shirt != 'black' else shirt)  # forearms
    rbox(F, *L(0, -0.05), ang, 0.12, 0.12, 1.13, 1.19, skin)                  # neck
    rbox(F, *L(0, -0.04), ang, 0.2, 0.22, 1.19, 1.43, skin)                   # head
    if scarf:
        rbox(F, *L(0, -0.07), ang, 0.26, 0.24, 1.12, 1.47, SCARVES[rng.integers(len(SCARVES))])
    else:
        rbox(F, *L(0, -0.06), ang, 0.21, 0.22, 1.37, 1.46, hair)
        rbox(F, *L(0, -0.13), ang, 0.21, 0.08, 1.2 if woman else 1.28, 1.44, hair)


def table(F, cx, ct, dark):
    top = 'dark' if dark else 'white'
    cyl(F, cx, ct, 0.36, 0.72, 0.75, top, 10)
    cyl(F, cx, ct, 0.035, 0.03, 0.72, 'alu', 6)
    cyl(F, cx, ct, 0.22, 0.0, 0.03, 'alu', 8)
    for _ in range(rng.integers(1, 4)):   # cups and glasses
        a, r = rng.random() * 6.28, 0.18
        cyl(F, cx + r * math.cos(a), ct + r * math.sin(a), 0.04, 0.75, 0.83 + 0.04 * rng.random(),
            ['white', 'juice', 'tea', 'white'][rng.integers(4)], 6)


def parasol(F, cx, ct, size):
    rbox(F, cx, ct, 0, 0.5, 0.5, 0, 0.15, 'concrete')
    cyl(F, cx, ct, 0.04, 0.15, 2.75, 'white', 6)
    h0, h1, r = 2.3, 2.8, size / 2
    c = [(cx - r, ct - r), (cx + r, ct - r), (cx + r, ct + r), (cx - r, ct + r)]
    quads = [[F(*c[k], h0), F(*c[(k + 1) % 4], h0), F(cx, ct, h1), F(cx, ct, h1)] for k in range(4)]
    tris('cafe_palette', quads, [[cell('offwhite')] * 4] * 4)


def seating(F, s0, s1, t0, t1, fill):
    """Tables with chairs around them over [s0, s1] x [t0, t1]; some people."""
    dark = rng.random() < 0.4
    for s in np.arange(s0 + 0.9, s1 - 0.6, 1.9):
        for t in np.arange(t0 + 0.8, t1 - 0.5, 1.8):
            table(F, s, t, dark)
            for k in range(rng.choice([2, 3, 4], p=[0.4, 0.3, 0.3])):
                a = k * math.pi / 2 + (math.pi / 4 if rng.random() < 0.2 else 0)
                cs, ct = s + 0.62 * math.sin(a), t - 0.62 * math.cos(a)
                # local +z of chair and person is (-sin ang, cos ang): toward the table
                ang = math.atan2(-(s - cs), t - ct)
                chair(F, cs, ct, ang)
                if rng.random() < fill:
                    person(F, cs, ct, ang)
                    stats['people'] += 1


# --- Cafés -------------------------------------------------------------------------------------------
stats = {'veranda': 0, 'terrace': 0, 'front': 0, 'people': 0}
for k, c in enumerate(cafes):
    i = c['front']
    a, d, n = A[i], Ds[i], N[i]
    F = Frame(a, d, n)
    here[:] = [int(a[0] // CELL), int(a[1] // CELL)]
    s0, s1 = c['s0'], c['s0'] + c['W']
    depth = free_depth(a, d, n, s0, s1)
    # glazed front with frames, lit inside
    tris('cafe_window', [[F(s0, 0.06, 0.0), F(s1, 0.06, 0.0), F(s1, 0.06, 3.3), F(s0, 0.06, 3.3)]], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    for s in np.arange(s0, s1 + 0.01, (s1 - s0) / max(1, round((s1 - s0) / 2.4))):
        rbox(F, s, 0.1, 0, 0.12, 0.1, 0.0, 3.3, 'alu')
    rbox(F, (s0 + s1) / 2, 0.1, 0, s1 - s0, 0.1, 3.2, 3.32, 'alu')
    # name band
    # glTF texture coordinates start at the top left of the image
    v_top, v_bottom = k * ROWH / sign.height, (k + 1) * ROWH / sign.height
    rbox(F, (s0 + s1) / 2, 0.25, 0, s1 - s0, 0.4, 3.32, 4.22, 'black')
    # read from the sidewalk: the text runs to the right of someone facing the wall
    u0, u1 = (0, 1) if d @ np.array([n[1], -n[0]]) > 0 else (1, 0)
    tris('cafe_sign', [[F(s0, 0.46, 3.38), F(s1, 0.46, 3.38), F(s1, 0.46, 4.16), F(s0, 0.46, 4.16)]],
         [[(u0, v_bottom), (u1, v_bottom), (u1, v_top), (u0, v_top)]])
    fill = 0.55 + 0.3 * rng.random()
    if depth >= 3.2 and rng.random() < 0.55:
        # glazed veranda on the sidewalk
        dv = min(depth - 0.3, 4.5)
        stats['veranda'] += 1
        rbox(F, (s0 + s1) / 2, dv / 2 + 0.1, 0, s1 - s0, dv, 2.7, 2.85, 'white')
        lamps = [[F(s, t - 0.15, 2.69), F(s + 0.3, t - 0.15, 2.69), F(s + 0.3, t + 0.15, 2.69), F(s, t + 0.15, 2.69)]
                 for s in np.arange(s0 + 0.8, s1 - 0.6, 1.6) for t in (dv * 0.35, dv * 0.75)]
        tris('cafe_light', lamps, [[(0, 0), (1, 0), (1, 1), (0, 1)]] * len(lamps))
        for s in np.arange(s0, s1 + 0.01, (s1 - s0) / max(1, round((s1 - s0) / 1.6))):
            rbox(F, s, dv + 0.1, 0, 0.08, 0.08, 0, 2.7, 'white')
        for t in np.arange(0.1, dv + 0.11, dv / 2):
            for s in (s0, s1): rbox(F, s, t, 0, 0.08, 0.08, 0, 2.7, 'white')
        rbox(F, (s0 + s1) / 2, dv + 0.1, 0, s1 - s0, 0.08, 0.0, 0.35, 'white')
        glass = [[F(s0, dv + 0.1, 0.35), F(s1, dv + 0.1, 0.35), F(s1, dv + 0.1, 2.7), F(s0, dv + 0.1, 2.7)],
                 [F(s0, 0.1, 0.0), F(s0, dv + 0.1, 0.0), F(s0, dv + 0.1, 2.7), F(s0, 0.1, 2.7)],
                 [F(s1, dv + 0.1, 0.0), F(s1, 0.1, 0.0), F(s1, 0.1, 2.7), F(s1, dv + 0.1, 2.7)]]
        tris('cafe_glass', glass, [[(0, 0), (1, 0), (1, 1), (0, 1)]] * 3)
        seating(F, s0, s1, 0.2, dv, fill)
    elif depth >= 2.0:
        # open terrace with big square parasols
        stats['terrace'] += 1
        dt = min(depth, 5.5)
        seating(F, s0, s1, 0.3, dt, fill)
        for s in np.arange(s0 + 1.8, s1 - 1.0, 3.6):
            parasol(F, s, dt / 2 + 0.2, min(3.2, dt))
    else:
        stats['front'] += 1

# --- Variety on the other shops: awnings, pharmacies ------------------------------------------------
awnings = pharmacies = 0
for i in range(len(fronts)):
    a, d, n, L = A[i], Ds[i], N[i], Ls[i]
    F = Frame(a, d, n)
    here[:] = [int(a[0] // CELL), int(a[1] // CELL)]
    taken = used.get(i, [])
    for s in np.arange(1.0, L - 6.0, 7.0):
        if any(s < b + 1 and s + 6 > a0 - 1 for a0, b in taken): continue
        r = rng.random()
        if r < 0.3:
            w = 3.2 * rng.integers(1, 3)
            col = AWNINGS[rng.integers(len(AWNINGS))]
            q = [[F(s, 0.1, 3.25), F(s + w, 0.1, 3.25), F(s + w, 1.4, 2.65), F(s, 1.4, 2.65)],
                 [F(s, 1.4, 2.65), F(s + w, 1.4, 2.65), F(s + w, 1.4, 2.4), F(s, 1.4, 2.4)]]
            tris('cafe_palette', q, [[cell(col)] * 4] * 2)
            awnings += 1
        elif r < 0.33:
            # pharmacy: green cross sign out from the wall
            rbox(F, s + 1.0, 0.45, 0, 0.12, 0.7, 3.3, 4.0, 'green', 'cafe_neon')
            pharmacies += 1

glb.write(out)
print(stats, 'awnings', awnings, 'pharmacies', pharmacies, 'size', os.path.getsize(out) // 1024, 'KB')
