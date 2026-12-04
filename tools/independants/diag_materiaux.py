# Diagnostic (2026-11-30) : matériaux d'un bâtiment issu d'un bloc comparés à ceux du bloc d'origine.
import unreal
out = []
def decrire(chemin):
    sm = unreal.load_asset(chemin)
    if not sm: out.append('ABSENT ' + chemin); return
    out.append(chemin)
    for s in sm.get_editor_property('static_materials'):
        mi = s.get_editor_property('material_interface')
        d = ''
        if mi:
            d = mi.get_path_name()
            try:
                bp = mi.get_editor_property('base_property_overrides')
                d += ' blend=%s' % mi.get_blend_mode()
            except Exception as e: pass
            try:
                tx = [(p.parameter_info.name, p.parameter_value.get_name() if p.parameter_value else None) for p in mi.get_editor_property('texture_parameter_values')]
                d += ' tex=%s' % tx
            except Exception as e: d += ' (%s)' % e
            try: d += ' parent=%s' % mi.get_editor_property('parent').get_name()
            except Exception: pass
        out.append('   %s -> %s' % (s.get_editor_property('material_slot_name'), d))
decrire('/Game/Casa/Batiments/tile__1__1/BAT_tile__1__1_0060')
decrire('/Game/Casa/Reperes/SM_centre_buildings_parts_centre_buildings_4')
open(r'C:\dev\game\tools\independants\journaux\diag_materiaux.txt', 'w', encoding='utf8').write('\n'.join(out))
