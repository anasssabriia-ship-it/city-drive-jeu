# Capture d'écran du niveau de la ville dans l'éditeur Unreal (contrôle des imports), 2026-11-12.
#   CASA_VUE="cx,cz,distance[,hauteur_relative]" (coordonnées du jeu, m) ; CASA_SORTIE=chemin.png ; CASA_HEURE=heure du soleil
# Charge les acteurs World Partition autour, pose une caméra, attend que les shaders et textures soient prêts,
# prend la capture puis ferme l'éditeur (CASA_QUITTER=1).
import json, math, os, time
import unreal

EXPORT = os.environ.get('CASA_EXPORT', r'C:\dev\game\export_unreal')
NIVEAU = os.environ.get('CASA_NIVEAU', '/Game/Maps/Casa')
cx, cz, dist, *reste = [float(v) for v in os.environ.get('CASA_VUE', '35,-477,300').split(',')]
haut = reste[0] if reste else 0.6
SORTIE = os.environ.get('CASA_SORTIE', r'C:\dev\game\comparaisons\unreal_20261112\capture.png')
P = json.load(open(os.path.join(EXPORT, 'etalonnage', 'P_unreal.json')))['P']
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
t0 = time.time()

def log(*a): unreal.log('[casa] %5.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a)))
def ue(x, y, z): return unreal.Vector(*[sum(P[i][k] * v for k, v in enumerate((x, y, z))) for i in range(3)])

les.load_level(NIVEAU)
monde = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
# World Partition : charger les acteurs autour de la vue
try:
    centre = ue(cx, 0, cz); r = max(dist * 3, 600) * 100
    boite = unreal.Box(unreal.Vector(centre.x - r, centre.y - r, -100000), unreal.Vector(centre.x + r, centre.y + r, 200000))
    descs = unreal.WorldPartitionBlueprintLibrary.get_intersecting_actor_descs(boite)
    unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in descs])
    log('acteurs World Partition chargés :', len(descs))
except Exception as e:
    log('(chargement World Partition :', e, ')')
tous = acteurs.get_all_level_actors()
compte = {}
for a in tous:
    k = str(a.get_folder_path()).split('/')[0:2]; k = '/'.join(k)
    compte[k] = compte.get(k, 0) + 1
log('acteurs :', compte)

# CASA_PERSO="anim,temps" : morocco et Manny côte à côte, figés dans une animation (contrôle du retarget)
perso = os.environ.get('CASA_PERSO')
if perso:
    nom_anim, t_anim = perso.split(',')
    for k, (sk, dossier) in enumerate((('/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco', '/Game/Casa/Personnage/Anims/%s_Morocco' % nom_anim),
                                      ('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple', None))):
        a = acteurs.spawn_actor_from_class(unreal.SkeletalMeshActor, ue(cx + (k - 0.5) * 1.6, 0.0, cz), unreal.Rotator(0, 0, 45))
        c = a.get_component_by_class(unreal.SkeletalMeshComponent)
        c.set_skeletal_mesh_asset(unreal.load_asset(sk))
        anim = unreal.load_asset(dossier) if dossier else None
        if anim is None and not dossier:
            for chemin in unreal.EditorAssetLibrary.list_assets('/Game/Characters/Mannequins/Anims', recursive=True):
                if chemin.split('.')[-1] == nom_anim: anim = unreal.load_asset(chemin.split('.')[0]); break
        if anim:
            c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            try: c.set_update_animation_in_editor(True)
            except Exception as e: log('(update in editor :', e, ')')
            c.override_animation_data(anim, True, True, float(t_anim), 1.0)
        log('perso', k, sk.split('/')[-1], anim.get_name() if anim else 'sans animation')
cible = ue(cx, 0.9 if perso else 0, cz)
pos = ue(cx + dist * 0.55, dist * haut, cz + dist * 0.55)
rot = unreal.MathLibrary.find_look_at_rotation(pos, cible)
os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
ues.set_level_viewport_camera_info(pos, rot)
try: unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).set_level_viewport_fov(70) if hasattr(les, 'set_level_viewport_fov') else None
except Exception: pass

etat = {'images': 0, 'demande': False, 'fin': None, 'fait': False}
def tic(dt):
    if etat['fait']: return
    etat['images'] += 1
    n = etat['images']
    if n < 5: ues.set_level_viewport_camera_info(pos, rot)
    if not etat['demande'] and n > 600 and time.time() - t0 > float(os.environ.get('CASA_ATTENTE', '240')):
        etat['demande'] = True; etat['fin'] = n + 150
        nom = SORTIE.replace(os.sep, '/')
        unreal.SystemLibrary.execute_console_command(monde, 'HighResShot 1920x1080 filename="%s"' % nom)
        log('capture demandée ->', nom)
    if etat['fin'] and n > etat['fin']:
        etat['fait'] = True
        unreal.unregister_slate_post_tick_callback(poignee)
        log('capture finie')
        if os.environ.get('CASA_QUITTER') == '1': unreal.SystemLibrary.quit_editor()
poignee = unreal.register_slate_post_tick_callback(tic)
