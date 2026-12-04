"""Recolour the Codex textures toward the reference sampled tones (white render, dark wood)."""
from pathlib import Path
from PIL import Image, ImageStat
ROOT=Path(__file__).resolve().parents[3]
SRC=ROOT/'assets/image_models_20261027/buildings_3d_v2/villa_louvers/textures'
OUT=Path(__file__).resolve().parent/'textures'
OUT.mkdir(exist_ok=True)
# target mean colours sampled on reference.png (lit white render, dark louver wood, grey podium)
targets={'enduit':(241,238,233),'bois':(92,64,47),'pierre':(150,150,150),'dallage':(200,196,188),'toiture':(236,234,230)}
for name,t in targets.items():
    im=Image.open(SRC/(name+'.jpg')).convert('RGB');m=ImageStat.Stat(im).mean
    ch=[c.point(lambda v,k=t[i]/m[i]:min(255,int(v*k))) for i,c in enumerate(im.split())]
    Image.merge('RGB',ch).save(OUT/(name+'.jpg'),quality=92)
    print(name,[round(v) for v in m],'->',t)
