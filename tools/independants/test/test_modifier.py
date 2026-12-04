# Test de bout en bout (2026-11-30), étape 1 (éditeur) : imite l'utilisateur. Supprime un bâtiment (A), en déplace un autre
# (B : +15 m, tourné de 30°), déplace un immeuble posé en repère (R : +5 m), glisse un immeuble du catalogue (Z01) à la place
# de A. Écrit tools/independants/journaux/test_etat.json (ce que la vérification attend).
import os, sys, json, traceback
os.environ['CASA_ETAPES'] = 'aucune'
sys.path.insert(0, r'C:\dev\game\tools\unreal'); sys.path.insert(0, r'C:\dev\game\tools\independants')
import unreal
J = []
try:
    import import_ville as iv, regles
    iv.faire_niveau(); iv.tout_charger()
    man = json.load(open(r'C:\dev\game\assets\independants\batiments.json', encoding='utf8'))
    cand = [b for b in man['batiments'] if b['tuile'] == 'tile_-1_-1' and b['hauteur'] > 10 and b['triangles'] > 500]
    A, B = cand[0], cand[1]
    par_id = {}
    for a in iv.acteurs.get_all_level_actors():
        i = regles.id_de(a) if regles.gere(a) else None
        if i: par_id[i] = a
    rs = sorted(i for i in par_id if i.startswith('assets/zerktouni/'))
    R = rs[0]
    iv.acteurs.destroy_actor(par_id[A['id']])
    # (modify() : comme une transaction de l'éditeur ; sans lui, un déplacement par script n'est pas enregistré)
    b = par_id[B['id']]; b.modify(); b.set_actor_location(b.get_actor_location() + unreal.Vector(1500, 0, 0), False, False)
    r0 = b.get_actor_rotation(); b.set_actor_rotation(unreal.Rotator(roll=r0.roll, pitch=r0.pitch, yaw=r0.yaw + 30), False)
    r = par_id[R]; r.modify(); r.set_actor_location(r.get_actor_location() + unreal.Vector(0, 500, 0), False, False)
    sm = unreal.load_asset('/Game/Casa/Catalogue/Z01_angle_cafe')
    pA = iv.transform_unreal(A['matrice']).translation
    z = iv.acteurs.spawn_actor_from_object(sm, pA)            # (comme un glisser-déposer : pas d'étiquette casa)
    etat = dict(A=A['id'], B=B['id'], R=R, R_url=R.split('@')[0], B_place=regles.decrire_ue(b), R_place=regles.decrire_ue(r),
                ajout=dict(nom=z.get_name(), asset='/Game/Casa/Catalogue/Z01_angle_cafe', place=regles.decrire_ue(z)))
    iv.sauver()
    json.dump(etat, open(r'C:\dev\game\tools\independants\journaux\test_etat.json', 'w', encoding='utf8'), indent=1)
    J.append('modifié : ' + json.dumps(etat))
except Exception: J.append(traceback.format_exc())
open(r'C:\dev\game\tools\independants\journaux\test_modifier.txt', 'w', encoding='utf8').write('\n'.join(J))
unreal.SystemLibrary.quit_editor()
