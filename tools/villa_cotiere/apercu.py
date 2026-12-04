"""Rendus de contrôle du kit (Blender) : lumière de la planche (soleil chaud haut à gauche, ciel clair).
    blender -b --python tools/villa_cotiere/apercu.py -- plantes <out.png>
Utilisé aussi par build.py (shot)."""
import bpy, math, sys, random
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import kit

def setup(res=(900, 900), sky=(0.92, 0.94, 0.97)):
    sc = bpy.context.scene
    ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in ids else 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'   # (planche : couleurs franches, contrastées)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*sky, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.75
    sun = bpy.data.objects.new('soleil', bpy.data.lights.new('soleil', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.4; sun.data.color = (1.0, 0.95, 0.85); sun.data.angle = math.radians(1.5)
    sun.rotation_euler = (math.radians(50), 0, math.radians(25))   # soleil haut, devant à droite : façades rue et côté éclairées (planche)
    try: sc.eevee.use_shadows = True
    except Exception: pass
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    return cam

def shot(cam, path, eye, target, ortho=None, lens=35):
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    if ortho: cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    else: cam.data.type = 'PERSP'; cam.data.lens = lens
    bpy.context.scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)

if __name__ == '__main__' and '--' in sys.argv:
    what, out = sys.argv[sys.argv.index('--') + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = random.Random(3)
    if what == 'plantes':
        M = kit.Mesh('palmier'); kit.palm_canary(M, rng, base=(-3, 0, 0), trunk_h=5.5); M.to_objects()
        M = kit.Mesh('palmier2'); kit.palm_canary(M, rng, base=(2, 0, 0), trunk_h=3.2, frond_len=3.0); M.to_objects()
        M = kit.Mesh('pin'); kit.norfolk_pine(M, rng, base=(9, 0, 0), h=14); M.to_objects()
        cam = setup((1400, 1000))
        shot(cam, out, (3, -40, 7), (3, 0, 7), ortho=22)
