# (2026-11-20) Matériaux des quais du tram qui manquaient depuis la migration (src/tram.js) :
# M_tram_vert (panneau de station), M_ligne_T1..T4 (pastilles aux couleurs des lignes), M_tram_ecran (tôle perforée de l'abri).
# UnrealEditor-Cmd C:/dev/Casa/Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/tram_materiaux.py
import unreal
D = '/Game/Casa/Tram'; at = unreal.AssetToolsHelpers.get_asset_tools(); mel = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary
def couleur(nom, rgb, rug=.5, emis=0.):
    if lib.does_asset_exist(f'{D}/{nom}'): lib.delete_asset(f'{D}/{nom}')
    m = at.create_asset(nom, D, unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0); c.set_editor_property('constant', unreal.LinearColor(*rgb, 1))
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); r.set_editor_property('r', rug)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    if emis:
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 400); e.set_editor_property('constant', unreal.LinearColor(*[v * emis for v in rgb], 1))
        mel.connect_material_property(e, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); lib.save_loaded_asset(m)
def srgb(h): return [((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
couleur('M_tram_vert', srgb('#159A4A'), .45, 2.5)   # lumineux : lisible à l'ombre de l'auvent
for ref, h in [('T1', '#F38230'), ('T2', '#FFDB2F'), ('T3', '#9B59B6'), ('T4', '#2EAD5B')]: couleur('M_ligne_' + ref, srgb(h), .4, 2.)
couleur('M_tram_gris', srgb('#8E9396'), .45)
# tôle perforée
t = unreal.AssetImportTask(); t.filename = r'C:\dev\game\export_unreal\tram\T_tram_ecran.png'; t.destination_path = D; t.destination_name = 'T_tram_ecran'
t.automated = True; t.replace_existing = True; t.save = True; at.import_asset_tasks([t])
tex = unreal.load_asset(D + '/T_tram_ecran'); tex.set_editor_property('filter', unreal.TextureFilter.TF_NEAREST)
tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)   # garde l'alpha des trous
lib.save_loaded_asset(tex)
if lib.does_asset_exist(D + '/M_tram_ecran'): lib.delete_asset(D + '/M_tram_ecran')
m = at.create_asset('M_tram_ecran', D, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED); m.set_editor_property('two_sided', True)
uv = mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -600, 0)
uv.set_editor_property('u_tiling', 7.5); uv.set_editor_property('v_tiling', 1.3)   # paroi de 12 m x 2 m, motif de 1,6 m
s = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -300, 0); s.set_editor_property('texture', tex)
mel.connect_material_expressions(uv, '', s, 'UVs')
mel.connect_material_property(s, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(s, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
mt = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 300); mt.set_editor_property('r', .4)
mel.connect_material_property(mt, '', unreal.MaterialProperty.MP_METALLIC)
mel.recompile_material(m); lib.save_loaded_asset(m)
unreal.log('TRAM_MATERIAUX_OK')
