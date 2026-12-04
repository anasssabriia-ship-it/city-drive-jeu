# Unreal (éditeur, pas commandlet : il faut poser un acteur) — 2026-11-14 :
#   - réimporte au même chemin le mur méditerranéen et la clôture de l'hôtel (tools/hotel_cloture : fleurs partout,
#     collé à l'hôtel ; clôture 2,5 m, végétation 6 m) : les acteurs du niveau gardent leur maillage ;
#   - importe le mur blanc à gradins (tools/mur_foret) et le pose une fois (étiquette SM_mur_foret_mur_blanc).
#   "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/mur_foret/import_unreal.py"
import os, sys, json, traceback
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
journal = []
def log(*a): journal.append(' '.join(str(x) for x in a)); unreal.log('[mur_foret] ' + journal[-1])
try:
    import import_ville as iv
    iv.REFAIRE = True     # (après l'import du module : sinon il efface les acteurs « casa »)
    iv.faire_niveau()
    # (liste : variable CASA_IMPORT_URLS, séparées par des virgules ; sinon les murs de Val d'Anfa) — 2026-11-14 : aussi le mur
    # végétalisé (tools/mur_vegetalise) et les escaliers de la corniche (tools/corniche_escaliers), posés une fois
    URLS = os.environ.get('CASA_IMPORT_URLS', 'assets/hotel_cloture/mur.glb,assets/hotel_cloture/cloture.glb,assets/mur_foret/mur_blanc.glb').split(',')
    def collision_exacte(sm):                            # (2026-11-15) sinon Unreal garde la collision par défaut (boîtes
        bs = sm.get_editor_property('body_setup')        # simplifiées) : murs invisibles en jeu ; cf. tools/unreal/collision_ville.py
        ns = sm.get_editor_property('nanite_settings')     # Nanite : la collision vient du repli, à garder complet
        if ns.enabled: ns.fallback_relative_error = 0.0; ns.fallback_percent_triangles = 1.0; sm.set_editor_property('nanite_settings', ns)
        if any(k in sm.get_name() for k in ('mur_vegetalise', 'hotel_cloture', 'grillage_foret', 'go_slow_mur', 'mur_foret', 'corniche_escaliers', 'marquages', 'parking_megarama')):   # (2026-11-23 : parking : Nanite réduisait piliers et grille du portail en pointes)
            ns.enabled = False; sm.set_editor_property('nanite_settings', ns)   # (2026-11-16 : longs murs : Nanite les affichait grossiers)
        if bs:
            bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            sm.set_editor_property('body_setup', bs); unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
    # (2026-11-26) empreintes (tools/mur_foret/empreintes.py : .glb + positions) : un modèle identique au dernier import
    # réussi, aux mêmes positions, est laissé tel quel (ni réimport ni repose). CASA_IMPORT_FORCER=1 pour tout refaire.
    # Écrites seulement après sauver().
    sys.path.insert(0, r'C:\dev\game\tools\mur_foret')
    import empreintes as emp
    empreintes = emp.charger(); nouvelles = {}
    FORCER = os.environ.get('CASA_IMPORT_FORCER') == '1'
    def deja_importe(url, chemin, dossier, nom):
        h = emp.calculer(url, iv.man)
        if h is None: return None
        nouvelles[url] = h
        if FORCER or empreintes.get(url) != h or not unreal.EditorAssetLibrary.does_asset_exist(dossier + '/' + nom): return None
        log(nom, 'inchangé (fichier et positions), laissé tel quel')
        return True
    # (2026-11-26) deux temps : 1) tous les imports, la ville NON chargée (avec les 2492 acteurs World Partition en mémoire,
    # chaque suppression d'asset parcourait toutes les références : ~100 s par modèle au lieu de ~25 s) ; 2) un seul
    # tout_charger(), puis les acteurs de chaque modèle sont remplacés par des neufs.
    a_poser = []                                         # (nom, sm, dossier, [transforms])
    TOUJOURS_POSER = ('ilots_ville/', 'bordures_mr/', 'grand_chantier/', 'morocco_mall/', 'corniche_ouest/', 'mur_blanc', 'mur_vegetalise', 'corniche_escaliers', 'haies', 'pont_maison', 'grillage_foret', 'hotel_cloture/', 'go_slow/mur_vegetal', 'marquages_lisses', 'marquages_arrondis', 'marquages_gemini/', 'complexe_balneaire/', 'promenade_hassan2/', 'el_hank/', 'anfa_cote/', 'anfa_routes/', 'presque_gratuit/', 'el_hank_mur/', 'bordures_larges/', 'moulay_youssef/', 'retouches_20261123/', 'assets/cabestan_strip.glb', 'parking_megarama/parking.glb', 'ain_diab_lignes/', 'bordures_jaunes/')   # (2026-11-28 : + marquages_gemini/) (2026-11-27 : + bordures jaunes) (2026-11-21 : + marquage/plateaux de la promenade Hassan II)
    for url in URLS:
        if url.startswith('tuiles/'):                    # (2026-11-14) tuile de la carte modifiée : réimport au même chemin
            nom = 'SM_' + iv.nom_asset(os.path.basename(url)[:-4])
            sm = deja_importe(url, os.path.join(iv.EXPORT, url), iv.RACINE + '/Tuiles', nom)
            if sm is True: continue
            if not sm:
                sm = iv.importer_glb(os.path.join(iv.EXPORT, url), iv.RACINE + '/Tuiles', nom, nanite=iv.NANITE_TUILES)
                if sm: iv.appliquer_table(sm); collision_exacte(sm)
                else: nouvelles.pop(url, None)
            if sm:                                       # (2026-11-15) les acteurs de la tuile restaient sans maillage : sol absent en jeu
                t_ = next(t for t in iv.man['tuiles'] if t['fichier'] == url)
                a_poser.append((nom, sm, 'Tuiles', [('tuile:' + url, iv.transform_unreal(origine=t_['origine']))]))
            log(nom, 'tuile réimportée' if sm else 'RATÉ'); continue
        nom = 'SM_' + iv.nom_asset(url.replace('assets/', '').replace('.glb', '').replace('/', '_'))
        sm = deja_importe(url, os.path.join(iv.JEU, url), iv.RACINE + '/Reperes', nom)
        if sm is True: continue
        if not sm:
            dossier_mat = iv.RACINE + '/Reperes/_import/' + nom      # (sinon Interchange garde les anciens matériaux du même nom)
            if unreal.EditorAssetLibrary.does_directory_exist(dossier_mat): unreal.EditorAssetLibrary.delete_directory(dossier_mat)
            sm = iv.importer_glb(os.path.join(iv.JEU, url), iv.RACINE + '/Reperes', nom, avec_materiaux=True, nanite=iv.NANITE)
            if sm: collision_exacte(sm)
            else: nouvelles.pop(url, None)
            log(nom, 'importé' if sm else 'RATÉ', sm.get_bounding_box() if sm else '')
        if not sm: continue
        mats_man = [r['matrice'] for r in iv.man['reperes'] if r['url'] == url]
        if mats_man:                                     # (2026-11-24) repère du manifeste (megarama, rond-point...) : reposé à ses matrices
            a_poser.append((nom, sm, 'Reperes', [(iv.regles.id_repere(url, m16), iv.transform_unreal(m16)) for m16 in mats_man]))
        elif any(k in url for k in TOUJOURS_POSER):      # (2026-11-14) la réimportation laissait les acteurs sans maillage (et les
            _I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]                                              # rebrancher ne tenait pas) : acteurs neufs
            a_poser.append((nom, sm, 'Reperes', [(iv.regles.id_repere(url, _I), iv.transform_unreal(_I))]))
    if a_poser:
        iv.tout_charger()
        par_nom = {}
        for a in iv.acteurs.get_all_level_actors(): par_nom.setdefault(a.get_actor_label(), []).append(a)
        for nom, sm, dossier, transforms in a_poser:
            # (2026-11-30) seuls les acteurs gérés (étiquette casa) sont remplacés, et editions.json est respecté :
            # supprimé à la main = pas reposé, déplacé = reposé à sa nouvelle place (règle : import_ville.reposer)
            n, sautes = iv.reposer(nom, sm, dossier, transforms, par_nom)
            log('repère reposé' if dossier == 'Reperes' else 'tuile reposée', nom, n, '(supprimés à la main : %d)' % sautes if sautes else '')
    # (2026-11-14) acteurs à supprimer (les arbres repères posés par l'utilisateur) : CASA_SUPPRIMER = étiquettes, virgules
    sup = [x for x in os.environ.get('CASA_SUPPRIMER', '').split(',') if x]
    if sup:
        iv.tout_charger()
        for a in iv.acteurs.get_all_level_actors():
            if a.get_actor_label() in sup: log('supprimé', a.get_actor_label()); iv.acteurs.destroy_actor(a)
    iv.sauver(); log('sauvé')
    try:
        empreintes = emp.charger(); empreintes.update(nouvelles)
        json.dump(empreintes, open(emp.FICHIER, 'w', encoding='utf8'), indent=0, sort_keys=True)
    except Exception: log('empreintes non écrites', traceback.format_exc())
except Exception:
    log(traceback.format_exc())
open(r'C:\dev\game\tools\mur_foret\import_unreal.txt', 'w', encoding='utf8').write('\n'.join(journal))
unreal.SystemLibrary.quit_editor()
# (ensuite : tools/unreal/nanite_transparents.py en commandlet — les feuilles de l'Ixora et le grillage sont translucides,
#  Nanite ne les dessine pas)
