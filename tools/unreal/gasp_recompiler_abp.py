# Après l'ajout des plugins de GASP (2026-11-13) : les AnimBP compilés avant (ABP_Unarmed des piétons...) faisaient
# planter le jeu (assertion « Subsystem », AnimInstance.h, via MovieSceneAnimMixer). On les recompile et on les sauve.
import unreal
out = []
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for dossier in ('/Game/Characters/Mannequins', '/Game/Casa', '/Game/ThirdPerson', '/Game/LevelPrototyping'):
    for d in reg.get_assets_by_path(dossier, recursive=True):
        if str(d.asset_class_path.asset_name) != 'AnimBlueprint': continue
        a = unreal.load_asset(str(d.package_name))
        unreal.BlueprintEditorLibrary.compile_blueprint(a)
        out.append('%s %s' % (d.package_name, unreal.EditorAssetLibrary.save_loaded_asset(a, False)))
open(r'C:\dev\game\export_unreal\gasp_recompiler_abp.txt', 'w', encoding='utf8').write('\n'.join(out))
