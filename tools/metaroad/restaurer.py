# Remet les textures / teintes d'avant le pack MetaRoad sur M_102865n et M_8i8j9i (sauvegarde_materiaux.json d'appliquer.py).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/metaroad/restaurer.py
import unreal, json
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
S = json.load(open(r'C:\dev\game\tools\metaroad\sauvegarde_materiaux.json'))
for nom, e in S.items():
    mi = unreal.load_asset('/Game/Casa/Materiaux/' + nom)
    for k, p in e['tex'].items():
        if p: mel.set_material_instance_texture_parameter_value(mi, k, unreal.load_asset(p.split('.')[0]))
    for k, v in e['vec'].items(): mel.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', 0.55 if nom == 'M_102865n' else 0.7)
    mel.update_material_instance(mi); lib.save_loaded_asset(mi, False)
