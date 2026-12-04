import cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
from scipy.linalg import orthogonal_procrustes
out=Path('resultats_codex/personnage_reference_match_20261203')
dest=out/'visage_reference'
ref=np.array(Image.open(out/'ref_detail.png').convert('RGB'))
target=np.array([[87,150],[175,145],[134,311]],float)
def registered(path,landmarks):
 im=np.array(Image.open(path).convert('RGB'));p=np.array(landmarks,float)
 x=p-p.mean(0);y=target-target.mean(0);rot,scale=orthogonal_procrustes(x,y);A=rot*scale/(x*x).sum()
 M=np.vstack([A,target.mean(0)-p.mean(0)@A]).T
 return cv2.warpAffine(im,M,(270,355),flags=cv2.INTER_CUBIC)
old=registered(out/'candidate_renders/personnage_final_face.png',[[378,132],[405,132],[393,181]])
new=registered(dest/'personnage_final_face.png',[[198,255],[306,247],[251,442]])
y,x=np.ogrid[:355,:270];mask=((x-134)/93)**2+((y-162)/143)**2<1
def error(im):return np.abs(ref.astype(float)-im.astype(float)).mean(2)
diff=error(new);heat=cv2.applyColorMap(np.uint8(np.clip(diff*2,0,255)),cv2.COLORMAP_INFERNO)[:,:,::-1].copy();heat[~mask]=245
canvas=Image.new('RGB',(1128,414),'#f4f3ef');d=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',19)
for k,(im,label) in enumerate([(ref,'Référence'),(old,'Version précédente'),(new,'Nouveau visage'),(heat,'Écart du nouveau visage')]):
 canvas.paste(Image.fromarray(im),(9+k*280,46));d.text((12+k*280,10),label,font=font,fill='#232729')
canvas.save(dest/'comparaison_visage.png')
print('MAE',int(mask.sum()),error(old)[mask].mean(),diff[mask].mean(),(dest/'morocco_portrait.glb').stat().st_size)
