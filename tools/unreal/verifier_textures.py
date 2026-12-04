# Vérification indistincte des plafonds de textures après optimiser_textures.py.
import unreal

SORTIE = r'C:\dev\game\resultats_opencode\verif_textures_20261121.txt'
CIBLES = [
    '/Game/Levels/LevelPrototyping/Textures/T_sky_01_8k',
    '/Game/Textures/Noise/T_Noises_Clouds_4k_',
    '/Game/Textures/Noise/T_Noises_Grunge_4k_',
    '/Game/Textures/SurfaceFeature/T_Imperfection_vdepdipc_8K',
    '/Game/Megascans/Atlases/Debris_Manmade_00/shmpulh_8K_Albedo',
    '/Game/Megascans/Atlases/Debris_Manmade_00/shmpulh_8K_Opacity',
    '/Game/Megascans/3D_Assets/Concrete_Barrier_06/Albedo_8K_tlisbicfa',
    '/Game/Megascans/3D_Assets/Concrete_Barrier_06/Normal_8K_LOD0_tlisbicfa',
    '/Game/Megascans/3D_Assets/Concrete_Barrier_06/Roughness_8K_tlisbicfa',
]
lignes = []
for chemin in CIBLES:
    t = unreal.EditorAssetLibrary.load_asset(chemin)
    if t is None:
        lignes.append('%s: INTROUVABLE' % chemin)
        continue
    try:
        val = t.get_editor_property('max_texture_size')
    except Exception as exc:
        val = 'ERREUR ' + str(exc)
    lignes.append('%s: max=%s' % (chemin, val))
with open(SORTIE, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lignes) + '\n')
unreal.SystemLibrary.quit_editor()
