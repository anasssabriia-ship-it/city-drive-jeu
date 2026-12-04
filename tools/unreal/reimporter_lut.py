# Reimporte seulement la LUT T_LUT_GTA6 dans le projet (test rapide, sans toucher aux autres reglages).
import os
import sys
import unreal

png = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\game\assets\postprocess\T_LUT_GTA6.png'
if not os.path.isfile(png):
    print('[lut2] FICHIER INTROUVABLE :', png)
    unreal.SystemLibrary.quit_editor()
    raise SystemExit

dest, nom = '/Game/Casa/PostProcess', 'T_LUT_GTA6'
cible = dest + '/' + nom
t = unreal.AssetImportTask()
t.filename = png
t.destination_path = dest
t.destination_name = nom
t.replace_existing = True
t.automated = True
t.save = True
t.options = unreal.TextureFactory()
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
tex = unreal.load_asset(cible)
if tex is None:
    print('[lut2] ECHEC : asset non cree')
    unreal.SystemLibrary.quit_editor()
    raise SystemExit
for prop, val in (('srgb', False),
                  ('lod_group', unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE),
                  ('compression_settings', unreal.TextureCompressionSettings.TC_HDR),
                  ('filter', unreal.TextureFilter.TF_NEAREST)):
    try:
        tex.set_editor_property(prop, val)
    except Exception as e:
        print('[lut2] echec', prop, e)
unreal.EditorAssetLibrary.save_loaded_asset(tex)
infos = []
for prop in ('srgb', 'compression_settings', 'lod_group', 'filter'):
    try:
        infos.append('%s=%s' % (prop, tex.get_editor_property(prop)))
    except Exception:
        infos.append('%s=?' % prop)
print('[lut2] importee depuis', png, '|', ' '.join(infos))
unreal.SystemLibrary.quit_editor()
