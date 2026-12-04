# (2026-11-21, tutoriel Unreal University « 5 Ways To Optimise Your Game In Unreal Engine », point 1)
# Réduit le « Maximum Texture Size » (UTexture.MaxTextureSize) de NEUF textures jamais vues de près.
# Politique conservatrice décidée avec l'utilisateur : routes, façades, véhicules et personnages INTACTS.
# Cible uniquement : ciel, bruits, imperfections de surface, atlas de débris, barrière de chantier.
# NE PAS relancer lumiere.py : ce script ne touche ni à la LUT ni aux matériaux d'éclairage.
# Invocation :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/unreal/optimiser_textures.py
# Puis recuisson complète via construire_windows.ps1 (le pak doit être régénéré).
import unreal

BIBLIO = unreal.EditorAssetLibrary

# chemin /Game/, plafond en pixels (puissance de deux)
CIBLES = [
    ('/Game/Levels/LevelPrototyping/Textures/T_sky_01_8k',                       4096),
    ('/Game/Textures/Noise/T_Noises_Clouds_4k_',                                 2048),
    ('/Game/Textures/Noise/T_Noises_Grunge_4k_',                                 2048),
    ('/Game/Textures/SurfaceFeature/T_Imperfection_vdepdipc_8K',                 2048),
    ('/Game/Megascans/Atlases/Debris_Manmade_00/shmpulh_8K_Albedo',              2048),
    ('/Game/Megascans/Atlases/Debris_Manmade_00/shmpulh_8K_Opacity',             2048),
    ('/Game/Megascans/3D_Assets/Concrete_Barrier_06/Albedo_8K_tlisbicfa',        4096),
    ('/Game/Megascans/3D_Assets/Concrete_Barrier_06/Normal_8K_LOD0_tlisbicfa',   4096),
    ('/Game/Megascans/3D_Assets/Concrete_Barrier_06/Roughness_8K_tlisbicfa',     2048),
]

modifies = 0
introuvables = []
for chemin, plafond in CIBLES:
    tex = BIBLIO.load_asset(chemin)
    if tex is None:
        introuvables.append(chemin)
        print('[opt-tex] INTROUVABLE', chemin)
        continue
    avant = tex.get_editor_property('max_texture_size')
    if avant != plafond:
        try:
            tex.set_editor_property('max_texture_size', plafond)
            BIBLIO.save_loaded_asset(tex)
            print('[opt-tex] %s : %s -> %s' % (chemin, avant, tex.get_editor_property('max_texture_size')))
            modifies += 1
        except Exception as exc:
            print('[opt-tex] ECHEC', chemin, exc)
    else:
        print('[opt-tex] deja conforme', chemin, plafond)

print('[opt-tex] terminé : %d modification(s), %d introuvable(s)' % (modifies, len(introuvables)))
for c in introuvables:
    print('[opt-tex] manquant:', c)

unreal.SystemLibrary.quit_editor()
