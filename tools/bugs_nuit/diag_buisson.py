# Bugs nuit (2026-12-01) : cherche le buisson rendu en masse noire (captures casa_050/051 de l'étude Sleeping Dogs),
# au sud du boulevard près du départ. Liste les composants maillés autour du départ, avec leurs matériaux.
#   UnrealEditor.exe C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/bugs_nuit/diag_buisson.py" -unattended -nosplash
import os, sys, json, math, traceback
sys.path.insert(0, r'C:\dev\game\tools\unreal')
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
import unreal
SORTIE = r'C:\dev\game\tools\bugs_nuit\diag_buisson.json'
CENTRES = [(-3750, -8800), (-3750, -1000), (-3750, -5000)]
RAYON = 9000.0
out = {'composants': [], 'departs': []}
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    def infos_mat(m):
        if not m: return None
        d = {'chemin': m.get_path_name(), 'classe': m.get_class().get_name()}
        try:
            base = m.get_base_material()
            d['base'] = base.get_path_name()
            d['blend'] = str(base.get_editor_property('blend_mode')); d['shading'] = str(base.get_editor_property('shading_model'))
            d['two_sided'] = bool(base.get_editor_property('two_sided'))
        except Exception as e: d['err'] = str(e)
        if isinstance(m, unreal.MaterialInstance):
            try:
                bp = m.get_editor_property('base_property_overrides')
                d['ov_blend'] = (bool(bp.get_editor_property('override_blend_mode')), str(bp.get_editor_property('blend_mode')))
                d['ov_two_sided'] = (bool(bp.get_editor_property('override_two_sided')), bool(bp.get_editor_property('two_sided')))
            except Exception as e: d['err2'] = str(e)
            try:
                d['scal'] = {str(p.parameter_info.name): p.parameter_value for p in m.get_editor_property('scalar_parameter_values')}
                d['vect'] = {str(p.parameter_info.name): [round(p.parameter_value.r, 3), round(p.parameter_value.g, 3), round(p.parameter_value.b, 3)] for p in m.get_editor_property('vector_parameter_values')}
                d['tex'] = {str(p.parameter_info.name): (p.parameter_value.get_path_name() if p.parameter_value else None) for p in m.get_editor_property('texture_parameter_values')}
            except Exception as e: d['err3'] = str(e)
        return d
    out['lampes'] = {}
    for nom in ('SM_I_kcidwh', 'SM_I_khuhio', 'SM_I_ofsi2o'):
        sm = unreal.load_asset('/Game/Casa/Modeles/' + nom)
        if sm:
            bb = sm.get_bounding_box()
            out['lampes'][nom] = {'min': [bb.min.x, bb.min.y, bb.min.z], 'max': [bb.max.x, bb.max.y, bb.max.z],
                                  'mats': [infos_mat(sm.get_material(i)) for i in range(len(sm.static_materials))],
                                  'nanite': bool(sm.get_editor_property('nanite_settings').enabled)}
    for a in iv.acteurs.get_all_level_actors():
        if isinstance(a, unreal.PlayerStart):
            l = a.get_actor_location(); out['departs'].append([l.x, l.y, l.z])
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            try:
                o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
            except Exception as ex:
                out.setdefault('erreurs_bornes', []).append(str(ex)); continue
            if min(math.hypot(o.x - cx, o.y - cy) - math.hypot(e.x, e.y) for cx, cy in CENTRES) > RAYON: continue
            sm = c.static_mesh
            mats = []
            try:
                for i in range(c.get_num_materials()): mats.append(infos_mat(c.get_material(i)))
            except Exception as ex: mats.append({'err': str(ex)})
            n = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1
            out['composants'].append({'acteur': a.get_actor_label(), 'classe': a.get_class().get_name(), 'comp': c.get_name(),
                'mesh': sm.get_path_name() if sm else None, 'o': [round(o.x), round(o.y), round(o.z)], 'e': [round(e.x), round(e.y), round(e.z)],
                'n': n, 'cache': bool(c.get_editor_property('hidden_in_game')), 'visible': bool(c.is_visible()), 'mats': mats})
except Exception:
    out['erreur'] = traceback.format_exc()
json.dump(out, open(SORTIE, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
unreal.SystemLibrary.quit_editor()
