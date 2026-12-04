# (2026-12-02) refait seulement le tissu Chaos du t-shirt de morocco_peau (sans réimport) : poids réglés dans
# unreal_tissu.py (même appel UCasaOutilsTissu.CreerTissu).
import unreal
B = unreal.EditorAssetLibrary
sk = unreal.load_asset('/Game/Casa/Personnage/MoroccoPeau/morocco_peau')
sec = [i for i, m in enumerate(sk.get_editor_property('materials')) if 'tshirt' in str(m.get_editor_property('material_slot_name')).lower()][0]
r = unreal.CasaOutilsTissu.creer_tissu(sk, sec, None, 4.0, 0.5, 0.3, 14.0)
sk.modify(); B.save_loaded_asset(sk, False)
open(r'C:\dev\game\tools\tissu\tissu_seul.log', 'w', encoding='utf8').write(r + '\n')
unreal.log('[tissu] ' + r)
