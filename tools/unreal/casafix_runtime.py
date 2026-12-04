# Casa — correctifs content-only charge's au demarrage de UnrealEditor.exe -game.
#
# 1) CAMERA : le DLL de confiance (Smart App Control) contient l'ancien ancrage filtre.
#    La position de l'ancre suit la caisse avec un retard variable -> la distance
#    caméra<->voiture « pompe ». On recopie la position exacte de la caisse sur l'ancre
#    apres le tick C++ (Slate post-tick), avec un lissage du seul cap (yaw).
# 2) PERF : les 1 762 466 haies/buissons de villa gardent leur distance d'origine
#    (600 m) mais ne portent plus d'ombre. Contrairement a instances_ab.bin, le
#    paysage ne change pas : seules les ombres de ces 10 meshes sont coupees.
#
# Aucun C++ recompile, aucun reglage Windows modifie. Le fichier ne fait rien si le
# processus n'est pas lance avec -game (editeur normal intact).
import math
import time
import unreal

_TESTS = []
_DERNIER_LOG = [0.0]
_CAP = [None]
_POSITION = [None]


def _log(*parts):
    unreal.log('[casafix] ' + ' '.join(str(p) for p in parts))


def _cmdline():
    try:
        return unreal.SystemLibrary.get_command_line().lower()
    except Exception:
        return ''


def _monde():
    """Trouve le monde de jeu, y compris en -game (ou get_pie_worlds() est vide)."""
    tentatives = []
    try:
        sous = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        tentatives.append(('UnrealEditorSubsystem.get_editor_world', lambda: sous.get_editor_world()))
    except Exception as e:
        tentatives.append(('UnrealEditorSubsystem absent', lambda: None))
    try:
        tentatives.append(('EditorLevelLibrary.get_editor_world', lambda: unreal.EditorLevelLibrary.get_editor_world()))
    except Exception:
        pass
    try:
        tentatives.append(('EditorLevelLibrary.get_pie_worlds', lambda: (unreal.EditorLevelLibrary.get_pie_worlds() or [None])[0]))
    except Exception:
        pass
    for nom, fn in tentatives:
        try:
            w = fn()
            if w is not None:
                return w, nom
        except Exception:
            continue
    return None, ', '.join(n for n, _ in tentatives)


def _voiture_du_joueur(world):
    """La voiture possedee par le joueur, sinon la premiere voiture present."""
    try:
        cls = unreal.CasaVoiture
    except Exception:
        return None, 'classe CasaVoiture absente'
    try:
        voitures = list(unreal.GameplayStatics.get_all_actors_of_class(world, cls))
    except Exception as e:
        return None, 'get_all_actors_of_class: %s' % e
    if not voitures:
        return None, '0 voiture'
    try:
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        pawn = pc.get_pawn() if pc else None
        for v in voitures:
            if pawn is not None and v.get_path_name() == pawn.get_path_name():
                return v, 'possedee'
    except Exception:
        pass
    for v in voitures:
        try:
            if v.get_controller() is not None:
                return v, 'controller'
        except Exception:
            pass
    return voitures[0], 'premiere (%d)' % len(voitures)


# Noms des 10 meshes de haies/buissons de villa (1 762 466 instances au total).
_HAIES = {
    'SM_I_zl68tu', 'SM_I_12dlaxw', 'SM_I_1ufn21y', 'SM_I_e0vvcx',
    'SM_I_xqqgpl', 'SM_I_1fnay6h', 'SM_I_1sfi4db',
    'SM_I_p35p2y', 'SM_I_enly3b', 'SM_I_2o03zn',
}
_OMBRES = [0]


def _couper_ombres_haies(world):
    """Desactive CastShadow sur les HISM des haies/buissons, sans toucher au fichier CASI."""
    try:
        cls = unreal.CasaInstances
        instances = list(unreal.GameplayStatics.get_all_actors_of_class(world, cls))
    except Exception as e:
        return 'classe CasaInstances: %s' % e
    if not instances:
        return '0 CasaInstances'
    touches = 0
    for acteur in instances:
        try:
            composants = list(acteur.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent))
        except Exception as e:
            return 'get_components_by_class: %s' % e
        for c in composants:
            try:
                mesh = c.get_editor_property('static_mesh')
                nom = mesh.get_name() if mesh else ''
                if nom in _HAIES and c.get_editor_property('cast_shadow'):
                    c.set_cast_shadow(False)
                    touches += 1
            except Exception:
                continue
    _OMBRES[0] = touches
    return '%d HISM / %d acteurs' % (touches, len(instances))


def _tick(delta_time):
    if not _TESTS or not _TESTS[0]:
        return
    maintenant = time.time()
    world = _TESTS[1]
    if world is None:
        world, origine = _monde()
        _TESTS[1] = world
        _log('monde:', origine)

    # Ombres : reapplique au debut (les composants peuvent naitre apres le Python).
    if maintenant - _DERNIER_LOG[0] > 2.0:
        _DERNIER_LOG[0] = maintenant
        etat = _couper_ombres_haies(world)
        if _TESTS[2] is None:
            v, origine = _voiture_du_joueur(world)
            _TESTS[2] = v
            _log('voiture:', origine, v.get_name() if v else 'AUCUNE')
        if _TESTS[2] is not None:
            v = _TESTS[2]
            try:
                p = v.get_actor_location()
                cam = v.get_editor_property('camera')
                pc = cam.get_component_location() if cam else p
                d = math.sqrt((pc.x - p.x) ** 2 + (pc.y - p.y) ** 2 + (pc.z - p.z) ** 2)
                _log('voiture trouvee, dist caisse-cam = %.1f cm, ombres haies = %s' % (d, etat))
            except Exception as e:
                _log('diagnostic: %s' % e)

    v = _TESTS[2]
    if v is None:
        return
    try:
        ancre = v.get_editor_property('ancre_camera')
        if ancre is None:
            return
        position = v.get_actor_location()
        cap_caisse = v.get_actor_rotation().yaw
        cap_vue = _CAP[0]
        if cap_vue is None or _POSITION[0] is None or math.dist(
                (position.x, position.y, position.z), _POSITION[0]) > 3000.0:
            cap_vue = cap_caisse
        else:
            ecart = (cap_caisse - cap_vue + 180.0) % 360.0 - 180.0
            cap_vue += ecart * (1.0 - math.exp(-3.0 * max(delta_time, 0.0)))
            # comme le C++ corrige : jamais plus de 60 degres d'ecart avec la caisse
            recent = (cap_vue - cap_caisse + 180.0) % 360.0 - 180.0
            cap_vue = cap_caisse + max(-60.0, min(60.0, recent))
        _CAP[0] = cap_vue
        _POSITION[0] = (position.x, position.y, position.z)
        ancre.set_world_location(unreal.Vector(position.x, position.y, position.z))
        ancre.set_world_rotation(unreal.Rotator(0.0, cap_vue, 0.0))
    except Exception as e:
        if maintenant - _DERNIER_LOG[0] > 1.9:
            _log('erreur ancrage: %s' % e)


if '-game' in _cmdline():
    try:
        _TESTS.append(True)
        _TESTS.append(None)
        _TESTS.append(None)
        unreal.register_slate_post_tick_callback(_tick)
        _log('actif (-game) — ancrage rigide + ombres haies coupees')
    except Exception as e:
        unreal.log_error('[casafix] echec enregistrement callback: %s' % e)
else:
    _log('inactif (editeur normal)')
