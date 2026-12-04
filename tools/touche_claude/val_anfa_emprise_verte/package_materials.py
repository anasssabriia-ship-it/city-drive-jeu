"""Assemble les comparatifs à caméra/éclairage identiques, sans retoucher les couleurs."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/val_anfa_emprise_verte'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',30);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
W,H=1400,670;sheet=Image.new('RGB',(W*2,H*2+145),'white');d=ImageDraw.Draw(sheet)
for row,view in enumerate(['ensemble','extensions']):
 for col,label in enumerate(['avant','apres']):
  im=Image.open(OUT/f'textures_{label}_{view}.png').convert('RGB').crop((0,240,1400,910));sheet.paste(im,(col*W,row*H+75));d.text((col*W+25,row*H+20),('Avant correction' if label=='avant' else 'Après — détails et UV du modèle source'),font=font,fill='#24313b')
d.text((25,H*2+100),'Rendus Blender : mêmes caméras, éclairage et exposition pour les deux versions.',font=small,fill='#555555');sheet.save(OUT/'comparaison_textures.jpg',quality=94)
preview=Image.open(OUT/'textures_apres_ensemble.png').convert('RGB').crop((0,240,1400,910));preview.save(OUT/'apercu.jpg',quality=95);preview.save(OUT/'apercu.png')
# Contrôle Three.js : le moteur charge directement les GLB avant/après, mêmes lumières.
a=Image.open(OUT/'webgl_avant.png').convert('RGB');b=Image.open(OUT/'webgl_apres.png').convert('RGB');box=(280,285,1080,650);a=a.crop(box);b=b.crop(box);s=Image.new('RGB',(1600,445),'white');s.paste(a,(0,50));s.paste(b,(800,50));sd=ImageDraw.Draw(s);sd.text((15,10),'Three.js : avant correction',font=small,fill='black');sd.text((815,10),'Three.js : après correction',font=small,fill='black');sd.text((15,420),'Aperçu GLB isolé ; ce ne sont pas des captures de la scène complète du jeu.',font=small,fill='#555555');s.save(OUT/'comparaison_webgl.jpg',quality=94)
# Mise à jour du montage d'emprise, avec la nouvelle projection (couleurs non modifiées).
ref=Image.open('/home/videtics/Images/Captures d’écran/2026-10-31_23-14.png').convert('RGB');base=Image.open(ROOT/'comparaisons/parcours_anfa_toits_rouges_20261031/07_hotels_calypso_eurolux.jpg').convert('RGBA').resize((1165,655));overlay=Image.open(OUT/'projection_corrigee.png').convert('RGBA').resize((250,215),Image.Resampling.LANCZOS);base.alpha_composite(overlay,(235,220))
s=Image.new('RGB',(1450,670),'white');s.paste(ref.crop((240,230,475,420)).resize((705,570)),(10,55));s.paste(base.crop((240,230,475,420)).resize((705,570)),(735,55));sd=ImageDraw.Draw(s);sd.text((15,15),'Tracé demandé',font=small,fill='black');sd.text((740,15),'Modèle corrigé : projection de contrôle',font=small,fill='black');sd.text((15,640),'Montage de géométrie (rendu Blender superposé), pas une capture du jeu.',font=small,fill='#555555');s.save(OUT/'controle_emprise.jpg',quality=94)
print(OUT/'comparaison_textures.jpg')
