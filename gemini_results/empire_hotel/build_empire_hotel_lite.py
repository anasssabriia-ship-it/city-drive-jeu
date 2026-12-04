"""Build optimized Empire Hotel PBR GLB strictly under 1.0 MB (standard glTF 2.0, no Draco)
while preserving full photorealistic v2 weathering quality!"""
import bpy
import bmesh
import math
import os
import sys
import time
import struct
import json
import io
import numpy as np
from mathutils import Vector

BRAIN = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd'
INPUT_GLB = os.path.join(BRAIN, 'scratch', 'input_model.glb')
BASE_TEX_DIR = os.path.join(BRAIN, 'scratch', 'base_tex')
BAKE_DIR = os.path.join(BRAIN, 'scratch', 'baked_lite')
OUT_RAW_GLB = os.path.join(BRAIN, 'scratch', 'empire_hotel_lite_raw.glb')
os.makedirs(BAKE_DIR, exist_ok=True)
os.chdir(BAKE_DIR)

t0 = time.time()
def log(msg):
    print(f"[{time.time()-t0:5.1f}s] {msg}", flush=True)

# ---------------------------------------------------------------------------
# Import GLB & Fix Normals
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=INPUT_GLB)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
log(f"Imported {len(meshes)} meshes")

for obj in meshes:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

# Separate Foundation_export material so it doesn't waste Walls atlas
found_obj = bpy.data.objects.get('Foundation_export')
if found_obj:
    fmat = bpy.data.materials.new('Foundation_Stone')
    fmat.use_nodes = True
    found_obj.data.materials.clear()
    found_obj.data.materials.append(fmat)

# ---------------------------------------------------------------------------
# Step 1: Safe Geometry Optimization (ZERO visible silhouette change!)
#   - Remove strictly-interior faces inside the closed building volume (under Flat roof deck)
#   - Remove underside of Flat roof deck & underside of Foundation (z <= 0.01 pointing down)
#   - Remove back-faces flush against solid walls (blocked at < 4cm along +normal)
#   - Simplify 32-sided tiny micro-cylinders (pipe straps, rainwater pipe, fan, vent)
#   - Merge into 1 clean multi-material mesh (eliminates 22-node buffer overhead)
# ---------------------------------------------------------------------------
roof_obj = bpy.data.objects.get('Flat roof deck_export')
roof_inv = roof_obj.matrix_world.inverted() if roof_obj else None

# Build BVH of entire scene in world space for exact occlusion culling of flush back-faces
from mathutils.bvhtree import BVHTree
all_verts = []
all_polys = []
v_off = 0
for obj in meshes:
    mw = obj.matrix_world
    me = obj.data
    for v in me.vertices:
        all_verts.append(mw @ v.co)
    for p in me.polygons:
        if len(p.vertices) == 3:
            all_polys.append((p.vertices[0] + v_off, p.vertices[1] + v_off, p.vertices[2] + v_off))
        elif len(p.vertices) == 4:
            all_polys.append((p.vertices[0] + v_off, p.vertices[1] + v_off, p.vertices[2] + v_off))
            all_polys.append((p.vertices[0] + v_off, p.vertices[2] + v_off, p.vertices[3] + v_off))
    v_off += len(me.vertices)

scene_bvh = BVHTree.FromPolygons(all_verts, all_polys)

# Pre-build hemisphere test directions around +Z (we'll rotate to face normal)
hemi_dirs = [Vector((0, 0, 1))]
for a in range(8):
    ang = a * math.pi / 4.0
    hemi_dirs.append(Vector((math.cos(ang) * 0.65, math.sin(ang) * 0.65, 0.76)).normalized())

total_before = 0
total_removed = 0

for obj in meshes:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    mw = obj.matrix_world
    mw3 = mw.to_3x3()
    mat_names = [m.name if m else '' for m in obj.data.materials]
    to_del = []
    total_before += len(bm.faces)

    for f in bm.faces:
        wc = mw @ f.calc_center_median()
        wn = (mw3 @ f.normal).normalized()
        mn = mat_names[f.material_index] if f.material_index < len(mat_names) else ''

        # 1. Underside of entire building (ground contact z < 0.05 facing down)
        if wc.z < 0.05 and wn.z < -0.7:
            to_del.append(f); continue
        # 2. Underside of flat roof deck (hidden ceiling inside building)
        if obj.name == 'Flat roof deck_export' and wn.z < -0.5:
            to_del.append(f); continue
        # 3. Underground Foundation_export (completely covered by walls & ground)
        if obj.name == 'Foundation_export':
            to_del.append(f); continue
        # 4. Strictly-interior wall back-faces (Ivory lime plaster) AND upper-floor shutter slat back-faces (z > 6.5m ONLY!)
        # NEVER touch ground-floor window bars, red door frames, glass, awnings, or reveals!
        if roof_obj and wc.z < 10.95 and abs(wn.z) < 0.5:
            is_wall_back = (mn == 'Ivory lime plaster')
            is_upper_slat_back = (mn == 'Mahogany joinery' and wc.z > 6.5 and f.calc_area() < 0.25)
            if is_wall_back or is_upper_slat_back:
                probe = wc + wn * 1.10
                hit_r, _, _, _ = roof_obj.ray_cast(roof_inv @ probe, Vector((0, 0, 1)), distance=15.0)
                if hit_r:
                    probe2 = wc + wn * 2.10
                    hit_r2, _, _, _ = roof_obj.ray_cast(roof_inv @ probe2, Vector((0, 0, 1)), distance=15.0)
                    if hit_r2:
                        to_del.append(f); continue

    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context='FACES')
        total_removed += len(to_del)

    # Lightly merge tiny duplicate vertices without hurting sharp edges
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

# Lightly decimate micro-cylinders (32-sided -> ~12-sided, identical look!)
micro_cyls = [o for o in meshes if any(k in o.name for k in ('Pipe strap', 'Rainwater', 'rainwater', 'Condenser fan', 'Vent surround', 'Vent throat', 'Flue stack'))]
for obj in micro_cyls:
    if len(obj.data.polygons) > 60:
        mod = obj.modifiers.new('Dec', 'DECIMATE')
        mod.ratio = 0.40
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

log(f"Geometry cleanup: removed {total_removed}/{total_before} hidden faces ({100*total_removed/max(total_before,1):.1f}%)")

# Join all remaining non-empty meshes into ONE clean object (saves massive glTF node/buffer overhead!)
valid_meshes = [o for o in meshes if len(o.data.polygons) > 0]
for o in meshes:
    if len(o.data.polygons) == 0:
        bpy.data.objects.remove(o, do_unlink=True)

bpy.ops.object.select_all(action='DESELECT')
for o in valid_meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = valid_meshes[0]
bpy.ops.object.join()
hotel_obj = bpy.context.view_layer.objects.active
hotel_obj.name = 'Empire_Hotel'
# Apply transform cleanly
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

bm = bmesh.new()
bm.from_mesh(hotel_obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
bm.to_mesh(hotel_obj.data)
bm.free()
hotel_obj.data.update()
log(f"Joined clean mesh: {len(hotel_obj.data.vertices)} verts, {len(hotel_obj.data.polygons)} polys")

# ---------------------------------------------------------------------------
# Step 2: Shader Network (Exact Photorealistic v2 Empire Hotel Shaders!)
# ---------------------------------------------------------------------------
def get_mix_sockets(mix_node):
    fac = mix_node.inputs[0]
    if mix_node.data_type == 'RGBA':
        return fac, mix_node.inputs[6], mix_node.inputs[7], mix_node.outputs[2]
    elif mix_node.data_type == 'FLOAT':
        return fac, mix_node.inputs[2], mix_node.inputs[3], mix_node.outputs[0]
    return fac, mix_node.inputs[4], mix_node.inputs[5], mix_node.outputs[1]

def mix_rgba(nodes, links, blend_type, fac_val_or_sock, col_a, col_b):
    m = nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    m.blend_type = blend_type
    m.clamp_factor = True
    m.clamp_result = True
    fac, a, b, res = get_mix_sockets(m)
    if isinstance(fac_val_or_sock, (int, float)): fac.default_value = float(fac_val_or_sock)
    else: links.new(fac_val_or_sock, fac)
    if isinstance(col_a, tuple): a.default_value = col_a
    else: links.new(col_a, a)
    if isinstance(col_b, tuple): b.default_value = col_b
    else: links.new(col_b, b)
    return res

def math_node(nodes, links, op, a, b=None, clamp=False):
    m = nodes.new('ShaderNodeMath')
    m.operation = op
    m.use_clamp = clamp
    if isinstance(a, (int, float)): m.inputs[0].default_value = float(a)
    else: links.new(a, m.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)): m.inputs[1].default_value = float(b)
        else: links.new(b, m.inputs[1])
    return m.outputs[0]

def map_range(nodes, links, val, fmin, fmax, tmin, tmax, clamp=True):
    mr = nodes.new('ShaderNodeMapRange')
    mr.clamp = clamp
    mr.inputs['From Min'].default_value = fmin
    mr.inputs['From Max'].default_value = fmax
    mr.inputs['To Min'].default_value = tmin
    mr.inputs['To Max'].default_value = tmax
    links.new(val, mr.inputs['Value'])
    return mr.outputs['Result']

def load_img(filename, colorspace='sRGB'):
    img = bpy.data.images.load(os.path.join(BASE_TEX_DIR, filename), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img

def box_tex(nodes, links, img, coord_out, scale=(0.2, 0.2, 0.2), loc=(0, 0, 0), rot=(0, 0, 0), blend=0.22):
    mp = nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    mp.inputs['Location'].default_value = loc
    mp.inputs['Rotation'].default_value = rot
    links.new(coord_out, mp.inputs['Vector'])
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = img
    tex.projection = 'BOX'
    tex.projection_blend = blend
    links.new(mp.outputs['Vector'], tex.inputs['Vector'])
    return tex.outputs['Color']

def noise_3d(nodes, links, coord_out, scale=1.0, detail=6.0, roughness=0.6, distortion=0.0, vec_scale=None):
    vec = coord_out
    if vec_scale is not None:
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = vec_scale
        links.new(coord_out, mp.inputs['Vector'])
        vec = mp.outputs['Vector']
    n = nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = roughness
    n.inputs['Distortion'].default_value = distortion
    links.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']

def ao_node(nodes, distance=1.2, samples=6):
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = samples
    ao.only_local = False
    ao.inputs['Distance'].default_value = distance
    return ao.outputs['AO']

def hsv_adjust(nodes, links, col_out, h=0.5, s=1.0, v=1.0):
    hsv = nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Hue'].default_value = h
    hsv.inputs['Saturation'].default_value = s
    hsv.inputs['Value'].default_value = v
    links.new(col_out, hsv.inputs['Color'])
    return hsv.outputs['Color']

def add_bump(nodes, links, height_sock, strength=0.3, distance=0.02, normal_in=None):
    b = nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = distance
    links.new(height_sock, b.inputs['Height'])
    if normal_in is not None:
        links.new(normal_in, b.inputs['Normal'])
    return b.outputs['Normal']

def init_mat(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    sep_pos = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geom.outputs['Position'], sep_pos.inputs['Vector'])
    sep_nrm = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geom.outputs['Normal'], sep_nrm.inputs['Vector'])
    return nt.nodes, nt.links, bsdf, out, geom.outputs['Position'], sep_pos, sep_nrm

img_stucco = load_img('stucco_plaster.png', 'sRGB')
img_stucco_h = load_img('stucco_plaster_height.png', 'Non-Color')
img_red = load_img('oxide_red_paint.png', 'sRGB')
img_wood = load_img('mahogany_wood.png', 'sRGB')
img_wood_h = load_img('mahogany_wood_height.png', 'Non-Color')
img_roof = load_img('roof_concrete.png', 'sRGB')
img_roof_h = load_img('roof_concrete_height.png', 'Non-Color')
img_awning = load_img('awning_canvas.png', 'sRGB')
img_awning_h = load_img('awning_canvas_height.png', 'Non-Color')
img_metal = load_img('corrugated_metal.png', 'sRGB')
img_metal_h = load_img('corrugated_metal_height.png', 'Non-Color')

# 1. Ivory lime plaster
mat = bpy.data.materials.get('Ivory lime plaster')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c1 = box_tex(nodes, links, img_stucco, pos, scale=(0.17, 0.17, 0.17), loc=(0.1, 0.2, 0.0))
    c2 = box_tex(nodes, links, img_stucco, pos, scale=(0.11, 0.11, 0.11), loc=(3.7, 1.9, 2.3), rot=(0, 0, 0.45))
    blend_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.09, detail=4.0), 0.30, 0.70, 0.0, 1.0)
    base = mix_rgba(nodes, links, 'MIX', blend_n, c1, c2)
    base = mix_rgba(nodes, links, 'MULTIPLY', 0.38, base, (0.98, 0.92, 0.84, 1.0))
    base = hsv_adjust(nodes, links, base, h=0.497, s=1.08, v=1.04)

    macro_n = noise_3d(nodes, links, pos, scale=0.16, detail=7.0, roughness=0.68)
    base = mix_rgba(nodes, links, 'MULTIPLY', map_range(nodes, links, macro_n, 0.38, 0.74, 0.0, 0.56), base, (0.58, 0.49, 0.39, 1.0))
    mid_n = noise_3d(nodes, links, pos, scale=0.52, detail=9.0, roughness=0.72)
    base = mix_rgba(nodes, links, 'MULTIPLY', map_range(nodes, links, mid_n, 0.56, 0.80, 0.0, 0.42), base, (0.52, 0.43, 0.35, 1.0))

    streak_broad = noise_3d(nodes, links, pos, scale=1.0, detail=7.0, roughness=0.66, vec_scale=(0.95, 0.95, 0.085))
    streak_fine = noise_3d(nodes, links, pos, scale=1.0, detail=9.0, roughness=0.75, vec_scale=(3.2, 3.2, 0.15))
    streak_comb = math_node(nodes, links, 'MULTIPLY',
                            map_range(nodes, links, streak_broad, 0.32, 0.70, 0.0, 1.0),
                            map_range(nodes, links, streak_fine, 0.25, 0.75, 0.30, 1.0), clamp=True)
    z = sep_pos.outputs['Z']
    parapet_band = math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, z, 7.6, 11.42, 0.0, 1.0), map_range(nodes, links, z, 11.46, 11.52, 1.0, 0.0), clamp=True)
    top_zone = math_node(nodes, links, 'MAXIMUM', parapet_band, map_range(nodes, links, z, 12.4, 14.42, 0.0, 1.0), clamp=True)
    top_streaks = math_node(nodes, links, 'MULTIPLY', top_zone, math_node(nodes, links, 'ADD', math_node(nodes, links, 'MULTIPLY', top_zone, 0.48), math_node(nodes, links, 'MULTIPLY', streak_comb, 0.95), clamp=True), clamp=True)

    belt_zone = math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, z, 3.3, 5.95, 0.0, 1.0), map_range(nodes, links, z, 6.02, 6.18, 1.0, 0.0), clamp=True)
    belt_streaks = math_node(nodes, links, 'MULTIPLY', belt_zone, math_node(nodes, links, 'ADD', math_node(nodes, links, 'MULTIPLY', belt_zone, 0.28), math_node(nodes, links, 'MULTIPLY', streak_comb, 0.95), clamp=True), clamp=True)
    dado_grime = math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, z, 2.65, 1.38, 0.0, 1.0), math_node(nodes, links, 'ADD', 0.30, math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.3, detail=7.0), 0.30, 0.72, 0.0, 1.0), 0.75), clamp=True), clamp=True)
    ambient_streaks = math_node(nodes, links, 'MULTIPLY', streak_comb, 0.38, clamp=True)

    inv_ao_wide = map_range(nodes, links, ao_node(nodes, distance=1.85, samples=6), 0.22, 0.97, 1.0, 0.0)
    inv_ao_tight = map_range(nodes, links, ao_node(nodes, distance=0.40, samples=6), 0.18, 0.95, 1.0, 0.0)
    ao_streaks = math_node(nodes, links, 'MULTIPLY', inv_ao_wide, math_node(nodes, links, 'ADD', 0.50, math_node(nodes, links, 'MULTIPLY', streak_comb, 0.65), clamp=True), clamp=True)

    dx_ac = math_node(nodes, links, 'ABSOLUTE', math_node(nodes, links, 'SUBTRACT', sep_pos.outputs['X'], -7.33))
    ac_drip = math_node(nodes, links, 'MULTIPLY',
                        math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, dx_ac, 0.0, 1.05, 1.0, 0.0), map_range(nodes, links, math_node(nodes, links, 'ABSOLUTE', sep_pos.outputs['Y']), 0.0, 0.9, 1.0, 0.0)),
                        math_node(nodes, links, 'MULTIPLY', math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, z, 1.38, 4.65, 0.35, 1.0), map_range(nodes, links, z, 4.65, 4.95, 1.0, 0.0), clamp=True), math_node(nodes, links, 'ADD', 0.45, streak_comb, clamp=True)), clamp=True)

    g1 = math_node(nodes, links, 'MAXIMUM', math_node(nodes, links, 'MULTIPLY', top_streaks, 0.95), math_node(nodes, links, 'MULTIPLY', belt_streaks, 0.80), clamp=True)
    g2 = math_node(nodes, links, 'MAXIMUM', g1, math_node(nodes, links, 'MULTIPLY', dado_grime, 0.68), clamp=True)
    g3 = math_node(nodes, links, 'MAXIMUM', g2, math_node(nodes, links, 'MULTIPLY', ao_streaks, 0.85), clamp=True)
    grime_all = math_node(nodes, links, 'MAXIMUM', math_node(nodes, links, 'MAXIMUM', g3, math_node(nodes, links, 'MULTIPLY', ac_drip, 0.82), clamp=True), ambient_streaks, clamp=True)

    col = mix_rgba(nodes, links, 'MIX', math_node(nodes, links, 'MULTIPLY', grime_all, 0.72, clamp=True), base, (0.24, 0.18, 0.13, 1.0))
    col = mix_rgba(nodes, links, 'MULTIPLY', math_node(nodes, links, 'MULTIPLY', inv_ao_tight, 0.82, clamp=True), col, (0.20, 0.15, 0.11, 1.0))
    peel_mask = map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.9, detail=10.0, roughness=0.78), 0.70, 0.79, 0.0, 0.55)
    col = mix_rgba(nodes, links, 'MIX', peel_mask, col, (0.42, 0.35, 0.28, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    links.new(map_range(nodes, links, grime_all, 0.0, 1.0, 0.85, 0.97), bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    h1 = box_tex(nodes, links, img_stucco_h, pos, scale=(0.17, 0.17, 0.17), loc=(0.1, 0.2, 0.0))
    nrm = add_bump(nodes, links, h1, strength=0.45, distance=0.018)
    nrm = add_bump(nodes, links, noise_3d(nodes, links, pos, scale=18.0, detail=6.0, roughness=0.7), strength=0.16, distance=0.007, normal_in=nrm)
    links.new(nrm, bsdf.inputs['Normal'])

# 2. Oxide red paint
mat = bpy.data.materials.get('Oxide red paint')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    st_tex = box_tex(nodes, links, img_stucco, pos, scale=(0.24, 0.24, 0.24), loc=(0.4, 0.1, 0.2))
    rich_red = mix_rgba(nodes, links, 'MULTIPLY', 1.0, st_tex, (0.38, 0.042, 0.036, 1.0))
    c_red = hsv_adjust(nodes, links, box_tex(nodes, links, img_red, pos, scale=(0.24, 0.24, 0.24), loc=(0.2, 0.5, 0.1)), h=0.5, s=1.18, v=0.74)
    base = mix_rgba(nodes, links, 'MIX', 0.30, rich_red, c_red)
    fade_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.32, detail=7.0, roughness=0.68), 0.42, 0.76, 0.0, 0.42)
    base = mix_rgba(nodes, links, 'MIX', fade_n, base, (0.28, 0.055, 0.045, 1.0))

    z = sep_pos.outputs['Z']
    low_band = map_range(nodes, links, z, 0.42, 0.0, 0.0, 1.0)
    chip_mask = map_range(nodes, links, math_node(nodes, links, 'MULTIPLY', noise_3d(nodes, links, pos, scale=0.95, detail=9.0, roughness=0.76), low_band), 0.36, 0.56, 0.0, 0.65)
    letter_mask = map_range(nodes, links, z, 9.5, 10.3, 0.0, 1.0)
    stucco_under = mix_rgba(nodes, links, 'MULTIPLY', 0.35, st_tex, (0.72, 0.64, 0.56, 1.0))
    col = mix_rgba(nodes, links, 'MIX', chip_mask, base, stucco_under)

    ground_dust = math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, z, 0.48, 0.0, 0.0, 0.55), map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.4, detail=6.0), 0.25, 0.78, 0.35, 1.0), clamp=True)
    col = mix_rgba(nodes, links, 'MIX', ground_dust, col, (0.26, 0.19, 0.15, 1.0))
    col = mix_rgba(nodes, links, 'MIX', math_node(nodes, links, 'MULTIPLY', letter_mask, 0.40), col, (0.42, 0.09, 0.075, 1.0))
    inv_ao = map_range(nodes, links, ao_node(nodes, distance=0.45, samples=6), 0.2, 0.92, 0.68, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.16, 0.08, 0.07, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    links.new(map_range(nodes, links, math_node(nodes, links, 'MAXIMUM', chip_mask, ground_dust, clamp=True), 0.0, 1.0, 0.72, 0.94), bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    nrm = add_bump(nodes, links, box_tex(nodes, links, img_stucco_h, pos, scale=(0.24, 0.24, 0.24), loc=(0.4, 0.1, 0.2)), strength=0.38, distance=0.014)
    links.new(add_bump(nodes, links, chip_mask, strength=0.25, distance=0.008, normal_in=nrm), bsdf.inputs['Normal'])

# 3. Mahogany joinery
mat = bpy.data.materials.get('Mahogany joinery')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    base = hsv_adjust(nodes, links, box_tex(nodes, links, img_wood, pos, scale=(0.48, 0.48, 0.48)), h=0.492, s=1.28, v=0.72)
    base = mix_rgba(nodes, links, 'MIX', map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.45, detail=5.0), 0.35, 0.72, 0.0, 0.28), base, (0.18, 0.06, 0.045, 1.0))
    up_mask = map_range(nodes, links, sep_nrm.outputs['Z'], 0.55, 0.92, 0.0, 0.36)
    col = mix_rgba(nodes, links, 'MIX', up_mask, base, (0.30, 0.24, 0.20, 1.0))
    inv_ao = map_range(nodes, links, ao_node(nodes, distance=0.25, samples=6), 0.15, 0.90, 0.82, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.10, 0.05, 0.04, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    links.new(map_range(nodes, links, up_mask, 0.0, 0.36, 0.62, 0.88), bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    links.new(add_bump(nodes, links, box_tex(nodes, links, img_wood_h, pos, scale=(0.48, 0.48, 0.48)), strength=0.42, distance=0.012), bsdf.inputs['Normal'])

# 4. Oxblood canvas
mat = bpy.data.materials.get('Oxblood canvas')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    base = hsv_adjust(nodes, links, box_tex(nodes, links, img_awning, pos, scale=(0.65, 0.65, 0.65)), h=0.498, s=1.28, v=0.62)
    up = map_range(nodes, links, sep_nrm.outputs['Z'], 0.35, 0.85, 0.0, 1.0)
    soot_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.5, detail=7.0, roughness=0.72), 0.32, 0.72, 0.0, 0.62)
    col = mix_rgba(nodes, links, 'MIX', math_node(nodes, links, 'MULTIPLY', up, 0.18), base, (0.36, 0.10, 0.09, 1.0))
    col = mix_rgba(nodes, links, 'MULTIPLY', soot_n, col, (0.28, 0.18, 0.16, 1.0))
    inv_ao = map_range(nodes, links, ao_node(nodes, distance=0.55, samples=6), 0.2, 0.92, 0.78, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.14, 0.07, 0.06, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    bsdf.inputs['Metallic'].default_value = 0.0
    links.new(add_bump(nodes, links, box_tex(nodes, links, img_awning_h, pos, scale=(0.65, 0.65, 0.65)), strength=0.28, distance=0.008), bsdf.inputs['Normal'])

# 5. Brown canvas
mat = bpy.data.materials.get('Brown canvas')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    base = hsv_adjust(nodes, links, box_tex(nodes, links, img_awning, pos, scale=(0.65, 0.65, 0.65)), h=0.54, s=0.35, v=0.16)
    dust = mix_rgba(nodes, links, 'MIX', map_range(nodes, links, sep_nrm.outputs['Z'], 0.40, 0.88, 0.0, 0.26), base, (0.16, 0.13, 0.11, 1.0))
    col = mix_rgba(nodes, links, 'MULTIPLY', map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.8, detail=7.0), 0.35, 0.75, 0.0, 0.55), dust, (0.30, 0.26, 0.23, 1.0))
    inv_ao = map_range(nodes, links, ao_node(nodes, distance=0.55, samples=6), 0.2, 0.92, 0.72, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.10, 0.08, 0.07, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.94
    bsdf.inputs['Metallic'].default_value = 0.0
    links.new(add_bump(nodes, links, box_tex(nodes, links, img_awning_h, pos, scale=(0.65, 0.65, 0.65)), strength=0.28, distance=0.008), bsdf.inputs['Normal'])

# 6. Galvanized hardware
mat = bpy.data.materials.get('Galvanized hardware')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_met = hsv_adjust(nodes, links, box_tex(nodes, links, img_metal, pos, scale=(0.35, 0.35, 0.35), blend=0.1), h=0.5, s=0.85, v=0.92)
    h_met = box_tex(nodes, links, img_metal_h, pos, scale=(0.35, 0.35, 0.35), blend=0.1)
    bot_grime = math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, sep_pos.outputs['Z'], 1.25, 0.05, 0.0, 0.65), map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.5, detail=6.0), 0.2, 0.8, 0.4, 1.0), clamp=True)
    col = mix_rgba(nodes, links, 'MIX', bot_grime, c_met, (0.19, 0.16, 0.14, 1.0))
    inv_ao = map_range(nodes, links, ao_node(nodes, distance=0.55, samples=6), 0.2, 0.92, 0.76, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.16, 0.14, 0.12, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    dirt = math_node(nodes, links, 'MAXIMUM', bot_grime, inv_ao, clamp=True)
    links.new(map_range(nodes, links, dirt, 0.0, 0.8, 0.62, 0.12), bsdf.inputs['Metallic'])
    links.new(map_range(nodes, links, dirt, 0.0, 0.8, 0.44, 0.84), bsdf.inputs['Roughness'])
    links.new(add_bump(nodes, links, h_met, strength=0.62, distance=0.018), bsdf.inputs['Normal'])

# 7. Buff stone
mat = bpy.data.materials.get('Buff stone')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_st = box_tex(nodes, links, img_stucco, pos, scale=(0.35, 0.35, 0.35))
    base = hsv_adjust(nodes, links, mix_rgba(nodes, links, 'MULTIPLY', 0.42, c_st, (0.86, 0.80, 0.72, 1.0)), h=0.5, s=1.05, v=0.84)
    col = mix_rgba(nodes, links, 'MULTIPLY', map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.4, detail=7.0), 0.38, 0.75, 0.0, 0.45), base, (0.52, 0.45, 0.38, 1.0))
    col = mix_rgba(nodes, links, 'MIX', map_range(nodes, links, sep_nrm.outputs['Z'], 0.45, 0.9, 0.0, 0.42), col, (0.34, 0.29, 0.24, 1.0))
    inv_ao = map_range(nodes, links, ao_node(nodes, distance=0.45, samples=6), 0.15, 0.92, 0.65, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.28, 0.23, 0.19, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.88
    bsdf.inputs['Metallic'].default_value = 0.0
    links.new(add_bump(nodes, links, box_tex(nodes, links, img_stucco_h, pos, scale=(0.35, 0.35, 0.35)), strength=0.38, distance=0.012), bsdf.inputs['Normal'])

# 8. Mineral roofing
mat = bpy.data.materials.get('Mineral roofing')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    grit_a = box_tex(nodes, links, img_stucco, pos, scale=(0.14, 0.14, 0.14), loc=(1.1, 2.3, 0.0), blend=0.2)
    grit_b = box_tex(nodes, links, img_roof, pos, scale=(0.08, 0.08, 0.08), loc=(0.3, 0.7, 0.0), blend=0.15)
    grit_c = box_tex(nodes, links, img_roof, pos, scale=(0.065, 0.065, 0.065), loc=(7.4, 3.9, 0.0), rot=(0, 0, 1.57), blend=0.15)
    roof_tex = mix_rgba(nodes, links, 'MIX', map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.06, detail=4.0), 0.25, 0.75, 0.0, 1.0), grit_b, grit_c)
    base = mix_rgba(nodes, links, 'MIX', 0.45, mix_rgba(nodes, links, 'MULTIPLY', 1.0, grit_a, (0.68, 0.65, 0.60, 1.0)), hsv_adjust(nodes, links, roof_tex, h=0.5, s=0.85, v=0.88))
    puddle_all = math_node(nodes, links, 'MAXIMUM',
                           map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.075, detail=8.0, roughness=0.68, distortion=0.35), 0.48, 0.72, 0.0, 0.58),
                           map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.20, detail=7.0, roughness=0.70, distortion=0.20), 0.52, 0.78, 0.0, 0.38), clamp=True)
    col = mix_rgba(nodes, links, 'MULTIPLY', puddle_all, base, (0.44, 0.41, 0.37, 1.0))
    col = mix_rgba(nodes, links, 'MIX', map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.11, detail=6.0, roughness=0.62, vec_scale=(1.2, 0.9, 1.0)), 0.54, 0.78, 0.0, 0.36), col, (0.58, 0.50, 0.40, 1.0))
    inv_w = map_range(nodes, links, ao_node(nodes, distance=3.5, samples=6), 0.32, 0.97, 0.75, 0.0)
    inv_t = map_range(nodes, links, ao_node(nodes, distance=0.85, samples=6), 0.18, 0.92, 0.80, 0.0)
    col = mix_rgba(nodes, links, 'MIX', inv_w, col, (0.38, 0.31, 0.25, 1.0))
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_t, col, (0.24, 0.20, 0.17, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    links.new(map_range(nodes, links, puddle_all, 0.0, 0.58, 0.87, 0.98), bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    nrm = add_bump(nodes, links, box_tex(nodes, links, img_roof_h, pos, scale=(0.08, 0.08, 0.08), loc=(0.3, 0.7, 0.0), blend=0.15), strength=0.32, distance=0.02)
    links.new(add_bump(nodes, links, box_tex(nodes, links, img_stucco_h, pos, scale=(0.14, 0.14, 0.14), loc=(1.1, 2.3, 0.0), blend=0.2), strength=0.24, distance=0.01, normal_in=nrm), bsdf.inputs['Normal'])

# 9. Painted sash
mat = bpy.data.materials.get('Painted sash')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    base = hsv_adjust(nodes, links, box_tex(nodes, links, img_stucco, pos, scale=(0.8, 0.8, 0.8)), h=0.5, s=0.45, v=1.08)
    inv_ao = map_range(nodes, links, ao_node(nodes, distance=0.2, samples=6), 0.2, 0.92, 0.55, 0.0)
    links.new(mix_rgba(nodes, links, 'MULTIPLY', inv_ao, base, (0.35, 0.32, 0.28, 1.0)), bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.58
    bsdf.inputs['Metallic'].default_value = 0.0

# 10. Dark reveal
mat = bpy.data.materials.get('Dark reveal')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    links.new(mix_rgba(nodes, links, 'MIX', map_range(nodes, links, noise_3d(nodes, links, pos, scale=4.0, detail=5.0), 0.2, 0.8, 0.0, 1.0), (0.025, 0.020, 0.018, 1.0), (0.055, 0.045, 0.038, 1.0)), bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    bsdf.inputs['Metallic'].default_value = 0.0

# 11. Smoked window glass (zero-texture clean PBR material!)
mat = bpy.data.materials.get('Smoked window glass')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    bsdf.inputs['Base Color'].default_value = (0.045, 0.058, 0.066, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.14
    bsdf.inputs['Metallic'].default_value = 0.15

# ---------------------------------------------------------------------------
# Step 3: Clean Compact UV Unwrapping (3 Baked Atlases + Zero-Tex Glass!)
# ---------------------------------------------------------------------------
GROUPS = {
    'Walls': {
        'mats': {'Ivory lime plaster', 'Oxide red paint', 'Buff stone'},
        'bc_res': 2048,
        'nrm_res': 1024,
        'orm_res': 512,
    },
    'Joinery': {
        'mats': {'Mahogany joinery', 'Oxblood canvas', 'Brown canvas', 'Galvanized hardware', 'Painted sash', 'Dark reveal'},
        'bc_res': 1024,
        'nrm_res': 512,
        'orm_res': 512,
    },
    'Roof': {
        'mats': {'Mineral roofing'},
        'bc_res': 1024,
        'nrm_res': 512,
        'orm_res': 256,
    },
}

while len(hotel_obj.data.uv_layers) > 1:
    hotel_obj.data.uv_layers.remove(hotel_obj.data.uv_layers[-1])
if len(hotel_obj.data.uv_layers) == 0:
    hotel_obj.data.uv_layers.new(name='UVMap')
hotel_obj.data.uv_layers[0].name = 'UVMap'
hotel_obj.data.uv_layers.active = hotel_obj.data.uv_layers[0]

bpy.ops.object.select_all(action='DESELECT')
hotel_obj.select_set(True)
bpy.context.view_layer.objects.active = hotel_obj

mat_names = [m.name if m else '' for m in hotel_obj.data.materials]
for gname, gcfg in GROUPS.items():
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.mesh.select_all(action='DESELECT')
    bm = bmesh.from_edit_mesh(hotel_obj.data)
    cnt = 0
    for f in bm.faces:
        mn = mat_names[f.material_index] if f.material_index < len(mat_names) else ''
        if mn in gcfg['mats']:
            f.select = True
            cnt += 1
    bmesh.update_edit_mesh(hotel_obj.data)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), margin_method='SCALED', island_margin=0.004, correct_aspect=True, scale_to_bounds=False)
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.005)
    bpy.ops.object.mode_set(mode='OBJECT')
    log(f"Unwrapped group {gname}: {cnt} exterior faces")

# ---------------------------------------------------------------------------
# Step 4: Fast CUDA Baking (BaseColor, Normal, Roughness, AO, Metallic)
# ---------------------------------------------------------------------------
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.get_devices()
    gpus = [d for d in prefs.devices if d.type == 'CUDA']
    if gpus:
        for d in prefs.devices: d.use = (d.type == 'CUDA')
        scene.cycles.device = 'GPU'
        log(f"Baking on CUDA GPU: {[d.name for d in gpus]}")
except Exception:
    pass

scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = 1
scene.cycles.diffuse_bounces = 0
scene.cycles.glossy_bounces = 0
scene.cycles.transmission_bounces = 0
scene.render.bake.use_selected_to_active = False
scene.render.bake.use_clear = True
scene.render.bake.margin_type = 'EXTEND'

# Dummy 16x16 bake target for Glass material so bake doesn't complain
dummy_img = bpy.data.images.new('__DUMMY__', width=16, height=16)

def setup_targets(pass_name, res_key, colorspace='sRGB'):
    imgs = {}
    for gname, gcfg in GROUPS.items():
        res = gcfg[res_key]
        img = bpy.data.images.new(f"{gname}_{pass_name}", width=res, height=res, alpha=False, float_buffer=False)
        img.colorspace_settings.name = colorspace
        imgs[gname] = img
        for mname in gcfg['mats']:
            m = bpy.data.materials.get(mname)
            if not m: continue
            nt = m.node_tree
            old = nt.nodes.get('__BAKE__')
            if old: nt.nodes.remove(old)
            bn = nt.nodes.new('ShaderNodeTexImage')
            bn.name = '__BAKE__'
            bn.image = img
            for n in nt.nodes: n.select = False
            bn.select = True
            nt.nodes.active = bn
    # Glass dummy target
    gm = bpy.data.materials.get('Smoked window glass')
    if gm:
        nt = gm.node_tree
        old = nt.nodes.get('__BAKE__')
        if old: nt.nodes.remove(old)
        bn = nt.nodes.new('ShaderNodeTexImage')
        bn.name = '__BAKE__'
        bn.image = dummy_img
        for n in nt.nodes: n.select = False
        bn.select = True
        nt.nodes.active = bn
    return imgs

def save_imgs(imgs, pass_name):
    for gname, img in imgs.items():
        p = os.path.join(BAKE_DIR, f"{gname}_{pass_name}.png")
        img.filepath_raw = p
        img.file_format = 'PNG'
        img.save()

log("Baking BaseColor...")
scene.cycles.samples = 2
scene.render.bake.margin = 8
scene.render.bake.use_pass_direct = False
scene.render.bake.use_pass_indirect = False
scene.render.bake.use_pass_color = True
imgs_bc = setup_targets('BaseColor', 'bc_res', 'sRGB')
bpy.ops.object.bake(type='DIFFUSE')
save_imgs(imgs_bc, 'BaseColor')

log("Baking Normal...")
scene.cycles.samples = 1
scene.render.bake.margin = 6
imgs_nrm = setup_targets('Normal', 'nrm_res', 'Non-Color')
bpy.ops.object.bake(type='NORMAL')
save_imgs(imgs_nrm, 'Normal')

log("Baking Roughness...")
imgs_rgh = setup_targets('Roughness', 'orm_res', 'Non-Color')
bpy.ops.object.bake(type='ROUGHNESS')
save_imgs(imgs_rgh, 'Roughness')

log("Baking AO...")
scene.cycles.samples = 12
imgs_ao = setup_targets('AO', 'orm_res', 'Non-Color')
bpy.ops.object.bake(type='AO')
save_imgs(imgs_ao, 'AO')

log("Baking Metallic...")
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not bsdf or not out: continue
    emit = nt.nodes.new('ShaderNodeEmission')
    met_in = bsdf.inputs['Metallic']
    if met_in.is_linked: nt.links.new(met_in.links[0].from_socket, emit.inputs['Color'])
    else:
        v = met_in.default_value
        emit.inputs['Color'].default_value = (v, v, v, 1.0)
    nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])

scene.cycles.samples = 1
imgs_met = setup_targets('Metallic', 'orm_res', 'Non-Color')
bpy.ops.object.bake(type='EMIT')
save_imgs(imgs_met, 'Metallic')

# Pack ORM in NumPy
for gname in GROUPS.keys():
    ao_img, rgh_img, met_img = imgs_ao[gname], imgs_rgh[gname], imgs_met[gname]
    w, h = ao_img.size[0], ao_img.size[1]
    a_px = np.empty(w * h * 4, dtype=np.float32)
    r_px = np.empty(w * h * 4, dtype=np.float32)
    m_px = np.empty(w * h * 4, dtype=np.float32)
    ao_img.pixels.foreach_get(a_px)
    rgh_img.pixels.foreach_get(r_px)
    met_img.pixels.foreach_get(m_px)
    orm_px = np.ones(w * h * 4, dtype=np.float32)
    orm_px[0::4] = np.clip(0.58 + a_px[0::4] * 0.42, 0.0, 1.0)
    orm_px[1::4] = np.clip(r_px[0::4], 0.0, 1.0)
    orm_px[2::4] = np.clip(m_px[0::4], 0.0, 1.0)
    orm_img = bpy.data.images.new(f"{gname}_ORM", width=w, height=h, alpha=False, float_buffer=False)
    orm_img.colorspace_settings.name = 'Non-Color'
    orm_img.pixels.foreach_set(orm_px)
    orm_img.filepath_raw = os.path.join(BAKE_DIR, f"{gname}_ORM.png")
    orm_img.file_format = 'PNG'
    orm_img.save()

# ---------------------------------------------------------------------------
# Step 5: Assign 4 Clean Final PBR Materials & Export Raw GLB
# ---------------------------------------------------------------------------
gltf_ng = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
gltf_ng.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')

final_mats = {}
for gname in GROUPS.keys():
    fm = bpy.data.materials.new(f"Empire_{gname}")
    fm.use_nodes = True
    nt = fm.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    bc_img = bpy.data.images.load(os.path.join(BAKE_DIR, f"{gname}_BaseColor.png"), check_existing=False)
    bc_img.colorspace_settings.name = 'sRGB'
    bc_tex = nt.nodes.new('ShaderNodeTexImage'); bc_tex.image = bc_img
    nt.links.new(bc_tex.outputs['Color'], bsdf.inputs['Base Color'])

    orm_img = bpy.data.images.load(os.path.join(BAKE_DIR, f"{gname}_ORM.png"), check_existing=False)
    orm_img.colorspace_settings.name = 'Non-Color'
    orm_tex = nt.nodes.new('ShaderNodeTexImage'); orm_tex.image = orm_img
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(orm_tex.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    go = nt.nodes.new('ShaderNodeGroup'); go.node_tree = gltf_ng
    nt.links.new(sep.outputs['Red'], go.inputs['Occlusion'])

    nrm_img = bpy.data.images.load(os.path.join(BAKE_DIR, f"{gname}_Normal.png"), check_existing=False)
    nrm_img.colorspace_settings.name = 'Non-Color'
    nrm_tex = nt.nodes.new('ShaderNodeTexImage'); nrm_tex.image = nrm_img
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.85
    nt.links.new(nrm_tex.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    final_mats[gname] = fm

# Zero-texture clean PBR Glass material
gm = bpy.data.materials.new('Empire_Glass')
gm.use_nodes = True
gbsdf = gm.node_tree.nodes['Principled BSDF']
gbsdf.inputs['Base Color'].default_value = (0.045, 0.058, 0.066, 1.0)
gbsdf.inputs['Roughness'].default_value = 0.14
gbsdf.inputs['Metallic'].default_value = 0.15
final_mats['Glass'] = gm

mat_to_group = {mn: gn for gn, gc in GROUPS.items() for mn in gc['mats']}
mat_to_group['Smoked window glass'] = 'Glass'

old_mats = [m.name if m else '' for m in hotel_obj.data.materials]
order = ['Walls', 'Joinery', 'Roof', 'Glass']
poly_g = [mat_to_group.get(old_mats[p.material_index] if p.material_index < len(old_mats) else '', 'Walls') for p in hotel_obj.data.polygons]
hotel_obj.data.materials.clear()
for g in order:
    hotel_obj.data.materials.append(final_mats[g])
g_idx = {g: i for i, g in enumerate(order)}
for p, g in zip(hotel_obj.data.polygons, poly_g):
    p.material_index = g_idx[g]

bpy.ops.export_scene.gltf(
    filepath=OUT_RAW_GLB,
    export_format='GLB',
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_image_format='JPEG',
    export_image_quality=80,
)
log(f"Exported raw lite GLB: {OUT_RAW_GLB} ({os.path.getsize(OUT_RAW_GLB)/1024:.1f} KB)")
