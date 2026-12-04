# Liste matériaux + textures des SM_Maison_NN (pourquoi certaines maisons restent vertes / bleutées)
import unreal
from pathlib import Path
out = []
for i in range(1, 51):
    sm = unreal.load_asset('/Game/Casa/VillasCotieresVille/Modeles/SM_Maison_%02d' % i)
    if not sm: out.append('%02d absent' % i); continue
    for s in sm.get_editor_property('static_materials'):
        m = s.material_interface; info = m.get_path_name() if m else 'None'
        if isinstance(m, unreal.MaterialInstanceConstant):
            for p in m.get_editor_property('vector_parameter_values'): info += ' V:%s=%s' % (p.parameter_info.name, p.parameter_value)
            for p in m.get_editor_property('texture_parameter_values'): info += ' T:%s=%s' % (p.parameter_info.name, p.parameter_value.get_path_name() if p.parameter_value else None)
        else:
            try:
                for t in unreal.MaterialEditingLibrary.get_used_textures(m): info += ' tex:' + t.get_path_name().split('.')[-1]
            except Exception as e: info += ' (%s)' % e
        out.append('%02d %s %s' % (i, s.material_slot_name, info))
Path(r'C:\dev\game\tools\villas_reference\maisons_materiaux.txt').write_text('\n'.join(out), encoding='utf8')
