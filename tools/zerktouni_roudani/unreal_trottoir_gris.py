# Trottoir gris (2026-12-04, l'utilisateur : « pour la texture des trottoirs mets ça sauf celles des villas et qui sont déjà
# mises en place ») : textures du pack UE5_Materiau_Trottoir_Gris_2K (assets/trottoir_gris_ue5) copiées en
# assets/trottoir_jaune/T_MR_Trottoir_C.png / _N.png (anciennes : assets/trottoir_jaune/avant_trottoir_gris_20261204/) et
# réimportées aux mêmes noms : le matériau des trottoirs ordinaires les prend tel quel. Trottoirs roses des villas
# (M_PavesBriques) et trottoirs à matériau propre (corniche, promenade...) non touchés.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/zerktouni_roudani/unreal_trottoir_gris.py
import unreal
lib = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools(); out = []
SRC = 'C:/dev/game/assets/trottoir_jaune/'; MR = '/Game/Casa/Textures/MetaRoad'
for nom, normale in (('T_MR_Trottoir_C', False), ('T_MR_Trottoir_N', True)):
    t = unreal.AssetImportTask(); t.filename = SRC + nom + '.png'; t.destination_path = MR; t.destination_name = nom
    t.automated = True; t.replace_existing = True; t.save = False; at.import_asset_tasks([t])
    x = unreal.load_asset(MR + '/' + nom); x.set_editor_property('virtual_texture_streaming', False)
    if normale:
        x.set_editor_property('srgb', False); x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        x.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    else: x.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_WORLD)
    lib.save_loaded_asset(x, False); out.append('texture ' + MR + '/' + nom)
open(r'C:\dev\game\tools\zerktouni_roudani\unreal_trottoir_gris.txt', 'w').write('\n'.join(out) + '\nFINI\n')
