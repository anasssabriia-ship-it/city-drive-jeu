"""Rectify the visible front and right facades from the supplied commissariat image."""
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path('/home/videtics/Téléchargements/Gemini_Generated_Image_gshxyigshxyigshx.jpeg')
OUT=ROOT/'assets/image_models_20261025/rebuild_commissariat/textures'
OUT.mkdir(parents=True,exist_ok=True)
image=cv2.imread(str(SOURCE),cv2.IMREAD_COLOR)
# Shared corners match tools/solve_commissariat_camera_v2.py.
front_src=[[464,530],[1890,500],[1900,1290],[490,1260]]
front_dst=[[0,0],[2000,0],[2000,720],[0,720]]
side_src=[[1890,500],[2420,580],[2490,1120],[1900,1290]]
side_dst=[[0,0],[1200,0],[1200,630],[0,630]]
sign_src=[[280,520],[482,530],[482,655],[280,650]]
sign_dst=[[0,0],[500,0],[500,300],[0,300]]
for name,src,dst,size in [('front.jpg',front_src,front_dst,(2000,720)),('side.jpg',side_src,side_dst,(1200,630)),('police_sign.jpg',sign_src,sign_dst,(500,300))]:
 matrix=cv2.getPerspectiveTransform(__import__('numpy').float32(src),__import__('numpy').float32(dst))
 out=cv2.warpPerspective(image,matrix,size,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
 cv2.imwrite(str(OUT/name),out,[cv2.IMWRITE_JPEG_QUALITY,97])
 print('WROTE',OUT/name)

# Remove the photographed CCTV silhouettes from the facade plates; the builder
# recreates these as actual, light-grey camera meshes with separate lenses.
for name,regions in {
 'front.jpg':[(35,158,105,213),(1815,150,1940,215),(1940,145,1999,210)],
 'side.jpg':[(0,150,125,225),(1005,235,1199,320)],
}.items():
 image=cv2.imread(str(OUT/name));mask=np.zeros(image.shape[:2],dtype=np.uint8)
 for x0,y0,x1,y1 in regions:
  cv2.rectangle(mask,(x0,y0),(x1,y1),255,-1)
 clean=cv2.inpaint(image,mask,19,cv2.INPAINT_TELEA)
 cv2.imwrite(str(OUT/name),clean,[cv2.IMWRITE_JPEG_QUALITY,97])

# The front crop crosses two overhead wires. Remove their thin traces from the
# white parapet band; the top edge of the 3D shell supplies the actual roof line.
front=cv2.imread(str(OUT/'front.jpg'))
mask=__import__('numpy').zeros(front.shape[:2],dtype='uint8')
cv2.line(mask,(0,17),(565,0),255,15)
cv2.line(mask,(1230,1),(1999,2),255,12)
front=cv2.inpaint(front,mask,14,cv2.INPAINT_TELEA)
# The crop intersects cables at its top border. Keep the sign pixels intact and
# replace the contaminated white parapet edge with the nearby clean plaster.
front[:28,:540]=front[32:60,:540].mean(axis=0,keepdims=True).astype('uint8')
front[:28,1220:]=front[32:60,1220:].mean(axis=0,keepdims=True).astype('uint8')
cv2.imwrite(str(OUT/'front.jpg'),front,[cv2.IMWRITE_JPEG_QUALITY,97])

# Keep the real flag cloth and Moroccan star, but cut it to its photographed
# silhouette so it does not become a plain geometric red triangle.
flag=cv2.imread(str(SOURCE))
flag_crop=flag[0:390,1420:1750]
cv2.imwrite(str(OUT/'flag.jpg'),flag_crop,[cv2.IMWRITE_JPEG_QUALITY,97])
hsv=cv2.cvtColor(flag_crop,cv2.COLOR_BGR2HSV)
red_mask=((((hsv[:,:,0] <= 12) | (hsv[:,:,0] >= 170)) & (hsv[:,:,1] > 75) & (hsv[:,:,2] > 45))).astype('uint8')*255
red_mask=cv2.morphologyEx(red_mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
red_mask=cv2.erode(red_mask,np.ones((3,3),np.uint8),iterations=1)
contours,_=cv2.findContours(red_mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
cloth=max(contours,key=cv2.contourArea)
flag_poly=cv2.approxPolyDP(cloth,2.5,True).reshape(-1,2).tolist()
flag_poly=[[int(x+1420),int(y)] for x,y in flag_poly]
with open(OUT/'flag_outline.json','w') as f:
 import json
 json.dump({'crop_origin':[1420,0],'polygon':flag_poly},f,indent=2)

