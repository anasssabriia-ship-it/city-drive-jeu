# (2026-11-30) « toutes les voitures conduisibles » + Casabus dans la circulation : une seule session de l'éditeur.
#   A. véhicules City Sample de la circulation -> FBX (cs_exporter.py)
#   B. Blender : FBX -> glb (cs_assembler.py) -> squelette + portière (tools/unreal/voiture_squelette.py)
#   C. tools/unreal/voiture.py pour chaque voiture (8 du pack + 13 City Sample) : SK / PA / roues / portière
#   D. City Sample : matériaux d'origine reposés sur la caisse, les roues et la portière (par nom)
#   E. tools/unreal/voitures_trafic.py (CASA_MODELES=casabus) : le bus dans la circulation
#   F. tools/unreal/peinture.py, puis drapeau « maillage à squelette » des matériaux des nouvelles caisses
#   G. voiture bâchée du parking Megarama -> /Game/Casa/Trafic/SM_bachee (posée par ACasaCirculation, parking_fixe.json)
# Journal : tools/voitures_toutes/chaine.log (+ Saved/Logs de l'éditeur, lignes [casa*]).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/voitures_toutes/chaine.py
import os, re, json, subprocess, time, traceback
import unreal
JEU = r'C:\dev\game'
ICI = os.path.join(JEU, 'tools', 'voitures_toutes')
BLENDER = r'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
PACK = ['car_lite', 'bmw_m8', 'mercedes_a45', 'honda_civic', 'ford_fusion', 'mercedes_cls55', 'lada_jigouli', 'alfa_romeo_sz']
CS = ['vehCar_vehicle02', 'vehCar_vehicle03', 'vehCar_vehicle05', 'vehCar_vehicle06', 'vehCar_vehicle07', 'vehCar_vehicle12',
      'vehCar_vehicle13', 'vehVan_vehicle01', 'vehVan_vehicle09', 'vehTruck_vehicle04', 'vehTruck_vehicle08',
      'vehTruck_vehicle11', 'vehBus_vehicle10']
ETAPES = os.environ.get('CASA_ETAPES', 'ABCDEFG')
if os.environ.get('CASA_PACK_SEUL'): PACK = os.environ['CASA_PACK_SEUL'].split(',') if os.environ['CASA_PACK_SEUL'] != '-' else []
if os.environ.get('CASA_CS_SEUL'): CS = os.environ['CASA_CS_SEUL'].split(',') if os.environ['CASA_CS_SEUL'] != '-' else []
LOG = open(os.path.join(ICI, 'chaine.log'), 'a', encoding='utf8')
t0 = time.time()
def log(*a):
    m = '%6.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a))
    LOG.write(m + '\n'); LOG.flush(); unreal.log('[casa-chaine] ' + m)

def lancer(script, env=None):
    g = {'__name__': '__main__', '__file__': script}
    old = {k: os.environ.get(k) for k in (env or {})}; os.environ.update(env or {})
    try:
        exec(compile(open(script, encoding='utf8').read(), script, 'exec'), g)
        return True
    except Exception:
        log('ERREUR', script, env, traceback.format_exc()); return False
    finally:
        for k, v in old.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v

log('=== début', ETAPES, 'pack', PACK, 'cs', CS)
if 'A' in ETAPES and CS:
    lancer(os.path.join(ICI, 'cs_exporter.py'), {'CASA_CS': ','.join(CS)}); log('A fini')
cs_ok = []
if 'B' in ETAPES:
    for v in CS:
        src = os.path.join(JEU, 'export_unreal', 'voitures_cs', v + '_source.glb')
        r = subprocess.run([BLENDER, '-b', '-P', os.path.join(ICI, 'cs_assembler.py'), '--', os.path.join(JEU, 'export_unreal', 'voitures_cs', v), src],
                           capture_output=True, text=True, encoding='utf8', errors='replace')
        lignes = [l for l in r.stdout.splitlines() if any(k in l for k in ('échelle', 'roues', 'miroir', 'retirées', 'portière', 'cs ->', 'Error', 'Traceback'))]
        log('B assembler', v, r.returncode, ' | '.join(lignes)[:900])
        if r.returncode or not os.path.exists(src): log('B ÉCHEC', v, r.stderr[-1500:]); continue
        r = subprocess.run([BLENDER, '-b', '-P', os.path.join(JEU, 'tools', 'unreal', 'voiture_squelette.py'), '--', src,
                            os.path.join(JEU, 'export_unreal', 'voitures', 'cs_' + v + '.glb'), '--porte', '--porte-plans'],
                           capture_output=True, text=True, encoding='utf8', errors='replace')
        lignes = [l for l in r.stdout.splitlines() if any(k in l for k in ('portière', 'squelette ->', 'Error', 'Traceback'))]
        log('B squelette', v, r.returncode, ' | '.join(lignes)[:900])
        js = os.path.join(JEU, 'export_unreal', 'voitures', 'cs_' + v + '.json')
        if r.returncode or not os.path.exists(js) or os.path.getmtime(js) < time.time() - 600:
            # contour de portière (utilitaire, camion, bus) qui ne prend aucune face : coupe générique
            fj = os.path.join(JEU, 'tools', 'unreal', 'voitures_fiches.json'); F = json.load(open(fj, encoding='utf8'))
            if F.get('cs_' + v, {}).pop('porte_contour', None) is not None:
                json.dump(F, open(fj, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
                r = subprocess.run([BLENDER, '-b', '-P', os.path.join(JEU, 'tools', 'unreal', 'voiture_squelette.py'), '--', src,
                                    os.path.join(JEU, 'export_unreal', 'voitures', 'cs_' + v + '.glb'), '--porte', '--porte-plans'],
                                   capture_output=True, text=True, encoding='utf8', errors='replace')
                log('B squelette (coupe générique)', v, r.returncode)
        if r.returncode == 0 and os.path.exists(js) and os.path.getmtime(js) > time.time() - 600: cs_ok.append(v)
        else: log('B ÉCHEC squelette', v, r.stderr[-1500:])
else:
    cs_ok = [v for v in CS if os.path.exists(os.path.join(JEU, 'export_unreal', 'voitures', 'cs_' + v + '.json'))]
log('B fini, City Sample prêts :', cs_ok)
noms = PACK + ['cs_' + v for v in cs_ok]
if 'C' in ETAPES:
    for n in noms:
        ok = lancer(os.path.join(JEU, 'tools', 'unreal', 'voiture.py'), {'CASA_VOITURE': n})
        sk = unreal.load_asset('/Game/Casa/Voitures/%s/SK_%s' % (n, n))
        log('C voiture.py', n, ok, 'SK' if sk else 'SANS SK')
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

def cle(n): return re.sub(r'([._]\d{3})+$', '', str(n)).replace('.', '_').lower()
if 'D' in ETAPES:
    biblio = unreal.EditorAssetLibrary
    for v in cs_ok:
        info = json.load(open(os.path.join(JEU, 'export_unreal', 'voitures_cs', v + '.json'), encoding='utf8'))
        n = 'cs_' + v; dossier = '/Game/Casa/Voitures/%s/' % n
        def table(pieces):
            t = {}
            for k in pieces:
                p = info['pieces'].get(k)
                for m in (p or {}).get('materiaux', []):
                    if m['nom']: t.setdefault(cle(m['nom']), m['materiau']); t.setdefault(cle(m['slot']), m['materiau'])
            return t
        def reposer_sm(chemin, t):
            sm = unreal.load_asset(chemin)
            if not sm: return 0
            k = 0
            for i, m in enumerate(sm.get_editor_property('static_materials')):
                mi = m.get_editor_property('material_interface')
                cible = t.get(cle(m.get_editor_property('material_slot_name'))) or (t.get(cle(mi.get_name())) if mi else None)
                if cible: sm.set_material(i, unreal.load_asset(cible)); k += 1
            biblio.save_loaded_asset(sm, False); return k
        tc = table(['corps']); tr = table(['WheelFL', 'WheelFR', 'WheelRL', 'WheelRR']); tout = dict(tr); tout.update(tc)
        sk = unreal.load_asset(dossier + 'SK_' + n); k = 0; manque = []
        if sk:
            ms = sk.get_editor_property('materials')
            for i in range(len(ms)):
                m = ms[i]; mi = m.get_editor_property('material_interface')
                cible = tout.get(cle(m.get_editor_property('material_slot_name'))) or (tout.get(cle(mi.get_name())) if mi else None)
                if cible:
                    m.set_editor_property('material_interface', unreal.load_asset(cible)); ms[i] = m; k += 1
                else: manque.append(str(m.get_editor_property('material_slot_name')))
            sk.set_editor_property('materials', ms); biblio.save_loaded_asset(sk, False)
        kr = sum(reposer_sm(dossier + 'SM_%s_%s' % (n, r), tr) for r in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'))
        kp = reposer_sm(dossier + 'SM_%s_porte' % n, tout)
        log('D matériaux', n, 'caisse', k, 'roues', kr, 'portière', kp, 'sans correspondance', manque[:8])
if 'E' in ETAPES:
    lancer(os.path.join(JEU, 'tools', 'unreal', 'voitures_trafic.py'), {'CASA_MODELES': 'casabus'})
    log('E trafic casabus', 'SM' if unreal.load_asset('/Game/Casa/Trafic/SM_casabus') else 'ABSENT')
if 'F' in ETAPES:
    # (peinture.py plante en 5.8 dans delete_all_material_expressions, assertion !IsRooted : M_Casa_Peinture existe
    # déjà, on ne refait que ses deux autres parties pour les nouvelles voitures : peinture sur « body_paint » et
    # drapeau « maillage à squelette » des matériaux importés des caisses)
    lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary
    peint = unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Peinture')
    for n in noms + ['casabus']:
        for chemin in lib.list_assets('/Game/Casa/Voitures/' + n, recursive=True):
            a = unreal.load_asset(chemin)
            if isinstance(a, unreal.SkeletalMesh) and peint and not n.startswith('cs_'):
                ms = a.get_editor_property('materials'); ch = False
                for i in range(len(ms)):
                    m = ms[i]
                    if 'body_paint' in str(m.get_editor_property('material_slot_name')):
                        m.set_editor_property('material_interface', peint); ms[i] = m; ch = True
                if ch: a.set_editor_property('materials', ms); lib.save_loaded_asset(a, False); log('F peinture', n)
            elif isinstance(a, unreal.Material) and '/_caisse/' in chemin and not a.get_editor_property('used_with_skeletal_mesh'):
                a.set_editor_property('used_with_skeletal_mesh', True); mel.recompile_material(a); lib.save_loaded_asset(a); log('F drapeau caisse', chemin)
    for n in noms:
        sk = unreal.load_asset('/Game/Casa/Voitures/%s/SK_%s' % (n, n))
        if not sk: continue
        for m in sk.get_editor_property('materials'):
            mi = m.get_editor_property('material_interface'); base = mi.get_base_material() if mi else None
            if base and not base.get_editor_property('used_with_skeletal_mesh'):
                base.set_editor_property('used_with_skeletal_mesh', True)
                unreal.MaterialEditingLibrary.recompile_material(base); lib.save_loaded_asset(base, False)
                log('F drapeau squelette', base.get_path_name())
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
if 'G' in ETAPES:
    try:
        biblio = unreal.EditorAssetLibrary; cible = '/Game/Casa/Trafic/SM_bachee'
        if not biblio.does_asset_exist(cible):
            params = unreal.ImportAssetParameters(); params.is_automated = True; params.replace_existing = True
            params.override_pipelines.append(unreal.SoftObjectPath('/Game/Casa/Pipelines/P_trafic'))
            objs = unreal.InterchangeManager.get_interchange_manager_scripted().import_asset('/Game/Casa/Trafic/_bachee',
                unreal.InterchangeManager.create_source_data(os.path.join(JEU, 'assets', 'parking_megarama', 'covered_car.glb')), params) or []
            sm = next((o for o in objs if isinstance(o, unreal.StaticMesh)), None)
            if sm: biblio.rename_asset(sm.get_path_name().split('.')[0], cible)
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        log('G bâche', 'OK' if unreal.load_asset(cible) else 'ABSENTE')
    except Exception: log('G ERREUR', traceback.format_exc())
log('=== FINI')
LOG.close()
