from pathlib import Path
import cv2,numpy as np,shutil,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23/ilot_commercial_lachbal';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=ROOT/'assets/all_new_models/ilot_commercial_lachbal/reference.png';shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('israa',[(155,280),(214,277),(214,321),(155,324)],512,384)
q('logo_rouge',[(325,277),(432,277),(432,321),(325,321)],768,320)
q('plats_etage',[(328,190),(432,188),(432,242),(328,244)],1024,512)
q('plats_haut',[(395,56),(494,49),(494,118),(395,124)],1024,768)
q('vitre_cafe',[(453,357),(660,357),(660,416),(453,416)],1536,512)
q('vitre_cafe_cote',[(701,361),(858,371),(858,415),(701,418)],1024,512)
q('vitre_lounge',[(226,346),(310,346),(310,413),(226,413)],512,640)
q('vitre_rouge',[(329,344),(430,344),(430,413),(329,413)],640,640)
q('vitre_haute',[(518,43),(649,29),(649,105),(518,117)],768,640)
q('vitre_claire',[(61,216),(140,216),(140,251),(61,252)],640,384)
rng=np.random.default_rng(25)
for name,rgb,noise in [('enduit',(218,213,199),1.4),('toit',(168,164,151),2),('socle',(164,157,141),3),('store',(188,157,117),1.1),('anthracite',(47,47,44),1.0)]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,noise,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)

ann=json.loads((OUT/'facade_annotations.json').read_text());H=cv2.getPerspectiveTransform(np.float32(ann['front_plane']),np.float32([[13.55,1],[23.05,1],[23.05,0],[13.55,0]]));ranges=[]
for i,quad in enumerate(ann['front_windows']):
 q('front_mesuree_'+str(i),quad,512,768);uv=cv2.perspectiveTransform(np.float32([quad]),H)[0];ranges.append([max(13.35,float(uv[:,0].min())),min(23.15,float(uv[:,0].max()))])
for i,quad in enumerate(ann['side_windows']):q('cote_mesuree_'+str(i),quad,512,768)
ann['world_ranges']=ranges;(OUT/'facade_annotations.json').write_text(json.dumps(ann,indent=2)+'\n')
overlay=im.copy()
for quad in ann['front_windows']+ann['side_windows']:cv2.polylines(overlay,[np.int32(quad)],True,(20,180,40),2)
cv2.imwrite(str(OUT/'releve_ouvertures.jpg'),overlay)
