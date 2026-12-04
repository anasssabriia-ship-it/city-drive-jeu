# Voitures de la circulation (2026-11-12) : les modèles légers du jeu (main.js, Traffic), en Static Mesh fusionnés
# avec leurs propres matériaux, dans /Game/Casa/Trafic/SM_<nom> (sans roues) + SM_<nom>_wheelxx (roues qui tournent,
# 2026-11-13 ; centres dans C:/dev/Casa/Donnees/trafic_roues.json). CASA_REFAIRE=1 pour réimporter. Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/voitures_trafic.py
import json, os, struct
import unreal
JEU = os.environ.get('CASA_JEU', r'C:\dev\game')
DOSSIER = '/Game/Casa/Trafic'
MODELES = {   # nom : (fichier, poids dans le tirage, comme main.js)
    'car_lite': ('assets/car_lite.glb', 1), 'aventador': ('assets/traffic/aventador_lite.glb', 1),
    'petit_taxi': ('assets/traffic/petit_taxi_lite.glb', 3.5), 'grand_taxi': ('assets/traffic/grand_taxi_lite.glb', 2),
    's600': ('assets/cars/mercedes_s600_trafic.glb', 1), 'tesla_model_s': ('assets/cars/tesla_model_s_lite.glb', 1),
    'ferrari_ff': ('assets/cars/ferrari_ff_lite.glb', 1), 'lamborghini_gallardo': ('assets/cars/lamborghini_gallardo_lite.glb', 1),
    # (2026-11-16) pack de Codex (resultats_codex/lumieres_ue5 -> tools/trafic_pack/preparer.py) ; CASA_PACK=1 : seulement eux
    'bmw_m8': ('assets/traffic_pack/bmw_m8.glb', 1), 'mercedes_a45': ('assets/traffic_pack/mercedes_a45.glb', 1),
    'honda_civic': ('assets/traffic_pack/honda_civic.glb', 1), 'ford_fusion': ('assets/traffic_pack/ford_fusion.glb', 1),
    'mercedes_cls55': ('assets/traffic_pack/mercedes_cls55.glb', 1), 'lada_jigouli': ('assets/traffic_pack/lada_jigouli.glb', 1),
    'alfa_romeo_sz': ('assets/traffic_pack/alfa_romeo_sz.glb', .7), 'camaro_1970': ('assets/traffic_pack/camaro_1970.glb', .7),
    # (2026-11-30) Casabus (tools/bus_casa ; roues recentrées par tools/voitures_toutes/bus_trafic.py)
    'casabus': ('assets/cars/casabus_trafic.glb', .5)}
if os.environ.get('CASA_PACK') == '1': MODELES = {k: v for k, v in MODELES.items() if 'traffic_pack' in v[0]}
# (2026-11-30) CASA_MODELES=a,b : seulement ces modèles
if os.environ.get('CASA_MODELES'): MODELES = {k: v for k, v in MODELES.items() if k in os.environ['CASA_MODELES'].split(',')}
biblio = unreal.EditorAssetLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
def log(*a): unreal.log('[casa] ' + ' '.join(str(x) for x in a))

def pipeline():
    chemin = '/Game/Casa/Pipelines/P_trafic'
    p = unreal.load_asset(chemin)
    if not p:
        p = outils.duplicate_asset('P_trafic', '/Game/Casa/Pipelines', unreal.load_asset('/Interchange/Pipelines/DefaultAssetsPipeline'))
    mp = p.get_editor_property('mesh_pipeline')
    mp.set_editor_property('combine_static_meshes_behavior', unreal.InterchangeCombineStaticMeshesBehavior.ALL)
    mp.set_editor_property('build_nanite', False)
    biblio.save_loaded_asset(p)
    return chemin

ROUES = ('WheelFL', 'WheelFR', 'WheelRL', 'WheelRR')

def lod0(fichier, garder=None, suffixe=''):
    """Copie du glb sans ses niveaux LOD1..LOD3 (nœuds retirés de la scène ; fusionnés, ils se superposaient).
    (2026-11-13) Sans les roues (garder=None), ou avec la seule roue `garder`, ramenée à l'origine pour qu'elle tourne
    sur son axe. Rend aussi le centre de la roue (repère glTF, m) : sa translation (maillage quantifié centré)."""
    d = open(fichier, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); reste = d[20 + n:]
    centre = None
    for sc in j['scenes']:
        if garder is None:
            sc['nodes'] = [i for i in sc['nodes'] if not j['nodes'][i].get('name', '').startswith(('LOD',) + ROUES)]
        else:
            sc['nodes'] = [i for i in sc['nodes'] if j['nodes'][i].get('name', '') == garder]
            for i in sc['nodes']:
                centre = j['nodes'][i].get('translation', [0, 0, 0]); j['nodes'][i]['translation'] = [0, 0, 0]
                if 'scale' in j['nodes'][i]: rayon = j['nodes'][i]['scale'][1]
                else:   # (2026-11-30) maillage non quantifié (casabus_trafic.glb) : rayon d'après les bornes
                    m = j['meshes'][j['nodes'][i]['mesh']]
                    rayon = max((j['accessors'][p['attributes']['POSITION']]['max'][1] - j['accessors'][p['attributes']['POSITION']]['min'][1]) / 2 for p in m['primitives'])
    js = json.dumps(j).encode('utf8'); js += b' ' * ((4 - len(js) % 4) % 4)
    base = os.path.splitext(os.path.basename(fichier))[0]
    sortie = os.path.join(JEU, 'export_unreal', 'trafic', base + suffixe + '.glb')
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    corps = struct.pack('<II', len(js), 0x4E4F534A) + js + reste
    open(sortie, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + len(corps)) + corps)
    return (sortie, centre, rayon) if garder else sortie

def importer(source, cible):
    if biblio.does_asset_exist(cible):
        if os.environ.get('CASA_REFAIRE') != '1': log('déjà', cible); return None
        biblio.delete_asset(cible)
    params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
    params.override_pipelines.append(unreal.SoftObjectPath(P))
    dossier = DOSSIER + '/_' + cible.split('/SM_')[-1]
    objs = unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(
        dossier, unreal.InterchangeManager.create_source_data(source), params) or []
    sm = next((o for o in objs if isinstance(o, unreal.StaticMesh)), None)
    if not sm: log('!', cible, [type(o).__name__ for o in objs]); return None
    biblio.rename_asset(sm.get_path_name().split('.')[0], cible)
    return unreal.load_asset(cible)

P = pipeline()
# centres des roues dans le repère du Static Mesh (cm ; glTF x,y,z -> Unreal x,z,y) : lus par ACasaCirculation
ROUES_JSON = 'C:/dev/Casa/Donnees/trafic_roues.json'
infos = json.load(open(ROUES_JSON, encoding='utf8')) if os.path.exists(ROUES_JSON) else {}
for nom, (fichier, poids) in MODELES.items():
    source = os.path.join(JEU, fichier)
    sm = importer(lod0(source), DOSSIER + '/SM_' + nom)
    if sm:
        b = sm.get_bounds()
        log(nom, 'bornes', b.origin, b.box_extent, 'emplacements', len(sm.get_editor_property('static_materials')))
    roues = []
    for r in ROUES:
        glb, c, rayon = lod0(source, r, '_' + r)
        importer(glb, DOSSIER + '/SM_%s_%s' % (nom, r.lower()))
        roues.append([round(c[0] * 100, 2), round(c[2] * 100, 2), round(c[1] * 100, 2)])
    infos[nom] = {'roues': roues, 'rayon': round(rayon * 100, 1)}
    log(nom, 'roues', roues, 'rayon', infos[nom]['rayon'])
json.dump(infos, open(ROUES_JSON, 'w', encoding='utf8'), indent=1)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('voitures de la circulation importées')
