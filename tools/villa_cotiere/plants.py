"""Plantes du kit villa côtière pour le jeu (lod0 / lod1 / lod2 comme assets/plants/*.glb, src/vegetation.js) :
palmier des Canaries en 3 tailles et pin de Norfolk, d'après la planche de l'utilisateur (2026-11-07).
    blender -b --python tools/villa_cotiere/plants.py
Sorties : assets/plants/palmier_canaries_{jeune,petit,moyen,grand}.glb, assets/plants/pin_norfolk.glb"""
import bpy, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import kit

OUT = kit.ROOT / 'assets/plants'
PALMS = {'jeune': (0.8, 1.85, 10), 'petit': (3.2, 2.5, 11), 'moyen': (5.4, 2.8, 12), 'grand': (7.4, 3.0, 13)}     # tronc, palmes, graine
LODS_PALM = ((46, 8, 14, True), (24, 5, 8, True), (11, 3, 6, False))                    # palmes, segments, côtés, dattes
LODS_PIN = ((6, 2, 6, 1.0), (4, 1, 4, 1.0), (3, 1, 3, 1.5))                             # branches par étage, cartes, segments, pas

def build(name, make):
    bpy.ops.wm.read_factory_settings(use_empty=True); kit._mats.clear()
    total = []
    for lvl in range(3):
        root = bpy.data.objects.new(f'lod{lvl}', None); bpy.context.scene.collection.objects.link(root)
        M = kit.Mesh(f'lod{lvl}'); make(M, lvl)
        objs = M.to_objects()
        for o in objs: o.parent = root
        total.append(sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(OUT / f'{name}.glb'), export_format='GLB', use_selection=True, export_image_format='AUTO', export_yup=True)
    print('PLANTE', name, 'triangles lod0/1/2', total, (OUT / f'{name}.glb').stat().st_size // 1024, 'Ko')

for size, (th, fl, seed) in PALMS.items():
    def make(M, lvl, th=th, fl=fl, seed=seed):
        n, segs, sides, dates = LODS_PALM[lvl]
        kit.palm_canary(M, random.Random(seed), trunk_h=th, frond_len=fl, n_fronds=n, segs=segs, sides=sides, dates=dates)
    build(f'palmier_canaries_{size}', make)

def make_pin(M, lvl):
    w, cards, nseg, tier = LODS_PIN[lvl]
    kit.norfolk_pine(M, random.Random(5), h=16.0, bare=0.36, branch_max=4.3, whorl=w, cards=cards, nseg=nseg, tier=tier)
build('pin_norfolk', make_pin)
