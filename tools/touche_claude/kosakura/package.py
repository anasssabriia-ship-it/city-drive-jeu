"""Package the reimported-model renders, source comparison and honest V3 notes."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageOps,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/kosakura'
info=json.loads((OUT/'model_info.json').read_text());v=json.loads((OUT/'validation.json').read_text())
assert all(v['checks'].values())
assert hashlib.sha256((OUT/info['glb']).read_bytes()).hexdigest()==v['sha256']
for name in ['reference_render','hauteur','face','gauche','droite','arriere','enseigne','entree','bardage']:
 assert (OUT/(name+'.png')).stat().st_mtime>=(OUT/info['glb']).stat().st_mtime,'Stale render: '+name
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
comparison=Image.new('RGB',(2400,590),'#eeede8')
source=Image.open(OUT/'reference.png').convert('RGB').crop((0,0,945,550))
for i,(im,title) in enumerate([(source,'Référence fournie'),(Image.open(OUT/'volumes.png').convert('RGB'),'Volumes gris — V3'),(Image.open(OUT/'reference_render.png').convert('RGB'),'Modèle final — même caméra')]):
 pic=ImageOps.contain(im,(788,480));comparison.paste(pic,(i*800+(800-pic.width)//2,60+(480-pic.height)//2));ImageDraw.Draw(comparison).text((i*800+18,15),title,font=font,fill='#29312e')
ImageDraw.Draw(comparison).text((18,559),'Nouvelle reconstruction V3 / façades V2.3 — dimensions indiquées sur la planche approximatives ; profondeur estimée.',font=small,fill='#34413b')
comparison.save(OUT/'comparaison.jpg',quality=95)

preview=Image.new('RGB',(1800,1130),'#eeede8')
views=[('reference_render.png','PERSPECTIVE AVANT GAUCHE',(0,0,1100,640)),
       ('face.png','FACE',(1104,0,696,318)),('arriere.png','ARRIÈRE',(1104,322,696,318)),
       ('gauche.png','MUR GAUCHE PATINÉ',(0,644,598,440)),('droite.png','BARDAGE À LAMES',(602,644,598,440)),('hauteur.png','TOITURE ET VOLUMES',(1204,644,596,440))]
for name,title,(x,y,w,h) in views:
 im=Image.open(OUT/name).convert('RGB');pic=ImageOps.contain(im,(w-10,h-40));preview.paste(pic,(x+(w-pic.width)//2,y+36+(h-40-pic.height)//2));ImageDraw.Draw(preview).text((x+12,y+8),title,font=small,fill='#29312e')
ImageDraw.Draw(preview).text((15,1100),'KoSakura — rendus du GLB réimporté — sans placement automatique dans la carte',font=small,fill='#34413b')
preview.save(OUT/'apercu.jpg',quality=95)
bounds=v['actual_bounds_blender'];dims=[bounds['max'][i]-bounds['min'][i] for i in range(3)]
notes=f'''# KoSakura — V3 silhouette + façades V2.3

Nouvelle reconstruction par Codex suivant la pipeline retravaillée avec Claude. Source : « Planche architecturale KoSakura multifacette.png ». Aucun ancien modèle n’est remplacé ; la comparaison montre Référence / Gris / Final, avec caméra et éclairage fixes entre gris et final.

## Silhouette et dimensions

La façade approximative de 24 m indiquée sur la planche est interprétée comme l’ensemble du volume blanc (20,8 m) et de l’annexe bois (3,2 m). Le volume blanc mesure 8,50 m de haut. La partie bois, visiblement plus haute, est estimée à 9,30 m, avec un retrait frontal de 1,2 m. La profondeur de 11,7 m et les profondeurs des baies sont estimées.

Dimensions réelles du GLB, trottoir et débords inclus : **{dims[0]:.2f} × {dims[1]:.2f} × {dims[2]:.2f} m**. Bornes sur vrais sommets réimportés (Blender) : `{bounds['min']}` → `{bounds['max']}`. Le bâtiment prend appui à Z=0 ; le trottoir descend à Z=−0,14 m. En GLB, Y est vertical et la façade regarde vers +Z. Le trottoir déborde des 24 m du bâtiment ; il ne faut pas confondre ces deux mesures.

## Éléments du relevé

| Élément | État |
|---|---|
| Volume blanc rectangulaire et annexe bois plus haute | Fait ; profondeur et annexe estimées |
| Six baies hautes de largeurs différentes | Relevées sur la vue de face, percées et vitrées en retrait |
| Quatre vitrines, entrée principale et accès secondaire | Relevés séparés, cadres/meneaux et marches en géométrie |
| Quatre fenêtres hautes arrière grillées | Relevées sur la vue arrière ; barreaux séparés |
| Porte de service et six grilles basses | Percements et fonds séparés ; dimensions estimées |
| Casquette haute, appui filant et couvertines | Fait ; débords estimés |
| Bardage vertical | Lames en géométrie, vrais interstices, retour supérieur habillé et socle continu |
| Deux enseignes noires | Caissons séparés, nom KōSakura en lettres de 0,16 m d’épaisseur |
| Fleurs à huit pétales | Contours courbes en métal, pas de logo plat sur un panneau |
| Restaurant japonais et texte « こさくら » | Lettres en géométrie ; typographie approchée depuis la référence |
| Mur gauche patiné et bande grise basse | Échantillon du mur aveugle de la vue gauche, sans fenêtres projetées |
| Patine de l’angle avant | Éclats localisés simplifiés, positions et formes estimées |
| Éclairage, caméra, interphone et descente d’eau | Petits équipements en géométrie, sans ajout de lumières au jeu |
| Toiture technique | Trois volumes de climatisation, ventilateurs et évents ; disposition interprétée |
| Trottoir arrondi et bornes à bagues claires | Fait ; largeur du trottoir et espacement estimés |

Le premier rendu gris a servi à ajuster l’angle de vue et les équipements de toit. La première passe texturée a conduit à agrandir les lettres, habiller le retour haut visible du bois et assurer le socle sous l’annexe. Les marches utilisent des volumes contigus pour éviter les surfaces superposées.

## Contrôles et fichiers

`{info['glb']}` : **{v['triangles']:,} triangles**, **{v['bytes']/1_000_000:.2f} Mo**, **{v['embedded_images']} images embarquées**, textures ≤ 2048 px, aucune extension obligatoire. `{len(v['checks'])}` contrôles réussis après réimport : ouvertures, murs pleins, quatre grilles arrière, lames et interstices du bois, socle, lettres et logos en géométrie, bornes des sommets et images.

Relevés : `silhouette.json`, `facade_annotations.json`, `reference_annotee.png`. Images : `comparaison.jpg`, `apercu.jpg`, neuf vues et détails, dont `enseigne.png`, `entree.png` et `bardage.png`. Construction : `kosakura_v3.blend`.

Les photos par baie conservent les reflets de palmiers de la référence ; il ne s’agit pas d’arbres réels ajoutés à la scène ni de reflets dynamiques. L’échantillon de patine et les vitrages sont limités par la résolution de la source. Le bois utilise une géométrie détaillée et des variantes de teinte, sans prétendre reconstituer chaque veinure. Les intérieurs, les équipements masqués et les côtes non indiquées restent simplifiés. Aucun score numérique de fidélité n’est annoncé.

La relecture visuelle du comparatif précède le placement dans le jeu. Aucun fichier de scène ni modèle déjà posé n’a été modifié.

## Reproduire

Depuis la racine du dépôt : `bash tools/touche_claude/kosakura/run.sh`. Blender 5 utilise quatre threads, en séquence : préparation et relevé, volumes gris, modèle final, validation du GLB réimporté, rendus et assemblage. Tous les résultats restent dans ce dossier dédié.
'''
(OUT/'NOTES.md').write_text(notes)
(OUT/'README.md').write_text(f'''# KoSakura — V3

[Modèle GLB](kosakura_v3.glb) · [Scène Blender](kosakura_v3.blend) · [Aperçu](apercu.jpg) · [Comparaison](comparaison.jpg)

{v['triangles']:,} triangles · {v['bytes']/1_000_000:.2f} Mo · {len(v['checks'])} contrôles réussis après réimport. Façades relevées, vitrages en retrait, enseignes et fleurs en relief, lames de bois réelles, mur patiné et toiture technique.

Façade complète environ 24 m ; volume blanc 8,50 m, bois plus haut estimé à 9,30 m. Profondeur et détails non cotés estimés. Modèle séparé, pas encore placé dans la carte.

[Notes et limites](NOTES.md) · [Relevé annoté](reference_annotee.png) · [Scripts](../../../tools/touche_claude/kosakura/README.md).
''')
print('PACKAGED',OUT,flush=True)
