# Bugs nuit (2026-12-01) : remplace la texture couleur c_net du bâtiment Godot vetuste_light par la version au feuillage
# éclairci (tools/bugs_nuit/eclaircir_feuillage.py). Ancienne texture : c_net.uasset.avant_bugs (même dossier, copie disque).
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/bugs_nuit/importer_feuillage.py" -unattended -nosplash
import unreal
LOTS = [(r'C:\dev\game\tools\bugs_nuit\textures\vetuste_light_c_net.png', '/Game/Casa/Reperes/_import/SM_godot_vetuste_light', 'c_net')]
def log(*a): unreal.log('[feuillage] ' + ' '.join(str(x) for x in a))
try:
    for src, dossier, nom in LOTS:
        ancien = unreal.load_asset(dossier + '/' + nom)
        reglages = {}
        if ancien:
            for p in ('srgb', 'compression_settings', 'lod_group', 'mip_gen_settings', 'never_stream', 'virtual_texture_streaming'):
                try: reglages[p] = ancien.get_editor_property(p)
                except Exception: pass
        log('avant', dossier + '/' + nom, reglages)
        t = unreal.AssetImportTask()
        t.filename = src; t.destination_path = dossier; t.destination_name = nom
        t.replace_existing = True; t.automated = True; t.save = False
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        tex = unreal.load_asset(dossier + '/' + nom)
        for p, v in reglages.items():
            try: tex.set_editor_property(p, v)
            except Exception as e: log('réglage', p, e)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
        log('OK', tex.get_path_name(), tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
except Exception:
    import traceback; log('ERREUR', traceback.format_exc())
unreal.SystemLibrary.quit_editor()
