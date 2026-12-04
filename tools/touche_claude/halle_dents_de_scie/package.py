"""Compose honest Reference | Gray volumes | Final comparisons and delivery notes."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageOps,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[3];KEY='halle_dents_de_scie';OUT=ROOT/'assets/models_touche_claude'/KEY
info=json.loads((OUT/'model_info.json').read_text());validation=json.loads((OUT/'validation.json').read_text())
assert all(validation['checks'].values())
assert hashlib.sha256((OUT/info['glb']).read_bytes()).hexdigest()==validation['sha256']
for name in ['reference_render','hauteur','cote','face','arriere','fenetres','porte']:
 assert (OUT/(name+'.png')).stat().st_mtime >= (OUT/info['glb']).stat().st_mtime, 'Stale render: '+name
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19)
sheet=Image.new('RGB',(2400,460),'#efeeea')
images=[Image.open(OUT/'reference.png').convert('RGB').crop((0,0,1448,465)),Image.open(OUT/'volumes.png').convert('RGB'),Image.open(OUT/'reference_render.png').convert('RGB')]
for i,(im,title) in enumerate(zip(images,['Référence fournie','Volumes gris — contrôle V3','Modèle final — même caméra'])):
 tile=ImageOps.contain(im,(790,375));sheet.paste(tile,(i*800+(800-tile.width)//2,55+(375-tile.height)//2))
 ImageDraw.Draw(sheet).text((i*800+18,15),title,font=font,fill='#26302f')
ImageDraw.Draw(sheet).text((18,435),'Nouveau modèle : aucun « avant Codex » préexistant. Dimensions et profondeur estimées.',font=small,fill='#34413b')
sheet.save(OUT/'comparaison.jpg',quality=95)

preview=Image.new('RGB',(2100,1640),'#eeeeea')
views=[('reference_render.png','Perspective principale',(0,0,2100,650)),('hauteur.png','Vue en hauteur',(0,654,1048,545)),('arriere.png','Arrière estimé',(1052,654,1048,545)),('cote.png','Élévation latérale',(0,1203,1400,390)),('face.png','Face avant',(1404,1203,696,390))]
for name,title,(x,y,w,h) in views:
 im=Image.open(OUT/name).convert('RGB');tile=ImageOps.contain(im,(w-12,h-46))
 preview.paste(tile,(x+(w-tile.width)//2,y+40+(h-44-tile.height)//2));ImageDraw.Draw(preview).text((x+16,y+9),title,font=font,fill='#26302f')
ImageDraw.Draw(preview).text((16,1611),'Rendus du GLB réimporté — pipeline V3 silhouette + façades V2.3',font=small,fill='#34413b')
preview.save(OUT/'apercu.jpg',quality=95)

bounds=validation['actual_bounds_blender'];dims=[bounds['max'][i]-bounds['min'][i] for i in range(3)]
notes=f'''# Halle à toiture en dents de scie — V3

Nouvelle reconstruction par Codex avec la méthode V3 « silhouette d’abord » issue des reprises Claude, complétée par les façades V2.3. Il n’existait pas de modèle antérieur pour ce bâtiment ; le comparatif montre donc la référence, les volumes gris et le modèle final. Aucune intégration dans la carte n’a été effectuée.

## Lecture et corrections

Les éléments déterminants de la référence sont les neuf plis du toit, le profil descendant de l’avant-corps, la cheminée étroite, l’encadrement connecté du bandeau vitré, la frise latérale grise, le soubassement et la porte double à fentes. Le premier rendu gris donnait trop de place à l’avant-corps ; la caméra a été corrigée, puis les sous-faces et angles ont été fermés. Le pilastre voisin de la porte a été ajusté au jambage pour éviter de traverser l’ouverture. Les murs se rejoignent bord à bord aux angles pour supprimer les faces coplanaires et leurs traits sombres.

## Éléments du relevé de silhouette

| Élément | État |
|---|---|
| Plan rectangulaire et avant-corps en saillie | Fait ; largeur et profondeur estimées |
| Profil de l’avant-corps descendant vers la première noue | Fait ; hauteur arrière et profondeur estimées |
| Neuf dents de toiture réellement plissées | Fait ; neuf crêtes et neuf versants testés par rayons |
| Débords de couverture et rives épaisses | Fait ; profondeur estimée |
| Bandeau gris et tympans triangulaires métalliques | Fait, joints et relief séparés |
| Bandeau avant de sept vitres visibles, groupes 2+2+2+1 | Relevé sur la référence, sept textures locales et vrais percements |
| Encadrement avant continu et vitrage en retrait | Fait ; profondeur estimée |
| Cheminée haute et étroite | Fait ; hauteur et section estimées |
| Pilastres, soubassement, porte métallique et poignées | Fait ; position longitudinale de la porte estimée |
| Fentes verticales des deux vantaux | Vrais trous et vitrages séparés, vérifiés |
| Petits objets gris sur les rives | Capots génériques simplifiés ; nature incertaine sur l’image |
| Arrière et face latérale masquée | Estimés et plus simples |

La dernière vue arrière de la planche suggère un pignon court à deux versants, contradictoire avec le toit plissé transversal continu des vues principale, latérale et aérienne. Cette variante de pignon n’a pas été reproduite : le schéma cohérent des neuf plis a été privilégié.

## Dimensions et origine

Dimensions de travail : corps de 16,4 × 63,7 m, avant-corps profond de 7 m, neuf travées de 6,3 m, noues à 7,05 m, crêtes à 9,65 m, cheminée à 12,4 m. Aucune cote n’était fournie.

Emprise réelle du GLB, débords et chapeau compris : **{dims[0]:.2f} × {dims[1]:.2f} × {dims[2]:.2f} m**. Bornes mesurées sur les vrais sommets après réimport : `{bounds['min']}` → `{bounds['max']}` en axes Blender. Les mesures incluent les épaisseurs de toiture appliquées ; le contrôle à 1 mm après réimport passe.

Origine au sol, au centre de la façade avant en plan. Blender : +Z haut, bâtiment vers +Y, façade avant vers −Y. GLB : +Y haut, bâtiment vers −Z, façade avant vers +Z. Il n’existe pas de version déjà placée permettant une comparaison d’emprise ancien/nouveau.

## Livrable et contrôles

- `{info['glb']}` : **{validation['triangles']:,} triangles**, **{validation['bytes']/1_000_000:.2f} Mo**, **{validation['embedded_images']} images embarquées**, textures ≤ 2048 px, aucune extension obligatoire.
- `{KEY}_v3.blend` : scène de construction.
- `silhouette.json`, `facade_annotations.json`, `reference_annotee.png` : hypothèses et relevés inspectables.
- `comparaison.jpg`, `apercu.jpg`, perspectives, élévations et détails : GLB réimporté, caméra et éclairage fixes pour le gris et le final.
- `validation.json` : {len(validation['checks'])} contrôles réussis, dont sept baies, ouverture de porte, fentes, murs pleins, neuf crêtes, neuf versants, bornes et textures.

Les textures de vitres proviennent de petites zones de l’image et conservent une partie de son éclairage ; leur détail est limité par cette résolution. L’enduit utilise un grain propre, sans projection de façade entière. Les intérieurs ne sont pas aménagés ; aucune collision simplifiée n’a été ajoutée. Les proportions et les élévations cachées restent des interprétations de la planche générée, sans score de fidélité prétendument mesuré.

## Reproduire

Depuis la racine du jeu : `bash tools/touche_claude/{KEY}/run.sh`.

Le constructeur et les rendus utilisent Blender avec quatre threads. Tous les résultats restent dans ce dossier dédié. La comparaison est livrée pour relecture par l’utilisateur avant placement dans le jeu, conformément à la méthode V3.
'''
(OUT/'NOTES.md').write_text(notes)
print('PACKAGED',OUT,flush=True)
