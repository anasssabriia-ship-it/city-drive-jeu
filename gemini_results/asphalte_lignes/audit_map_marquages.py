"""Audit World Partition complet de Maps/Casa pour tous les marquages, tuiles, plateaux et materiaux."""
import unreal, json, os
from collections import Counter

OUT = r'C:\dev\game\gemini_results\asphalte_lignes\audit_wp.json'
os.makedirs(os.path.dirname(OUT), exist_ok=True)

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Maps/Casa')
descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs()

by_prefix = Counter()
marq_descs = []
tile_count = 0
for d in descs:
    lbl = str(d.label)
    low = lbl.lower()
    if low.startswith('tile_') or low.startswith('sm_tile_'):
        tile_count += 1
    if any(k in low for k in ('marquage', 'ligne', 'plateau', 'route_0', 'route_1', 'route_2', 'route_3', 'asphalte', 'bordure', 'zebra', 'passage')):
        pref = '_'.join(lbl.split('_')[:3])
        by_prefix[pref] += 1
        marq_descs.append({
            'label': lbl,
            'guid': str(d.guid),
            'bounds_min': [round(d.bounds.min.x, 0), round(d.bounds.min.y, 0), round(d.bounds.min.z, 0)],
            'bounds_max': [round(d.bounds.max.x, 0), round(d.bounds.max.y, 0), round(d.bounds.max.z, 0)],
        })

# Check ALL SM_tile_* assets in /Game/Casa/Tuiles to see which ones have M_r8jhh8 visible vs M_Casa_Invisible!
lib = unreal.EditorAssetLibrary
tuiles_assets = lib.list_assets('/Game/Casa/Tuiles', recursive=False, include_folder=False)
tile_marq_state = Counter()
tiles_visible_marq = []
tiles_hidden_marq = []
for p in tuiles_assets:
    sm = unreal.load_asset(p.split('.')[0])
    if not isinstance(sm, unreal.StaticMesh):
        continue
    for s in sm.get_editor_property('static_materials'):
        slot = str(s.get_editor_property('material_slot_name')).split('.')[0]
        mi = s.get_editor_property('material_interface')
        mn = mi.get_name() if mi else 'None'
        if slot == 'M_r8jhh8' or mn == 'M_r8jhh8':
            tile_marq_state[f'{slot}->{mn}'] += 1
            if mn == 'M_r8jhh8':
                tiles_visible_marq.append(sm.get_name())
            else:
                tiles_hidden_marq.append(sm.get_name())

# Load ONLY the marking actors in WP to inspect their exact StaticMesh, visibility, and materials!
marq_only_guids = [d.guid for d in descs if any(k in str(d.label).lower() for k in ('marquage', 'ligne', 'plateau'))]
if marq_only_guids:
    unreal.WorldPartitionBlueprintLibrary.load_actors(marq_only_guids)
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
loaded_marq = []
mat_counter = Counter()
for a in sub.get_all_level_actors():
    lbl = a.get_actor_label()
    if not any(k in lbl.lower() for k in ('marquage', 'ligne', 'plateau')):
        continue
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    smc = a.static_mesh_component
    sm = smc.static_mesh if smc else None
    mats = [smc.get_material(i).get_name() if smc.get_material(i) else 'None' for i in range(smc.get_num_materials())] if smc else []
    for mn in mats:
        mat_counter[mn] += 1
    vis = bool(smc and smc.is_visible() and not a.is_hidden_ed() and not a.get_editor_property('hidden'))
    loaded_marq.append({
        'label': lbl,
        'sm': sm.get_name() if sm else 'None',
        'vis': vis,
        'mats': mats,
    })

report = {
    'total_wp_descs': len(descs),
    'tile_actors': tile_count,
    'by_prefix': dict(by_prefix),
    'tile_marq_state': dict(tile_marq_state),
    'tiles_visible_marq_count': len(tiles_visible_marq),
    'tiles_hidden_marq_count': len(tiles_hidden_marq),
    'tiles_visible_marq_sample': tiles_visible_marq[:30],
    'loaded_marq_count': len(loaded_marq),
    'loaded_marq_mats': dict(mat_counter),
    'loaded_marq_list': loaded_marq,
}
with open(OUT, 'w', encoding='utf8') as f:
    json.dump(report, f, indent=2, ensure_ascii=False)
unreal.log('[audit-wp] SUMMARY ' + json.dumps({
    'total_wp_descs': report['total_wp_descs'],
    'by_prefix': report['by_prefix'],
    'tile_marq_state': report['tile_marq_state'],
    'loaded_marq_count': report['loaded_marq_count'],
    'loaded_marq_mats': report['loaded_marq_mats'],
}))
