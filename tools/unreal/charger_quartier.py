# Dans l'éditeur ouvert : charge les acteurs d'un quartier (World Partition) et y amène la caméra (2026-11-14 : à
# l'ouverture, rien n'est chargé et la caméra est dans le ciel à l'origine, loin de la ville).
# À coller dans la ligne « Cmd » en bas de l'éditeur :
#   py C:/dev/game/tools/unreal/charger_quartier.py
# (quartier par défaut : la corniche du GO SLOW au mall, bande de 250 m autour : couloir_go_slow_mall.json ;
#  autre zone : CASA_QUARTIER=val_anfa)
import os
import unreal
ZONES = {   # nom : (x0, x1, y0, y1) en m du jeu (x, z) ; caméra : (x, z, hauteur, cible x, cible z)
    'val_anfa': ((-4600, -4050, 1400, 1850), (-4250, 1520, 60, -4300, 1620)),
    'corniche_mall': ((-6900, -4050, 1400, 3200), (-4250, 1520, 60, -4300, 1620)),
}
import json
nom = os.environ.get('CASA_QUARTIER', 'go_slow_mall')
COULOIR = None
if nom == 'go_slow_mall':
    COULOIR = json.load(open('C:/dev/game/tools/unreal/couloir_go_slow_mall.json'))   # points de la corniche, en m
    (x0, x1, y0, y1) = (-1e9, 1e9, -1e9, 1e9); (cx, cy, ch, tx, ty) = (-4600, 1760, 45, -4640, 1825)
else:
    (x0, x1, y0, y1), (cx, cy, ch, tx, ty) = ZONES[nom]
RAYON = 250 * 100
def pres(c, e):
    if COULOIR is None: return True
    for px, py in COULOIR:
        dx = max(abs(px * 100 - c.x) - e.x, 0); dy = max(abs(py * 100 - c.y) - e.y, 0)
        if dx * dx + dy * dy < RAYON * RAYON: return True
    return False
lib = unreal.WorldPartitionBlueprintLibrary
descs = lib.get_actor_descs()
garde = []
for d in descs:
    b = d.get_editor_property('bounds')
    if hasattr(b, 'min'):                                  # (Box : min / max)
        c = (b.min + b.max) * .5; e = (b.max - b.min) * .5
    else: c = b.origin; e = b.box_extent
    # (cm Unreal = 100 x mètres du jeu ; les très grands acteurs - ciel, mer, ambiance - sont toujours gardés)
    if e.x > 300000 or (c.x + e.x >= x0 * 100 and c.x - e.x <= x1 * 100 and c.y + e.y >= y0 * 100 and c.y - e.y <= y1 * 100 and pres(c, e)):
        garde.append(d.guid)
lib.load_actors(garde)
cam = unreal.Vector(cx * 100, cy * 100, ch * 100); cible = unreal.Vector(tx * 100, ty * 100, 0)
rot = unreal.MathLibrary.find_look_at_rotation(cam, cible)
unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(cam, rot)
unreal.log('[quartier] %s : %d acteurs chargés sur %d, caméra posée' % (nom, len(garde), len(descs)))
