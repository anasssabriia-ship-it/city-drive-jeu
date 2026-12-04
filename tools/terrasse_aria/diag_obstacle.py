# Diagnostic (éditeur) : qu'est-ce qui bloque le joueur de -CasaTest à x = -34 m (jeu) avant la portière ?
# Liste les acteurs/composants dont la boîte contient les points du trajet départ (-37,5 ; -88) -> voiture (-30,5 ; -90),
# avec maillage, matériaux et collision. Sortie : tools/terrasse_aria/diag_obstacle.txt ; ferme l'éditeur.
import unreal, traceback
L = []
try:
    import sys; sys.path.insert(0, r'C:\dev\game\tools\unreal')
    import os; os.environ['CASA_ETAPES'] = 'aucune'
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    pts = [unreal.Vector(x*100, z*100, 60) for x, z in ((-37.5, -88.0), (-36.0, -88.4), (-34.5, -88.8), (-34.0, -88.8), (-33.0, -89.2), (-31.5, -89.7))]
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    for a in acts:
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            try:
                b = c.get_editor_property('bounds') if False else None
                o, e = a.get_actor_bounds(False)
            except Exception: continue
            touche = [i for i, p in enumerate(pts) if abs(p.x-o.x) <= e.x and abs(p.y-o.y) <= e.y and abs(p.z-o.z) <= e.z + 100]
            if e.x > 60000 or e.y > 60000: continue
            if not touche: continue
            mesh = ''
            if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh: mesh = c.static_mesh.get_path_name()
            mats = []
            try:
                for m in c.get_materials()[:4]:
                    if not m: mats.append(None); continue
                    base = m.get_base_material() if hasattr(m, 'get_base_material') else m
                    mats.append('%s (base %s, blend %s, 2faces %s)' % (m.get_path_name(), base.get_name(), base.get_editor_property('blend_mode'), base.get_editor_property('two_sided')))
            except Exception as ex: mats.append(str(ex))
            if isinstance(c, unreal.StaticMeshComponent) and c.static_mesh:
                sm = c.static_mesh; bs = sm.get_editor_property('body_setup')
                mesh += ' nanite=%s ctf=%s' % (sm.get_editor_property('nanite_settings').enabled, bs.get_editor_property('collision_trace_flag') if bs else None)
            L.append('%s | %s | %s | %s | coll=%s | pts=%s | bornes o=%s e=%s | mats=%s' % (a.get_actor_label(), a.get_class().get_name(), c.get_name(), mesh,
                     c.get_collision_enabled(), touche, [round(v) for v in (o.x, o.y, o.z)], [round(v) for v in (e.x, e.y, e.z)], mats))
            break
except Exception:
    L.append(traceback.format_exc())
open(r'C:\dev\game\tools\terrasse_aria\diag_obstacle.txt', 'w', encoding='utf8').write('\n'.join(L))
unreal.SystemLibrary.quit_editor()
