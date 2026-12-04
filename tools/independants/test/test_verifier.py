# Test de bout en bout (2026-11-30) : vérification (éditeur). CASA_TEST_PHASE=modifie : les 4 modifications tiennent après
# relecture + réimports ; =retabli : tout est revenu comme avant le test. Écrit journaux/test_verifier_<phase>.txt (OK / ÉCHEC).
import os, sys, json, traceback
os.environ['CASA_ETAPES'] = 'aucune'
sys.path.insert(0, r'C:\dev\game\tools\unreal'); sys.path.insert(0, r'C:\dev\game\tools\independants')
import unreal
PH = os.environ.get('CASA_TEST_PHASE', 'modifie'); J = []
try:
    import import_ville as iv, regles
    iv.faire_niveau(); iv.tout_charger()
    E = json.load(open(r'C:\dev\game\tools\independants\journaux\test_etat.json', encoding='utf8'))
    man = json.load(open(r'C:\dev\game\assets\independants\batiments.json', encoding='utf8')); mb = {b['id']: b for b in man['batiments']}
    par_id = {}; noms = {}
    for a in iv.acteurs.get_all_level_actors():
        noms[a.get_name()] = a
        i = regles.id_de(a) if regles.gere(a) else None
        if i: par_id.setdefault(i, []).append(a)
    def prevu(i):
        m = mb[i]['matrice'] if i in mb else next(r['matrice'] for r in iv.man['reperes'] if regles.id_repere(r['url'], r['matrice']) == i)
        t = iv.transform_unreal(m); r = t.rotation.rotator()
        return dict(loc=[t.translation.x, t.translation.y, t.translation.z], rot=[r.roll, r.pitch, r.yaw], ech=[t.scale3d.x, t.scale3d.y, t.scale3d.z])
    ok = True
    def verif(cond, txt):
        global ok
        ok = ok and cond; J.append(('OK     ' if cond else 'ÉCHEC  ') + txt)
    if PH == 'modifie':
        verif(E['A'] not in par_id, 'A %s supprimé : pas reposé' % E['A'])
        verif(len(par_id.get(E['B'], [])) == 1 and regles.meme_place(regles.decrire_ue(par_id[E['B']][0]), E['B_place']), 'B %s reposé à sa nouvelle place' % E['B'])
        verif(len(par_id.get(E['R'], [])) == 1 and regles.meme_place(regles.decrire_ue(par_id[E['R']][0]), E['R_place']), 'R %s (repère réimporté) à sa nouvelle place' % E['R'])
        z = noms.get(E['ajout']['nom'])
        verif(z is not None and regles.meme_place(regles.decrire_ue(z), E['ajout']['place']) and z.static_mesh_component.static_mesh.get_path_name().split('.')[0] == E['ajout']['asset'], 'ajout du catalogue intact')
    else:
        verif(len(par_id.get(E['A'], [])) == 1 and regles.meme_place(regles.decrire_ue(par_id[E['A']][0]), prevu(E['A'])), 'A revenu à sa place')
        verif(len(par_id.get(E['B'], [])) == 1 and regles.meme_place(regles.decrire_ue(par_id[E['B']][0]), prevu(E['B'])), 'B revenu à sa place')
        verif(len(par_id.get(E['R'], [])) == 1 and regles.meme_place(regles.decrire_ue(par_id[E['R']][0]), prevu(E['R'])), 'R revenu à sa place')
        verif(E['ajout']['nom'] not in noms, 'ajout de test enlevé')
    J.insert(0, 'TEST %s : %s' % (PH, 'RÉUSSI' if ok else 'RATÉ'))
except Exception: J.append(traceback.format_exc())
open(r'C:\dev\game\tools\independants\journaux\test_verifier_%s.txt' % PH, 'w', encoding='utf8').write('\n'.join(J))
unreal.SystemLibrary.quit_editor()
