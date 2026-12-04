"""Retrace road paint offline, preserving every non-paint accessor in city tiles.

python3 tools/road_markings/build.py [--tiles tile_0_0.glb ...] [--install]
Candidates and immutable input copies live in render-backups/road_markings_20261110.
No extra runtime loader, textures or per-frame processing.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import pickle

import numpy as np
from scipy.ndimage import gaussian_filter1d
from shapely import STRtree, make_valid
from shapely.geometry import LineString, MultiLineString, Polygon, Point, box
from shapely.ops import linemerge, unary_union, triangulate

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from glb_edit import Glb

BASE = ROOT / 'assets/casablanca_tiles'
OUT = ROOT / 'render-backups/road_markings_20261110'
MAJOR = ('trunk', 'primary', 'secondary', 'tertiary')


def parts(shape, kind):
    if shape.is_empty:
        return []
    if shape.geom_type == kind:
        return [shape]
    return [p for g in getattr(shape, 'geoms', []) for p in parts(g, kind)]


def smooth(line, spacing=1.0, sigma=3.0):
    """Suppress metre-grid skeleton chatter, with fixed endpoint tangents."""
    u = np.linspace(0, line.length, max(2, math.ceil(line.length / spacing)+1))
    p = np.array([line.interpolate(x).coords[0] for x in u])
    if len(p) < 4:
        return line
    closed = np.linalg.norm(p[0]-p[-1]) < .01
    if closed:
        q = gaussian_filter1d(p[:-1], sigma, axis=0, mode='wrap')
        q = np.vstack([q, q[0]])
    else:
        pad = min(len(p)-1, math.ceil(sigma*4))
        ext = np.vstack([2*p[0]-p[1:pad+1][::-1], p,
                         2*p[-1]-p[-pad-1:-1][::-1]])
        q = gaussian_filter1d(ext, sigma, axis=0, mode='nearest')[pad:-pad]
        q[0], q[-1] = p[0], p[-1]
    return LineString(q).simplify(.035)


def subline(line, start, end):
    from shapely.ops import substring
    return substring(line, max(0, start), min(line.length, end))


def dashed(line, width=.14, phase=0, painted=3., period=8.):
    out = []
    for k in range(math.floor(phase/period), math.ceil((line.length+phase)/period)):
        a, b = max(0, k*period-phase), min(line.length, k*period+painted-phase)
        if b-a > .08:
            out.append(subline(line, a, b).buffer(width/2, cap_style=2, join_style=2))
    return out


def network():
    cache_file = OUT/'network-v1.pkl'
    if cache_file.exists():
        paths = pickle.loads(cache_file.read_bytes())
        return paths, STRtree(paths)
    data = json.loads((ROOT/'assets/roads.json').read_text())
    lines, widths, directions = [], [], []
    degree = Counter()
    node_width = {}
    for e in data['edges']:
        for n in e[:2]:
            degree[n] += 1
            node_width[n] = max(node_width.get(n, 0), e[2]/10)
        if not e[3] or e[2] < 58:
            continue
        p = np.array(e[5:]).reshape(-1, 2)/10
        if len(p) > 1:
            line = LineString(p)
            if line.length > .2:
                lines.append(line); widths.append(e[2]/10); directions.append(e[4])
    raw_tree = STRtree(lines)
    junctions = [Point(np.array(data['nodes'][n])/10).buffer(max(3, node_width[n]*.55+1), quad_segs=8)
                 for n, d in degree.items() if d >= 3]
    junction_tree = STRtree(junctions)
    merged = linemerge(MultiLineString(lines))
    paths = []
    for source in parts(merged, 'LineString'):
        if source.length < 16:
            continue
        ids = raw_tree.nearest([source.interpolate(source.length*f) for f in (.2,.5,.8)])
        width = float(np.median([widths[i] for i in ids]))
        if source.length < max(16, width*1.5):
            continue
        one_way = sum(directions[i] != 0 for i in ids) >= 2
        lanes = max(1, min(4, int(width/3.3))) if one_way else max(2, min(6, int(width/6.5)*2))
        center = smooth(source)
        # Junction paint is removed after buffering too: no crosshatching inside intersections.
        nearby = junction_tree.query(center.buffer(width/2+2))
        cut = unary_union([junctions[i] for i in nearby])
        # All coordinates measured along the smoothed line, never independently per triangle.
        for k in range(1, lanes):
            offset = width*(k/lanes-.5)
            for line in parts(center.offset_curve(offset, join_style=2), 'LineString'):
                for run in parts(line.difference(cut), 'LineString'):
                    if run.length < 5:
                        continue
                    # Keep the dash phase across junction cuts on the same road.
                    phase = line.project(Point(run.coords[0]))
                    paths.extend(dashed(run, phase=phase))
    print('paint network', len(paths), 'dash polygons', flush=True)
    cache_file.write_bytes(pickle.dumps(paths))
    return paths, STRtree(paths)


def snapshot(file):
    p = OUT/'before'/file
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        shutil.copy2(BASE/file, p)
    return p


def tile_geometry(file):
    g = Glb(snapshot(file))
    roads, old_white = [], []
    for mi, pi, triangles in g.triangles(lambda n: 'roads_' in n or n.startswith('markings_white')):
        name = g.json['meshes'][mi]['name']
        target = old_white if name.startswith('markings_white') else roads
        for t in triangles:
            p = Polygon(t[:, [0,2]])
            if p.area > 1e-7:
                target.append(p)
    road = unary_union(roads)
    # Seal numerical cracks in exported triangles, without moving the road edges materially.
    road = road.buffer(.015, join_style=2).buffer(-.015, join_style=2)
    return road, unary_union(old_white)


def paint_triangles(shape, height=.064):
    result = []
    for p in parts(make_valid(shape), 'Polygon'):
        if p.area < .0008:
            continue
        for t in triangulate(p):
            # Delaunay alone would span holes and concave road corners.
            if t.area < 1e-7 or not p.covers(t):
                continue
            xy = np.asarray(t.exterior.coords)[:3]
            v = np.c_[xy[:,0], np.full(3, height), xy[:,1]]
            if np.cross(v[1]-v[0], v[2]-v[0])[1] < 0:
                v = v[[0,2,1]]
            result.append(v)
    triangles = np.array(result, dtype=np.float32).reshape(-1,3,3)
    # At kilometre coordinates float32 can collapse a sub-millimetre sliver
    # which was nonzero in GEOS's float64 triangulation.
    area = np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0]),axis=1)/2
    return triangles[area > 1e-7]


def replace(g, prefix, triangles):
    meshes = [(i,m) for i,m in enumerate(g.json['meshes']) if m.get('name','').startswith(prefix)]
    if not meshes:
        return 0
    mi, mesh = meshes[0]
    material = mesh['primitives'][0].get('material', 0)
    # Tiles use one identity transform for each paint mesh.
    assert np.allclose(g.world_matrices()[mi][0], np.eye(4))
    positions = triangles.reshape(-1,3)
    if not len(positions):
        # Retain an empty node, not a degenerate triangle, and no drawable primitive.
        for _, m in meshes:
            m['primitives'] = []
        return 0
    unique, idx = np.unique(positions, axis=0, return_inverse=True)
    normal = np.zeros_like(unique); normal[:,1] = 1
    attrs = {'POSITION': g.add_accessor(unique, {'componentType':5126,'type':'VEC3'}, True),
             'NORMAL': g.add_accessor(normal, {'componentType':5126,'type':'VEC3'}, False)}
    dt, ct = (np.uint16, 5123) if len(unique) <= 65535 else (np.uint32, 5125)
    indices = g.add_accessor(idx.astype(dt), {'componentType':ct,'type':'SCALAR'}, False, target=34963)
    mesh['primitives'] = [{'attributes':attrs, 'indices':indices, 'material':material, 'mode':4}]
    for _, m in meshes[1:]:
        m['primitives'] = []
    return len(triangles)


def fingerprint(g):
    out = hashlib.sha256()
    for mesh in g.json['meshes']:
        if mesh.get('name','').startswith('markings_'):
            continue
        out.update(mesh.get('name','').encode())
        for p in mesh['primitives']:
            for k, ai in sorted(p['attributes'].items()):
                out.update(k.encode()); out.update(g.accessor(ai).tobytes())
            out.update(g.indices(p).tobytes())
    return out.hexdigest()


def build(selected, install=False):
    tiles = json.loads((BASE/'tiles.json').read_text())['tiles']
    infos = {t['file']:t for t in tiles}
    paths, tree = network()
    cache = {}
    report = []
    for count, file in enumerate(selected):
        info = infos[file]
        core = box(info['minX'], info['minZ'], info['maxX'], info['maxZ'])
        extent = core.buffer(50, join_style=2)
        nearby = [t['file'] for t in tiles if box(t['minX'],t['minZ'],t['maxX'],t['maxZ']).intersects(extent)]
        for f in nearby:
            if f not in cache:
                cache[f] = tile_geometry(f)
        road = unary_union([cache[f][0] for f in nearby]).intersection(extent)
        old_white = unary_union([cache[f][1] for f in nearby]).intersection(extent)
        if old_white.is_empty:
            continue
        # Reconstruct edge stripes on the actual inset road outline. Restrict
        # to the authored edge corridors, preserving intentional junction gaps.
        inset = road.buffer(-.375, join_style=1, quad_segs=6)
        edges = inset.boundary.simplify(.025).buffer(.06, cap_style=2, join_style=2)
        edges = edges.intersection(old_white.buffer(.65, join_style=2))
        # Original dashed roundabout lane rings are away from the road boundary.
        ring_paint = old_white.difference(road.boundary.buffer(1.1))
        white = unary_union([edges, ring_paint]).intersection(core).intersection(road.buffer(-.08))
        ids = tree.query(core)
        lane_paint = unary_union([paths[i] for i in ids]).intersection(core).intersection(road.buffer(-.8))
        # Clipping near islands may leave tiny paint flecks. Keep meaningful
        # dashes, and short portions crossing a tile seam (completed next tile).
        seam = core.boundary.buffer(.005)
        lane_paint = unary_union([p for p in parts(lane_paint,'Polygon')
                                 if p.area >= .16 or p.intersects(seam)])
        g = Glb(snapshot(file))
        before = fingerprint(g)
        original_count = sum(len(tri) for _,_,tri in g.triangles(lambda n:n.startswith('markings_')))
        nwhite = replace(g, 'markings_white', paint_triangles(white))
        nlanes = replace(g, 'markings_yellow', paint_triangles(lane_paint))
        # glTF requires at least one primitive per mesh: drop emptied paint
        # meshes and clear/remap their node references instead of emitting an
        # invalid empty primitive or a visible degenerate triangle.
        remap = {}; kept = []
        for i, m in enumerate(g.json['meshes']):
            if m['primitives']:
                remap[i] = len(kept); kept.append(m)
        for node in g.json['nodes']:
            if 'mesh' in node:
                old = node.pop('mesh')
                if old in remap:
                    node['mesh'] = remap[old]
        g.json['meshes'] = kept
        assert before == fingerprint(g), 'Non-paint geometry changed'
        candidate = OUT/'candidate'/file
        candidate.parent.mkdir(parents=True, exist_ok=True)
        g.save(candidate)
        loaded = Glb(candidate)
        assert fingerprint(loaded) == before
        assert loaded.json['materials'] == g.json['materials']
        # Quantitative containment check on every new triangle, not just its centre.
        outside = 0.
        supported = road.buffer(.004)
        for _,_,tri in loaded.triangles(lambda n:n.startswith('markings_')):
            for t in tri:
                outside += Polygon(t[:,[0,2]]).difference(supported).area
        assert outside < .002, (file, outside)
        if install:
            shutil.copyfile(candidate, BASE/file)
        report.append({'file':file, 'before_triangles':original_count,
                       'after_triangles':nwhite+nlanes, 'bytes_before':snapshot(file).stat().st_size,
                       'bytes_after':candidate.stat().st_size, 'outside_road_m2':outside,
                       'non_paint_sha256':before})
        print(f'{count+1}/{len(selected)} {file}: {original_count} -> {nwhite+nlanes} triangles', flush=True)
        # Retain just the neighbourhood; no city-sized geometry cache.
        cache = {f:cache[f] for f in nearby}
    (OUT/('installed.json' if install else 'candidates.json')).write_text(json.dumps(report, indent=2)+'\n')
    print('TOTAL',len(report),'tiles',sum(r['before_triangles'] for r in report),
          '->',sum(r['after_triangles'] for r in report),'paint triangles', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tiles', nargs='+')
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    files = args.tiles or [t['file'] for t in json.loads((BASE/'tiles.json').read_text())['tiles']]
    build(files, args.install)
