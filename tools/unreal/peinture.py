# Peinture des voitures (2026-11-13) : la « body_paint » importée (Interchange) est un Material sans paramètre, avec une
# texture de teinte tachée (Tesla, Ferrari, Lamborghini) : on la remplace par M_Casa_Peinture, peinture métallisée peu rugueuse dont
# la couleur est le paramètre « Couleur » (instance dynamique par voiture : CasaPeindre, CasaVoiture.cpp ; les données
# de primitive ne marchent pas sur la caisse à squelette), réglée par ACasaVoiture (fiche « couleurs ») et ACasaCirculation (une couleur par voiture de la circulation).
# Marque aussi les matériaux des caisses « utilisés avec un maillage à squelette » (voir plus bas). À relancer après voiture.py / voitures_trafic.py (le réimport remet la body_paint d'origine).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/peinture.py
import unreal
biblio = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
def log(*a): unreal.log('[casa] ' + ' '.join(str(x) for x in a))
CHEMIN = '/Game/Casa/Materiaux/M_Casa_Peinture'
SANS = ('grand_taxi',)   # texture peinte (damier, logo) : on la garde

mat = unreal.load_asset(CHEMIN)
if not mat: mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_Casa_Peinture', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(mat)
mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_CLEAR_COAT)
mat.set_editor_property('use_material_attributes', True)
mat.set_editor_property('two_sided', True)
mat.set_editor_property('used_with_skeletal_mesh', True)   # caisse à squelette (sinon : matériau gris par défaut en jeu)
mat.set_editor_property('used_with_instanced_static_meshes', True)
attributs = mel.create_material_expression(mat, unreal.MaterialExpressionMakeMaterialAttributes, 0, 0)
entrees = {str(n).replace(' ', '').lower(): str(n) for n in mel.get_material_expression_input_names(attributs)}
def attribut(e, nom):
    assert mel.connect_material_expressions(e, '', attributs, entrees[nom.lower()])
assert mel.connect_material_property(attributs, '', unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES)
c = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -500, -100)
c.set_editor_property('parameter_name', 'Couleur')
c.set_editor_property('default_value', unreal.LinearColor(0.45, 0.46, 0.48, 1))
attribut(c, 'BaseColor')
def scalaire(nom, v, prop, y):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -500, y)
    e.set_editor_property('parameter_name', nom); e.set_editor_property('default_value', v)
    attribut(e, prop)
scalaire('Metal', 0.45, 'Metallic', 100)
scalaire('Rugosite', 0.30, 'Roughness', 200)
scalaire('Speculaire', 0.5, 'Specular', 300)
scalaire('ClearCoat', 1.0, 'ClearCoat', 400)
scalaire('ClearCoatRoughness', 0.12, 'ClearCoatRoughness', 500)
mel.recompile_material(mat)
biblio.save_loaded_asset(mat, False)

n = 0
for chemin in biblio.list_assets('/Game/Casa/Voitures', recursive=True) + biblio.list_assets('/Game/Casa/Trafic', recursive=False):
    nom = chemin.split('/')[-1].split('.')[0]
    if any(s in chemin for s in SANS): continue
    if not (nom.startswith('SK_') or nom.endswith('_porte') or (chemin.startswith('/Game/Casa/Trafic/SM_'))): continue
    a = unreal.load_asset(chemin)
    if isinstance(a, unreal.SkeletalMesh):
        ms = a.get_editor_property('materials'); ch = False
        for i in range(len(ms)):
            m = ms[i]
            if 'body_paint' in str(m.get_editor_property('material_slot_name')):
                m.set_editor_property('material_interface', mat); ms[i] = m; ch = True
        if ch: a.set_editor_property('materials', ms); biblio.save_loaded_asset(a, False); n += 1; log('peinture', nom)
    elif isinstance(a, unreal.StaticMesh):
        ch = False
        for i, m in enumerate(a.get_editor_property('static_materials')):
            if 'body_paint' in str(m.get_editor_property('material_slot_name')):
                a.set_material(i, mat); ch = True
        if ch: biblio.save_loaded_asset(a, False); n += 1; log('peinture', nom)
log('peinture posée sur', n, 'maillages')
# (2026-11-13) LA cause de la « peinture grise tachée » : les matériaux importés des caisses (Material d'Interchange)
# n'étaient pas marqués « utilisés avec un maillage à squelette » ; en jeu (-game) ils ne peuvent pas être recompilés
# et la caisse prend le matériau par défaut (gris). On les marque ici.
k = 0
for chemin in biblio.list_assets('/Game/Casa/Voitures', recursive=True):
    if '/_caisse/' not in chemin: continue
    a = unreal.load_asset(chemin)
    if isinstance(a, unreal.Material) and not a.get_editor_property('used_with_skeletal_mesh'):
        a.set_editor_property('used_with_skeletal_mesh', True); mel.recompile_material(a); biblio.save_loaded_asset(a); k += 1
log('matériaux de caisse marqués pour maillage à squelette :', k)
