# Installe la LUT ajustee la ou le jeu la lit reellement : /Game/Casa/Lumiere/T_Casa_Lut,
# utilisee par le noeud Custom de M_Casa_Rendu (MelangeLut = reglage utilisateur « Lut »).
# L'ancienne texture est dupliquee a cote (T_Casa_Lut_sauvegarde) pour pouvoir revenir en arriere.
import unreal

SOURCE = r'C:\dev\game\assets\lumiere\T_Casa_Lut_ajustee.png'
CIBLE = '/Game/Casa/Lumiere/T_Casa_Lut'
SAUVEGARDE = '/Game/Casa/Lumiere/T_Casa_Lut_sauvegarde'

if not unreal.EditorAssetLibrary.does_asset_exist(CIBLE):
    print('[lutmat] cible absente :', CIBLE)
    raise SystemExit(1)
if not unreal.EditorAssetLibrary.does_asset_exist(SAUVEGARDE):
    unreal.EditorAssetLibrary.duplicate_asset(CIBLE, SAUVEGARDE)
    print('[lutmat] sauvegarde creee :', SAUVEGARDE)
else:
    print('[lutmat] sauvegarde deja presente :', SAUVEGARDE)

t = unreal.AssetImportTask()
t.filename = SOURCE
t.destination_path = '/Game/Casa/Lumiere'
t.destination_name = 'T_Casa_Lut'
t.replace_existing = True
t.automated = True
t.save = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
tex = unreal.load_asset(CIBLE)
if tex is None:
    print('[lutmat] ECHEC : texture absente apres import')
    raise SystemExit(1)
for prop, val in (('srgb', False),
                  ('compression_settings', unreal.TextureCompressionSettings.TC_HDR),
                  ('lod_group', unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE),
                  ('filter', unreal.TextureFilter.TF_DEFAULT),
                  ('address_x', unreal.TextureAddress.TA_CLAMP),
                  ('address_y', unreal.TextureAddress.TA_CLAMP),
                  ('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)):
    try:
        tex.set_editor_property(prop, val)
    except Exception as e:
        print('[lutmat] echec', prop, e)
unreal.EditorAssetLibrary.save_loaded_asset(tex)
print('[lutmat] en place :', CIBLE, '| srgb', tex.get_editor_property('srgb'),
      '| filtre', tex.get_editor_property('filter'),
      '| compression', tex.get_editor_property('compression_settings'),
      '| mips', tex.get_editor_property('mip_gen_settings'))

# le jeu doit avoir Lut=True pour que MelangeLut vaille 1
for ini in (r'C:\dev\Casa-builds\Windows\Casa\Saved\Config\Windows\GameUserSettings.ini',
            r'C:\dev\Casa\Saved\Config\Windows\GameUserSettings.ini',
            r'C:\dev\Casa\Saved\Config\WindowsEditor\GameUserSettings.ini'):
    try:
        s = open(ini, encoding='utf8', errors='replace').read()
        nouveau = s.replace('Lut=False', 'Lut=True').replace('Gta4=True', 'Gta4=False')
        if 'Lut=True' not in nouveau:
            nouveau = nouveau.replace('[Casa]', '[Casa]\nLut=True')
        if nouveau != s:
            open(ini, 'w', encoding='utf8').write(nouveau)
        print('[lutmat] ini maj :', ini)
    except Exception as e:
        print('[lutmat] ini', ini, e)

import os
if os.environ.get('SANS_QUIT', '0') != '1':
    unreal.SystemLibrary.quit_editor()