# (2026-11-21) Matériaux de la haie bombée v2 / du lierre retombant, et murs de clôture blancs / blanc cassé :
#  - M_Role_haie_f1/f2/f3/haie_fond : verts unis deux faces (feuilles du buisson sans texture) ;
#  - M_Role_lierre_a/b : textures des vignes réduites à 512 (haie_vigne/vigne_a.png, vigne_b.png), deux faces ;
#  - M_EnduitBlanc / M_EnduitBlancCasse : même texture mur_Ivoire que M_EnduitSableClair, teintes blanche / blanc cassé ;
#  - variantes SM_ClotureJardin_{MurBas,PilierChapeau,Mur,Entree_NN}_{Blanc,BlancCasse} : copies dont l'enduit sable est remplacé
#    (choisies par villa dans tools/villas_reference/murs_hauts.py).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/villas_reference/haie_vigne/unreal_materiaux.py
import unreal
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\villas_reference\haie_vigne'); D = '/Game/Casa/ClotureVillasAffinage'; MOD = '/Game/Casa/Modeles'
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools(); out = []

def materiau(nom, couleur=None, texture=None, teinte=(1, 1, 1), rough=.8, deux_faces=True):
    p = D + '/' + nom; m = unreal.load_asset(p) or tools.create_asset(nom, D, unreal.Material, unreal.MaterialFactoryNew())
    E.delete_all_material_expressions(m)
    if texture:
        t = E.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0); t.texture = texture
        k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 250); k.set_editor_property('constant', unreal.LinearColor(*teinte, 1))
        mu = E.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
        E.connect_material_expressions(t, 'RGB', mu, 'A'); E.connect_material_expressions(k, '', mu, 'B')
        E.connect_material_property(mu, '', unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        k = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0); k.set_editor_property('constant', unreal.LinearColor(*couleur, 1))
        E.connect_material_property(k, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = E.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 300); r.r = rough
    E.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    m.set_editor_property('two_sided', deux_faces)
    E.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES); E.recompile_material(m); lib.save_loaded_asset(m, False)
    out.append('matériau ' + nom); return m

def texture(png, nom):
    t = unreal.AssetImportTask(); t.filename = str(png); t.destination_path = D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True
    tools.import_asset_tasks([t]); return unreal.load_asset(D + '/' + nom)

# haie : vert foncé en bas -> clair au soleil (sRGB ~ 60,85,40 / 85,110,50 / 110,135,60), fond vert moyen sombre
for role, c in (('haie_f1', (.045, .09, .021)), ('haie_f2', (.09, .155, .031)), ('haie_f3', (.155, .242, .045)), ('haie_fond', (.035, .07, .018))):
    materiau('M_Role_' + role, c, rough=.75)
for role, png in (('lierre_a', 'vigne_a.png'), ('lierre_b', 'vigne_b.png')):
    materiau('M_Role_' + role, texture=texture(ICI / png, 'T_' + role.capitalize()), teinte=(.9, .95, .85), rough=.7)

# murs
ivoire = unreal.load_asset('/Game/Casa/VillasCotieresCatalogue50/Imports/V01/mur_Ivoire')
VAR = {'Blanc': materiau('M_EnduitBlanc', texture=ivoire, teinte=(1.22, 1.22, 1.18), rough=.85, deux_faces=False),
       'BlancCasse': materiau('M_EnduitBlancCasse', texture=ivoire, teinte=(1.18, 1.10, .93), rough=.85, deux_faces=False)}
SABLE = ('sable', 'enduit_sable', 'mur', 'wall')
bases = ['MurBas', 'PilierChapeau', 'Mur'] + ['Entree_%02d' % k for k in range(1, 51)]
for b in bases:
    src = MOD + '/SM_ClotureJardin_' + b
    if not lib.does_asset_exist(src): out.append('absent ' + b); continue
    for v, mat in VAR.items():
        dst = src + '_' + v
        if lib.does_asset_exist(dst): lib.delete_asset(dst)
        m = lib.duplicate_asset(src, dst)
        slots = m.get_editor_property('static_materials'); ch = []
        for i, s in enumerate(slots):
            nom = str(s.material_slot_name); mi = s.material_interface; mn = mi.get_name() if mi else ''
            if nom.lower() in SABLE or nom.lower().startswith('mur') or 'EnduitSable' in mn:
                s.set_editor_property('material_interface', mat); slots[i] = s; ch.append(nom)
        m.set_editor_property('static_materials', slots); lib.save_loaded_asset(m, False)
        if v == 'Blanc': out.append('%s : %s (emplacements %s)' % (b, ch, [str(s.material_slot_name) + '=' + (s.material_interface.get_name() if s.material_interface else '-') for s in slots]))
(ICI / 'unreal_materiaux.txt').write_text('\n'.join(out), encoding='utf8')
