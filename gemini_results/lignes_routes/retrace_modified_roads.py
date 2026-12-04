"""Retracage propre (v2) des lignes de routes sur les 6 quartiers modifies
(zone24, zone29, bourgogne, bourgogne2, bourgogne3, bourgogne4).

Approche hybride complete :
  1. Veritable emprise d'asphalte R extraite des tuiles export_unreal/tuiles/*.glb
  2. Detection stricte des vrais ronds-points circulaires (circularite >= 0.87,
     variance radiale <= 11%, rayon 3.5..22 m) -> anneaux concentriques lisses
  3. Graphe topologique assets/roads.json (hors routes_fermees.json) fusionne en
     chaines colineaires continues
  4. Reprise automatique par squelette morphologique (skimage) de TOUTES les
     chaussees d'asphalte non couvertes par roads.json (notamment les deux sens
     du Bd Zerktouni et les boulevards divises a terre-plein), avec detection
     automatique des chaussees a sens unique paralleles !
  5. Recentrage exact de chaque axe sur le vrai milieu de la chaussee R par
     lancer de rayons perpendiculaires gauche/droite (resolution 0,20 m)
  6. Hierarchie lisible :
     - < 5.2 m : ruelles sans marquage
     - 5.2..7.8 m : axe median pointille (3m / 5m) propre
     - >= 7.8 m : rives continues (12 cm a 0.32 m du bord, ouvertes aux rues
       transversales) + voies pointillees (3m / 5m) + double ligne continue sur
       les grands boulevards bidirectionnels >= 12.8 m
     - Passages pietons zebres aux grands carrefours & ronds-points (espaces >= 45m)
       avec coupure nette des lignes de voie a travers chaque passage.
"""
import json, math, struct, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, MultiLineString, Point, box, shape
from shapely.ops import unary_union, substring
from shapely import STRtree, make_valid
from scipy import ndimage
from scipy.ndimage import gaussian_filter1d, median_filter
from skimage import morphology
from PIL import Image, ImageDraw, ImageFont

t0 = time.time()
def log(msg):
    print(f"[{time.time()-t0:5.1f}s] {msg}", flush=True)

ROOT = Path(r'C:\dev\game')
EX = ROOT / 'export_unreal'
OUT = Path(r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\road_retrace')
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB

def iter_polys(g):
    if g.is_empty:
        return
    if g.geom_type == 'Polygon':
        yield g
    elif hasattr(g, 'geoms'):
        for sub in g.geoms:
            yield from iter_polys(sub)

# ---------------------------------------------------------------------------
# 1. Load the 6 modified neighborhood zones & existing redone zones to exclude
# ---------------------------------------------------------------------------
zones_cfg = json.loads((ROOT / 'tools/zone24/zones.json').read_text(encoding='utf8'))
zone_polys = {}
zone_boxes = {}
for z in zones_cfg:
    d = json.loads((ROOT / z['json']).read_text(encoding='utf8'))
    pts = d.get('pts')
    xs, ys = [], []
    def collect(o):
        if isinstance(o, list):
            if len(o) == 2 and all(isinstance(v, (int, float)) for v in o):
                xs.append(o[0]); ys.append(o[1])
            else:
                for it in o: collect(it)
        elif isinstance(o, dict):
            for v in o.values(): collect(v)
    collect(d)
    zone_boxes[z['nom']] = (min(xs), min(ys), max(xs), max(ys))
    p = make_valid(Polygon(pts)) if (pts and len(pts) >= 3) else box(min(xs), min(ys), max(xs), max(ys))
    if 'vider' in d and isinstance(d['vider'], dict):
        try:
            p = unary_union([p, make_valid(shape(d['vider']))])
        except Exception:
            pass
    zone_polys[z['nom']] = p

TARGET_RAW = unary_union(list(zone_polys.values())).buffer(65.0, join_style=2)
exclude_geoms = []
for zp in sorted(ROOT.glob('tools/**/zone_marquage.json')):
    try:
        exclude_geoms.append(make_valid(shape(json.loads(zp.read_text(encoding='utf8')))))
    except Exception:
        pass
EXCLUDE = unary_union(exclude_geoms).buffer(1.0) if exclude_geoms else Polygon()
TARGET = TARGET_RAW.difference(EXCLUDE)
TX0, TY0, TX1, TY1 = TARGET.bounds
log(f"Target modified region bounds: X=[{TX0:.0f},{TX1:.0f}] Y=[{TY0:.0f},{TY1:.0f}] area={TARGET.area/1e4:.1f}ha")

# ---------------------------------------------------------------------------
# 2. Load real road asphalt polygons from export_unreal/tuiles/*.glb
# ---------------------------------------------------------------------------
man = json.loads((EX / 'manifeste.json').read_text(encoding='utf8'))
PAD = 65.0
road_polys = []
road_tris_np = []
sidewalk_tris_np = []
road_zs = []

for t in man['tuiles']:
    b = t['bornes']
    if b[1] < TX0 - PAD or b[0] > TX1 + PAD or b[3] < TY0 - PAD or b[2] > TY1 + PAD:
        continue
    g = GLB(EX / t['fichier'])
    o = t['origine']
    for node, prim, P, ids in g.geometry((0, 0, 0)):
        is_road = ('roads_' in node) and not any(k in node for k in ('footway', 'pedestrian', 'path', 'steps', 'track'))
        is_sw = ('sidewalk' in node.lower()) or ('trottoir' in node.lower()) or ('footway' in node)
        if not (is_road or is_sw):
            continue
        P = np.asarray(P, float)
        I = np.asarray(ids).reshape(-1, 3)
        c2 = np.stack([P[:, 0] + o[0], P[:, 2] + o[2]], axis=-1)
        tris = c2[I]
        mn = tris.min(axis=1); mx = tris.max(axis=1)
        keep = (mx[:, 0] >= TX0 - PAD) & (mn[:, 0] <= TX1 + PAD) & (mx[:, 1] >= TY0 - PAD) & (mn[:, 1] <= TY1 + PAD)
        tris_k = tris[keep]
        if len(tris_k) == 0:
            continue
        if is_road:
            road_tris_np.append(tris_k)
            road_zs.append((P[:, 1] + o[1])[I[keep]].ravel())
            for tri in tris_k:
                area2 = abs((tri[1, 0] - tri[0, 0]) * (tri[2, 1] - tri[0, 1]) - (tri[2, 0] - tri[0, 0]) * (tri[1, 1] - tri[0, 1]))
                if area2 > 2e-4:
                    road_polys.append(Polygon(tri))
        else:
            sidewalk_tris_np.append(tris_k)

road_tris_np = np.concatenate(road_tris_np, axis=0)
sidewalk_tris_np = np.concatenate(sidewalk_tris_np, axis=0) if sidewalk_tris_np else np.zeros((0, 3, 2))
Z_ROAD = float(np.median(np.concatenate(road_zs)))
Z_MARQ = Z_ROAD + 0.018
log(f"Loaded {len(road_tris_np)} road tris (Z_ROAD={Z_ROAD:.3f}m, Z_MARQ={Z_MARQ:.3f}m)")

R_FULL = make_valid(unary_union(road_polys).buffer(0.06, join_style=2).buffer(-0.06, join_style=2))
R_CLIP = R_FULL.buffer(-0.18, join_style=2)
R_TARGET = R_FULL.intersection(TARGET)
shapely.prepare(R_FULL)
shapely.prepare(R_CLIP)
shapely.prepare(TARGET)
log(f"Real road asphalt area in target: {R_TARGET.area/1e4:.2f} ha")

# ---------------------------------------------------------------------------
# 3. High-resolution 0.25 m raster of R_FULL for curb raycasting & skeleton fallback
# ---------------------------------------------------------------------------
RES = 0.25
RX0, RY0, RX1, RY1 = R_FULL.bounds
RW = int((RX1 - RX0) / RES) + 6
RH = int((RY1 - RY0) / RES) + 6
im_r = Image.new('L', (RW, RH), 0)
dr_r = ImageDraw.Draw(im_r)
def w2px(x, y):
    return ((x - RX0) / RES + 2.0, (y - RY0) / RES + 2.0)
def px2w(r, c):
    return (RX0 + (c - 2.0) * RES, RY0 + (r - 2.0) * RES)

for poly in iter_polys(R_FULL):
    dr_r.polygon([w2px(*c) for c in poly.exterior.coords], fill=1)
    for hole in poly.interiors:
        dr_r.polygon([w2px(*c) for c in hole.coords], fill=0)

M_ROAD = np.asarray(im_r, dtype=bool)
log(f"Rasterized asphalt mask: {RW}x{RH} @ {RES}m/px")

def is_asphalt(x, y):
    c = int((x - RX0) / RES + 2.0)
    r = int((y - RY0) / RES + 2.0)
    return 0 <= r < RH and 0 <= c < RW and bool(M_ROAD[r, c])

def cast_curb(pt, dir_vec, max_d=24.0, step=0.25):
    if not is_asphalt(pt[0], pt[1]):
        return 0.0
    steps = int(max_d / step)
    s_vals = np.arange(1, steps + 1, dtype=np.float64) * step
    xs = pt[0] + dir_vec[0] * s_vals
    ys = pt[1] + dir_vec[1] * s_vals
    cs = ((xs - RX0) / RES + 2.0).astype(np.int32)
    rs = ((ys - RY0) / RES + 2.0).astype(np.int32)
    valid = (rs >= 0) & (rs < RH) & (cs >= 0) & (cs < RW)
    inside = np.zeros(steps, dtype=bool)
    inside[valid] = M_ROAD[rs[valid], cs[valid]]
    out_idx = np.flatnonzero(~inside)
    if len(out_idx) == 0:
        return max_d
    return float(s_vals[out_idx[0]]) - step * 0.5

def has_parallel_carriageway(pt, dir_vec, curb_d):
    """Detect if there is another carriageway >= 5.5m wide just across a narrow 0.6..7.5m median."""
    # Start probing past the curb
    s = curb_d + 0.6
    found_other = False
    other_start = 0.0
    while s < curb_d + 8.0:
        p = pt + dir_vec * s
        if is_asphalt(p[0], p[1]):
            found_other = True
            other_start = s
            break
        s += 0.5
    if not found_other:
        return False
    # Measure width of the adjacent carriageway
    w_other = cast_curb(pt + dir_vec * other_start, dir_vec, max_d=18.0)
    return w_other >= 5.0

# ---------------------------------------------------------------------------
# 4. STRICT Roundabout Detection (ONLY true circular roundabouts!)
# ---------------------------------------------------------------------------
roundabouts = []
for poly in iter_polys(R_FULL):
    for ring in poly.interiors:
        hp = Polygon(ring)
        if not hp.intersects(TARGET.buffer(30.0)):
            continue
        area = hp.area
        perim = hp.length
        if area < 35.0 or area > 1600.0 or perim < 1e-3:
            continue
        circ = 4.0 * math.pi * area / (perim * perim)
        # Square = 0.785, triangle = 0.60, TRUE roundabout circle >= 0.87!
        if circ < 0.87:
            continue
        r_eq = math.sqrt(area / math.pi)
        if r_eq < 3.5 or r_eq > 22.0:
            continue
        # Check radial uniformity around centroid (excludes rounded rectangles & ovals!)
        c = np.array([hp.centroid.x, hp.centroid.y])
        ext = LineString(hp.exterior.coords)
        n_ang = 72
        radii = []
        ws = []
        valid_out = 0
        for k in range(n_ang):
            p0 = np.array(ext.interpolate(ext.length * k / n_ang).coords[0])
            dvec = p0 - c
            dn = np.linalg.norm(dvec)
            if dn < 1e-3: continue
            radii.append(dn)
            dvec /= dn
            p_start = p0 + dvec * 0.35
            if is_asphalt(p_start[0], p_start[1]):
                valid_out += 1
                dist = cast_curb(p_start, dvec, max_d=24.0) + 0.35
                if dist < 21.0:
                    ws.append(dist)
        if len(radii) < 20:
            continue
        rad_cv = float(np.std(radii) / (np.mean(radii) + 1e-6))
        if rad_cv > 0.11:
            continue
        if valid_out < n_ang * 0.82 or len(ws) < 12:
            continue
        w_rb = float(np.percentile(ws, 35))
        if w_rb < 5.5 or w_rb > 18.0:
            continue
        hp_smooth = hp.buffer(0.3, join_style=1, quad_segs=24).buffer(-0.3, join_style=1, quad_segs=24)
        outer_zone = hp_smooth.buffer(w_rb + 1.8, join_style=1, quad_segs=24)
        roundabouts.append({
            'hole': hp_smooth, 'center': c, 'r_in': r_eq, 'w_rb': w_rb, 'outer_zone': outer_zone, 'circ': circ
        })

# Filter out small splitter islands sitting right next to a true roundabout (within 32m)
roundabouts.sort(key=lambda x: -(x['circ'] * 10.0 + x['r_in']))
filtered_rb = []
for rb in roundabouts:
    if rb['r_in'] < 6.0 and rb['circ'] < 0.91:
        continue
    if any(np.linalg.norm(rb['center'] - o['center']) < 32.0 for o in filtered_rb):
        continue
    filtered_rb.append(rb)
roundabouts = filtered_rb

log(f"Detected {len(roundabouts)} TRUE circular roundabouts:")
for rb in roundabouts:
    log(f"  RB center=({rb['center'][0]:.1f},{rb['center'][1]:.1f}) r_in={rb['r_in']:.1f}m w_rb={rb['w_rb']:.1f}m")

RB_EXCLUSION = unary_union([rb['outer_zone'] for rb in roundabouts]) if roundabouts else Polygon()
shapely.prepare(RB_EXCLUSION)

# ---------------------------------------------------------------------------
# 5. Load roads.json graph + merge collinear chains
# ---------------------------------------------------------------------------
rd = json.loads((ROOT / 'assets/roads.json').read_text(encoding='utf8'))
closed_ids = set()
cf = EX / 'routes_fermees.json'
if cf.exists():
    cd = json.loads(cf.read_text(encoding='utf8'))
    if isinstance(cd, dict):
        for v in cd.values():
            if isinstance(v, list):
                closed_ids.update(int(x) for x in v if isinstance(x, (int, float)))
    elif isinstance(cd, list):
        closed_ids.update(int(x) for x in cd if isinstance(x, (int, float)))

nodes_xy = {i: np.array(p, dtype=float) / 10.0 for i, p in enumerate(rd['nodes'])}
edges = []
adj = defaultdict(list)

for ei, e in enumerate(rd['edges']):
    if ei in closed_ids:
        continue
    u, v, w10, is_major, oneway = e[0], e[1], e[2], e[3], e[4]
    pts = np.array(e[5:], dtype=float).reshape(-1, 2) / 10.0
    if len(pts) < 2:
        continue
    if pts[:, 0].max() < TX0 - PAD or pts[:, 0].min() > TX1 + PAD or pts[:, 1].max() < TY0 - PAD or pts[:, 1].min() > TY1 + PAD:
        continue
    line = LineString(pts)
    if line.length < 1.5:
        continue
    n_samp = max(3, min(15, int(line.length / 4.0) + 1))
    hits = sum(1 for k in range(n_samp) if is_asphalt(*line.interpolate(line.length * k / (n_samp - 1)).coords[0]))
    if hits < n_samp * 0.55:
        continue
    if not RB_EXCLUSION.is_empty:
        in_rb = sum(1 for k in range(n_samp) if RB_EXCLUSION.contains(line.interpolate(line.length * k / (n_samp - 1))))
        if in_rb >= n_samp * 0.75 and line.length < 60.0:
            continue
    idx = len(edges)
    edges.append({
        'id': idx, 'u': u, 'v': v, 'pts': pts, 'w': w10 / 10.0,
        'major': bool(is_major), 'oneway': (oneway != 0), 'len': line.length
    })
    adj[u].append((idx, 0))
    adj[v].append((idx, 1))

def edge_out_dir(eid, side):
    pts = edges[eid]['pts']
    if side == 0:
        p0 = pts[0]
        for p in pts[1:]:
            d = p - p0
            if np.linalg.norm(d) >= 3.0: return d / np.linalg.norm(d)
        d = pts[-1] - p0
    else:
        p0 = pts[-1]
        for p in pts[-2::-1]:
            d = p - p0
            if np.linalg.norm(d) >= 3.0: return d / np.linalg.norm(d)
        d = pts[0] - p0
    return d / (np.linalg.norm(d) + 1e-9)

paired_next = {}
junction_nodes = []  # (xy, max_w, is_major_j, bws)

for nid, inc in adj.items():
    if len(inc) >= 3:
        bws = [edges[eid]['w'] for eid, _ in inc]
        junction_nodes.append((nodes_xy[nid], max(bws), sum(1 for eid, _ in inc if edges[eid]['w'] >= 9.0) >= 2, bws))
    if len(inc) < 2:
        continue
    cand = []
    for i in range(len(inc)):
        e1, s1 = inc[i]; d1 = edge_out_dir(e1, s1)
        for j in range(i + 1, len(inc)):
            e2, s2 = inc[j]
            if e1 == e2: continue
            d2 = edge_out_dir(e2, s2)
            dot = float(np.clip(d1 @ d2, -1.0, 1.0))
            turn = math.acos(max(-1.0, min(1.0, -dot)))
            if turn > math.radians(32.0): continue
            w1, w2 = edges[e1]['w'], edges[e2]['w']
            ratio = max(w1, w2) / max(min(w1, w2), 0.1)
            if ratio > 1.45: continue
            if edges[e1]['oneway'] != edges[e2]['oneway']: continue
            cand.append((turn + (ratio - 1.0) * 0.4, (e1, s1), (e2, s2)))
    cand.sort(key=lambda x: x[0])
    used = set()
    for _, k1, k2 in cand:
        if k1 not in used and k2 not in used:
            paired_next[k1] = k2; paired_next[k2] = k1
            used.add(k1); used.add(k2)

visited_edges = set()
chains = []

def trace_chain(start_e):
    curr_e, enter_side = start_e, 0
    seen = {start_e}
    while (curr_e, enter_side) in paired_next:
        ne, ns = paired_next[(curr_e, enter_side)]
        if ne in seen: break
        seen.add(ne); curr_e = ne; enter_side = 1 - ns
    pts_list, ws_list, ow_votes = [], [], []
    e, in_s = curr_e, enter_side
    while True:
        if e in visited_edges: break
        visited_edges.add(e)
        ed = edges[e]
        p = ed['pts'] if in_s == 0 else ed['pts'][::-1]
        pts_list.append(p[1:] if pts_list else p)
        ws_list.append((ed['w'], ed['len']))
        ow_votes.append((ed['oneway'], ed['len']))
        out_s = 1 - in_s
        if (e, out_s) not in paired_next: break
        ne, ns = paired_next[(e, out_s)]
        if ne in visited_edges: break
        e, in_s = ne, ns
    if not pts_list: return None
    pts = np.vstack(pts_list)
    tot_len = sum(l for _, l in ws_list)
    w_nom = sum(w * l for w, l in ws_list) / max(tot_len, 1e-6)
    ow = sum(l for flag, l in ow_votes if flag) > tot_len * 0.55
    return {'pts': pts, 'w_nom': w_nom, 'oneway': ow, 'source': 'graph'}

for ed in sorted(edges, key=lambda x: -x['w']):
    if ed['id'] not in visited_edges:
        ch = trace_chain(ed['id'])
        if ch is not None and len(ch['pts']) >= 2:
            chains.append(ch)

log(f"Graph chains from roads.json: {len(chains)}")

# ---------------------------------------------------------------------------
# 6. SKELETON FALLBACK for ALL asphalt carriageways missing from roads.json
#    (e.g. both halves of Bd Zerktouni north, SW Bourgogne divided blvd, etc.!)
# ---------------------------------------------------------------------------
# Paint coverage mask of existing graph chains + roundabouts onto a raster
im_cov = Image.new('L', (RW, RH), 0)
dr_cov = ImageDraw.Draw(im_cov)
for ch in chains:
    L = LineString(ch['pts'])
    buf = L.buffer(max(3.5, ch['w_nom'] * 0.65), cap_style=2)
    for poly in iter_polys(buf):
        dr_cov.polygon([w2px(*c) for c in poly.exterior.coords], fill=1)
for rb in roundabouts:
    for poly in iter_polys(rb['outer_zone']):
        dr_cov.polygon([w2px(*c) for c in poly.exterior.coords], fill=1)

M_COV = np.asarray(im_cov, dtype=bool)
# Find uncovered asphalt carriageways (opened slightly to avoid tiny edge slivers)
M_OPEN = ndimage.binary_opening(M_ROAD, morphology.disk(2))
DT_ROAD = ndimage.distance_transform_edt(M_OPEN) * RES
SQ_ALL = morphology.skeletonize(M_OPEN) & (DT_ROAD >= 2.1) & (~M_COV)

# Split uncovered skeleton into clean ordered branches at junction pixels (deg >= 3)
K_sq = ndimage.convolve(SQ_ALL.astype(np.int32), np.ones((3, 3), dtype=np.int32), mode='constant') - 1
sq_nodes = SQ_ALL & ((K_sq >= 3) | (K_sq == 1))
lab_sn, n_sn = ndimage.label(SQ_ALL & (K_sq >= 3), np.ones((3, 3)))
for k in range(1, n_sn + 1):
    rc = ndimage.center_of_mass(lab_sn == k)
    xy = np.array(px2w(rc[0], rc[1]))
    w_est = float(DT_ROAD[int(round(rc[0])), int(round(rc[1]))]) * 2.0
    junction_nodes.append((xy, max(w_est, 8.0), w_est >= 9.0, [w_est, w_est, w_est]))

sq_branches = SQ_ALL & ~ndimage.binary_dilation(SQ_ALL & (K_sq >= 3), np.ones((3, 3)))
lab_sb, n_sb = ndimage.label(sq_branches, np.ones((3, 3)))

def order_skeleton_pixels(pts_rc):
    S = set(map(tuple, pts_rc))
    def nbrs(p):
        r, c = p
        return [(r + dr, c + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr or dc) and (r + dr, c + dc) in S]
    start = next((p for p in S if len(nbrs(p)) <= 1), next(iter(S)))
    path = [start]; seen = {start}
    while True:
        nx = [q for q in nbrs(path[-1]) if q not in seen]
        if not nx: break
        path.append(nx[0]); seen.add(nx[0])
    return path

# Collect raw skeleton branches & merge collinear skeleton branches across small gaps (up to 14m across T-junctions!)
raw_sq_branches = []
for k in range(1, n_sb + 1):
    pts_rc = np.argwhere(lab_sb == k)
    if len(pts_rc) < 28:  # < ~7m
        continue
    ord_rc = order_skeleton_pixels(pts_rc)
    pts_w = np.array([px2w(r, c) for r, c in ord_rc])
    ws = np.array([DT_ROAD[r, c] * 2.0 for r, c in ord_rc])
    L = LineString(pts_w).simplify(0.25)
    if L.length < 7.5:
        continue
    raw_sq_branches.append({
        'pts': np.array(L.coords), 'w': float(np.median(ws)), 'len': L.length
    })

# Greedily stitch collinear skeleton branches whose endpoints are within 14m and aligned (< 26 deg)
def dir_at_end(pts, at_start):
    if at_start:
        p0 = pts[0]
        for p in pts[1:]:
            d = p - p0
            if np.linalg.norm(d) >= 3.0: return d / np.linalg.norm(d)
        d = pts[-1] - p0
    else:
        p0 = pts[-1]
        for p in pts[-2::-1]:
            d = p - p0
            if np.linalg.norm(d) >= 3.0: return d / np.linalg.norm(d)
        d = pts[0] - p0
    return d / (np.linalg.norm(d) + 1e-9)

used_sq = [False] * len(raw_sq_branches)
sq_chains_added = 0
for i in sorted(range(len(raw_sq_branches)), key=lambda x: -raw_sq_branches[x]['len']):
    if used_sq[i]: continue
    used_sq[i] = True
    cur_pts = raw_sq_branches[i]['pts'].copy()
    cur_w = raw_sq_branches[i]['w']
    # Extend both ends greedily
    for side in (1, 0):  # 1=append to end, 0=prepend to start
        while True:
            end_pt = cur_pts[-1] if side == 1 else cur_pts[0]
            # Forward direction of travel out of end_pt
            fwd = -dir_at_end(cur_pts, at_start=(side == 0))
            best = None
            for j, br in enumerate(raw_sq_branches):
                if used_sq[j]: continue
                if max(cur_w, br['w']) / max(min(cur_w, br['w']), 0.1) > 1.45: continue
                for b_start in (True, False):
                    bp = br['pts'][0] if b_start else br['pts'][-1]
                    gap_v = bp - end_pt
                    gap_d = np.linalg.norm(gap_v)
                    if gap_d > 15.0 or gap_d < 0.1: continue
                    gap_dir = gap_v / gap_d
                    if float(fwd @ gap_dir) < math.cos(math.radians(26.0)): continue
                    # Continuing direction into br
                    b_fwd = dir_at_end(br['pts'], at_start=b_start)
                    if float(fwd @ b_fwd) < math.cos(math.radians(28.0)): continue
                    # Check midpoint of gap is on asphalt!
                    mid = (end_pt + bp) * 0.5
                    if not is_asphalt(mid[0], mid[1]): continue
                    score = gap_d + (1.0 - float(fwd @ b_fwd)) * 20.0
                    if best is None or score < best[0]:
                        best = (score, j, b_start)
            if best is None:
                break
            _, j, b_start = best
            used_sq[j] = True
            add_p = raw_sq_branches[j]['pts'] if b_start else raw_sq_branches[j]['pts'][::-1]
            cur_pts = np.vstack([cur_pts, add_p]) if side == 1 else np.vstack([add_p[::-1], cur_pts])
            cur_w = 0.5 * (cur_w + raw_sq_branches[j]['w'])
    chains.append({'pts': cur_pts, 'w_nom': cur_w, 'oneway': False, 'source': 'skeleton'})
    sq_chains_added += 1

log(f"Added {sq_chains_added} skeleton fallback chains (total chains: {len(chains)})")

# ---------------------------------------------------------------------------
# 7. Paint helpers
# ---------------------------------------------------------------------------
paint_polys = []
crosswalk_boxes = []
crosswalk_centers = []

def add_strip(pts_xy, width):
    if len(pts_xy) < 2: return
    L = LineString(pts_xy)
    if L.length < 0.30: return
    p = L.buffer(width * 0.5, cap_style=2, join_style=1, quad_segs=4)
    if not p.is_empty:
        paint_polys.append(p)

def add_dashed(pts_xy, width=0.14, dash=3.0, gap=5.0, phase=0.0):
    if len(pts_xy) < 2: return
    L = LineString(pts_xy)
    tot = L.length
    if tot < 1.5: return
    period = dash + gap
    s = -phase % period
    if s > dash:
        s -= period
    while s < tot:
        a = max(0.0, s)
        b = min(tot, s + dash)
        if b - a >= 0.75:
            sub = substring(L, a, b)
            p = sub.buffer(width * 0.5, cap_style=2, join_style=1, quad_segs=3)
            if not p.is_empty:
                paint_polys.append(p)
        s += period

def add_crosswalk(center, tangent, normal, oneway=False, depth=3.0):
    # Prevent crowded crosswalks: >= 45m along same road direction, >= 10m any direction
    for oc, ot in crosswalk_centers:
        dist = np.linalg.norm(center - oc)
        if dist < 10.0:
            return False
        if dist < 45.0 and abs(float(tangent @ ot)) > 0.72:
            return False
    ls = [cast_curb(center + tangent * u, -normal, max_d=18.0) for u in (-1.2, 0.0, 1.2)]
    rs = [cast_curb(center + tangent * u, +normal, max_d=18.0) for u in (-1.2, 0.0, 1.2)]
    dl = float(min(ls)); dr = float(min(rs))
    span = dl + dr
    if span < 6.2 or span > 22.0 or dl < 1.8 or dr < 1.8:
        return False
    crosswalk_centers.append((center.copy(), tangent.copy()))

    a_start = -dl + 0.38
    a_end = dr - 0.38
    avail = a_end - a_start
    bar_w = 0.50
    n_bars = max(4, int(round((avail + 0.50) / 1.00)))
    step = (avail - bar_w) / max(n_bars - 1, 1)
    if step < 0.82:
        n_bars = max(4, int(avail / 0.96))
        step = (avail - bar_w) / max(n_bars - 1, 1)

    t0_, t1_ = -depth * 0.5, +depth * 0.5
    for i in range(n_bars):
        o0 = a_start + i * step
        o1 = o0 + bar_w
        paint_polys.append(Polygon([
            center + tangent * t0_ + normal * o0,
            center + tangent * t1_ + normal * o0,
            center + tangent * t1_ + normal * o1,
            center + tangent * t0_ + normal * o1,
        ]))

    # Exclusion box so lane dividers stop cleanly before & after crosswalk!
    crosswalk_boxes.append(Polygon([
        center + tangent * (t0_ - 1.3) + normal * (-dl - 0.6),
        center + tangent * (t1_ + 1.3) + normal * (-dl - 0.6),
        center + tangent * (t1_ + 1.3) + normal * (dr + 0.6),
        center + tangent * (t0_ - 1.3) + normal * (dr + 0.6),
    ]))
    return True

# ---------------------------------------------------------------------------
# 8. Draw TRUE Roundabouts (concentric smooth rings!)
# ---------------------------------------------------------------------------
for rb in roundabouts:
    hp = rb['hole']; w_rb = rb['w_rb']
    in_ring = hp.buffer(0.35, join_style=1, quad_segs=28).exterior
    add_strip(np.array(in_ring.coords), width=0.14)

    n_lanes = max(2, min(3, int(round(w_rb / 3.6))))
    for k in range(1, n_lanes):
        off = w_rb * (k / n_lanes)
        lane_ring = hp.buffer(off, join_style=1, quad_segs=28).exterior
        add_dashed(np.array(lane_ring.coords), width=0.14, dash=2.2, gap=3.0, phase=0.0)

    out_ring = hp.buffer(w_rb - 0.35, join_style=1, quad_segs=28).exterior
    L_out = LineString(out_ring.coords)
    n_seg = max(48, int(L_out.length / 0.8))
    pts_o = np.array([L_out.interpolate(L_out.length * i / n_seg).coords[0] for i in range(n_seg + 1)])
    c_rb = rb['center']
    cur_run = []
    for pt in pts_o:
        rad = pt - c_rb
        rad /= (np.linalg.norm(rad) + 1e-9)
        probe_out = pt + rad * 0.70
        if is_asphalt(pt[0], pt[1]) and not is_asphalt(probe_out[0], probe_out[1]):
            cur_run.append(pt)
        else:
            if len(cur_run) >= 3:
                add_strip(np.array(cur_run), width=0.12)
            cur_run = []
    if len(cur_run) >= 3:
        add_strip(np.array(cur_run), width=0.12)

# ---------------------------------------------------------------------------
# 9. Process All Chains (Graph + Skeleton): Recenter, Measure, Crosswalks, Lanes!
# ---------------------------------------------------------------------------
j_pts = np.array([j[0] for j in junction_nodes]) if junction_nodes else np.zeros((0, 2))
j_maxw = np.array([j[1] for j in junction_nodes]) if junction_nodes else np.zeros(0)
j_maj = np.array([j[2] for j in junction_nodes]) if junction_nodes else np.zeros(0, dtype=bool)
j_bws = [j[3] for j in junction_nodes]

cw_count = 0
chain_records = []

for ch in chains:
    L0 = LineString(ch['pts'])
    if L0.length < 7.5:
        continue
    n_st = max(5, int(round(L0.length / 1.0)) + 1)
    Q = np.array([L0.interpolate(s).coords[0] for s in np.linspace(0.0, L0.length, n_st)])

    # Smooth raw centerline (stronger for skeleton to remove pixel chatter)
    if len(Q) >= 5:
        sig = min(3.8 if ch['source'] == 'skeleton' else 2.8, len(Q) / 4.0)
        pad = min(len(Q) - 1, int(math.ceil(sig * 3)))
        ext_x = np.concatenate([2 * Q[0, 0] - Q[1:pad + 1, 0][::-1], Q[:, 0], 2 * Q[-1, 0] - Q[-pad - 1:-1, 0][::-1]])
        ext_y = np.concatenate([2 * Q[0, 1] - Q[1:pad + 1, 1][::-1], Q[:, 1], 2 * Q[-1, 1] - Q[-pad - 1:-1, 1][::-1]])
        Q[:, 0] = gaussian_filter1d(ext_x, sig, mode='nearest')[pad:-pad]
        Q[:, 1] = gaussian_filter1d(ext_y, sig, mode='nearest')[pad:-pad]

    T = np.gradient(Q, axis=0)
    T /= (np.linalg.norm(T, axis=1, keepdims=True) + 1e-9)
    N = np.column_stack([-T[:, 1], T[:, 0]])

    dL = np.array([cast_curb(Q[i], -N[i], max_d=22.0) for i in range(len(Q))])
    dR = np.array([cast_curb(Q[i], +N[i], max_d=22.0) for i in range(len(Q))])
    W_tot = dL + dR

    valid_w = (dL > 1.2) & (dR > 1.2) & (W_tot < 28.0)
    if np.sum(valid_w) < 4:
        continue
    W_base = float(np.percentile(W_tot[valid_w], 35))
    if W_base < 5.2:
        continue

    clean_st = valid_w & (W_tot >= W_base * 0.78) & (W_tot <= W_base * 1.32)
    if np.sum(clean_st) < 3:
        clean_st = valid_w

    raw_shift = (dR - dL) * 0.5
    idx_all = np.arange(len(Q))
    idx_cln = np.flatnonzero(clean_st)
    shift_interp = np.interp(idx_all, idx_cln, raw_shift[idx_cln])
    shift_smooth = gaussian_filter1d(median_filter(shift_interp, size=min(5, len(Q))), sigma=min(4.0, len(Q) / 3.0), mode='nearest')
    shift_smooth = np.clip(shift_smooth, -W_base * 0.45, W_base * 0.45)

    Qc = Q + N * shift_smooth[:, None]
    if len(Qc) >= 6:
        sig2 = min(2.4, len(Qc) / 4.0)
        Qc[:, 0] = gaussian_filter1d(Qc[:, 0], sig2, mode='nearest')
        Qc[:, 1] = gaussian_filter1d(Qc[:, 1], sig2, mode='nearest')
    Tc = np.gradient(Qc, axis=0)
    Tc /= (np.linalg.norm(Tc, axis=1, keepdims=True) + 1e-9)
    Nc = np.column_stack([-Tc[:, 1], Tc[:, 0]])

    dL2 = np.array([cast_curb(Qc[i], -Nc[i], max_d=22.0) for i in range(len(Qc))])
    dR2 = np.array([cast_curb(Qc[i], +Nc[i], max_d=22.0) for i in range(len(Qc))])
    W_loc = dL2 + dR2
    clean2 = (dL2 > 1.2) & (dR2 > 1.2) & (W_loc <= W_base * 1.28)
    W_eff = float(np.median(W_loc[clean2])) if np.sum(clean2) >= 3 else W_base
    if W_eff < 5.2:
        continue

    # Auto-detect divided boulevard one-way carriageway (another carriageway sits right across a narrow median!)
    ow = ch['oneway']
    if not ow and W_eff >= 6.8:
        samp_idx = idx_all[::max(1, len(Qc) // 12)]
        par_hits = 0
        for si in samp_idx:
            if not clean2[si]: continue
            if has_parallel_carriageway(Qc[si], -Nc[si], dL2[si]) or has_parallel_carriageway(Qc[si], +Nc[si], dR2[si]):
                par_hits += 1
        if par_hits >= max(2, int(len(samp_idx) * 0.42)):
            ow = True

    idx_c2 = np.flatnonzero(clean2) if np.sum(clean2) >= 2 else idx_cln
    hL_sm = gaussian_filter1d(np.interp(idx_all, idx_c2, np.clip(dL2[idx_c2], W_eff * 0.35, W_eff * 0.68)), sigma=3.5, mode='nearest')
    hR_sm = gaussian_filter1d(np.interp(idx_all, idx_c2, np.clip(dR2[idx_c2], W_eff * 0.35, W_eff * 0.68)), sigma=3.5, mode='nearest')

    keep_lane = np.ones(len(Qc), dtype=bool)
    if not RB_EXCLUSION.is_empty:
        for i in range(len(Qc)):
            if RB_EXCLUSION.contains(Point(Qc[i, 0], Qc[i, 1])):
                keep_lane[i] = False

    if len(j_pts):
        xmn, ymn = Qc.min(axis=0) - 25.0
        xmx, ymx = Qc.max(axis=0) + 25.0
        near_j = np.flatnonzero((j_pts[:, 0] >= xmn) & (j_pts[:, 0] <= xmx) & (j_pts[:, 1] >= ymn) & (j_pts[:, 1] <= ymx))
        for ji in near_j:
            bws_sorted = sorted(j_bws[ji], reverse=True)
            cross_w = bws_sorted[2] if len(bws_sorted) >= 3 else bws_sorted[-1]
            # Do NOT interrupt wide boulevards/avenues (>= 8.5m) for minor residential side streets!
            if W_eff >= 8.5 and cross_w < 8.5:
                continue
            r_cut = max(cross_w * 0.55 + 1.8, 4.2) if W_eff >= 9.0 else max(j_maxw[ji] * 0.55 + 1.5, 4.0)
            dists = np.hypot(Qc[:, 0] - j_pts[ji, 0], Qc[:, 1] - j_pts[ji, 1])
            keep_lane[dists < r_cut] = False
            # Crosswalks ONLY at major intersections on roads >= 8.2m
            if W_eff >= 8.2 and (j_maj[ji] or cross_w >= 8.5):
                in_j = dists < r_cut
                for i in range(3, len(Qc) - 3):
                    if in_j[i] and not in_j[i - 1]:
                        k_cw = max(0, i - 3)
                        if keep_lane[k_cw] and TARGET.contains(Point(Qc[k_cw, 0], Qc[k_cw, 1])):
                            if add_crosswalk(Qc[k_cw], Tc[k_cw], Nc[k_cw], oneway=ow):
                                cw_count += 1
                    elif in_j[i] and not in_j[i + 1]:
                        k_cw = min(len(Qc) - 1, i + 3)
                        if keep_lane[k_cw] and TARGET.contains(Point(Qc[k_cw, 0], Qc[k_cw, 1])):
                            if add_crosswalk(Qc[k_cw], -Tc[k_cw], Nc[k_cw], oneway=ow):
                                cw_count += 1

    # Crosswalks right before roundabout entries
    if W_eff >= 7.5 and not RB_EXCLUSION.is_empty:
        in_rb = np.array([RB_EXCLUSION.contains(Point(Qc[i, 0], Qc[i, 1])) for i in range(len(Qc))])
        for i in range(3, len(Qc) - 3):
            if in_rb[i] and not in_rb[i - 1]:
                k_cw = max(0, i - 3)
                if keep_lane[k_cw] and TARGET.contains(Point(Qc[k_cw, 0], Qc[k_cw, 1])):
                    if add_crosswalk(Qc[k_cw], Tc[k_cw], Nc[k_cw], oneway=ow):
                        cw_count += 1
            elif in_rb[i] and not in_rb[i + 1]:
                k_cw = min(len(Qc) - 1, i + 3)
                if keep_lane[k_cw] and TARGET.contains(Point(Qc[k_cw, 0], Qc[k_cw, 1])):
                    if add_crosswalk(Qc[k_cw], -Tc[k_cw], Nc[k_cw], oneway=ow):
                        cw_count += 1

    keep_lane[(dL2 > W_eff * 1.18) & (dR2 > W_eff * 1.18)] = False
    chain_records.append({
        'Qc': Qc, 'Tc': Tc, 'Nc': Nc,
        'dL2': dL2, 'dR2': dR2, 'hL_sm': hL_sm, 'hR_sm': hR_sm,
        'W_eff': W_eff, 'oneway': ow, 'keep_lane': keep_lane
    })

CW_UNION = unary_union(crosswalk_boxes) if crosswalk_boxes else Polygon()
shapely.prepare(CW_UNION)
log(f"Placed {cw_count} crosswalks; drawing lanes & edge lines for {len(chain_records)} chains...")

RIVE_OFF = 0.32
def iter_runs(mask, min_len=4):
    i = 0; n = len(mask)
    while i < n:
        if not mask[i]:
            i += 1; continue
        j = i
        while j < n and mask[j]:
            j += 1
        if j - i >= min_len:
            yield i, j
        i = j

for rec in chain_records:
    Qc, Tc, Nc = rec['Qc'], rec['Tc'], rec['Nc']
    dL2, dR2, hL_sm, hR_sm = rec['dL2'], rec['dR2'], rec['hL_sm'], rec['hR_sm']
    W_eff, ow, keep_lane = rec['W_eff'], rec['oneway'], rec['keep_lane'].copy()

    if not CW_UNION.is_empty:
        for i in range(len(Qc)):
            if keep_lane[i] and CW_UNION.contains(Point(Qc[i, 0], Qc[i, 1])):
                keep_lane[i] = False

    lane_specs = []
    if ow:
        n_lanes = max(2, min(5, int(round(W_eff / 3.35))))
        if W_eff < 5.8:
            n_lanes = 1
        for k in range(1, n_lanes):
            frac = 2.0 * (k / n_lanes) - 1.0
            lane_specs.append((frac, False, 0.0))
    else:
        if W_eff < 10.6:
            lane_specs.append((0.0, False, 0.0))
        elif W_eff < 12.8:
            if W_eff >= 11.4:
                lane_specs.append((-0.333, False, 0.0))
                lane_specs.append((+0.333, False, 0.0))
            else:
                lane_specs.append((0.0, False, 0.0))
        else:
            lane_specs.append((0.0, True, -0.14))
            lane_specs.append((0.0, True, +0.14))
            lanes_per_side = max(2, min(3, int(round((W_eff * 0.5) / 3.35))))
            for side_s in (-1.0, 1.0):
                for k in range(1, lanes_per_side):
                    frac = side_s * (k / lanes_per_side)
                    lane_specs.append((frac, False, 0.0))

    for frac, is_solid, fixed_off in lane_specs:
        for a, b in iter_runs(keep_lane, min_len=4):
            pts_l = np.array([
                Qc[i] + Nc[i] * (0.5 * (hR_sm[i] - hL_sm[i]) + frac * 0.5 * (hL_sm[i] + hR_sm[i]) + fixed_off)
                for i in range(a, b)
            ])
            if is_solid:
                add_strip(pts_l, width=0.14)
            else:
                add_dashed(pts_l, width=0.14, dash=3.0, gap=5.0, phase=0.0)

    # Edge lines (rives) ONLY on roads >= 7.8m (clear hierarchy between avenues/boulevards & quiet streets!)
    if W_eff >= 7.8:
        for side_sign, d_arr, h_arr in ((-1.0, dL2, hL_sm), (+1.0, dR2, hR_sm)):
            edge_mask = np.zeros(len(Qc), dtype=bool)
            edge_pts = np.zeros_like(Qc)
            for i in range(len(Qc)):
                if not keep_lane[i]:
                    continue
                if abs(d_arr[i] - h_arr[i]) > 1.15:
                    continue
                off_e = side_sign * max(1.0, d_arr[i] - RIVE_OFF)
                pt_e = Qc[i] + Nc[i] * off_e
                pt_out = Qc[i] + Nc[i] * (side_sign * (d_arr[i] + 0.45))
                if is_asphalt(pt_e[0], pt_e[1]) and not is_asphalt(pt_out[0], pt_out[1]):
                    edge_mask[i] = True
                    edge_pts[i] = pt_e
            for a, b in iter_runs(edge_mask, min_len=4):
                ep = edge_pts[a:b].copy()
                if len(ep) >= 5:
                    ep[:, 0] = gaussian_filter1d(ep[:, 0], 1.6, mode='nearest')
                    ep[:, 1] = gaussian_filter1d(ep[:, 1], 1.6, mode='nearest')
                add_strip(ep, width=0.12)

log(f"Built raw paint geometry: {len(paint_polys)} polygons")

# ---------------------------------------------------------------------------
# 10. Strict Geometric Clipping to Safe Asphalt Interior R_CLIP & TARGET
# ---------------------------------------------------------------------------
SAFE_CLIP = R_CLIP.intersection(TARGET)
shapely.prepare(SAFE_CLIP)

clipped_polys = []
for p in paint_polys:
    if not p.is_valid:
        p = make_valid(p)
    if p.is_empty or not SAFE_CLIP.intersects(p):
        continue
    c = p.intersection(SAFE_CLIP)
    for sub in iter_polys(c):
        if sub.area >= 0.045:
            clipped_polys.append(sub)

PAINT_UNION = unary_union(clipped_polys)
final_polys = [p for p in iter_polys(PAINT_UNION) if p.area >= 0.045]
log(f"Final clean paint polygons: {len(final_polys)} (total area {sum(p.area for p in final_polys):.1f} m2)")

json.dump(shapely.geometry.mapping(TARGET), open(OUT / 'zone_marquage.json', 'w'))
poly_export = []
for p in final_polys:
    ext = [[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]]
    holes = [[[round(x, 3), round(y, 3)] for x, y in list(r.coords)[:-1]] for r in p.interiors]
    if len(ext) >= 3:
        poly_export.append({'ext': ext, 'holes': holes})
json.dump({'z_marq': Z_MARQ, 'polys': poly_export}, open(OUT / 'marquages_polys.json', 'w'))
log(f"Saved {len(poly_export)} polygons to marquages_polys.json")

# ---------------------------------------------------------------------------
# 11. Render Crisp Side-by-Side Comparison Plates (AVANT vs APRES)
# ---------------------------------------------------------------------------
def read_glb_tris_2d(path):
    d = path.read_bytes()
    n = struct.unpack('<I', d[12:16])[0]
    J = json.loads(d[20:20 + n])
    B0 = 20 + n + 8
    def acc(i, dt, k):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
        o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(d[o:o + a['count'] * k * np.dtype(dt).itemsize], dt).reshape(-1, k)
    out = []
    for nd in J.get('nodes', []):
        if 'mesh' not in nd: continue
        t_off = np.array(nd.get('translation', [0, 0, 0]), dtype=float)
        for p in J['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION'], '<f4', 3).astype(float) + t_off
            if 'indices' in p:
                ia = J['accessors'][p['indices']]
                I = acc(p['indices'], '<u2' if ia['componentType'] == 5123 else '<u4', 1).reshape(-1, 3).astype(int)
                out.append(P[I][:, :, [0, 2]])
    return np.concatenate(out, axis=0) if out else np.zeros((0, 3, 2))

cur_marq = []
for gf in sorted((ROOT / 'assets/marquages_arrondis').glob('m_*.glb')):
    if '.avant' in gf.name: continue
    T = read_glb_tris_2d(gf)
    if len(T) == 0: continue
    mn = T.min(axis=(0, 1)); mx = T.max(axis=(0, 1))
    if mx[0] < TX0 - PAD or mn[0] > TX1 + PAD or mx[1] < TY0 - PAD or mn[1] > TY1 + PAD: continue
    tmn = T.min(axis=1); tmx = T.max(axis=1)
    keep = (tmx[:, 0] >= TX0 - PAD) & (tmn[:, 0] <= TX1 + PAD) & (tmx[:, 1] >= TY0 - PAD) & (tmn[:, 1] <= TY1 + PAD)
    cur_marq.append(T[keep])
cur_marq = np.concatenate(cur_marq, axis=0) if cur_marq else np.zeros((0, 3, 2))

final_tree = STRtree(final_polys)

try:
    FONT_TITLE = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    FONT_SM = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 14)
except Exception:
    FONT_TITLE = ImageFont.load_default()
    FONT_SM = FONT_TITLE

def render_panel(bbox, mode, title, res=0.25, show_zones=False):
    x0, y0, x1, y1 = bbox
    W = int((x1 - x0) / res)
    H = int((y1 - y0) / res)
    im = Image.new('RGB', (W, H), (30, 34, 38))
    dr = ImageDraw.Draw(im)
    def px(pt):
        return ((pt[0] - x0) / res, (pt[1] - y0) / res)

    if len(sidewalk_tris_np):
        mn = sidewalk_tris_np.min(axis=1); mx = sidewalk_tris_np.max(axis=1)
        sel = (mx[:, 0] >= x0) & (mn[:, 0] <= x1) & (mx[:, 1] >= y0) & (mn[:, 1] <= y1)
        for t in sidewalk_tris_np[sel]:
            dr.polygon([px(t[0]), px(t[1]), px(t[2])], fill=(54, 57, 55))

    mn = road_tris_np.min(axis=1); mx = road_tris_np.max(axis=1)
    sel = (mx[:, 0] >= x0) & (mn[:, 0] <= x1) & (mx[:, 1] >= y0) & (mn[:, 1] <= y1)
    for t in road_tris_np[sel]:
        dr.polygon([px(t[0]), px(t[1]), px(t[2])], fill=(82, 86, 92))

    if mode == 'before':
        if len(cur_marq):
            mn = cur_marq.min(axis=1); mx = cur_marq.max(axis=1)
            sel = (mx[:, 0] >= x0) & (mn[:, 0] <= x1) & (mx[:, 1] >= y0) & (mn[:, 1] <= y1)
            for t in cur_marq[sel]:
                dr.polygon([px(t[0]), px(t[1]), px(t[2])], fill=(255, 255, 255))
    else:
        # Render white paint using a proper binary mask so ring interiors stay 100% transparent!
        mask_im = Image.new('L', (W, H), 0)
        mdr = ImageDraw.Draw(mask_im)
        vb = box(x0, y0, x1, y1)
        for idx in final_tree.query(vb):
            p = final_polys[idx]
            mdr.polygon([px(c) for c in p.exterior.coords], fill=255)
            for h in p.interiors:
                mdr.polygon([px(c) for c in h.coords], fill=0)
        white_im = Image.new('RGB', (W, H), (255, 255, 255))
        im.paste(white_im, (0, 0), mask_im)

    if show_zones:
        colors = {'zone24': (255,180,50), 'zone29': (80,220,255), 'bourgogne': (255,95,125),
                  'bourgogne2': (120,255,120), 'bourgogne3': (220,130,255), 'bourgogne4': (255,240,90)}
        for zn, zb in zone_boxes.items():
            p0 = px((zb[0], zb[1])); p1 = px((zb[2], zb[3]))
            dr.rectangle([p0[0], p0[1], p1[0], p1[1]], outline=colors.get(zn, (255,255,0)), width=2)
            dr.text((p0[0]+4, p0[1]+4), zn, fill=colors.get(zn, (255,255,0)), font=FONT_SM)

    dr.rectangle([0, 0, W, 34], fill=(16, 20, 24))
    col_t = (255, 190, 120) if mode == 'before' else (130, 255, 165)
    dr.text((12, 7), title, fill=col_t, font=FONT_TITLE)
    return im

def save_side_by_side(bbox, out_file, label, res=0.25, show_zones=False, vertical=False):
    im_b = render_panel(bbox, 'before', f"AVANT (ACTUEL) — {label}", res=res, show_zones=show_zones)
    im_a = render_panel(bbox, 'after',  f"APRES (RETRACE GEMINI) — {label}", res=res, show_zones=show_zones)
    gap = 12
    if vertical:
        comb = Image.new('RGB', (im_b.width, im_b.height * 2 + gap), (15, 18, 22))
        comb.paste(im_b, (0, 0)); comb.paste(im_a, (0, im_b.height + gap))
    else:
        comb = Image.new('RGB', (im_b.width * 2 + gap, im_b.height), (15, 18, 22))
        comb.paste(im_b, (0, 0)); comb.paste(im_a, (im_b.width + gap, 0))
    comb.save(out_file, quality=93, optimize=True)
    log(f"Saved plate: {out_file.name} ({comb.size[0]}x{comb.size[1]})")

save_side_by_side((-1180, -140, 1100, 1000), OUT / 'planche_ensemble_avant_apres.jpg',
                  'ENSEMBLE DES 6 QUARTIERS MODIFIES', res=1.25, show_zones=True, vertical=True)
save_side_by_side((-920, 180, -490, 580), OUT / 'planche_zone24_bourgogne1_3.jpg',
                  'ZONE 24 / BOURGOGNE 1 & 3 (ROND-POINT & BD ZERKTOUNI)', res=0.35)
save_side_by_side((-580, 140, -100, 620), OUT / 'planche_bourgogne2_4.jpg',
                  'BOURGOGNE 2 & 4 (BOULEVARDS & RUES)', res=0.38)
save_side_by_side((220, 40, 820, 560), OUT / 'planche_zone29.jpg',
                  'ZONE 29 (AVENUE & QUARTIER EST)', res=0.42)

spots = [
    ((-720, 355, -520, 535), "ROND-POINT BOURGOGNE & CARREFOUR"),
    ((-575, 200, -415, 380), "BD ZERKTOUNI (BOULEVARD DIVISE)"),
    ((-420, 360, -220, 540), "BOULEVARD A TERRE-PLEIN (BOURGOGNE 4)"),
    ((420, 340, 640, 520),   "ZONE 29 (BOULEVARD SUD & RUES)"),
]
rows = []
for sb, sl in spots:
    ib = render_panel(sb, 'before', f"AVANT — {sl}", res=0.22)
    ia = render_panel(sb, 'after',  f"APRES — {sl}", res=0.22)
    row = Image.new('RGB', (ib.width + ia.width + 10, max(ib.height, ia.height)), (15, 18, 22))
    row.paste(ib, (0, 0)); row.paste(ia, (ib.width + 10, 0))
    rows.append(row)

max_w = max(r.width for r in rows)
tot_h = sum(r.height for r in rows) + 12 * (len(rows) - 1)
sheet = Image.new('RGB', (max_w, tot_h), (15, 18, 22))
y_cur = 0
for r in rows:
    sheet.paste(r, ((max_w - r.width) // 2, y_cur))
    y_cur += r.height + 12
sheet.save(OUT / 'planche_zooms_details.jpg', quality=93, optimize=True)
log(f"Saved plate: planche_zooms_details.jpg ({sheet.size[0]}x{sheet.size[1]})")
log("DONE!")
