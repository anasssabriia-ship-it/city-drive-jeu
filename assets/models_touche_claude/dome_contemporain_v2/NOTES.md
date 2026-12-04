# dome_contemporain_v2 — touche Claude (2026-10-29)

Source : `assets/all_new_models_v23/dome_contemporain_v2/dome_contemporain_v2_3d_v2.glb` (V23 Codex), conservé tel quel ;
géométrie ajoutée par `tools/touche_claude/dome_contemporain_v2/build.py` (rendus : `render.py`, planche : `compare.py`).

## Écarts relevés (référence vs V23)
- Voûte : nervures quasi plates (relief 0,12 m), la voûte se lisait comme un tube lisse ; la référence montre des arcs marqués et clairs.
- Pignons : tympan blanc uni, arête de voûte mince ; la référence a une rive épaisse, un bandeau d'arc et un calepinage horizontal de panneaux.
- Soubassement : pans plats, pas de corniche à la naissance de la voûte ni de rythme de piles blanches.

## Changements
- 15 nervures en relief (caisson 0,70 × 0,47 m, vert patiné) + couvre-joint alu clair, alignées sur les portiques existants (tous les 7 m), profil = demi-ellipse mesurée (a = 22 m, b = 12,4 m, naissance z = 5,8 m).
- Rive épaisse verte (1,15 m radial, 1 m de débord) + bandeau ivoire d'arc sur les deux pignons.
- Tympans : joints horizontaux tous les 1,55 m et joints verticaux tous les 4 m (alignés sur les baies) ; corniche ivoire au-dessus des vitrages.
- Longs pans : corniche ivoire continue à la naissance de la voûte ; 30 pilastres blancs (tous les 7 m) + 4 piles d'angle.
- Rien de supprimé ; textures/matériaux d'origine inchangés (2 matériaux ajoutés : nervures, joints de pignon).

## Chiffres
- Triangles : 122 760 → 146 080 ; poids : 7,2 Mo → 8,2 Mo.
- Bounds (import Blender, Z haut) identiques : X −30,5…30,5, Y −64…64, sol z = 0, faîtage 18,2 m (nervures 18,7 m). Même origine, orientation et façade avant (−Y Blender / +Z glTF).

## Limites
- La référence montre les oculus plus gros et la verrière d'entrée plus haute/en saillie : non modifiés.
- Les nervures restent régulières (7 m) ; la référence en a un peu plus serrées.
