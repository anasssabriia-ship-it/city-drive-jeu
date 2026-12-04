"""Cleanup shared by crop_city.py and tile_city.py (run inside Blender).

process(offset) works on the mesh objects of the current scene (Blender Z-up,
meters, transforms applied) and returns the street furniture to place, as [kind, x, y, z, yaw] in game
coordinates (y up, z = -Blender y; yaw: facing (sin yaw, cos yaw) in x, z):
- the whole city is flattened onto z = 0: no slope anywhere, roads are
  perfectly flat; buildings keep their height above the original ground;
- roads get a few mm per class (no flicker where they overlap), and painted
  markings: white edge lines and a yellow center line on the main roads;
- sidewalks are generated along the roads: a raised band with a curb,
  following the outline of all the roads merged (no jagged pieces where
  road ribbons overlap), its block corners rounded in arcs (CORNER_RADIUS:
  the road surface fills the corner up to the arc);
- buildings get a roof parapet and are cut at the ground floor height so the
  game can give them shopfronts;
- street furniture is placed along the curbs (streetlights, trees, benches,
  bins, signs, bus stops) and at intersections (traffic lights, stop signs);
- white edge lines follow the curbs (arcs and roundabouts included), and
  gardens, lawns and woods get rounded outlines (smooth_green);
- hand-drawn fixes come from overrides.json;
- in the zones of reality/*.json (tools/reality_compare.py, real-world open
  data), buildings are added and removed, sidewalks reach the building line,
  street trees stand only where the canopy map has trees, and bus stops
  (Casabus totems) are where OpenStreetMap has them;
- the parks, gardens, lawns and woods of reality/green.json
  (tools/green_areas.py, OpenStreetMap) the model lacks are added as green
  layers, the whole city over.
"""
import bpy, bmesh, math, json, os, random, glob, sys
from mathutils import Vector, kdtree, geometry
from mathutils.bvhtree import BVHTree
# shapely for the roads' outline (installed for Blender's Python in tools/pylib:
#   <blender>/5.0/python/bin/python3.11 -m pip install --target tools/pylib shapely==2.0.6)
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pylib'))
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.prepared import prep

# Road surface height per class (a few mm apart so overlapping roads don't flicker)
ROADS = {'trunk': 0.05, 'primary': 0.048, 'secondary': 0.046, 'tertiary': 0.044,
         'residential': 0.042, 'unclassified': 0.04, 'service': 0.038}
OTHER_ROADS = 0.036          # pedestrian, track, other...
MAJOR = ('trunk', 'primary', 'secondary', 'tertiary')
TERRAIN_Z = -0.02
LAYERS = [('paths', 0.03), ('areas', 0.02), ('railways', 0.025), ('vegetation', 0.01), ('forest', 0.01), ('water', 0.0)]
SIDEWALK_WIDTH = 3.0
CORNER_RADIUS = 4.0          # m: block corners of the sidewalks rounded in arcs
CORNER_SEG = 2.0             # m between the points of an arc
CORNER_MAX_AREA = 25.0       # m2: bigger fills are gaps between roads, not corners
GAP_WIDTH = 2.5              # m: mean width under which a gap between roads in a road_gaps zone becomes road
ROUND_R = (5.0, 60.0)        # m: radius range of a roundabout's island
ROUND_SEG = 1.5              # m between the points of a roundabout's curbs
CURB = 0.15                  # sidewalk height above the road
BUILDING_SINK = 0.5          # building bases go this far into the ground
GROUND_FLOOR = 4.2           # m, walls are cut here (shops below)
PARAPET = (0.35, 0.9)        # roof parapet thickness and height
MARK_Z = 0.012               # markings above the road surface
EDGE_LINE = (0.3, 0.15)      # inset from the road edge, width
LANE_DASH = (3.0, 4.5)       # m: dashes of a roundabout's lane line, and the gaps between
CENTER_LINE = 0.12           # width of each yellow line
GREEN_ROUND = 2.0            # m: corners of gardens, lawns and woods rounded up to this far

OVERRIDES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overrides.json')
REALITY = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reality')
SIDEWALK_MIN, SIDEWALK_MAX = 1.5, 10.0   # real sidewalks: curb to building line, clamped
SIDEWALK_OPEN = 3.0                      # ... where no building faces the road
TREE_MATCH = 4.0                         # m from a canopy crown for a street tree
DOWN = Vector((0, 0, -1))


def inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def find_roundabouts(roads2d, in_building):
    """Roundabouts in the roads' outline: holes nearly round (the island)
    inside a ring road of a steady width, with no building on the island
    and not overlapping another (round blocks in a grid of streets). Returns [(x, y, r_in, r_out)]:
    r_in the island's radius (its outline's nearest point), r_out reaching
    past the ring's outer corners (most rays from the center leave the road
    there; the others follow the entries)."""
    found = []
    roads_p = prep(roads2d)
    for g in getattr(roads2d, 'geoms', [roads2d]):
        for ring in g.interiors:
            hole = Polygon(ring)
            if not math.pi * ROUND_R[0] ** 2 < hole.area < math.pi * ROUND_R[1] ** 2: continue
            if 4 * math.pi * hole.area / hole.length ** 2 < 0.88: continue
            c = hole.centroid
            r_in = c.distance(ring)
            r_max = max(math.hypot(x - c.x, y - c.y) for x, y in ring.coords)
            if r_in < ROUND_R[0] or r_max > 1.25 * r_in: continue
            if any(in_building(c.x + math.cos(a) * r_in * f, c.y + math.sin(a) * r_in * f)
                   for f in (0, 0.3, 0.6, 0.85) for a in [k * math.pi / 6 for k in range(12)]): continue
            exits = []
            for k in range(72):
                dx, dy = math.cos(k * math.pi / 36), math.sin(k * math.pi / 36)
                at = lambda d: roads_p.contains(Point(c.x + dx * d, c.y + dy * d))
                d = r_in
                while d < r_max + 1 and not at(d): d += 0.25
                while d < r_max + 40 and at(d): d += 0.25
                exits.append(d)
            exits.sort()
            r_out = exits[int(len(exits) * 0.6)]
            if 3 <= r_out - r_max <= 25: found.append((c.x, c.y, r_in, r_out))
    return [a for a in found if not any(b is not a and math.hypot(a[0] - b[0], a[1] - b[1]) < a[3] + b[3] for b in found)]


def no_holes(g):
    """A polygon cut into pieces without holes (fills are made from exteriors)."""
    if not g.interiors: return [g]
    x = g.interiors[0].centroid.x
    x0, y0, x1, y1 = g.bounds
    out = []
    for half in (box(x0 - 1, y0 - 1, x, y1 + 1), box(x, y0 - 1, x1 + 1, y1 + 1)):
        part = g.intersection(half)
        out += [q for p in getattr(part, 'geoms', [part]) if p.geom_type == 'Polygon' for q in no_holes(p)]
    return out


def round_ring(coords, d_max):
    """A polygon ring with its corners rounded (quadratic curves starting up
    to d_max from each corner, less on short sides); nearly straight
    points kept as they are."""
    pts = [Vector(c) for c in coords[:-1]]
    if len(pts) < 3: return coords
    out = []
    for i, p1 in enumerate(pts):
        a, b = pts[i - 1] - p1, pts[(i + 1) % len(pts)] - p1
        la, lb = a.length, b.length
        if la < 1e-6 or lb < 1e-6: continue
        turn = math.pi - a.angle(b, math.pi)
        if turn < math.radians(10):
            out.append(p1)
            continue
        d = min(d_max, 0.4 * la, 0.4 * lb)
        s, e = p1 + a / la * d, p1 + b / lb * d
        k = max(2, int(turn / math.radians(15)))
        out += [s * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + e * t * t for t in (j / k for j in range(k + 1))]
    return [(q.x, q.y) for q in out]


def smooth_green(objects, circles=()):
    """Gardens, lawns and woods with rounded outlines (the model's are
    polygons): their faces merged in 500 m cells (a margin around each, so
    that the cells' edges are not rounded), the outlines' corners rounded
    (round_ring), filled again. Grass on a roundabout's island becomes a
    disk filling it up under its sidewalk (circles: (x, y, r_in, r_out))."""
    CELL, MARGIN = 500.0, 4 * GREEN_ROUND
    for o in [o for o in objects if o.type == 'MESH' and ('vegetation' in o.name or 'forest' in o.name)]:
        bm = bmesh.new(); bm.from_mesh(o.data)
        cells, touched = {}, set()
        for f in bm.faces:
            pts = [v.co.xy[:] for v in f.verts]
            if len(pts) < 3: continue
            cx = sum(q[0] for q in pts) / len(pts); cy = sum(q[1] for q in pts) / len(pts)
            cells.setdefault((math.floor(cx / CELL), math.floor(cy / CELL)), []).append(pts)
            # every cell the face reaches into (its centroid's cell alone would cut it)
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            touched |= {(i, j) for i in range(math.floor(min(xs) / CELL), math.floor(max(xs) / CELL) + 1)
                        for j in range(math.floor(min(ys) / CELL), math.floor(max(ys) / CELL) + 1)}
        for cx, cy, r_in, _ in circles:
            touched |= {(i, j) for i in range(math.floor((cx - r_in) / CELL), math.floor((cx + r_in) / CELL) + 1)
                        for j in range(math.floor((cy - r_in) / CELL), math.floor((cy + r_in) / CELL) + 1)}
        n_in = len(bm.faces)
        bm.free()
        out = bmesh.new()
        for (i, j) in touched:
            cell = box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL)
            area = cell.buffer(MARGIN, join_style=2)
            near = [q for di in (-1, 0, 1) for dj in (-1, 0, 1) for q in cells.get((i + di, j + dj), [])]
            polys = [g for g in (Polygon(q) for q in near) if g.is_valid and g.area > 1e-6 and g.intersects(area)]
            if not polys: continue
            u = unary_union(polys).buffer(0).intersection(area)
            for cx, cy, r_in, _ in circles:
                if r_in - SIDEWALK_WIDTH < 0.5: continue
                island = Point(cx, cy).buffer(r_in, quad_segs=max(8, int(math.pi * r_in / ROUND_SEG / 2)))
                if not island.intersects(area) or u.intersection(island).area < 1.0: continue
                lawn = Point(cx, cy).buffer(r_in - SIDEWALK_WIDTH + 0.3, quad_segs=max(8, int(math.pi * r_in / ROUND_SEG / 2)))
                u = unary_union([u.difference(island), lawn])
            smooth = []
            for g in getattr(u, 'geoms', [u]):
                if g.geom_type != 'Polygon' or g.is_empty: continue
                holes = [h for h in (round_ring(list(r.coords), GREEN_ROUND) for r in g.interiors) if len(h) >= 3]
                smooth.append(Polygon(round_ring(list(g.exterior.coords), GREEN_ROUND), holes).buffer(0))
            piece = unary_union(smooth).intersection(cell) if smooth else Polygon()
            for g in getattr(piece, 'geoms', [piece]):
                if g.geom_type != 'Polygon' or g.is_empty: continue
                loops = [[Vector((x, y, 0)) for x, y in list(r.coords)[:-1]] for r in (g.exterior, *g.interiors)]
                verts = [out.verts.new(q) for loop in loops for q in loop]
                for tri in geometry.tessellate_polygon(loops):
                    try:
                        f = out.faces.new([verts[k] for k in tri])
                    except ValueError:
                        continue
                    f.normal_update()
                    if f.normal.z < 0: f.normal_flip()
        out.to_mesh(o.data); out.free()
        print('green rounded', o.name, n_in, '->', len(o.data.polygons), 'faces', flush=True)


def road_class(name):
    return next((k for k in ROADS if f'roads_{k}' in name), None)


def add_override_areas(objects, offset):
    """Adds the hand-drawn areas of overrides.json as flat layers.
    offset: source position of the scene origin. Returns the polygons under
    which buildings must be removed."""
    areas = json.load(open(OVERRIDES))['areas'] if os.path.exists(OVERRIDES) else []
    removals = []
    for area in areas:
        poly = [(x - offset[0], y - offset[1]) for x, y in area['polygon']]
        bm = bmesh.new()
        face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in poly])
        bmesh.ops.triangulate(bm, faces=[face], quad_method='BEAUTY', ngon_method='BEAUTY')
        for f in bm.faces:  # face up, whatever the polygon's winding
            if f.normal.z < 0: f.normal_flip()
        me = bpy.data.meshes.new(area['name'])
        bm.to_mesh(me); bm.free()
        like = next((o for o in objects.values() if area['layer'] in o.name), None)
        if like and like.data.materials: me.materials.append(like.data.materials[0])
        ob = bpy.data.objects.new(f"map_5.osm_{area['layer']}_{area['name']}", me)
        bpy.context.scene.collection.objects.link(ob)
        objects[ob.name] = ob
        if area.get('remove_buildings'): removals.append(poly)
        print('override area', area['name'])
    return removals


class Reality:
    """Corrections of tools/reality/*.json, in scene coordinates (Blender x,
    y = game x, -z; the scene origin is the game origin)."""
    def __init__(self):
        self.zones, self.removals, self.added, self.trees, self.stops = [], [], [], [], []
        for path in sorted(glob.glob(os.path.join(REALITY, '*.json'))):
            d = json.load(open(path))
            if 'zone' not in d: continue   # green.json: see add_green_areas
            x0, x1, z0, z1 = d['zone']
            self.zones.append((x0, x1, -z1, -z0))
            self.removals += [(r['x'], -r['z']) for r in d['remove_buildings']]
            self.added += [([(x, -z) for x, z in b['polygon']], b['height']) for b in d['add_buildings']]
            self.trees += [(x, -z) for x, z, _ in d['trees']]
            self.stops += [(s['x'], -s['z']) for s in d['bus_stops']]
            print('reality', os.path.basename(path), len(d['remove_buildings']), 'removed', len(d['add_buildings']), 'added',
                  len(d['trees']), 'trees', len(d['bus_stops']), 'bus stops')
        self.tree_kd = kdtree.KDTree(len(self.trees))
        for i, (x, y) in enumerate(self.trees): self.tree_kd.insert((x, y, 0), i)
        self.tree_kd.balance()

    def inside(self, x, y):
        return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in self.zones)

    def near_tree(self, x, y):
        return bool(self.trees) and self.tree_kd.find((x, y, 0))[2] < TREE_MATCH


def add_real_buildings(objects, reality, ground):
    """Extruded footprints of the buildings the model lacks, as one more
    buildings layer (processed like the others: parapets, ground floor cut)."""
    if not reality.added: return
    bm = bmesh.new()
    for poly, height in reality.added:
        cx = sum(x for x, _ in poly) / len(poly); cy = sum(y for _, y in poly) / len(poly)
        g = ground(cx, cy)
        try:
            face = bm.faces.new([bm.verts.new((x, y, g)) for x, y in poly])
        except ValueError:
            continue  # degenerate footprint
        if face.normal.z < 0: face.normal_flip()
        ext = bmesh.ops.extrude_face_region(bm, geom=[face])
        top = [v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)]
        for v in top: v.co.z = g + height
        # bottom face points down
        if face.normal.z > 0: face.normal_flip()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    like = next((o for o in objects.values() if 'buildings' in o.name), None)
    ob = new_object('map_5.osm_buildings_real', bm, like.data.materials[:1] if like else [])
    objects[ob.name] = ob
    print('real buildings added', len(reality.added))


def add_green_areas(objects):
    """Green layers from reality/green.json (game x, z polygons with holes)."""
    path = os.path.join(REALITY, 'green.json')
    if not os.path.exists(path): return
    data = json.load(open(path))
    for kind in ('vegetation', 'forest'):
        bm = bmesh.new()
        for rings in data[kind]:
            loops = [[Vector((x, -z, 0)) for x, z in ring] for ring in rings]
            pts = [p for loop in loops for p in loop]
            verts = [bm.verts.new(p) for p in pts]
            for tri in geometry.tessellate_polygon(loops):
                try:
                    f = bm.faces.new([verts[i] for i in tri])
                except ValueError:
                    continue
                if f.normal.z < 0: f.normal_flip()
        like = next((o for o in objects.values() if f'osm_{kind}' in o.name), None) \
            or next((o for o in objects.values() if 'osm_vegetation' in o.name), None)
        ob = new_object(f'map_5.osm_{kind}_green', bm, like.data.materials[:1] if like else [])
        objects[ob.name] = ob
        print('green', kind, len(data[kind]), 'areas')


def islands(bm):
    seen = set()
    for f in bm.faces:
        if f in seen: continue
        island, stack = [], [f]
        while stack:
            g = stack.pop()
            if g in seen: continue
            seen.add(g); island.append(g)
            for e in g.edges:
                stack.extend(h for h in e.link_faces if h not in seen)
        yield island


def new_object(name, bm, materials):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in materials: me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def material(name, color):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = color
    return m


def process(offset=(0.0, 0.0)):
    rnd = random.Random(1)
    objects = {o.name: o for o in bpy.context.scene.objects}
    terrain = objects['Terrain']
    ground_bvh = BVHTree.FromObject(terrain, bpy.context.evaluated_depsgraph_get())

    def ground(x, y):
        hit = ground_bvh.ray_cast(Vector((x, y, 5000)), DOWN)
        return hit[0].z if hit[0] is not None else 0.0

    no_buildings = add_override_areas(objects, offset)
    add_green_areas(objects)
    reality = Reality()
    add_real_buildings(objects, reality, ground)

    def removed(island):
        """An island the real-world data does not have (its footprint holds a removal point)."""
        if not reality.removals: return False
        xs = [v.co.x for g in island for v in g.verts]; ys = [v.co.y for g in island for v in g.verts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        pts = [(x, y) for x, y in reality.removals if x0 <= x <= x1 and y0 <= y <= y1]
        return any(inside([v.co.xy for v in g.verts], x, y) for x, y in pts for g in island if g.normal.z > 0.5)

    # --- Buildings: on the flat ground, parapets, ground floor cut ------------
    building_objs = [o for o in objects.values() if 'buildings' in o.name]
    for o in building_objs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        roofs = []
        for island in list(islands(bm)):
            verts = {v for g in island for v in g.verts}
            cx = sum(v.co.x for v in verts) / len(verts); cy = sum(v.co.y for v in verts) / len(verts)
            if any(inside(poly, cx, cy) for poly in no_buildings) or removed(island):
                bmesh.ops.delete(bm, geom=list(verts), context='VERTS')
                continue
            g = ground(cx, cy)
            base = min(v.co.z for v in verts)
            for v in verts:
                v.co.z = -BUILDING_SINK if v.co.z <= base + 0.3 else v.co.z - g
            top = max(v.co.z for v in verts)
            if top > 3.5:
                roofs += [f for f in island if f.normal.z > 0.95 and f.calc_center_median().z > top - 0.5]
        bm.normal_update()
        roofs = [f for f in roofs if f.is_valid]
        if roofs:
            bmesh.ops.inset_region(bm, faces=roofs, thickness=PARAPET[0], depth=-PARAPET[1],
                                   use_even_offset=True, use_boundary=True)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                               plane_co=(0, 0, GROUND_FLOOR), plane_no=(0, 0, 1))
        bm.to_mesh(o.data); bm.free()
        print('buildings', o.name, 'roofs', len(roofs))
    buildings_bvh = [BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()) for o in building_objs]

    def in_building(x, y):
        for b in buildings_bvh:
            hit = b.ray_cast(Vector((x, y, 1000)), DOWN)
            if hit[0] is not None and hit[0].z > 1: return True
        return False

    # --- Roads: flat ----------------------------------------------------------
    road_objs = [o for o in objects.values() if 'roads_' in o.name]
    for o in road_objs:
        z = ROADS.get(road_class(o.name), OTHER_ROADS)
        for v in o.data.vertices: v.co.z = z

    # All roads with sidewalks, merged, to find edges and what lies on a roadway
    bm = bmesh.new()
    names = list(ROADS)
    face_cls = []
    for o in road_objs:
        c = road_class(o.name)
        if c is None: continue
        bm.from_mesh(o.data)
        face_cls += [names.index(c)] * (len(bm.faces) - len(face_cls))
    cls_layer = bm.faces.layers.int.new('cls')
    bm.faces.ensure_lookup_table()
    for f, c in zip(bm.faces, face_cls): f[cls_layer] = c
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)
    bm.verts.index_update()
    road_bvh = BVHTree.FromPolygons([(v.co.x, v.co.y, 0) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])

    def on_road(x, y):
        return road_bvh.ray_cast(Vector((x, y, 1)), DOWN, 2)[0] is not None

    def covering(x, y):
        """Number of road triangles under a point (2+ inside junctions)."""
        return len(road_bvh.find_nearest_range(Vector((x, y, 0)), 0.01))

    # --- Markings ---------------------------------------------------------------
    white, yellow = bmesh.new(), bmesh.new()

    def strip(target, a, b, d, width, z):
        """Quad from a to b (2D), shifted by d across, of the given width."""
        t = (b - a)
        if t.length < 0.05: return
        n = Vector((-t.y, t.x)).normalized()
        p = [a + n * (d - width / 2), b + n * (d - width / 2), b + n * (d + width / 2), a + n * (d + width / 2)]
        c = (a + b) / 2 + n * d
        if covering(c.x, c.y) != 1: return  # crosses a junction or another road
        target.faces.new([target.verts.new((q.x, q.y, z)) for q in p])

    for f in bm.faces:
        cls = names[f[cls_layer]]
        if cls not in MAJOR: continue
        z = ROADS[cls] + MARK_Z
        inner = [e for e in f.edges if not e.is_boundary]
        # Center line between the midpoints of the triangle's inner edges
        if len(inner) == 2:
            m1 = (inner[0].verts[0].co.xy + inner[0].verts[1].co.xy) / 2
            m2 = (inner[1].verts[0].co.xy + inner[1].verts[1].co.xy) / 2
            width = min(e.calc_length() for e in inner)
            if width < 6: continue
            if cls in ('trunk', 'primary', 'secondary'):
                strip(yellow, m1, m2, 0.12, CENTER_LINE, z)
                strip(yellow, m1, m2, -0.12, CENTER_LINE, z)
            else:
                strip(yellow, m1, m2, 0, CENTER_LINE, z)

    # --- Sidewalks --------------------------------------------------------------
    def edge_normal(e):
        a, b = e.verts[0].co.xy, e.verts[1].co.xy
        d = (b - a).normalized()
        n = Vector((d.y, -d.x))
        inside_pt = e.link_faces[0].calc_center_median().xy
        return -n if n.dot(inside_pt - a) > 0 else n

    # The roads merged into one outline, the block corners (concave corners
    # of the roads) closed in arcs: the curb follows it
    # (in 500 m cells, a margin around each: the whole city at once takes
    # too much memory)
    from shapely.geometry import box as sbox
    CELL, MARGIN = 500.0, 3 * CORNER_RADIUS
    cells = {}
    for f in bm.faces:
        pts = [v.co.xy[:] for v in f.verts]
        if len(pts) < 3: continue
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        cells.setdefault((math.floor(cx / CELL), math.floor(cy / CELL)), []).append(pts)
    def cell_roads(i, j):
        """The roads merged in cell (i, j) and a margin around it."""
        cell = sbox(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL)
        near = []
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                near += cells.get((i + di, j + dj), [])
        polys = [p for p in (Polygon(q) for q in near) if p.is_valid and p.area > 1e-4]
        area = cell.buffer(MARGIN, join_style=2)
        return cell, area, unary_union([p for p in polys if p.intersects(area)]).buffer(0).intersection(area)

    # Roundabouts: found on the whole outline, then their ring road laid as a
    # true annulus (the model's is a polygon) in each cell, before the
    # corners are closed: both curbs become circles, the corners with the
    # entries rounded like the others (no operation on the whole city's
    # outline after that: they take hours)
    road_parts = []
    for (i, j) in list(cells):
        cell, _, u = cell_roads(i, j)
        road_parts.append(u.intersection(cell))
        del u
    roads2d = unary_union(road_parts).buffer(0)
    del road_parts
    rounds, circles = [], []
    for cx, cy, r_in, r_out in find_roundabouts(roads2d, in_building):
        ctr = Point(cx, cy)
        segs = lambda r: max(8, int(2 * math.pi * r / ROUND_SEG / 4))
        island = ctr.buffer(r_in, quad_segs=segs(r_in))
        rounds.append((ctr.buffer(r_out, quad_segs=segs(r_out)).difference(island), island))
        circles.append((cx, cy, r_in, r_out))
        print('roundabout', round(cx, 1), round(cy, 1), 'radius', round(r_in, 1), '-', round(r_out, 1), flush=True)
    del roads2d

    road_parts, closed_parts, round_fills = [], [], []
    for (i, j) in list(cells):
        cell, area, u = cell_roads(i, j)
        here = [(ann, isl) for ann, isl in rounds if ann.intersects(area)]
        if here:
            anns = unary_union([ann for ann, _ in here]).intersection(area)
            round_fills.append(anns.intersection(cell).difference(u))
            u = unary_union([u, anns]).difference(unary_union([isl for _, isl in here]))
        c = u.buffer(CORNER_RADIUS, quad_segs=6).buffer(-CORNER_RADIUS, quad_segs=6)
        road_parts.append(u.intersection(cell))
        closed_parts.append(c.intersection(cell))
        del u, c
    del cells
    roads2d = unary_union(road_parts).buffer(0)
    closed = unary_union(closed_parts).simplify(0.05).buffer(0)
    del road_parts, closed_parts
    # only the corners: closing also fills narrow gaps between two roads
    # (islands, medians), left as they were
    fills = closed.difference(roads2d)
    small = [g for g in getattr(fills, 'geoms', [fills]) if not g.is_empty and g.area < CORNER_MAX_AREA]
    fills = unary_union(small)
    closed = unary_union([roads2d, fills]).buffer(0)
    # the ring roads' surface where the model's road does not reach
    round_fills = unary_union(round_fills) if round_fills else Polygon()
    # road_gaps zones (overrides.json): the narrow gaps between two road
    # ribbons there (a boulevard's carriageways side by side, no median)
    # become road; their curbs stay for the edge lines, which mark the middle
    zones = json.load(open(OVERRIDES)).get('road_gaps', []) if os.path.exists(OVERRIDES) else []
    gaps = []
    if zones:
        zone = unary_union([Polygon([(x, -z) for x, z in g['polygon']]) for g in zones])
        zone_p = prep(zone)
        for g in getattr(closed, 'geoms', [closed]):
            for ring in g.interiors:
                hole = Polygon(ring)
                # narrow holes met by a zone: their part in it (the median runs on past the
                # zone's ends, 2026-10-22: none was wholly inside, nothing was turned to road)
                if zone_p.intersects(hole) and 2 * hole.area / hole.length < GAP_WIDTH:
                    part = hole.intersection(zone)
                    if not part.is_empty: gaps.append(part)
    gaps = unary_union(gaps) if gaps else Polygon()
    gaps_p = prep(gaps.buffer(0.3)) if gaps else None
    print('road gaps', len(getattr(gaps, 'geoms', [gaps])) if gaps else 0, round(gaps.area), 'm2', flush=True)
    print('road outline', round(roads2d.area), 'm2, corner fills', round(fills.area), 'm2, roundabouts', len(rounds), flush=True)
    if rounds:
        rings_p = prep(unary_union([ann for ann, _ in rounds]))
        on_ring = [f for f in yellow.faces if rings_p.contains(Point(*f.calc_center_median().xy))]
        bmesh.ops.delete(yellow, geom=on_ring, context='FACES')
    closed_p = prep(closed)

    # curb loops: rings of the outline, densified on the long sides
    cb = bmesh.new()
    edge_cls = {}
    rings = []
    for g in getattr(closed, 'geoms', [closed]):
        rings.append(g.exterior)
        rings.extend(g.interiors)
    for ring in rings:
        line = LineString(ring.coords)
        pts = [Vector(c) for c in line.coords][:-1]
        dense = []
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            k = max(1, int((b - a).length // 6.0))
            dense += [a + (b - a) * (j / k) for j in range(k)]
        if len(dense) < 3: continue
        vs = [cb.verts.new((p.x, p.y, 0)) for p in dense]
        for i in range(len(vs)):
            try: cb.edges.new((vs[i], vs[(i + 1) % len(vs)]))
            except ValueError: pass
    cb.verts.ensure_lookup_table()

    def curb_normal(e):
        a, b = e.verts[0].co.xy, e.verts[1].co.xy
        d = (b - a).normalized()
        n = Vector((d.y, -d.x))
        m = (a + b) / 2
        p = m + n * 0.3
        return -n if closed_p.contains(Point(p.x, p.y)) else n

    boundary = [e for e in cb.edges if e.calc_length() > 1e-3]
    normals = {e: curb_normal(e) for e in boundary}
    # each curb edge takes the class of the road beside it (nearest road face)
    bm.faces.ensure_lookup_table()
    for e in boundary:
        m = (e.verts[0].co.xy + e.verts[1].co.xy) / 2 - normals[e] * 1.0
        hit = road_bvh.find_nearest(Vector((m.x, m.y, 0)))
        edge_cls[e] = names[bm.faces[hit[2]][cls_layer]] if hit[2] is not None else 'residential'

    # the corners' road surface, up to the arcs
    fill_bm = bmesh.new()
    fill_z = ROADS['residential']
    for g in [*getattr(fills, 'geoms', [fills]), *(q for p in [*getattr(round_fills, 'geoms', [round_fills]), *getattr(gaps, 'geoms', [gaps])] if p.geom_type == 'Polygon' for q in no_holes(p))]:
        if g.is_empty or g.area < 0.05 or g.geom_type != 'Polygon': continue
        pts = list(g.exterior.coords)[:-1]
        if len(pts) < 3: continue
        try:
            f = fill_bm.faces.new([fill_bm.verts.new((x, y, fill_z)) for x, y in pts])
        except ValueError:
            continue
    bmesh.ops.triangulate(fill_bm, faces=fill_bm.faces[:])
    for f in fill_bm.faces:
        f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    road_mat = next((o.active_material for o in road_objs if road_class(o.name) == 'residential' and o.active_material), None)
    new_object('map_5.osm_roads_residential_corners', fill_bm, [road_mat or material('RoadCorner', (0.3, 0.3, 0.3, 1))])

    band = bmesh.new()
    inner_v, outer_v, vnormal = {}, {}, {}
    sidewalk_z = max(ROADS.values()) + CURB
    curb_n, curb_scale = {}, {}
    for e in boundary:
        for v in e.verts:
            if v in curb_n: continue
            ns = [normals[x] for x in v.link_edges if x in normals]
            n = sum(ns, Vector((0, 0)))
            curb_n[v] = n.normalized() if n.length > 1e-6 else ns[0]
            curb_scale[v] = 1 / max(0.5, min(curb_n[v].dot(m) for m in ns))

    # White edge lines along the main roads' curbs, inset into the road
    # (curb_n points away from the road), following the arcs and the
    # roundabouts' circles; not around the corners at crossings
    # (on the roundabouts' curbs whatever the road's class)
    corners_p = prep(fills.buffer(0.5)) if not fills.is_empty else None
    circle_grid = {}
    for c in circles:
        circle_grid.setdefault((int(c[0] // 100), int(c[1] // 100)), []).append(c)

    def on_circle(m):
        near = [c for di in (-1, 0, 1) for dj in (-1, 0, 1) for c in circle_grid.get((int(m.x // 100) + di, int(m.y // 100) + dj), [])]
        return any(min(abs(math.hypot(m.x - cx, m.y - cy) - r) for r in (r_in, r_out)) < 0.3 for cx, cy, r_in, r_out in near)

    for e in boundary:
        cls = edge_cls[e]
        a, b = e.verts
        m = (a.co.xy + b.co.xy) / 2
        if not on_circle(m):
            if cls not in MAJOR: continue
            if corners_p and corners_p.contains(Point(m.x, m.y)): continue
        z = ROADS.get(cls, OTHER_ROADS) + MARK_Z
        q = [v.co.xy - curb_n[v] * d * curb_scale[v]
             for v, d in ((a, EDGE_LINE[0]), (b, EDGE_LINE[0]), (b, sum(EDGE_LINE)), (a, sum(EDGE_LINE)))]
        try:
            white.faces.new([white.verts.new((p.x, p.y, z)) for p in q])
        except ValueError:
            pass
    # Lane line in the middle of the wide rings: dashes along the circle
    lane_z = max(ROADS.values()) + MARK_Z
    for cx, cy, r_in, r_out in circles:
        if r_out - r_in < 7: continue
        r = (r_in + r_out) / 2
        step = sum(LANE_DASH) / r
        for k in range(int(2 * math.pi / step)):
            a0 = k * step
            arc = [a0 + LANE_DASH[0] / r * t / 3 for t in range(4)]
            ring = [(r - EDGE_LINE[1] / 2, t) for t in arc] + [(r + EDGE_LINE[1] / 2, t) for t in reversed(arc)]
            white.faces.new([white.verts.new((cx + d * math.cos(t), cy + d * math.sin(t), lane_z)) for d, t in ring])
    for target, name, color in ((white, 'markings_white', (0.92, 0.92, 0.9, 1)), (yellow, 'markings_yellow', (0.95, 0.72, 0.1, 1))):
        for f in target.faces:
            f.normal_update()
            if f.normal.z < 0: f.normal_flip()
        print(name, len(target.faces))
        new_object(name, target, [material(name, color)])

    # Real sidewalks (reality zones): from the curb to the building line,
    # smoothed along the curb so the outer edge does not zigzag
    def building_line(p, n):
        d = 0.5
        while d <= SIDEWALK_MAX:
            q = p + n * d
            if in_building(q.x, q.y): return max(SIDEWALK_MIN, d - 0.25)
            d += 0.5
        return SIDEWALK_OPEN
    width = {v: building_line(v.co.xy, curb_n[v]) if reality.inside(v.co.x, v.co.y) else SIDEWALK_WIDTH for v in curb_n}
    for _ in range(3):
        nxt = {}
        for v, w in width.items():
            ws = [width[x.other_vert(v)] for x in v.link_edges if x in normals and x.other_vert(v) in width]
            nxt[v] = min(w, (w * 2 + sum(ws)) / (2 + len(ws)))   # never past the building line
        width = nxt
    for v, n in curb_n.items():
        inner_v[v] = band.verts.new((v.co.x, v.co.y, sidewalk_z))
        o = v.co.xy + n * width[v] * curb_scale[v]
        outer_v[v] = band.verts.new((o.x, o.y, sidewalk_z))
        vnormal[v] = n
    band_faces = {}
    for e in boundary:
        a, b = e.verts
        try:
            band_faces[e] = band.faces.new((inner_v[a], inner_v[b], outer_v[b], outer_v[a]))
        except ValueError:
            pass

    # Drop pieces over another road (crossings, overlapping ribbons)
    def over_road(f):
        c = f.calc_center_median().xy
        return closed_p.contains(Point(c.x, c.y))
    def in_gap(f):
        c = f.calc_center_median().xy
        return gaps_p is not None and gaps_p.contains(Point(c.x, c.y))
    dead = {e for e, f in band_faces.items() if over_road(f) or in_gap(f)}
    bmesh.ops.delete(band, geom=[band_faces[e] for e in dead], context='FACES')
    kept = {e: f for e, f in band_faces.items() if e not in dead}
    curb_verts = set(inner_v.values())
    curb_edges = [e for e in band.edges if e.is_valid and e.is_boundary and all(v in curb_verts for v in e.verts)]
    ext = bmesh.ops.extrude_edge_only(band, edges=curb_edges)
    for v in (g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)):
        v.co.z = min(ROADS.values()) - 0.02
    bmesh.ops.delete(band, geom=[v for v in band.verts if not v.link_faces], context='VERTS')
    for f in band.faces:
        if f.normal.z < -0.5: f.normal_flip()
    paving = bpy.data.materials.get('Map-L.012') or material('Sidewalk', (0.8, 0.78, 0.74, 1))

    # --- Street furniture -------------------------------------------------------
    props = []
    taken = {}
    sparse = set()

    def free(kind, x, y, spacing):
        """True if no prop of this kind within spacing and nothing within 1.5 m."""
        cx, cy = int(x // 20), int(y // 20)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for k, px, py in taken.get((cx + dx, cy + dy), []):
                    d = math.hypot(px - x, py - y)
                    if d < 1.5 or (k == kind and d < spacing): return False
        return True

    def place(kind, x, y, heading, spacing, z=None):
        key = (kind, int(x // spacing), int(y // spacing)) if spacing > 20 else None
        if key in sparse: return False
        if not free(kind, x, y, min(spacing, 20)): return False
        if on_road(x, y) or in_building(x, y): return False
        if key: sparse.add(key)
        taken.setdefault((int(x // 20), int(y // 20)), []).append((kind, x, y))
        # Game coordinates: x, y up, z = -y
        props.append([kind, round(x, 2), round(sidewalk_z if z is None else z, 2), round(-y, 2), round(heading, 3)])
        return True

    SIGNS = ['sign_speed', 'sign_noparking', 'sign_pedestrian', 'sign_direction']
    # Bus stops of the reality zones first (Casabus totems, on the closest
    # curb, facing the road)
    curbs = list(kept)
    curb_kd = kdtree.KDTree(len(curbs))
    for i, e in enumerate(curbs):
        curb_kd.insert(((e.verts[0].co.x + e.verts[1].co.x) / 2, (e.verts[0].co.y + e.verts[1].co.y) / 2, 0), i)
    curb_kd.balance()
    half_curb = max(((e.verts[1].co.xy - e.verts[0].co.xy).length / 2 for e in curbs), default=0)
    def nearest_curb(x, y, radius):
        """(distance, point on the curb, normal toward the sidewalk) or None."""
        best = None
        # (indexed by edge middles: search wider by half the longest edge)
        for _, i, _ in curb_kd.find_range((x, y, 0), radius + half_curb):
            e = curbs[i]
            a, b = e.verts[0].co.xy, e.verts[1].co.xy
            t = max(0.0, min(1.0, (Vector((x, y)) - a).dot(b - a) / max((b - a).length_squared, 1e-9)))
            q = a + (b - a) * t
            d = (q - Vector((x, y))).length
            if d <= radius and (best is None or d < best[0]): best = (d, q, normals[e])
        return best

    for x, y in reality.stops:
        best = nearest_curb(x, y, 25)
        if best:
            _, q, n = best
            place('casabus', *(q + n * 1.0), math.atan2(-n.x, n.y), 5)
    for e, f in kept.items():
        cls = edge_cls[e]
        major = cls in MAJOR
        a, b = e.verts[0].co.xy, e.verts[1].co.xy
        n = normals[e]                    # from the road toward the sidewalk
        heading = math.atan2(-n.x, n.y)   # game yaw of -n: props face the road
        length = (b - a).length
        for k in range(int(length // 4) + 1):
            p = a + (b - a) * min(1, (k * 4 + 2) / max(length, 1e-6))
            r = rnd.random()
            if place('streetlight', *(p + n * 0.45), heading, 30 if major else 36): continue
            real = reality.inside(p.x, p.y)
            tp = p + n * 1.8
            if r < 0.55 and (not real or reality.near_tree(tp.x, tp.y)) and place('tree', *tp, heading, 11): continue
            if major and not real and r < 0.05 and place('busstop', *(p + n * 1.7), heading, 400): continue
            if r < 0.08 and place('bench', *(p + n * 2.4), heading, 50): continue
            if r < 0.12 and place('bin', *(p + n * 0.5), heading, 45): continue
            if r < 0.07 and place(rnd.choice(SIGNS), *(p + n * 0.35), heading, 70): continue
    # Real trees (canopy crowns) not matched by a street tree: on sidewalks,
    # squares, lawns (off the roads and buildings; place() checks)
    # (with a tree pit on the sidewalks, straight in the ground elsewhere)
    band_bvh = BVHTree.FromBMesh(band) if reality.trees else None
    for x, y in reality.trees:
        if on_road(x, y):
            # A crown over the street: its trunk is on the sidewalk beside
            best = nearest_curb(x, y, 6)
            if not best: continue
            _, q, n = best
            x, y = q + n * 1.2
        on_sidewalk = band_bvh.ray_cast(Vector((x, y, 10)), DOWN, 20)[0] is not None
        place('tree' if on_sidewalk else 'tree_free', x, y, rnd.uniform(-math.pi, math.pi), 4,
              None if on_sidewalk else LAYERS[3][1])
    # Curb ends (the sidewalk stops at a crossing road): traffic lights / stop signs
    for e, f in kept.items():
        cls = edge_cls[e]
        for v in e.verts:
            if sum(1 for x in v.link_edges if x in kept) != 1: continue
            n = vnormal[v]
            p = v.co.xy + n * 0.6
            heading = math.atan2(-n.x, n.y)
            if cls in MAJOR:
                place('trafficlight', p.x, p.y, heading, 14)
            elif rnd.random() < 0.35:
                place('sign_stop', p.x, p.y, heading, 25)
    # Corners rounded at crossings: a traffic light (main roads) or a stop sign
    # on the sidewalk at the arc's middle
    for g in getattr(fills, 'geoms', [fills]):
        if g.is_empty or g.area < 2.0 or g.geom_type != 'Polygon': continue
        c = g.representative_point()
        best = nearest_curb(c.x, c.y, CORNER_RADIUS * 2)
        if not best: continue
        _, q, n = best
        e_cls = 'residential'
        hit = road_bvh.find_nearest(Vector((c.x, c.y, 0)))
        if hit[2] is not None: e_cls = names[bm.faces[hit[2]][cls_layer]]
        p = q + n * 0.6
        heading = math.atan2(-n.x, n.y)
        if e_cls in MAJOR: place('trafficlight', p.x, p.y, heading, 14)
        elif rnd.random() < 0.35: place('sign_stop', p.x, p.y, heading, 25)
    print('sidewalks', len(band.faces), 'props', len(props))
    new_object('sidewalks', band, [paving])
    cb.free()
    bm.free()

    smooth_green(list(bpy.context.scene.objects), circles)

    # --- Other flat layers and terrain -------------------------------------------
    for o in objects.values():
        off = next((h for key, h in LAYERS if key in o.name), None)
        if off is None or o is terrain or 'roads_' in o.name: continue
        for v in o.data.vertices: v.co.z = off
    for v in terrain.data.vertices: v.co.z = TERRAIN_Z
    return props
