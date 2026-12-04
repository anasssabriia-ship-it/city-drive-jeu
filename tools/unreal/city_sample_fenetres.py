# Point 3 de la liste City Sample (2026-11-13) : fenêtres avec intérieurs. MI_Casa_Fenetre (enfant de M_Window de City
# Sample : pièces capturées hall / salon / chambre en parallaxe, stores, lumières) posé sur les emplacements « vitre »
# des repères de Casa (nom du matériau : glass / verre / vitr / window / vitrage). Les matériaux d'origine sont notés
# dans export_unreal/fenetres_avant.json ; CASA_FENETRES_ANNULER=1 les remet.
# Commandlet : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=city_sample_fenetres.py
import json, os, re
import unreal
biblio = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()
SAUVE = r'C:\dev\game\export_unreal\fenetres_avant.json'
MOTIF = re.compile(r'glass|verre|vitr|window|fenetre', re.I)
out = []
annuler = os.environ.get('CASA_FENETRES_ANNULER') == '1'
avant = json.load(open(SAUVE, encoding='utf8')) if os.path.exists(SAUVE) else {}

mi_chemin = '/Game/Casa/Materiaux/MI_Casa_Fenetre'
mi = unreal.load_asset(mi_chemin)
if mi is None:
    mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset('MI_Casa_Fenetre', '/Game/Casa/Materiaux', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property('parent', unreal.load_asset('/Game/Building/Material/Window/M_Window'))
    biblio.save_loaded_asset(mi)

n_maillages = n_places = 0
for dossier in ('/Game/Casa/Reperes', '/Game/Casa/ReperesTraites'):
    for d in reg.get_assets_by_path(dossier, recursive=True):
        if str(d.asset_class_path.asset_name) != 'StaticMesh': continue
        sm = unreal.load_asset(str(d.package_name))
        cle = sm.get_path_name(); change = False
        mats = sm.get_editor_property('static_materials')
        for i, m in enumerate(mats):
            mat = m.get_editor_property('material_interface')
            if annuler:
                orig = avant.get(cle, {}).get(str(i))
                if orig: sm.set_material(i, unreal.load_asset(orig)); change = True
                continue
            if not mat or mat == mi: continue
            nom = mat.get_name() + ' ' + str(m.get_editor_property('material_slot_name'))
            if not MOTIF.search(nom) or re.search(r'photo', nom, re.I): continue   # vitrages photographiques : on garde la photo
            avant.setdefault(cle, {})[str(i)] = mat.get_path_name()
            sm.set_material(i, mi); change = True; n_places += 1
        if change: biblio.save_loaded_asset(sm); n_maillages += 1
if not annuler: json.dump(avant, open(SAUVE, 'w', encoding='utf8'), indent=1)
out.append('%s : %d maillages, %d emplacements' % ('annulé' if annuler else 'fenêtres', n_maillages, n_places))
open(r'C:\dev\game\export_unreal\city_sample_fenetres.txt', 'w', encoding='utf8').write('\n'.join(out))
