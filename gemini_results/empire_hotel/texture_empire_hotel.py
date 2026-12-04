import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

BRAIN = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd'
INPUT_GLB = os.path.join(BRAIN, 'scratch', 'input_model.glb')
BASE_TEX_DIR = os.path.join(BRAIN, 'scratch', 'base_tex')
BAKE_DIR = os.path.join(BRAIN, 'scratch', 'baked')
OUT_GLB = os.path.join(BRAIN, 'scratch', 'empire_hotel_textured_v2.glb')
os.makedirs(BAKE_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Helpers for Blender 5.0 Shader Nodes
# ---------------------------------------------------------------------------
def get_mix_sockets(mix_node):
    """Return (fac, a, b, result) sockets for Blender 4/5 ShaderNodeMix."""
    fac = mix_node.inputs[0]
    if mix_node.data_type == 'RGBA':
        return fac, mix_node.inputs[6], mix_node.inputs[7], mix_node.outputs[2]
    elif mix_node.data_type == 'FLOAT':
        return fac, mix_node.inputs[2], mix_node.inputs[3], mix_node.outputs[0]
    else:
        return fac, mix_node.inputs[4], mix_node.inputs[5], mix_node.outputs[1]

def mix_rgba(nodes, links, blend_type, fac_val_or_sock, col_a, col_b):
    m = nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    m.blend_type = blend_type
    m.clamp_factor = True
    m.clamp_result = True
    fac, a, b, res = get_mix_sockets(m)
    if isinstance(fac_val_or_sock, (int, float)):
        fac.default_value = float(fac_val_or_sock)
    else:
        links.new(fac_val_or_sock, fac)
    if isinstance(col_a, tuple):
        a.default_value = col_a
    else:
        links.new(col_a, a)
    if isinstance(col_b, tuple):
        b.default_value = col_b
    else:
        links.new(col_b, b)
    return res

def math_node(nodes, links, op, a, b=None, clamp=False):
    m = nodes.new('ShaderNodeMath')
    m.operation = op
    m.use_clamp = clamp
    if isinstance(a, (int, float)):
        m.inputs[0].default_value = float(a)
    else:
        links.new(a, m.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            m.inputs[1].default_value = float(b)
        else:
            links.new(b, m.inputs[1])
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
    path = os.path.join(BASE_TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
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

def ao_node(nodes, distance=1.2, samples=6, inside=False):
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = samples
    ao.inside = inside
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

# ---------------------------------------------------------------------------
# Import GLB
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=INPUT_GLB)

meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print("Loaded meshes:", len(meshes))

# Fix any inverted face normals (e.g. corbel brackets under belt course had inward normals!)
for obj in meshes:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
print("Recalculated outward face normals on all meshes.")

# Separate Foundation_export's Buff stone material so it goes into the Roof atlas (not wasting Walls 4K space)
found_obj = bpy.data.objects.get('Foundation_export')
if found_obj:
    fmat = bpy.data.materials.new('Foundation_Stone')
    fmat.use_nodes = True
    found_obj.data.materials.clear()
    found_obj.data.materials.append(fmat)

# Load base textures
img_stucco = load_img('stucco_plaster.png', 'sRGB')
img_stucco_h = load_img('stucco_plaster_height.png', 'Non-Color')
img_red = load_img('oxide_red_paint.png', 'sRGB')
img_red_h = load_img('oxide_red_paint_height.png', 'Non-Color')
img_wood = load_img('mahogany_wood.png', 'sRGB')
img_wood_h = load_img('mahogany_wood_height.png', 'Non-Color')
img_roof = load_img('roof_concrete.png', 'sRGB')
img_roof_h = load_img('roof_concrete_height.png', 'Non-Color')
img_awning = load_img('awning_canvas.png', 'sRGB')
img_awning_h = load_img('awning_canvas_height.png', 'Non-Color')
img_metal = load_img('corrugated_metal.png', 'sRGB')
img_metal_h = load_img('corrugated_metal_height.png', 'Non-Color')

# ---------------------------------------------------------------------------
# Build World-Space Architectural Weathering Shaders for all 12 materials
# ---------------------------------------------------------------------------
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

# 1. IVORY LIME PLASTER (Main Hotel Stucco Walls)
mat = bpy.data.materials.get('Ivory lime plaster')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    # Dual-scale anti-tiling triplanar stucco
    c1 = box_tex(nodes, links, img_stucco, pos, scale=(0.17, 0.17, 0.17), loc=(0.1, 0.2, 0.0))
    c2 = box_tex(nodes, links, img_stucco, pos, scale=(0.11, 0.11, 0.11), loc=(3.7, 1.9, 2.3), rot=(0, 0, 0.45))
    blend_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.09, detail=4.0), 0.30, 0.70, 0.0, 1.0)
    base = mix_rgba(nodes, links, 'MIX', blend_n, c1, c2)
    # Warm aged ivory/parchment lime plaster tone matching reference Empire Hotel
    base = mix_rgba(nodes, links, 'MULTIPLY', 0.38, base, (0.98, 0.92, 0.84, 1.0))
    base = hsv_adjust(nodes, links, base, h=0.497, s=1.08, v=1.04)

    # Richer large-scale aged patina blotches (warm ochre-brown aging & damp patches)
    macro_n = noise_3d(nodes, links, pos, scale=0.16, detail=7.0, roughness=0.68)
    patina_mask = map_range(nodes, links, macro_n, 0.38, 0.74, 0.0, 0.56)
    base = mix_rgba(nodes, links, 'MULTIPLY', patina_mask, base, (0.58, 0.49, 0.39, 1.0))

    # Secondary mid-scale weathered plaster stains & cracks
    mid_n = noise_3d(nodes, links, pos, scale=0.52, detail=9.0, roughness=0.72)
    mid_mask = map_range(nodes, links, mid_n, 0.56, 0.80, 0.0, 0.42)
    base = mix_rgba(nodes, links, 'MULTIPLY', mid_mask, base, (0.52, 0.43, 0.35, 1.0))

    # Vertical rain/grime drip streaks (stronger & more expressive like reference!)
    streak_broad = noise_3d(nodes, links, pos, scale=1.0, detail=7.0, roughness=0.66, vec_scale=(0.95, 0.95, 0.085))
    streak_fine = noise_3d(nodes, links, pos, scale=1.0, detail=9.0, roughness=0.75, vec_scale=(3.2, 3.2, 0.15))
    streak_comb = math_node(nodes, links, 'MULTIPLY',
                            map_range(nodes, links, streak_broad, 0.32, 0.70, 0.0, 1.0),
                            map_range(nodes, links, streak_fine, 0.25, 0.75, 0.30, 1.0), clamp=True)

    # Parapet top drip band (z=7.8..11.45) + Stairwell top drip band (z=12.4..14.45)
    z = sep_pos.outputs['Z']
    parapet_band = map_range(nodes, links, z, 7.6, 11.42, 0.0, 1.0)
    below_roof = map_range(nodes, links, z, 11.46, 11.52, 1.0, 0.0)
    parapet_band = math_node(nodes, links, 'MULTIPLY', parapet_band, below_roof, clamp=True)
    stair_top = map_range(nodes, links, z, 12.4, 14.42, 0.0, 1.0)
    top_zone = math_node(nodes, links, 'MAXIMUM', parapet_band, stair_top, clamp=True)
    top_streaks = math_node(nodes, links, 'MULTIPLY', top_zone,
                            math_node(nodes, links, 'ADD', math_node(nodes, links, 'MULTIPLY', top_zone, 0.48),
                                      math_node(nodes, links, 'MULTIPLY', streak_comb, 0.95), clamp=True), clamp=True)

    # Belt course drip band (just below z=6.05, dripping down to ~3.4)
    belt_below = map_range(nodes, links, z, 3.3, 5.95, 0.0, 1.0)
    belt_cutoff = map_range(nodes, links, z, 6.02, 6.18, 1.0, 0.0)
    belt_zone = math_node(nodes, links, 'MULTIPLY', belt_below, belt_cutoff, clamp=True)
    belt_streaks = math_node(nodes, links, 'MULTIPLY', belt_zone,
                             math_node(nodes, links, 'ADD', math_node(nodes, links, 'MULTIPLY', belt_zone, 0.28),
                                       math_node(nodes, links, 'MULTIPLY', streak_comb, 0.95), clamp=True), clamp=True)

    # Bottom dampness/splash above red dado (z=1.38 to 2.65)
    dado_splash = map_range(nodes, links, z, 2.65, 1.38, 0.0, 1.0)
    splash_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.3, detail=7.0), 0.30, 0.72, 0.0, 1.0)
    dado_grime = math_node(nodes, links, 'MULTIPLY', dado_splash,
                           math_node(nodes, links, 'ADD', 0.30, math_node(nodes, links, 'MULTIPLY', splash_n, 0.75), clamp=True), clamp=True)

    # Subtle ambient vertical streaking across entire wall height (aged weathered Mediterranean stucco)
    ambient_streaks = math_node(nodes, links, 'MULTIPLY', streak_comb, 0.38, clamp=True)

    # Cycles Ambient Occlusion (wide + tight) for overhangs, sills, awnings, shutters, AC unit, pipes
    ao_wide = ao_node(nodes, distance=1.85, samples=6)
    ao_tight = ao_node(nodes, distance=0.40, samples=6)
    inv_ao_wide = map_range(nodes, links, ao_wide, 0.22, 0.97, 1.0, 0.0)
    inv_ao_tight = map_range(nodes, links, ao_tight, 0.18, 0.95, 1.0, 0.0)
    ao_streaks = math_node(nodes, links, 'MULTIPLY', inv_ao_wide,
                           math_node(nodes, links, 'ADD', 0.50, math_node(nodes, links, 'MULTIPLY', streak_comb, 0.65), clamp=True), clamp=True)

    # Specific AC unit drip streak on front wall (x around -7.33, y near 0, z=1.4..4.65)
    dx_ac = math_node(nodes, links, 'ABSOLUTE', math_node(nodes, links, 'SUBTRACT', sep_pos.outputs['X'], -7.33))
    ac_x_mask = map_range(nodes, links, dx_ac, 0.0, 1.05, 1.0, 0.0)
    ac_y_mask = map_range(nodes, links, math_node(nodes, links, 'ABSOLUTE', sep_pos.outputs['Y']), 0.0, 0.9, 1.0, 0.0)
    ac_z_mask = math_node(nodes, links, 'MULTIPLY',
                          map_range(nodes, links, z, 1.38, 4.65, 0.35, 1.0),
                          map_range(nodes, links, z, 4.65, 4.95, 1.0, 0.0), clamp=True)
    ac_drip = math_node(nodes, links, 'MULTIPLY',
                        math_node(nodes, links, 'MULTIPLY', ac_x_mask, ac_y_mask),
                        math_node(nodes, links, 'MULTIPLY', ac_z_mask, math_node(nodes, links, 'ADD', 0.45, streak_comb, clamp=True)), clamp=True)

    # Combine all grime masks
    g1 = math_node(nodes, links, 'MAXIMUM', math_node(nodes, links, 'MULTIPLY', top_streaks, 0.95),
                   math_node(nodes, links, 'MULTIPLY', belt_streaks, 0.80), clamp=True)
    g2 = math_node(nodes, links, 'MAXIMUM', g1, math_node(nodes, links, 'MULTIPLY', dado_grime, 0.68), clamp=True)
    g3 = math_node(nodes, links, 'MAXIMUM', g2, math_node(nodes, links, 'MULTIPLY', ao_streaks, 0.85), clamp=True)
    g4 = math_node(nodes, links, 'MAXIMUM', g3, math_node(nodes, links, 'MULTIPLY', ac_drip, 0.82), clamp=True)
    grime_all = math_node(nodes, links, 'MAXIMUM', g4, ambient_streaks, clamp=True)

    # Apply warm brownish-ochre grime streaks
    col = mix_rgba(nodes, links, 'MIX', math_node(nodes, links, 'MULTIPLY', grime_all, 0.72, clamp=True),
                   base, (0.24, 0.18, 0.13, 1.0))
    # Tight dark crevice AO right against shutters, sills, awnings, lettering
    col = mix_rgba(nodes, links, 'MULTIPLY', math_node(nodes, links, 'MULTIPLY', inv_ao_tight, 0.82, clamp=True),
                   col, (0.20, 0.15, 0.11, 1.0))

    # Subtle flaking / rough exposed plaster spots
    peel_n = noise_3d(nodes, links, pos, scale=1.9, detail=10.0, roughness=0.78)
    peel_mask = map_range(nodes, links, peel_n, 0.70, 0.79, 0.0, 0.55)
    col = mix_rgba(nodes, links, 'MIX', peel_mask, col, (0.42, 0.35, 0.28, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    h1 = box_tex(nodes, links, img_stucco_h, pos, scale=(0.17, 0.17, 0.17), loc=(0.1, 0.2, 0.0))
    rough = map_range(nodes, links, grime_all, 0.0, 1.0, 0.85, 0.97)
    links.new(rough, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    fine_g = noise_3d(nodes, links, pos, scale=18.0, detail=6.0, roughness=0.7)
    nrm = add_bump(nodes, links, h1, strength=0.45, distance=0.018)
    nrm = add_bump(nodes, links, fine_g, strength=0.16, distance=0.007, normal_in=nrm)
    links.new(nrm, bsdf.inputs['Normal'])

# 2. OXIDE RED PAINT (Dado, Belt Course, Red Door Trim, EMPIRE HOTEL Lettering)
mat = bpy.data.materials.get('Oxide red paint')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    # Build rich, deep weathered brick-crimson using stucco plaster texture tinted crimson + oxide_red_paint
    # (This eliminates the excessive uniform white polka-dots across mid-dado while keeping real plaster grit!)
    st_tex = box_tex(nodes, links, img_stucco, pos, scale=(0.24, 0.24, 0.24), loc=(0.4, 0.1, 0.2))
    rich_red = mix_rgba(nodes, links, 'MULTIPLY', 1.0, st_tex, (0.38, 0.042, 0.036, 1.0))
    c_red = box_tex(nodes, links, img_red, pos, scale=(0.24, 0.24, 0.24), loc=(0.2, 0.5, 0.1))
    c_red = hsv_adjust(nodes, links, c_red, h=0.5, s=1.18, v=0.74)

    # Use rich_red cleanly in mid/upper dado and blend in oxide_red_paint weathering softly (30%)
    base = mix_rgba(nodes, links, 'MIX', 0.30, rich_red, c_red)

    # Organic weathered sun-fading & patchy pigment variation
    fade_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.32, detail=7.0, roughness=0.68), 0.42, 0.76, 0.0, 0.42)
    base = mix_rgba(nodes, links, 'MIX', fade_n, base, (0.28, 0.055, 0.045, 1.0))

    # Organic larger-scale eroded paint patches concentrated STRICTLY near ground level (z < 0.38)
    z = sep_pos.outputs['Z']
    low_band = map_range(nodes, links, z, 0.42, 0.0, 0.0, 1.0)
    chip_n = noise_3d(nodes, links, pos, scale=0.95, detail=9.0, roughness=0.76)
    chip_mask = map_range(nodes, links, math_node(nodes, links, 'MULTIPLY', chip_n, low_band), 0.36, 0.56, 0.0, 0.65)
    # Keep EMPIRE HOTEL letters (z > 9.5) slightly brighter weathered brick red & legible
    letter_mask = map_range(nodes, links, z, 9.5, 10.3, 0.0, 1.0)
    stucco_under = mix_rgba(nodes, links, 'MULTIPLY', 0.35, st_tex, (0.72, 0.64, 0.56, 1.0))
    col = mix_rgba(nodes, links, 'MIX', chip_mask, base, stucco_under)

    # Dusty brownish street grime along bottom edge (z < 0.45)
    ground_dust = math_node(nodes, links, 'MULTIPLY', map_range(nodes, links, z, 0.48, 0.0, 0.0, 0.55),
                            map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.4, detail=6.0), 0.25, 0.78, 0.35, 1.0), clamp=True)
    col = mix_rgba(nodes, links, 'MIX', ground_dust, col, (0.26, 0.19, 0.15, 1.0))

    # Slightly brighten EMPIRE HOTEL letters so they pop cleanly like the reference
    col = mix_rgba(nodes, links, 'MIX', math_node(nodes, links, 'MULTIPLY', letter_mask, 0.40), col, (0.42, 0.09, 0.075, 1.0))

    # AO darkening in corners, around doors, behind garage pillars
    ao_t = ao_node(nodes, distance=0.45, samples=6)
    inv_ao = map_range(nodes, links, ao_t, 0.2, 0.92, 0.68, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.16, 0.08, 0.07, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    rough = map_range(nodes, links, math_node(nodes, links, 'MAXIMUM', chip_mask, ground_dust, clamp=True), 0.0, 1.0, 0.72, 0.94)
    links.new(rough, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    h_red = box_tex(nodes, links, img_stucco_h, pos, scale=(0.24, 0.24, 0.24), loc=(0.4, 0.1, 0.2))
    nrm = add_bump(nodes, links, h_red, strength=0.38, distance=0.014)
    nrm = add_bump(nodes, links, chip_mask, strength=0.25, distance=0.008, normal_in=nrm)
    links.new(nrm, bsdf.inputs['Normal'])

# 3. MAHOGANY JOINERY (Shutters, Doors, Frames, Parapet Coping, Garage Pillars)
mat = bpy.data.materials.get('Mahogany joinery')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    w1 = box_tex(nodes, links, img_wood, pos, scale=(0.48, 0.48, 0.48))
    # Richer deeper dark oxblood-mahogany matching reference shutters & doors
    base = hsv_adjust(nodes, links, w1, h=0.492, s=1.28, v=0.72)

    var_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.45, detail=5.0), 0.35, 0.72, 0.0, 0.28)
    base = mix_rgba(nodes, links, 'MIX', var_n, base, (0.18, 0.06, 0.045, 1.0))

    up_mask = map_range(nodes, links, sep_nrm.outputs['Z'], 0.55, 0.92, 0.0, 0.36)
    col = mix_rgba(nodes, links, 'MIX', up_mask, base, (0.30, 0.24, 0.20, 1.0))

    ao_t = ao_node(nodes, distance=0.25, samples=6)
    inv_ao = map_range(nodes, links, ao_t, 0.15, 0.90, 0.82, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.10, 0.05, 0.04, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    rough = map_range(nodes, links, up_mask, 0.0, 0.36, 0.62, 0.88)
    links.new(rough, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    h_w = box_tex(nodes, links, img_wood_h, pos, scale=(0.48, 0.48, 0.48))
    nrm = add_bump(nodes, links, h_w, strength=0.42, distance=0.012)
    links.new(nrm, bsdf.inputs['Normal'])

# 4. OXBLOOD CANVAS (Red Awnings)
mat = bpy.data.materials.get('Oxblood canvas')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_aw = box_tex(nodes, links, img_awning, pos, scale=(0.65, 0.65, 0.65))
    # Deeper rich weathered crimson-burgundy canvas matching reference awnings
    base = hsv_adjust(nodes, links, c_aw, h=0.498, s=1.28, v=0.62)

    up = map_range(nodes, links, sep_nrm.outputs['Z'], 0.35, 0.85, 0.0, 1.0)
    soot_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.5, detail=7.0, roughness=0.72), 0.32, 0.72, 0.0, 0.62)
    col = mix_rgba(nodes, links, 'MIX', math_node(nodes, links, 'MULTIPLY', up, 0.18), base, (0.36, 0.10, 0.09, 1.0))
    col = mix_rgba(nodes, links, 'MULTIPLY', soot_n, col, (0.28, 0.18, 0.16, 1.0))

    ao_t = ao_node(nodes, distance=0.55, samples=6)
    inv_ao = map_range(nodes, links, ao_t, 0.2, 0.92, 0.78, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.14, 0.07, 0.06, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    bsdf.inputs['Metallic'].default_value = 0.0
    h_aw = box_tex(nodes, links, img_awning_h, pos, scale=(0.65, 0.65, 0.65))
    links.new(add_bump(nodes, links, h_aw, strength=0.28, distance=0.008), bsdf.inputs['Normal'])

# 5. BROWN CANVAS (Center Door Awnings)
mat = bpy.data.materials.get('Brown canvas')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_aw = box_tex(nodes, links, img_awning, pos, scale=(0.65, 0.65, 0.65))
    # Deep dark charcoal-umber matching reference center awning
    base = hsv_adjust(nodes, links, c_aw, h=0.54, s=0.35, v=0.16)

    up = map_range(nodes, links, sep_nrm.outputs['Z'], 0.40, 0.88, 0.0, 0.26)
    dust = mix_rgba(nodes, links, 'MIX', up, base, (0.16, 0.13, 0.11, 1.0))
    soot_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.8, detail=7.0), 0.35, 0.75, 0.0, 0.55)
    col = mix_rgba(nodes, links, 'MULTIPLY', soot_n, dust, (0.30, 0.26, 0.23, 1.0))

    ao_t = ao_node(nodes, distance=0.55, samples=6)
    inv_ao = map_range(nodes, links, ao_t, 0.2, 0.92, 0.72, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.10, 0.08, 0.07, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.94
    bsdf.inputs['Metallic'].default_value = 0.0
    h_aw = box_tex(nodes, links, img_awning_h, pos, scale=(0.65, 0.65, 0.65))
    links.new(add_bump(nodes, links, h_aw, strength=0.28, distance=0.008), bsdf.inputs['Normal'])

# 6. GALVANIZED HARDWARE (Garage Corrugated Roller Shutter, Rainwater Pipe, AC Grille)
mat = bpy.data.materials.get('Galvanized hardware')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_met = box_tex(nodes, links, img_metal, pos, scale=(0.35, 0.35, 0.35), blend=0.1)
    c_met = hsv_adjust(nodes, links, c_met, h=0.5, s=0.85, v=0.92)
    h_met = box_tex(nodes, links, img_metal_h, pos, scale=(0.35, 0.35, 0.35), blend=0.1)

    z = sep_pos.outputs['Z']
    bot_grime = math_node(nodes, links, 'MULTIPLY',
                          map_range(nodes, links, z, 1.25, 0.05, 0.0, 0.65),
                          map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.5, detail=6.0), 0.2, 0.8, 0.4, 1.0), clamp=True)
    col = mix_rgba(nodes, links, 'MIX', bot_grime, c_met, (0.19, 0.16, 0.14, 1.0))

    ao_t = ao_node(nodes, distance=0.55, samples=6)
    inv_ao = map_range(nodes, links, ao_t, 0.2, 0.92, 0.76, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.16, 0.14, 0.12, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    dirt = math_node(nodes, links, 'MAXIMUM', bot_grime, inv_ao, clamp=True)
    met_val = map_range(nodes, links, dirt, 0.0, 0.8, 0.62, 0.12)
    rough_val = map_range(nodes, links, dirt, 0.0, 0.8, 0.44, 0.84)
    links.new(met_val, bsdf.inputs['Metallic'])
    links.new(rough_val, bsdf.inputs['Roughness'])
    links.new(add_bump(nodes, links, h_met, strength=0.62, distance=0.018), bsdf.inputs['Normal'])

# 7. BUFF STONE (Sills, Corbels, AC Casing, Rear Lintel, Flue Stack, Steps)
mat = bpy.data.materials.get('Buff stone')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_st = box_tex(nodes, links, img_stucco, pos, scale=(0.35, 0.35, 0.35))
    # Weathered warm stone/concrete matching sills, corbels, and dirty AC box
    base = mix_rgba(nodes, links, 'MULTIPLY', 0.42, c_st, (0.86, 0.80, 0.72, 1.0))
    base = hsv_adjust(nodes, links, base, h=0.5, s=1.05, v=0.84)
    grime_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=1.4, detail=7.0), 0.38, 0.75, 0.0, 0.45)
    col = mix_rgba(nodes, links, 'MULTIPLY', grime_n, base, (0.52, 0.45, 0.38, 1.0))
    up = map_range(nodes, links, sep_nrm.outputs['Z'], 0.45, 0.9, 0.0, 0.42)
    col = mix_rgba(nodes, links, 'MIX', up, col, (0.34, 0.29, 0.24, 1.0))
    ao_t = ao_node(nodes, distance=0.45, samples=6)
    inv_ao = map_range(nodes, links, ao_t, 0.15, 0.92, 0.65, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, col, (0.28, 0.23, 0.19, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.88
    bsdf.inputs['Metallic'].default_value = 0.0
    h_st = box_tex(nodes, links, img_stucco_h, pos, scale=(0.35, 0.35, 0.35))
    links.new(add_bump(nodes, links, h_st, strength=0.38, distance=0.012), bsdf.inputs['Normal'])

# 8. MINERAL ROOFING (Flat Roof Deck - ZERO visible tiling repetition!)
mat = bpy.data.materials.get('Mineral roofing')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    # Use stucco fine concrete grit + subtle roof concrete joints (softly blended at 3 scales/rotations)
    # so macro puddle stains are 100% unique world-space procedural (ZERO repeating stain silhouettes!)
    grit_a = box_tex(nodes, links, img_stucco, pos, scale=(0.14, 0.14, 0.14), loc=(1.1, 2.3, 0.0), blend=0.2)
    grit_b = box_tex(nodes, links, img_roof, pos, scale=(0.08, 0.08, 0.08), loc=(0.3, 0.7, 0.0), blend=0.15)
    grit_c = box_tex(nodes, links, img_roof, pos, scale=(0.065, 0.065, 0.065), loc=(7.4, 3.9, 0.0), rot=(0, 0, 1.57), blend=0.15)
    bn_rc = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.06, detail=4.0), 0.25, 0.75, 0.0, 1.0)
    roof_tex = mix_rgba(nodes, links, 'MIX', bn_rc, grit_b, grit_c)
    # Blend 55% fine gritty concrete + 45% slab-jointed roof texture so slabs show without repeating blotches
    base = mix_rgba(nodes, links, 'MIX', 0.45,
                    mix_rgba(nodes, links, 'MULTIPLY', 1.0, grit_a, (0.68, 0.65, 0.60, 1.0)),
                    hsv_adjust(nodes, links, roof_tex, h=0.5, s=0.85, v=0.88))

    # Unique world-space large puddle / damp water stains (two frequencies, never repeats!)
    puddle_1 = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.075, detail=8.0, roughness=0.68, distortion=0.35), 0.48, 0.72, 0.0, 0.58)
    puddle_2 = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.20, detail=7.0, roughness=0.70, distortion=0.20), 0.52, 0.78, 0.0, 0.38)
    puddle_all = math_node(nodes, links, 'MAXIMUM', puddle_1, puddle_2, clamp=True)
    col = mix_rgba(nodes, links, 'MULTIPLY', puddle_all, base, (0.44, 0.41, 0.37, 1.0))

    # Warm dusty sandy-ochre patches across roof concrete
    sand_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.11, detail=6.0, roughness=0.62, vec_scale=(1.2, 0.9, 1.0)), 0.54, 0.78, 0.0, 0.36)
    col = mix_rgba(nodes, links, 'MIX', sand_n, col, (0.58, 0.50, 0.40, 1.0))

    # Dark weathered grime + warm dust hugging all parapet walls & stairwell via wide + tight AO!
    ao_wide = ao_node(nodes, distance=3.5, samples=6)
    ao_tight = ao_node(nodes, distance=0.85, samples=6)
    inv_w = map_range(nodes, links, ao_wide, 0.32, 0.97, 0.75, 0.0)
    inv_t = map_range(nodes, links, ao_tight, 0.18, 0.92, 0.80, 0.0)
    col = mix_rgba(nodes, links, 'MIX', inv_w, col, (0.38, 0.31, 0.25, 1.0))
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_t, col, (0.24, 0.20, 0.17, 1.0))

    links.new(col, bsdf.inputs['Base Color'])
    rough = map_range(nodes, links, puddle_all, 0.0, 0.58, 0.87, 0.98)
    links.new(rough, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.0
    h_r = box_tex(nodes, links, img_roof_h, pos, scale=(0.08, 0.08, 0.08), loc=(0.3, 0.7, 0.0), blend=0.15)
    h_g = box_tex(nodes, links, img_stucco_h, pos, scale=(0.14, 0.14, 0.14), loc=(1.1, 2.3, 0.0), blend=0.2)
    nrm = add_bump(nodes, links, h_r, strength=0.32, distance=0.02)
    nrm = add_bump(nodes, links, h_g, strength=0.24, distance=0.01, normal_in=nrm)
    links.new(nrm, bsdf.inputs['Normal'])

# 9. FOUNDATION STONE (Underneath building)
mat = bpy.data.materials.get('Foundation_Stone')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_f = box_tex(nodes, links, img_roof, pos, scale=(0.15, 0.15, 0.15))
    col = hsv_adjust(nodes, links, c_f, h=0.5, s=0.8, v=0.65)
    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    bsdf.inputs['Metallic'].default_value = 0.0

# 10. PAINTED SASH (White window mullions on upper-left main & east windows)
mat = bpy.data.materials.get('Painted sash')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    c_s = box_tex(nodes, links, img_stucco, pos, scale=(0.8, 0.8, 0.8))
    base = hsv_adjust(nodes, links, c_s, h=0.5, s=0.45, v=1.08)
    ao_t = ao_node(nodes, distance=0.2, samples=16)
    inv_ao = map_range(nodes, links, ao_t, 0.2, 0.92, 0.55, 0.0)
    col = mix_rgba(nodes, links, 'MULTIPLY', inv_ao, base, (0.35, 0.32, 0.28, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.58
    bsdf.inputs['Metallic'].default_value = 0.0

# 11. DARK REVEAL (Recesses, AC Fan, Vent Throat)
mat = bpy.data.materials.get('Dark reveal')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    n_d = map_range(nodes, links, noise_3d(nodes, links, pos, scale=4.0, detail=5.0), 0.2, 0.8, 0.0, 1.0)
    col = mix_rgba(nodes, links, 'MIX', n_d, (0.025, 0.020, 0.018, 1.0), (0.055, 0.045, 0.038, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    bsdf.inputs['Metallic'].default_value = 0.0

# 12. SMOKED WINDOW GLASS
mat = bpy.data.materials.get('Smoked window glass')
if mat:
    nodes, links, bsdf, out, pos, sep_pos, sep_nrm = init_mat(mat)
    # Subtle dark slate-blue interior glass with dusty edges near frames via AO
    g_n = map_range(nodes, links, noise_3d(nodes, links, pos, scale=0.8, detail=4.0), 0.25, 0.75, 0.0, 1.0)
    base = mix_rgba(nodes, links, 'MIX', g_n, (0.032, 0.042, 0.048, 1.0), (0.068, 0.082, 0.092, 1.0))
    ao_t = ao_node(nodes, distance=0.25, samples=16)
    inv_ao = map_range(nodes, links, ao_t, 0.2, 0.92, 0.65, 0.0)
    # Dusty film right near mullions/frames
    col = mix_rgba(nodes, links, 'MIX', math_node(nodes, links, 'MULTIPLY', inv_ao, 0.45), base, (0.14, 0.13, 0.11, 1.0))
    links.new(col, bsdf.inputs['Base Color'])
    rough = map_range(nodes, links, inv_ao, 0.0, 0.65, 0.12, 0.42)
    links.new(rough, bsdf.inputs['Roughness'])
    bsdf.inputs['Metallic'].default_value = 0.12

# ---------------------------------------------------------------------------
# Atlas Group Definitions & Smart UV Unwrapping
# ---------------------------------------------------------------------------
GROUPS = {
    'Walls': {
        'mats': {'Ivory lime plaster', 'Oxide red paint', 'Buff stone'},
        'color_res': 4096,
        'map_res': 2048,
        'margin': 12,
    },
    'Joinery': {
        'mats': {'Mahogany joinery', 'Oxblood canvas', 'Brown canvas', 'Galvanized hardware', 'Painted sash', 'Dark reveal'},
        'color_res': 2048,
        'map_res': 2048,
        'margin': 8,
    },
    'Roof': {
        'mats': {'Mineral roofing', 'Foundation_Stone'},
        'color_res': 2048,
        'map_res': 2048,
        'margin': 8,
    },
    'Glass': {
        'mats': {'Smoked window glass'},
        'color_res': 512,
        'map_res': 512,
        'margin': 4,
    },
}

# Ensure every mesh has a clean UV layer named 'UVMap'
for obj in meshes:
    while len(obj.data.uv_layers) > 1:
        obj.data.uv_layers.remove(obj.data.uv_layers[-1])
    if len(obj.data.uv_layers) == 0:
        obj.data.uv_layers.new(name='UVMap')
    else:
        obj.data.uv_layers[0].name = 'UVMap'
    obj.data.uv_layers.active = obj.data.uv_layers[0]

# Helper to test if a face is strictly interior (under Flat roof deck_export)
roof_obj = bpy.data.objects.get('Flat roof deck_export')
roof_inv = roof_obj.matrix_world.inverted() if roof_obj else None

def is_strictly_interior(obj, poly):
    if obj.name == 'Foundation_export':
        return True
    if obj.name == 'Flat roof deck_export':
        wn = (obj.matrix_world.to_3x3() @ poly.normal).normalized()
        return wn.z < -0.5  # underside of roof deck
    if not roof_obj:
        return False
    wc = obj.matrix_world @ poly.center
    wn = (obj.matrix_world.to_3x3() @ poly.normal).normalized()
    # Only consider vertical-ish wall back faces below roof
    if wc.z > 10.9 or abs(wn.z) > 0.7:
        return False
    probe = wc + wn * 0.25
    # Raycast straight up from probe point: if it hits the Flat roof deck, it's inside the building!
    orig_local = roof_inv @ probe
    hit, loc, nrm, idx = roof_obj.ray_cast(orig_local, Vector((0, 0, 1)), distance=15.0)
    return bool(hit)

print("Unwrapping UV atlases per group...")
for gname, gcfg in GROUPS.items():
    target_mats = gcfg['mats']
    group_objs = []
    for obj in meshes:
        has_any = any((m and m.name in target_mats) for m in obj.data.materials)
        if has_any:
            group_objs.append(obj)

    bpy.ops.object.select_all(action='DESELECT')
    for obj in group_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = group_objs[0]

    # Select only polygons belonging to this group in edit mode across all group_objs
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.mesh.select_all(action='DESELECT')

    interior_count = 0
    exterior_count = 0
    for obj in group_objs:
        bm = bmesh.from_edit_mesh(obj.data)
        mat_names = [m.name if m else '' for m in obj.data.materials]
        for f in bm.faces:
            mn = mat_names[f.material_index] if f.material_index < len(mat_names) else ''
            if mn in target_mats:
                f.select = True
            else:
                f.select = False
        bmesh.update_edit_mesh(obj.data)

    # Smart UV Project selected faces together
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(66.0),
        margin_method='SCALED',
        island_margin=0.003,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=False
    )

    # Shrink strictly-interior faces in UV space so visible exterior walls & roof top get ~2x texel density!
    for obj in group_objs:
        bm = bmesh.from_edit_mesh(obj.data)
        uv_layer = bm.loops.layers.uv.active
        mat_names = [m.name if m else '' for m in obj.data.materials]
        for f in bm.faces:
            if not f.select:
                continue
            # Check interior using world coords
            wc = obj.matrix_world @ f.calc_center_median()
            wn = (obj.matrix_world.to_3x3() @ f.normal).normalized()
            shrink = False
            if obj.name == 'Foundation_export':
                shrink = True
            elif obj.name == 'Flat roof deck_export' and wn.z < -0.5:
                shrink = True
            elif roof_obj and wc.z < 10.9 and abs(wn.z) < 0.7:
                probe = wc + wn * 0.25
                hit, _, _, _ = roof_obj.ray_cast(roof_inv @ probe, Vector((0, 0, 1)), distance=15.0)
                if hit:
                    shrink = True
            if shrink:
                interior_count += 1
                # Scale loop UVs around face UV center by 0.15
                c_uv = sum((l[uv_layer].uv for l in f.loops), Vector((0.0, 0.0))) / len(f.loops)
                for l in f.loops:
                    l[uv_layer].uv = c_uv + (l[uv_layer].uv - c_uv) * 0.15
            else:
                exterior_count += 1
        bmesh.update_edit_mesh(obj.data)

    # Pack islands cleanly into [0,1] across all objects in this group
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    print(f"  Group {gname}: objs={len(group_objs)} ext_faces={exterior_count} int_shrunk={interior_count}")

# ---------------------------------------------------------------------------
# Configure Cycles Baking (CUDA GPU preferred for instant precompiled kernels)
# ---------------------------------------------------------------------------
import time
os.chdir(BAKE_DIR)
t0 = time.time()
def log(msg):
    print(f"[{time.time()-t0:6.1f}s] {msg}", flush=True)

# Reduce AO node samples to 6 so cycles.samples=2 gives 12 crisp AO rays/px
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'AMBIENT_OCCLUSION':
                n.samples = 6

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    # Prefer CUDA over OPTIX in sandbox because CUDA uses precompiled kernels with zero cache DB needed
    for dev_type in ('CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == dev_type]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                scene.cycles.device = 'GPU'
                log(f"Using Cycles GPU ({dev_type}): {[d.name for d in gpus]}")
                break
        except Exception:
            pass
except Exception:
    pass
if scene.cycles.device == 'CPU':
    log("Using Cycles CPU")

scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = 1
scene.cycles.diffuse_bounces = 0
scene.cycles.glossy_bounces = 0
scene.cycles.transmission_bounces = 0
scene.render.bake.use_selected_to_active = False
scene.render.bake.use_clear = True
scene.render.bake.margin_type = 'EXTEND'

# Create ONE temporary joined mesh for baking (22x faster than baking 22 objects sequentially!)
# Original 22 meshes stay untouched and preserve exact GLB hierarchy/nodes!
log("Creating temporary joined mesh for single-pass baking...")
dup_objs = []
for obj in meshes:
    dup = obj.copy()
    dup.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(dup)
    dup_objs.append(dup)
    obj.hide_render = True

bpy.ops.object.select_all(action='DESELECT')
for d in dup_objs:
    d.select_set(True)
bpy.context.view_layer.objects.active = dup_objs[0]
bpy.ops.object.join()
bake_obj = bpy.context.view_layer.objects.active
bake_obj.name = '__BAKE_MERGED__'
log(f"Joined bake mesh: {len(bake_obj.data.polygons)} polys, {len(bake_obj.data.materials)} mats")

def setup_bake_targets(pass_name, use_color_res=False, colorspace='sRGB'):
    imgs = {}
    for gname, gcfg in GROUPS.items():
        res = gcfg['color_res'] if use_color_res else gcfg['map_res']
        img = bpy.data.images.new(f"{gname}_{pass_name}", width=res, height=res, alpha=False, float_buffer=False)
        img.colorspace_settings.name = colorspace
        imgs[gname] = img
        for mname in gcfg['mats']:
            m = bpy.data.materials.get(mname)
            if not m:
                continue
            nt = m.node_tree
            old = nt.nodes.get('__BAKE_TARGET__')
            if old:
                nt.nodes.remove(old)
            bn = nt.nodes.new('ShaderNodeTexImage')
            bn.name = '__BAKE_TARGET__'
            bn.image = img
            for n in nt.nodes:
                n.select = False
            bn.select = True
            nt.nodes.active = bn
    return imgs

def save_imgs(imgs, pass_name):
    for gname, img in imgs.items():
        p = os.path.join(BAKE_DIR, f"{gname}_{pass_name}.png")
        img.filepath_raw = p
        img.file_format = 'PNG'
        img.save()
        log(f"  Saved {p} ({img.size[0]}x{img.size[1]})")

# 1. Bake BaseColor (DIFFUSE Color only)
log("Baking BaseColor (DIFFUSE color)...")
scene.cycles.samples = 2
scene.render.bake.margin = 10
scene.render.bake.use_pass_direct = False
scene.render.bake.use_pass_indirect = False
scene.render.bake.use_pass_color = True
imgs_col = setup_bake_targets('BaseColor', use_color_res=True, colorspace='sRGB')
bpy.ops.object.bake(type='DIFFUSE')
save_imgs(imgs_col, 'BaseColor')

# 2. Bake Normal (Tangent space)
log("Baking Normal...")
scene.cycles.samples = 1
scene.render.bake.margin = 8
imgs_nrm = setup_bake_targets('Normal', use_color_res=False, colorspace='Non-Color')
bpy.ops.object.bake(type='NORMAL')
save_imgs(imgs_nrm, 'Normal')

# 3. Bake Roughness
log("Baking Roughness...")
scene.cycles.samples = 1
scene.render.bake.margin = 8
imgs_rgh = setup_bake_targets('Roughness', use_color_res=False, colorspace='Non-Color')
bpy.ops.object.bake(type='ROUGHNESS')
save_imgs(imgs_rgh, 'Roughness')

# 4. Bake Ambient Occlusion (clean contact AO for glTF occlusionTexture)
log("Baking AO...")
scene.cycles.samples = 12
scene.render.bake.margin = 8
imgs_ao = setup_bake_targets('AO', use_color_res=False, colorspace='Non-Color')
bpy.ops.object.bake(type='AO')
save_imgs(imgs_ao, 'AO')

# 5. Bake Metallic via EMIT pass (exact, fast, zero noise!)
log("Baking Metallic (via EMIT)...")
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not bsdf or not out:
        continue
    emit = nt.nodes.new('ShaderNodeEmission')
    emit.name = '__MET_EMIT__'
    met_in = bsdf.inputs['Metallic']
    if met_in.is_linked:
        nt.links.new(met_in.links[0].from_socket, emit.inputs['Color'])
    else:
        v = met_in.default_value
        emit.inputs['Color'].default_value = (v, v, v, 1.0)
    nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])

scene.cycles.samples = 1
scene.render.bake.margin = 8
imgs_met = setup_bake_targets('Metallic', use_color_res=False, colorspace='Non-Color')
bpy.ops.object.bake(type='EMIT')
save_imgs(imgs_met, 'Metallic')

# Remove temporary joined bake mesh & restore original 22 meshes
bpy.data.objects.remove(bake_obj, do_unlink=True)
for obj in meshes:
    obj.hide_render = False
log("All 5 bake passes complete! Packing ORM...")

# ---------------------------------------------------------------------------
# Pack ORM (R=AO, G=Roughness, B=Metallic) using pure NumPy + Blender Images
# ---------------------------------------------------------------------------
print("Packing ORM maps in Blender (NumPy)...")
import numpy as np

PACKED_DIR = os.path.join(BAKE_DIR, 'packed')
os.makedirs(PACKED_DIR, exist_ok=True)

packed_paths = {}
for gname in GROUPS.keys():
    ao_img = imgs_ao[gname]
    rgh_img = imgs_rgh[gname]
    met_img = imgs_met[gname]
    w, h = ao_img.size[0], ao_img.size[1]

    ao_px = np.empty(w * h * 4, dtype=np.float32)
    rgh_px = np.empty(w * h * 4, dtype=np.float32)
    met_px = np.empty(w * h * 4, dtype=np.float32)
    ao_img.pixels.foreach_get(ao_px)
    rgh_img.pixels.foreach_get(rgh_px)
    met_img.pixels.foreach_get(met_px)

    ao_r = ao_px[0::4]
    rgh_g = rgh_px[0::4]
    met_b = met_px[0::4]

    # Soften AO to 0.58..1.0 since BaseColor already has artistic grime AO
    ao_soft = np.clip(0.58 + ao_r * 0.42, 0.0, 1.0)

    orm_px = np.ones(w * h * 4, dtype=np.float32)
    orm_px[0::4] = ao_soft
    orm_px[1::4] = np.clip(rgh_g, 0.0, 1.0)
    orm_px[2::4] = np.clip(met_b, 0.0, 1.0)

    orm_img = bpy.data.images.new(f"{gname}_ORM", width=w, height=h, alpha=False, float_buffer=False)
    orm_img.colorspace_settings.name = 'Non-Color'
    orm_img.pixels.foreach_set(orm_px)
    orm_p = os.path.join(PACKED_DIR, f"{gname}_ORM.png")
    orm_img.filepath_raw = orm_p
    orm_img.file_format = 'PNG'
    orm_img.save()

    packed_paths[gname] = {
        'bc': os.path.join(BAKE_DIR, f"{gname}_BaseColor.png"),
        'nrm': os.path.join(BAKE_DIR, f"{gname}_Normal.png"),
        'orm': orm_p,
    }
    print(f"  Packed {gname}_ORM ({w}x{h})")

# ---------------------------------------------------------------------------
# Build 4 Clean Final glTF PBR Materials & Reassign Polygons
# ---------------------------------------------------------------------------
# Create glTF Material Output node group for Occlusion channel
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

    # BaseColor
    bc_img = bpy.data.images.load(packed_paths[gname]['bc'], check_existing=False)
    bc_img.colorspace_settings.name = 'sRGB'
    bc_tex = nt.nodes.new('ShaderNodeTexImage')
    bc_tex.image = bc_img
    nt.links.new(bc_tex.outputs['Color'], bsdf.inputs['Base Color'])

    # ORM (R=Occlusion, G=Roughness, B=Metallic)
    orm_img = bpy.data.images.load(packed_paths[gname]['orm'], check_existing=False)
    orm_img.colorspace_settings.name = 'Non-Color'
    orm_tex = nt.nodes.new('ShaderNodeTexImage')
    orm_tex.image = orm_img
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(orm_tex.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])

    gltf_out = nt.nodes.new('ShaderNodeGroup')
    gltf_out.node_tree = gltf_ng
    nt.links.new(sep.outputs['Red'], gltf_out.inputs['Occlusion'])

    # Normal (skip for Glass so windows stay crisp & mirror-flat)
    if gname != 'Glass':
        nrm_img = bpy.data.images.load(packed_paths[gname]['nrm'], check_existing=False)
        nrm_img.colorspace_settings.name = 'Non-Color'
        nrm_tex = nt.nodes.new('ShaderNodeTexImage')
        nrm_tex.image = nrm_img
        nrm_map = nt.nodes.new('ShaderNodeNormalMap')
        nrm_map.inputs['Strength'].default_value = 0.85
        nt.links.new(nrm_tex.outputs['Color'], nrm_map.inputs['Color'])
        nt.links.new(nrm_map.outputs['Normal'], bsdf.inputs['Normal'])

    final_mats[gname] = fm

# Map old material name -> group name
mat_to_group = {}
for gname, gcfg in GROUPS.items():
    for mname in gcfg['mats']:
        mat_to_group[mname] = gname

# Reassign every object's materials cleanly to the 4 final PBR materials
for obj in meshes:
    old_mats = [m.name if m else '' for m in obj.data.materials]
    used_groups = []
    poly_groups = []
    for p in obj.data.polygons:
        old_mn = old_mats[p.material_index] if p.material_index < len(old_mats) else ''
        g = mat_to_group.get(old_mn, 'Walls')
        if g not in used_groups:
            used_groups.append(g)
        poly_groups.append(g)

    obj.data.materials.clear()
    for g in used_groups:
        obj.data.materials.append(final_mats[g])
    g_to_idx = {g: i for i, g in enumerate(used_groups)}
    for p, g in zip(obj.data.polygons, poly_groups):
        p.material_index = g_to_idx[g]

# Export textured GLB
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB,
    export_format='GLB',
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_image_format='JPEG',
    export_image_quality=92,
)
print(f"EXPORTED: {OUT_GLB} ({os.path.getsize(OUT_GLB) / (1024*1024):.2f} MB)")
