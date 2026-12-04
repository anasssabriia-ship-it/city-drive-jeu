#!/usr/bin/env python3
"""Build four lightweight GLB building models from the supplied reference renders.

Usage:
  blender -b --python tools/build_image_models.py

The source renders stay outside the repository. The generated GLBs include their
image textures, so they can be moved or imported into Godot independently.
"""
import os
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "image_models_20261025")
REFS = "/home/videtics/Téléchargements"

IMAGES = {
    "police": os.path.join(REFS, "Gemini_Generated_Image_gshxyigshxyigshx.jpeg"),
    "calypso": os.path.join(REFS, "Gemini_Generated_Image_edjziqedjziqedjz.jpeg"),
    "eurolex": os.path.join(REFS, "Gemini_Generated_Image_or6iuaor6iuaor6i.jpeg"),
    "suisse": os.path.join(REFS, "Gemini_Generated_Image_7xi2fp7xi2fp7xi2.jpeg"),
}


def material(name, color, roughness=0.75, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


WHITE = material("warm white plaster", (0.82, 0.81, 0.77))
STONE = material("sandstone", (0.58, 0.43, 0.27))
DARK = material("charcoal cladding", (0.035, 0.045, 0.055), 0.38)
GLASS = material("blue grey glazing", (0.045, 0.105, 0.15), 0.2, 0.35)
METAL = material("dark metal", (0.075, 0.085, 0.095), 0.42, 0.72)
SILVER = material("silver louvres", (0.46, 0.49, 0.5), 0.4, 0.62)
PAVING = material("paving", (0.31, 0.3, 0.28))
RED = material("Moroccan flag red", (0.7, 0.025, 0.035), 0.6)


def box(name, loc, scale, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new("small softened edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        ob.modifiers.new("weighted corner normals", "WEIGHTED_NORMAL")
    return ob


def cylinder(name, loc, radius, depth, mat, vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    return ob


def beam(name, a, b, radius, mat, vertices=8):
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = cylinder(name, (a + b) / 2, radius, d.length, mat, vertices)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return ob


def label(name, body, loc, size, mat, align="CENTER"):
    bpy.ops.object.text_add(location=loc, rotation=(1.5707963, 0, 0))
    ob = bpy.context.object
    ob.name = name
    ob.data.body = body
    ob.data.align_x = align
    ob.data.align_y = "CENTER"
    ob.data.size = size
    ob.data.extrude = 0.012
    ob.data.materials.append(mat)
    return ob


def image_material(key, crop=None):
    image = bpy.data.images.load(IMAGES[key], check_existing=True)
    image.pack()
    mat = bpy.data.materials.new(key + " reference detail")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Linear"
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    return mat, image, crop


def image_panel(name, loc, size, key, crop):
    """A UV-mapped crop from a render, placed as a shallow facade/sign panel."""
    w, _, h = size
    x, y, z = loc
    verts = [(x-w/2, y, z-h/2), (x+w/2, y, z-h/2),
             (x+w/2, y, z+h/2), (x-w/2, y, z+h/2)]
    mesh = bpy.data.meshes.new(name + " mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.materials.append(image_material(key)[0])
    uv = mesh.uv_layers.new(name="reference crop")
    u0, v0, u1, v1 = crop  # normalized image coords, origin at top left
    uvcoords = [(u0, 1-v1), (u1, 1-v1), (u1, 1-v0), (u0, 1-v0)]
    for loop in mesh.polygons[0].loop_indices:
        uv.data[loop].uv = uvcoords[loop]
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def reset():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def export(filename):
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, filename), export_format="GLB",
                              export_apply=True, export_yup=True, export_image_format="AUTO")


def build_police():
    reset()
    # Compact one-storey police post, raised stone plinth and covered entry.
    box("site apron", (0, 0, 0.1), (23, 15, 0.2), PAVING)
    box("stone base", (0, 0.1, 0.72), (20.5, 11.3, 1.05), STONE, 0.08)
    box("white police station", (0, 0.1, 3.25), (20.5, 11.3, 4.1), WHITE, 0.06)
    # Deep dark front openings and their security bars.
    for x, width in [(-6.0, 2.6), (-2.6, 1.45), (3.4, 2.3), (7.2, 1.6)]:
        box("recessed opening", (x, -5.62, 2.65), (width, 0.12, 2.55), GLASS)
        for j in range(6):
            xx = x - width*0.42 + j*width*0.168
            box("security grille", (xx, -5.74, 2.65), (0.055, 0.08, 2.55), METAL)
    box("front stone band", (0, -5.68, 1.25), (20.6, 0.22, 1.05), STONE)
    box("entry canopy", (-0.4, -6.1, 5.12), (20.8, 1.25, 0.3), WHITE, 0.04)
    for x in (-8.4, 8.4):
        beam("leaning porch column", (x, -6.5, 0.3), (x+0.55, -5.9, 5.0), 0.38, WHITE, 8)
    # The bilingual police sign is a faithful crop from the reference render.
    box("sign backing", (0.2, -5.92, 5.8), (5.8, 0.18, 1.65), METAL, 0.04)
    image_panel("national police sign", (0.2, -6.03, 5.8), (5.5, 0.02, 1.5),
                "police", (0.325, 0.325, 0.50, 0.445))
    box("left police plaque", (-9.0, -5.95, 5.6), (2.25, 0.18, 1.5), METAL)
    image_panel("police plaque", (-9.0, -6.06, 5.6), (2.1, 0.02, 1.32),
                "police", (0.10, 0.34, 0.165, 0.445))
    # Long barred side window and its half-round corrugated canopy.
    box("side window recess", (10.38, 0.0, 2.7), (0.12, 9.4, 2.75), GLASS)
    for i in range(21):
        yy = -4.55 + i*0.455
        box("side security grille", (10.49, yy, 2.7), (0.08, 0.055, 2.75), METAL)
    for y in (-4.7, 4.7):
        beam("canopy end rail", (10.4, y, 5.25), (14.2, y, 5.25), 0.075, METAL)
    # Each rib is a half ellipse in the x/z plane; rails join ribs along the side.
    for i in range(13):
        yy = -4.6 + i*0.767
        points = []
        for j in range(13):
            theta = j*3.14159265/12
            points.append((10.4 + 3.8*(1-__import__('math').cos(theta))/2,
                           yy, 5.25 + 2.0*__import__('math').sin(theta)))
        for a,b in zip(points,points[1:]):
            beam("arched canopy rib", a,b,0.055,METAL,6)
    for j in range(1,12):
        theta = j*3.14159265/12
        x = 10.4 + 3.8*(1-__import__('math').cos(theta))/2
        z = 5.25 + 2.0*__import__('math').sin(theta)
        beam("canopy longitudinal rail", (x,-4.6,z),(x,4.6,z),0.035,METAL,6)
    # Telecom mast and a small red flag, matching the silhouette in the image.
    for z in (6.3, 7.5, 8.7, 9.9, 11.1):
        beam("mast upright", (4.6, 1.5, z), (5.7, 1.5, z+0.65), 0.045, METAL, 6)
        beam("mast upright", (5.7, 1.5, z+0.65), (6.8, 1.5, z), 0.045, METAL, 6)
        beam("mast crossbar", (4.6, 1.5, z), (6.8, 1.5, z), 0.035, METAL, 6)
    for x in (4.6, 6.8):
        beam("mast leg", (x, 1.5, 5.6), (x, 1.5, 12.0), 0.07, METAL, 6)
    beam("flag pole", (7.1, 1.4, 4.4), (7.1, 1.4, 14.4), 0.06, METAL, 10)
    box("Moroccan flag", (6.15, 1.38, 12.5), (1.8, 0.035, 1.35), RED)
    export("poste_police.glb")


def build_calypso():
    reset()
    # Broad black music venue with the front mural/sign as an image-derived panel.
    box("venue base", (0, 0, 0.16), (43, 24, 0.32), PAVING)
    box("main venue", (-1.0, 1.7, 4.1), (39, 17, 7.7), DARK, 0.08)
    box("raised rear volume", (-4.0, 5.0, 9.15), (23, 10, 2.8), WHITE, 0.05)
    # Full mural/sign crop. Geometry below it remains a simple, closed building.
    image_panel("Calypso rose mural", (-1.0, -6.92, 5.75), (36.5, 0.025, 7.4),
                "calypso", (0.02, 0.29, 0.75, 0.56))
    # Vertical corner pylon and lettering panel.
    box("Calypso corner pylon", (8.8, -7.22, 5.0), (1.35, 0.5, 7.1), METAL, 0.04)
    # The pylon is a real vertical sign, rather than another stretched photo crop.
    label("Calypso lettering", "C A L Y P S O", (8.8, -7.51, 5.0), 0.54, WHITE)
    # Projecting metal awning, with seams, canopy supports and storefront glazing.
    box("front awning", (-1.2, -10.25, 2.45), (39, 6.0, 0.22), SILVER)
    for x in range(-19, 19, 2):
        box("awning standing seam", (x, -10.25, 2.58), (0.045, 5.9, 0.035), METAL)
    for x in (-17, -11, -5, 1, 7, 13, 18):
        beam("awning post", (x, -7.4, 0.25), (x, -7.4, 2.5), 0.09, METAL)
    for x in range(-18, 19, 3):
        box("storefront glass", (x, -6.93, 1.3), (2.65, 0.08, 1.95), GLASS)
        box("storefront mullion", (x, -7.02, 1.3), (0.07, 0.08, 1.95), METAL)
    # Upper terrace and red shade canopies.
    box("terrace slab", (-2, 5.0, 10.75), (19, 9, 0.22), PAVING)
    for x in (-9, -3, 3, 9):
        for y in (2.0, 7.5):
            beam("terrace post", (x, y, 10.8), (x, y, 13.2), 0.07, METAL)
    for y in (2.0, 7.5):
        beam("terrace rail", (-9, y, 12.5), (9, y, 12.5), 0.045, METAL)
    for x in (-7, -1, 5):
        box("red terrace shade", (x, 4.5, 13.2), (4.2, 6.0, 0.14), RED)
    export("complexe_calypso.glb")


def build_eurolex():
    reset()
    # Contemporary office block with a chamfered corner and a dense louvre skin.
    box("office podium", (0, 0, 0.35), (34, 21, 0.7), PAVING)
    box("office main mass", (0, 1.0, 8.3), (32, 18, 15.2), WHITE, 0.12)
    box("dark louvre backing front", (0, -8.12, 9.35), (31.8, 0.13, 10.2), DARK)
    box("dark louvre backing right", (16.08, 1.0, 9.35), (0.13, 17.8, 10.2), DARK)
    box("ground floor glazing", (0, -8.12, 2.2), (29.5, 0.12, 3.4), GLASS)
    for x in range(-14, 15, 2):
        box("ground mullion", (x, -8.22, 2.2), (0.10, 0.13, 3.5), SILVER)
    # Continuous horizontal sunshades across the two exposed elevations.
    for row in range(34):
        z = 4.15 + row*0.32
        box("front horizontal louvre", (0, -8.35, z), (32.5, 0.48, 0.09), METAL)
        box("right horizontal louvre", (16.2, 1.0, z), (0.48, 18.1, 0.09), METAL)
    # Corner glazing and deep roof terrace/parapet.
    box("roof terrace", (0, 1, 16.0), (32.5, 18.5, 0.28), WHITE)
    box("roof mechanical screen", (-2, 3, 17.25), (24, 8, 2.2), WHITE)
    box("glass roof balustrade front", (0, -7.95, 16.65), (28.5, 0.08, 1.15), GLASS)
    for x in range(-14, 15, 3):
        box("balustrade post", (x, -8.02, 16.65), (0.055, 0.08, 1.2), METAL)
    # The brand plaque is a crop of the actual rendered sign.
    box("EuroLUX sign backing", (9.4, -8.43, 6.1), (10.2, 0.25, 1.6), DARK)
    cylinder("EuroLUX emblem", (5.3, -8.60, 6.1), 0.58, 0.06, SILVER, 32)
    label("EuroLUX lettering", "EUROLUX", (10.1, -8.61, 6.1), 1.05, WHITE)
    # Ground-level entry surround.
    box("entry portal left", (-4.4, -8.5, 2.55), (0.32, 0.65, 4.8), WHITE)
    box("entry portal right", (4.4, -8.5, 2.55), (0.32, 0.65, 4.8), WHITE)
    box("entry portal lintel", (0, -8.5, 4.9), (9.1, 0.65, 0.32), WHITE)
    export("immeuble_eurolex.glb")


def build_suisse():
    reset()
    # Six-storey hotel tower with repeated recessed balconies and a lower sign wing.
    box("hotel forecourt", (0, 0, 0.12), (41, 21, 0.24), PAVING)
    box("hotel tower", (-2.0, 2.0, 10.35), (35, 16, 19.5), WHITE, 0.08)
    # Ground-floor glazing.
    box("hotel lobby glazing", (-2, -6.12, 2.0), (34, 0.15, 3.3), GLASS)
    for x in range(-18, 15, 2):
        box("lobby mullion", (x, -6.23, 2.0), (0.09, 0.14, 3.4), METAL)
    # Five levels of inset dark window bays, balcony slabs and rails.
    for floor in range(5):
        z = 5.0 + floor*2.65
        for bay in range(8):
            x = -16.8 + bay*4.2
            box("recessed hotel window", (x, -6.14, z+0.88), (2.8, 0.12, 1.55), GLASS)
            box("balcony slab", (x, -6.72, z), (3.8, 1.15, 0.18), WHITE)
            box("balcony rail", (x, -7.29, z+0.56), (3.72, 0.07, 0.86), METAL)
            for post in range(6):
                xx = x - 1.78 + post*0.71
                box("balcony baluster", (xx, -7.3, z+0.56), (0.035, 0.06, 0.82), SILVER)
            # Cream piers divide the bays and form the repeated balcony frame.
            box("balcony side pier", (x-1.88, -6.85, z+1.1), (0.18, 0.75, 2.2), WHITE)
            box("balcony side pier", (x+1.88, -6.85, z+1.1), (0.18, 0.75, 2.2), WHITE)
            # Shallow horseshoe crown over each recessed balcony opening.
            arch_points=[]
            for k in range(13):
                theta=k*3.14159265/12
                arch_points.append((x+1.7*__import__('math').cos(theta),-6.8,
                                    z+1.55+1.05*__import__('math').sin(theta)))
            for a,b in zip(arch_points,arch_points[1:]):
                beam("balcony arch",a,b,0.075,WHITE,8)
    # Slightly lower hotel entrance wing in front of the tower.
    box("hotel entrance wing", (10.0, -5.0, 4.05), (14, 6.0, 7.3), WHITE, 0.08)
    box("hotel red facade stripe", (2.0, -6.18, 13.0), (1.15, 0.24, 10.0), RED)
    box("hotel wing ground glass", (10.0, -8.08, 1.9), (13.0, 0.12, 3.2), GLASS)
    for x in (4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0):
        box("wing mullion", (x, -8.17, 1.9), (0.09, 0.1, 3.3), METAL)
    # Sign crop preserves the Arabic/French hotel lettering from the reference.
    box("hotel sign frame", (10, -8.2, 6.25), (12.6, 0.25, 1.75), METAL)
    label("Hotel Suisse lettering", "HOTEL  ★★★★  SUISSE", (10, -8.38, 6.5), 0.95, WHITE)
    # Rooftop service wall and parapet.
    box("roof parapet", (-2, -5.75, 20.15), (35.2, 0.35, 0.85), WHITE)
    box("roof service block", (-5, 4.5, 20.5), (16, 7, 1.3), WHITE)
    export("hotel_suisse.glb")


def main():
    os.makedirs(OUT, exist_ok=True)
    for key, path in IMAGES.items():
        if not os.path.isfile(path):
            raise FileNotFoundError("Missing reference image: " + path)
    build_police()
    build_calypso()
    build_eurolex()
    build_suisse()
    print("Exported four image-based building models to " + OUT)


if __name__ == "__main__":
    main()
