# (2026-12-02) texture propre au t-shirt (T_Tshirt_Couleur, tools/tissu/retoucher_texture.py : liserés retouchés) :
# import, matériau du t-shirt dupliqué depuis celui de morocco avec cette texture, posé sur la section « tshirt » de
# MoroccoPeau/morocco_peau (le corps garde MI_Casa_PeauJoueur).
import unreal
B = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); MEL = unreal.MaterialEditingLibrary
D = '/Game/Casa/Personnage/MoroccoPeau'
LOG = open(r'C:\dev\game\tools\tissu\unreal_tshirt_texture.log', 'w', encoding='utf8')
def L(*a):
    m = ' '.join(str(x) for x in a); LOG.write(m + '\n'); LOG.flush(); unreal.log('[tshirt] ' + m)
t = unreal.AssetImportTask(); t.filename = r'C:\dev\game\tools\tissu\T_Tshirt_Couleur.png'; t.destination_path = D
t.destination_name = 'T_Tshirt_Couleur'; t.replace_existing = True; t.automated = True; t.save = True
AT.import_asset_tasks([t]); tex = unreal.load_asset(D + '/T_Tshirt_Couleur'); L('texture', tex)
sk = unreal.load_asset(D + '/morocco_peau')
ms = sk.get_editor_property('materials')
i = [k for k, m in enumerate(ms) if 'tshirt' in str(m.get_editor_property('material_slot_name')).lower()][0]
src = ms[i].get_editor_property('material_interface'); L('matériau source', src.get_path_name(), type(src).__name__)
cible = D + '/MI_Casa_Tshirt'
if B.does_asset_exist(cible): B.delete_asset(cible)
if isinstance(src, unreal.MaterialInstanceConstant):
    mi = AT.duplicate_asset('MI_Casa_Tshirt', D, src)
    n = 0
    for p in MEL.get_texture_parameter_names(mi):
        v = MEL.get_material_instance_texture_parameter_value(mi, p)
        L('param', p, v.get_name() if v else None)
        if v and 'diffuse' in v.get_name().lower(): MEL.set_material_instance_texture_parameter_value(mi, p, tex); n += 1
    if n == 0:   # paramètre hérité du parent : on prend le premier paramètre de couleur
        for p in MEL.get_texture_parameter_names(mi):
            if any(k in str(p).lower() for k in ('base', 'color', 'albedo', 'diffuse')): MEL.set_material_instance_texture_parameter_value(mi, p, tex); n += 1; break
    L('paramètres remplacés', n)
else:
    mi = AT.duplicate_asset('MI_Casa_Tshirt', D, src); n = 0
    for e in MEL.get_material_expressions(mi) if hasattr(MEL, 'get_material_expressions') else []:
        if isinstance(e, unreal.MaterialExpressionTextureSample):
            tx = e.get_editor_property('texture')
            if tx and 'diffuse' in tx.get_name().lower(): e.set_editor_property('texture', tex); n += 1
    mi.set_editor_property('used_with_clothing', True); mi.set_editor_property('used_with_skeletal_mesh', True)
    MEL.recompile_material(mi); L('échantillons remplacés', n)
B.save_loaded_asset(mi)
m = ms[i]; m.set_editor_property('material_interface', mi); ms[i] = m
sk.modify(); sk.set_editor_property('materials', ms); B.save_loaded_asset(sk, False)
L('vérif', [x.get_editor_property('material_interface').get_name() for x in unreal.load_asset(D + '/morocco_peau').get_editor_property('materials')])
L('FINI'); LOG.close()
