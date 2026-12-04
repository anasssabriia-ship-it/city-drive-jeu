# Bâtiments indépendants (2026-11-30) — 2e temps, ÉDITEUR (pose d'acteurs) :
#   - un acteur par bâtiment (StaticMeshActor, étiquette = id BAT_<tuile>_<n>, tags casa + casa_id:<id>), dossier d'outliner
#     Batiments/<tuile> ; les anciens acteurs BAT de la tuile (gérés) sont remplacés ; editions.json respecté (supprimé à la
#     main = pas reposé ; déplacé = reposé à sa nouvelle place) ; bâtiments vidés par une zone (retires_par_zone.json) sautés ;
#   - la 1re fois (ou CASA_INDEP_BASE=1) : état de référence pour relire_editeur.py : les acteurs de repères déjà posés
#     reçoivent leur casa_id (url@x,y,z, retrouvés par leur position prévue au manifeste) ; les StaticMeshActor non gérés
#     présents avant (posés par d'autres outils) sont notés dans hors_gestion.json (pas comptés comme « ajoutés à la main »).
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/independants/poser_batiments.py"
#   CASA_INDEP_TUILES=tile_-1_-1 : seulement ces tuiles (défaut : tout le quartier de batiments.json)
import os, sys, json, traceback, time
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal'); sys.path.insert(0, r'C:\dev\game\tools\independants')
import unreal
journal = []; t0 = time.time()
def log(*a): journal.append('%5.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a))); unreal.log('[independants] ' + journal[-1])
D = r'C:\dev\game\assets\independants'
try:
    import import_ville as iv
    import regles
    # (2026-11-30) les maillages neufs se compilent (rendu, champs de distance) au 1er chargement dans l'éditeur, en
    # parallèle : ~250-350 Mo chacun, avec toute la ville chargée l'éditeur a manqué de mémoire au 1er essai.
    # -> compilation limitée à 2 à la fois, sauvegarde + ramasse-miettes tous les 150 bâtiments
    for cmd in ('Editor.AsyncStaticMeshCompilation.MaxConcurrency 2', 'Editor.AsyncStaticMeshCompilation.Resume'):
        unreal.SystemLibrary.execute_console_command(None, cmd)
    iv.faire_niveau(); iv.tout_charger()
    man = json.load(open(os.path.join(D, 'batiments.json'), encoding='utf8'))
    try: retires = set(json.load(open(os.path.join(D, 'retires_par_zone.json'), encoding='utf8')))
    except Exception: retires = set()
    tuiles = [t for t in os.environ.get('CASA_INDEP_TUILES', '').split(',') if t] or man['quartier']
    tous = iv.acteurs.get_all_level_actors()
    try:                                                  # contrôle : collision et matériaux d'un bâtiment
        b0 = man['batiments'][0]; sm0 = unreal.load_asset('/Game/Casa/Batiments/%s/%s' % (iv.nom_asset(b0['tuile']), iv.nom_asset(b0['id'])))
        bs = sm0.get_editor_property('body_setup')
        log('contrôle', b0['id'], ': collision', bs.get_editor_property('collision_trace_flag') if bs else 'AUCUNE', '; matériaux',
            [m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else None for m in sm0.get_editor_property('static_materials')])
    except Exception as ex: log('contrôle raté :', ex)
    e = regles.charger()
    for t in tuiles:
        vieux = [a for a in tous if regles.gere(a) and (regles.id_de(a) or '').startswith('BAT_%s_' % t)]
        for a in vieux: iv.acteurs.destroy_actor(a)
        n = s = z = absents = 0; poses = []
        with unreal.ScopedSlowTask(len(man['batiments']), 'Bâtiments ' + t) as tache:
            for b in man['batiments']:
                if b['tuile'] != t: continue
                tache.enter_progress_frame(1)
                if b['id'] in retires: z += 1; continue
                sm = unreal.load_asset('/Game/Casa/Batiments/%s/%s' % (iv.nom_asset(t), iv.nom_asset(b['id'])))
                if not sm: absents += 1; continue
                k, sk = regles.poser_avec_editions(iv.poser, sm, [(b['id'], iv.transform_unreal(b['matrice']))], 'x', b['id'], e, noter=False)
                n += k; s += sk
                if k: poses.append(b['id'])
                if k and n % 150 == 0:
                    iv.sauver(); unreal.SystemLibrary.collect_garbage(); log('  ', t, n, 'posés (sauvé)')
        regles.noter_poses(poses)
        for a in iv.acteurs.get_all_level_actors():                   # dossier d'outliner Batiments/<tuile>
            i = regles.id_de(a) if regles.gere(a) else None
            if i and i.startswith('BAT_%s_' % t): a.set_folder_path('Batiments/' + t)
        log('%s : %d anciens remplacés, %d posés, %d supprimés à la main (sautés), %d vidés par une zone, %d sans maillage' % (t, len(vieux), n, s, z, absents))
    # ---- état de référence (une fois)
    hg = os.path.join(D, 'hors_gestion.json')
    if not os.path.exists(hg) or os.environ.get('CASA_INDEP_BASE') == '1':
        par = {}
        for a in iv.acteurs.get_all_level_actors():
            if regles.gere(a) and not regles.id_de(a) and str(a.get_folder_path()).startswith('Casa/Reperes'):
                par.setdefault(a.get_actor_label(), []).append(a)
        ids = []; vus = set()
        for r in iv.man['reperes']:
            nom = 'SM_' + iv.nom_asset(r['url'].replace('assets/', '').replace('.glb', '').replace('/', '_'))
            L = par.get(nom)
            if not L: continue
            p = iv.transform_unreal(r['matrice']).translation; ident = regles.id_repere(r['url'], r['matrice'])
            if ident in vus: continue
            a = min(L, key=lambda a: (a.get_actor_location() - p).length())
            if (a.get_actor_location() - p).length() > 5.0: continue  # (cm)
            L.remove(a); a.modify(); a.tags = [regles.TAG, regles.TAG_ID + ident]; ids.append(ident); vus.add(ident)   # (modify : sinon le tag n'est pas enregistré)
        regles.noter_poses(ids)
        autres = [a.get_name() for a in iv.acteurs.get_all_level_actors() if isinstance(a, unreal.StaticMeshActor) and not regles.gere(a)]
        json.dump(sorted(autres), open(hg, 'w', encoding='utf8'), indent=0)
        log('référence : %d acteurs de repères reconnus (casa_id), %d StaticMeshActor non gérés notés' % (len(ids), len(autres)))
    iv.sauver(); log('sauvé')
except Exception:
    log(traceback.format_exc())
open(r'C:\dev\game\tools\independants\journaux\poser_batiments.txt', 'w', encoding='utf8').write('\n'.join(journal))
if os.environ.get('CASA_INDEP_RESTER') != '1': unreal.SystemLibrary.quit_editor()
