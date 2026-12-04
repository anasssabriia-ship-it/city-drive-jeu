# Correctif camera sans recompiler le DLL (Smart App Control bloque tout nouveau binaire).
# Le DLL de confiance charge contient l'ancien filtre d'ancrage : AncreCamera suit la
# caisse avec un retard variable (jusqu'a 24 cm), ce qui fait « pomper » la distance
# caméra<->voiture. Ce script rejoint l'éditeur (binaire signé/autorisé), attend le PIE,
# puis recopie rigidement la position de la caisse dans AncreCamera à chaque frame,
# après le Tick C++ (Slate post-tick). Seul le yaw est transmis : pas de tangage/roulis.
import time
import unreal

_DEBUT = time.time()
_VOITURE = [None]
_COMPTEUR = [0]


def _trouver_voiture():
    try:
        mondes = unreal.EditorLevelLibrary.get_pie_worlds()
    except Exception:
        mondes = []
    for monde in mondes:
        try:
            voitures = unreal.GameplayStatics.get_all_actors_of_class(monde, unreal.CasaVoiture)
        except Exception:
            continue
        if voitures:
            return voitures[0]
    return None


def _tick(delta_time):
    if _VOITURE[0] is None:
        v = _trouver_voiture()
        if v is not None:
            _VOITURE[0] = v
            unreal.log('[camfix] voiture trouvee : %s' % v.get_name())
        return

    v = _VOITURE[0]
    try:
        ancre = v.get_editor_property('ancre_camera')
        bras = v.get_editor_property('bras')
        position = v.get_actor_location()
        rotation = v.get_actor_rotation()
        ancre.set_world_location(unreal.Vector(position.x, position.y, position.z))
        ancre.set_world_rotation(unreal.Rotator(0.0, rotation.yaw, 0.0))
        # Diagnostic ponctuel : la distance caisse<->caméra doit rester constante.
        _COMPTEUR[0] += 1
        if _COMPTEUR[0] % 40 == 0 and bras is not None:
            cam = v.get_editor_property('camera')
            if cam is not None:
                pc = cam.get_component_location()
                d = ((pc.x - position.x) ** 2 + (pc.y - position.y) ** 2 + (pc.z - position.z) ** 2) ** 0.5
                unreal.log('[camfix] dist caisse-cam = %.2f cm, bras = %.1f' % (d, bras.target_arm_length))
    except Exception as e:
        unreal.log_error('[camfix] erreur : %s' % e)


unreal.register_slate_post_tick_callback(_tick)
unreal.log('[camfix] callback enregistree (attente du PIE)')
