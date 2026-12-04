# MetaRoad, 2e réglage (2026-11-24, photo de bordure granit + caniveau de l'utilisateur) : réimporte les textures recomposées
# (asphalte plus sombre, trottoir clair à joints marqués, granit, caniveau), crée M_MR_Caniveau (enfant de M_Casa_Maitre,
# pour assets/bordures_mr) et passe la bordure M_ihuu3v (face verticale des tuiles + dessus bordures_larges) du maître
# M_Bordure (pierre peinte) à M_Casa_Maitre avec le granit. Ancien état de M_ihuu3v : sauvegarde_bordure.json.
import unreal, json
from pathlib import Path
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); out = []
DOS = '/Game/Casa/Textures/MetaRoad'; SRC = 'C:/dev/game/assets/metaroad/'
noms = ['T_MR_Asphalte_C', 'T_MR_Asphalte_N', 'T_MR_Plaque_C', 'T_MR_Plaque_N', 'T_MR_Trottoir_C', 'T_MR_Trottoir_N', 'T_MR_Granit_C', 'T_MR_Caniveau_C']
taches = []
for n in noms:
    t = unreal.AssetImportTask(); t.filename = SRC + n + '.png'; t.destination_path = DOS; t.destination_name = n; t.automated = True; t.replace_existing = True; taches.append(t)
at.import_asset_tasks(taches); tex = {}
for n in noms:
    t = unreal.load_asset(DOS + '/' + n); t.set_editor_property('virtual_texture_streaming', False)
    if n.endswith('_N'):
        t.set_editor_property('srgb', False); t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    else: t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    lib.save_loaded_asset(t, False); tex[n] = t
maitre = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Maitre')
if not unreal.load_asset('/Game/Casa/Materiaux/M_MR_Caniveau'):
    at.create_asset('M_MR_Caniveau', '/Game/Casa/Materiaux', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
can = unreal.load_asset('/Game/Casa/Materiaux/M_MR_Caniveau'); can.set_editor_property('parent', maitre)
bord = unreal.load_asset('/Game/Casa/Materiaux/M_ihuu3v')
sv = Path(r'C:\dev\game\tools\metaroad\sauvegarde_bordure.json')
if not sv.exists():
    sv.write_text(json.dumps(dict(parent=bord.get_editor_property('parent').get_path_name(),
        tex={str(v.parameter_info.name): v.parameter_value.get_path_name() if v.parameter_value else None for v in bord.get_editor_property('texture_parameter_values')},
        vec={str(v.parameter_info.name): [v.parameter_value.r, v.parameter_value.g, v.parameter_value.b, v.parameter_value.a] for v in bord.get_editor_property('vector_parameter_values')}), indent=1))
bord.set_editor_property('parent', maitre)
for mi, c, n, ns in ((can, 'T_MR_Caniveau_C', 'T_MR_Trottoir_N', 0.4), (bord, 'T_MR_Granit_C', 'T_MR_Trottoir_N', 0.25)):
    mel.set_material_instance_texture_parameter_value(mi, 'BaseColorTex', tex[c]); mel.set_material_instance_texture_parameter_value(mi, 'NormalTex', tex[n])
    mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(1, 1, 1, 1))
    mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', ns); mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', 0.85)
    mel.update_material_instance(mi); lib.save_loaded_asset(mi, False); out.append('materiau ' + mi.get_name())
for p in ('/Game/Casa/Materiaux/M_102865n', '/Game/Casa/Materiaux/M_MR_Plaque', '/Game/Casa/Materiaux/M_8i8j9i'):
    mi = unreal.load_asset(p); mel.update_material_instance(mi); lib.save_loaded_asset(mi, False)
Path(r'C:\dev\game\tools\metaroad\appliquer2.txt').write_text('\n'.join(out), encoding='utf8')
