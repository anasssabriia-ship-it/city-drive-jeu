# Diagnostic : emplacements de matériaux vides / par défaut (damier) dans les meshes de la ville.
import unreal
from collections import Counter
reg = unreal.AssetRegistryHelpers.get_asset_registry()
stats = Counter(); exemples = {}
for dossier in ('/Game/Casa/Tuiles', '/Game/Casa/Reperes', '/Game/Casa/ReperesTraites'):
    for a in reg.get_assets_by_path(dossier, True):
        if str(a.asset_class_path.asset_name) != 'StaticMesh': continue
        sm = a.get_asset()
        for s in sm.get_editor_property('static_materials'):
            mi = s.get_editor_property('material_interface')
            nom = str(s.get_editor_property('material_slot_name'))
            if mi is None: k = 'vide'
            elif 'WorldGrid' in mi.get_name() or mi.get_path_name().startswith('/Engine'): k = 'engine:' + mi.get_name()
            elif isinstance(mi, unreal.MaterialInstanceConstant): k = 'MI'
            else: k = 'autre:' + mi.get_class().get_name()
            stats[(dossier.split('/')[-1], k)] += 1
            if k != 'MI': exemples.setdefault((dossier.split('/')[-1], k), []).append('%s.%s' % (a.asset_name, nom))
for k, n in sorted(stats.items()): unreal.log('[casa] %s : %d' % (k, n))
for k, l in exemples.items(): unreal.log('[casa] ex %s : %s' % (k, l[:8]))
