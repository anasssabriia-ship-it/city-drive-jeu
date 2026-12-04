# Couleurs plus réelles des plantes des villas (2026-11-21), d'après la couleur moyenne mesurée des textures :
#  - palmes des Canaries (M_PalmeClaire) : texture désaturée de 35 % puis légère teinte -> vert olive ~ sRGB(92,112,65)
#    (avant : x1,25/1,45/1,0 -> vert pomme sRGB(94,137,31)) ;
#  - crotons / buisson doré : teintes moins saturées (feuille d'ixora moyenne lin 0,071/0,10/0,03) ;
#  - haie bombée : éclaircie (texture « hedge » très sombre sRGB 45,53,29) -> vert de haie ~ sRGB(70,90,45).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/villas_reference/villas_couleurs.py
import unreal
from pathlib import Path
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; D = '/Game/Casa/ClotureVillasAffinage'; out = []
# palmes
m = unreal.load_asset(D + '/M_PalmeClaire'); tex = unreal.load_asset('/Game/Casa/VillasCotieresCatalogue50/Imports/V01/palme')
E.delete_all_material_expressions(m)
t = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -700, 0); t.texture = tex
ds = E.create_material_expression(m, unreal.MaterialExpressionDesaturation, -450, 0)
f = E.create_material_expression(m, unreal.MaterialExpressionConstant, -650, 200); f.r = .35
E.connect_material_expressions(t, 'RGB', ds, ''); E.connect_material_expressions(f, '', ds, 'Fraction')
k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -450, 250); k.set_editor_property('constant', unreal.LinearColor(1.0, 1.0, .9, 1))
mu = E.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 0)
E.connect_material_expressions(ds, '', mu, 'A'); E.connect_material_expressions(k, '', mu, 'B')
E.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
E.connect_material_property(t, 'A', unreal.MaterialProperty.MP_OPACITY_MASK)
r = E.create_material_expression(m, unreal.MaterialExpressionConstant, -250, 300); r.r = .8
E.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
E.recompile_material(m); lib.save_loaded_asset(m, False); out.append('M_PalmeClaire désaturée')
# crotons / buisson doré
for nom, rgb in (('MI_CrotonRouge', (3.6, .35, .6)), ('MI_CrotonOrange', (5.5, 1.3, .7)), ('MI_CrotonJaune', (6.0, 3.6, 1.3)),
                 ('MI_CrotonVertJaune', (2.4, 2.5, 1.1)), ('MI_FeuilleDoree', (2.6, 2.5, 1.2))):
    mi = unreal.load_asset(D + '/' + nom)
    if mi: E.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(*rgb, 1)); lib.save_loaded_asset(mi, False); out.append(nom + ' ' + str(rgb))
# haie bombée : instances de matériau propres, plus claires
sm = unreal.load_asset('/Game/Casa/Modeles/SM_ClotureJardin_HaieBombee')
if sm:
    slots = sm.get_editor_property('static_materials')
    for i, s in enumerate(slots):
        mi = s.material_interface; nom = 'MI_HaieBombee_%d' % i
        if not isinstance(mi, unreal.MaterialInstanceConstant): out.append('slot %d pas une instance : %s' % (i, mi.get_path_name() if mi else None)); continue
        if not mi.get_name().startswith('MI_HaieBombee'):
            mi = lib.duplicate_asset(mi.get_path_name().split('.')[0], D + '/' + nom) or unreal.load_asset(D + '/' + nom)
        E.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(1.85, 2.3, 1.5, 1)); lib.save_loaded_asset(mi, False)
        s.set_editor_property('material_interface', mi); slots[i] = s; out.append('haie slot %d -> %s' % (i, mi.get_name()))
    sm.set_editor_property('static_materials', slots); lib.save_loaded_asset(sm, False)
else: out.append('SM_ClotureJardin_HaieBombee absent')
Path(r'C:\dev\game\tools\villas_reference\villas_couleurs.txt').write_text('\n'.join(out), encoding='utf8')
