# West L.A / Auto Nejma — touche Claude (2026-10-29)

Script : `tools/touche_claude/west_la_complex/build.py` (part du GLB V23 de Codex, supprime/ajoute des volumes),
rendus : `render.py` (même caméra Avant/Après), `compose.py`.
`blender -b -t 4 --python tools/touche_claude/west_la_complex/build.py`

## Écarts relevés (planche vs V23)
- Restaurant : toit plat gris avec blocs crème (acrotères, volumes techniques) ; la planche montre des étages
  supérieurs en briques en gradins, garde-corps vitrés, auvent noir et pavillon vitré sur le toit.
- Une seule enseigne WEST en façade ; la planche en montre aussi une sur la marquise ; éclairage trop terne.
- Showroom : pergola bois + petit auvent rond sur le toit (absents de la planche) ; la planche a un grand
  auvent ovale (« chapeau ») sur un étage vitré en retrait.
- Étoile Mercedes trop basse ; pas de bloc d'angle bleu nuit à droite ; lames bronze foncé (argentées sur la planche).

## Changements
- Restaurant : 3e niveau en briques en retrait (tour gauche plus haute + cheminée, bloc principal avec pilastres),
  couvertines, baies avec cadres noirs/appuis crème, auvent noir avec guirlande d'ampoules, pavillon vitré à droite,
  garde-corps verre en façade du toit, parapets briques ; enseigne « WEST / CAFE & RESTAURANT » lumineuse sur la marquise ;
  néon chaud sous le bandeau noir ; émission enseignes 2,2→4 et ampoules 2,8→4,5 ; texture briques réchauffée/éclaircie.
- Showroom : pergola, auvent rond et ancienne plaque supprimés ; étage vitré fumé en retrait + ossature ;
  grand auvent ovale (rive alu, sous-face blanche, couronne bombée) ; machines remontées sur l'auvent ;
  étoile Mercedes remontée de 2,9 m sur mât chromé ; bloc d'angle bleu nuit (avant-droit + flanc droit) avec
  arête chromée et lettres « Auto Nejma » en relief ; lames passées en aluminium argent clair.
- Parties séparées régénérées avec exactement la même translation que les originales (méthode variants.py).

## Chiffres (triangles / poids)
| fichier | avant | après |
|---|---|---|
| complexe | 136 024 tris / 9,4 Mo | 139 308 tris / 11,0 Mo |
| restaurant seul | 42 472 / 2,9 Mo | 46 764 / 4,5 Mo |
| showroom seul | 93 468 / 6,6 Mo | 92 460 / 6,7 Mo |

## Bounds (m, Blender Z haut ; export glTF Y haut)
- complexe : [-2.54,-2.5,-0.34]→[60.29,37.5,16.41] devient [-2.54,-2.5,-0.34]→[60.29,37.5,19.31] (emprise identique, +2,9 m de haut : étoile).
- restaurant : X/Y identiques ±13.30/±14.93, Z 14.50→18.75 ; showroom : X/Y identiques ±15.78/±20.0, Z 16.75→19.65.
- Origine au sol, orientation et façade avant inchangées. Extensions utilisées (non obligatoires) : emissive_strength, specular.

## Limites
- Le showroom garde son plan en « stade » (deux bouts arrondis) : sur la planche le bout droit est plus carré.
- Les vitrages restent des photos opaques ; végétation et terrasse basse inchangées (déjà correctes).
- Texture briques ré-empaquetée en PNG (d'où +1,5 Mo sur le restaurant).
