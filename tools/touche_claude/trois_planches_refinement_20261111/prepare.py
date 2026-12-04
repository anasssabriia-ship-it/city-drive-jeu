"""Prepare only new refinement textures; Claude's references/assets stay untouched."""
from pathlib import Path
import json
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'assets/models_touche_claude'
SOURCE=ROOT/'render-backups/trois_batiments_refinement_20261111/before'
KEYS=['hotel_balcons_reference','go_deep_chantier','immeuble_courbe_contemporain']

def reflections(key,out):
    image=Image.open(SOURCE/key/'reference.png').convert('RGB')
    box=(798,92,844,105) if key=='hotel_balcons_reference' else (905,110,1025,130) if key=='immeuble_courbe_contemporain' else (100,720,150,755)
    pixels=np.asarray(image.crop(box),dtype=float).reshape(-1,3)
    valid=(pixels[:,2]>pixels[:,0]*1.05)&(pixels.mean(1)<140)&(pixels.mean(1)>18)
    mean=np.median(pixels[valid],axis=0) if valid.any() else np.array([35,59,78])
    # Keep the photographed hue, with restrained low-frequency reflections.
    mean=mean*.65+np.array([39,64,80])*.35
    rng=np.random.default_rng(511);w,h=1024,512;y,x=np.mgrid[0:h,0:w];u=(x%256)/255;v=1-y/(h-1);tile=x//256
    light=.67+.43*v+.10*np.exp(-((v-.69)/.13)**2)+.055*np.sin(u*4+tile*1.2)
    light+=.035*np.exp(-((u-.17-tile*.06)/.08)**2)
    values=mean[None,None,:]*light[:,:,None]+rng.normal(0,.65,(h,w,1))
    values+=np.stack((v*1.0,v*3.0,v*5.5),axis=2)
    Image.fromarray(np.uint8(np.clip(values,0,255))).save(out/'vitrage_nuances.jpg',quality=96)
    return {'reference_crop':box,'median_rgb':mean.tolist()}

if __name__=='__main__':
    report={}
    for key in KEYS:
        out=BASE/(key+'_refine')/'textures';out.mkdir(parents=True,exist_ok=True)
        report[key]=reflections(key,out)
        if key=='hotel_balcons_reference':
            sign=Image.open(SOURCE/key/'textures/enseigne_reference.png').convert('RGB')
            # Keep the original Arabic glyphs; exclude the stone and metal rim.
            roi=sign.crop((194,13,273,44));a=np.asarray(roi,dtype=float);alpha=np.clip((a.max(2)-105)/135,0,1)
            rgb=np.array([37,41,43])[None,None,:]*(1-alpha[:,:,None])+np.array([244,242,232])[None,None,:]*alpha[:,:,None]
            Image.fromarray(np.uint8(rgb)).resize((632,248),Image.Resampling.LANCZOS).save(out/'arabe_net.png')
        if key=='go_deep_chantier':
            a=np.asarray(Image.open(SOURCE/key/'textures/isolant_imprime.png').convert('RGB'),dtype=float)
            blue=np.clip((a[:,:,2]-a[:,:,0]-7)/50,0,1)*np.clip((a[:,:,2]-a[:,:,1]+1)/30,0,1)
            rgb=np.array([230,231,225])[None,None,:]*(1-blue[:,:,None])+np.array([46,103,151])[None,None,:]*blue[:,:,None]
            Image.fromarray(np.uint8(rgb)).save(out/'isolant_sans_fenetre.png')
        if key=='immeuble_courbe_contemporain':
            # Claude's cutout technique is retained, at a consistent 2 m tile.
            w=1024;yy,xx=np.mgrid[0:w,0:w];rgba=np.empty((w,w,4),dtype='uint8');rgba[:,:,:3]=[228,230,225];rgba[:,:,3]=255
            rng=np.random.default_rng(811)
            for j in range(25):
                for i in range(25):
                    cx=(i+.5)*w/25+rng.uniform(-4,4);cy=(j+.5)*w/25+rng.uniform(-4,4);r=rng.uniform(8.5,12.5)
                    distance=np.sqrt((xx-cx)**2+(yy-cy)**2);alpha=np.clip((distance-r+.65)/1.3,0,1)*255
                    rgba[:,:,3]=np.minimum(rgba[:,:,3],alpha.astype('uint8'))
            Image.fromarray(rgba).save(out/'perforations_regulieres.png',optimize=True)
    (ROOT/'comparaisons/trois_batiments_refinement_20261111/texture_sources.json').write_text(json.dumps(report,indent=2))
    print('New refinement textures prepared; source textures unchanged')
