"""Keep the three original references and prepare local architectural materials."""
from pathlib import Path
import json, shutil
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'assets/models_touche_claude'
INPUT=Path('/home/videtics/Images/3d_chatgpt_à_faire_game')
SPECS={
 'hotel_balcons_reference':{'source':'395630a9-70cb-4544-93f9-06ef67a7941f.png','title':'Hôtel à balcons et entrée en pierre','width':25,'depth':16,'height':25.1,'storeys':7},
 'go_deep_chantier':{'source':'Planche architecturale du chantier GO DEEP.png','title':'GO DEEP — bâtiment commercial en chantier','width':54,'depth':17,'height':10.4,'storeys':2},
 'immeuble_courbe_contemporain':{'source':'Planche architecturale d’un bâtiment moderne courbé.png','title':'Immeuble contemporain à façade courbe','width':30,'depth':15,'height':19.25,'storeys':5},
}

def tint(source,dest,color,strength=.18):
    im=Image.open(source).convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS)
    a=np.asarray(im,dtype=np.float32);gray=a.mean(2);gray=(gray-gray.mean())*strength
    rgb=np.clip(np.array(color)[None,None,:]+gray[:,:,None],0,255).astype('uint8')
    Image.fromarray(rgb).save(dest,quality=94,optimize=True)

if __name__=='__main__':
 for key,spec in SPECS.items():
    out=OUT/key;tex=out/'textures';tex.mkdir(parents=True,exist_ok=True)
    shutil.copy2(INPUT/spec['source'],out/'reference.png')
    (out/'reference_measurements.json').write_text(json.dumps({**spec,'dimensions_status':'Hotel and curved building: approximate dimensions printed on the reference. GO DEEP: estimated from door/storey proportions.','coordinate_frame':'Blender Z up; front -Y; x centered; ground Z=0; GLB Y up/front +Z'},indent=2,ensure_ascii=False))
    tint(ROOT/'assets/textures/v2/plaster.jpg',tex/'enduit.jpg',(234,232,225),.10)
    tint(ROOT/'assets/textures/concrete/concrete.jpg',tex/'beton.jpg',(177,175,165),.35)
    tint(ROOT/'assets/textures/mobilier/stone_color.png',tex/'pierre_beige.jpg',(211,197,173),.30)
    tint(ROOT/'assets/textures/roof_concrete.png',tex/'toiture.jpg',(146,145,136),.38)
    if key=='go_deep_chantier':
        im=Image.open(out/'reference.png');w,h=im.size
        # Insulation wrap only, not a projected photograph of the building.
        im.crop((int(w*.148),int(h*.151),int(w*.163),int(h*.235))).resize((192,384),Image.Resampling.LANCZOS).save(tex/'isolant_imprime.png')
    if key=='hotel_balcons_reference':
        im=Image.open(out/'reference.png');w,h=im.size
        # Sign detail preserves the supplied Arabic type and crest.
        im.crop((int(w*.348),int(h*.779),int(w*.543),int(h*.836))).save(tex/'enseigne_reference.png')
    print(key,Image.open(out/'reference.png').size,flush=True)
