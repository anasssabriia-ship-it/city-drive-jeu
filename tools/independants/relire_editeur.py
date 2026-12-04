# Relecture des modifications faites à la main dans l'éditeur Unreal (2026-11-30, tools/independants/LISEZMOI.md).
# Éditeur FERMÉ d'abord (niveau sauvegardé), puis :
#   "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/independants/relire_editeur.py"
# Lit les acteurs du niveau, compare aux places prévues (assets/independants/batiments.json, repères du manifeste) et écrit
# assets/independants/editions.json (l'ancien gardé en editions.json.precedent) :
#   supprimes : ids d'objets gérés qui ne sont plus dans le niveau      -> jamais reposés par les imports
#   deplaces  : id -> nouvelle place (loc cm, rot roll/pitch/yaw, ech ; + matrice du jeu)   -> reposés là
#   ajoutes   : StaticMeshActor posés à la main (asset + place)         -> jamais touchés par les imports
# Un objet géré dupliqué à la main (Ctrl+D / Alt+glisser) : la copie perd ses tags « casa » et devient un ajout à la main.
# Résumé lisible : tools/independants/journaux/relire_editeur.txt
import os, sys, json, traceback, time, shutil
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal'); sys.path.insert(0, r'C:\dev\game\tools\independants')
import unreal
journal = []; t0 = time.time()
def log(*a): journal.append(' '.join(str(x) for x in a)); unreal.log('[relire] ' + journal[-1])
D = r'C:\dev\game\assets\independants'
try:
    import import_ville as iv
    import regles
    iv.faire_niveau(); iv.tout_charger()
    man = json.load(open(os.path.join(D, 'batiments.json'), encoding='utf8'))
    prevu = {b['id']: b['matrice'] for b in man['batiments']}              # id -> matrice du jeu prévue
    for r in iv.man['reperes']: prevu.setdefault(regles.id_repere(r['url'], r['matrice']), r['matrice'])
    def place_prevue(i):
        if i in prevu: return iv.transform_unreal(prevu[i])
        if i.startswith('tuile:'):
            t = next((t for t in iv.man['tuiles'] if t['fichier'] == i[6:]), None)
            return iv.transform_unreal(origine=t['origine']) if t else None
        return None
    def decrire_t(t):
        r = t.rotation.rotator(); return dict(loc=[t.translation.x, t.translation.y, t.translation.z], rot=[r.roll, r.pitch, r.yaw], ech=[t.scale3d.x, t.scale3d.y, t.scale3d.z])
    ancien = regles.charger()
    try: poses = set(json.load(open(regles.POSES, encoding='utf8')))
    except Exception: poses = set()
    try: hors = set(json.load(open(os.path.join(D, 'hors_gestion.json'), encoding='utf8')))
    except Exception: hors = set()
    par_id = {}; ajoutes = []; copies = 0
    for a in iv.acteurs.get_all_level_actors():
        if regles.gere(a):
            i = regles.id_de(a)
            if i: par_id.setdefault(i, []).append(a)
    # copies d'un objet géré : on garde celui le plus près de sa place prévue (ou de sa place déplacée), les autres
    # deviennent des ajouts à la main (tags retirés : un import ne les supprimera pas)
    for i, L in par_id.items():
        if len(L) < 2: continue
        t = place_prevue(i); ref = ancien['deplaces'].get(i) or (decrire_t(t) if t else None)
        L.sort(key=lambda a: sum((x - y) ** 2 for x, y in zip(regles.decrire_ue(a)['loc'], ref['loc'])) if ref else 0)
        for a in L[1:]: a.modify(); a.tags = []; copies += 1
        par_id[i] = L[:1]
    deplaces = {}
    for i, (a,) in par_id.items():
        t = place_prevue(i)
        if t is None: continue
        d = regles.decrire_ue(a)
        if not regles.meme_place(d, decrire_t(t)):
            d['jeu'] = regles.matrice_jeu(a, iv); d['etiquette'] = a.get_actor_label(); deplaces[i] = d
    presents = set(par_id)
    supprimes = sorted((poses | set(ancien['supprimes'])) - presents)
    for a in iv.acteurs.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor) or regles.gere(a) or a.get_name() in hors: continue
        sm = a.static_mesh_component.static_mesh
        d = regles.decrire_ue(a); d.update(nom=a.get_name(), etiquette=a.get_actor_label(), asset=sm.get_path_name().split('.')[0] if sm else None,
                                           dossier=str(a.get_folder_path()), jeu=regles.matrice_jeu(a, iv))
        ajoutes.append(d)
    nouv = set(supprimes) - set(ancien['supprimes'])
    if len(nouv) > 200 and os.environ.get('CASA_INDEP_FORCER') != '1':   # (garde-fou : niveau mal chargé, tags non enregistrés...)
        raise RuntimeError('%d suppressions nouvelles d\'un coup : editions.json NON écrit (vérifier ; CASA_INDEP_FORCER=1 pour accepter)' % len(nouv))
    if os.path.exists(regles.EDITIONS): shutil.copy2(regles.EDITIONS, str(regles.EDITIONS) + '.precedent')
    out = dict(_doc='tools/independants/relire_editeur.py : modifications faites à la main dans l\'éditeur (respectées par les imports)',
               date=time.strftime('%Y-%m-%d %H:%M'), supprimes=supprimes, deplaces=deplaces, ajoutes=ajoutes)
    json.dump(out, open(regles.EDITIONS, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    nouveaux = sorted(set(supprimes) - set(ancien['supprimes']))
    log('RELECTURE %s : %d objets gérés lus' % (out['date'], len(presents)))
    log('  supprimés à la main : %d (nouveaux : %d) %s' % (len(supprimes), len(nouveaux), nouveaux[:20]))
    log('  déplacés / tournés / mis à l\'échelle : %d %s' % (len(deplaces), sorted(deplaces)[:20]))
    log('  ajoutés à la main : %d %s' % (len(ajoutes), [(x['etiquette'], x['asset']) for x in ajoutes[:20]]))
    if copies: log('  copies d\'objets gérés devenues des ajouts à la main : %d' % copies)
    if copies: iv.sauver()
    log('écrit', regles.EDITIONS)
except Exception:
    log(traceback.format_exc())
open(r'C:\dev\game\tools\independants\journaux\relire_editeur.txt', 'w', encoding='utf8').write('\n'.join(journal))
if os.environ.get('CASA_INDEP_RESTER') != '1': unreal.SystemLibrary.quit_editor()
