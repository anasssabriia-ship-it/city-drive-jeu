"""Parement de pierre à joints fins, teinte relevée sur la partie dégagée de la façade."""
import sys
import numpy as np
from pathlib import Path
from PIL import Image

root=Path(__file__).resolve().parents[2]
dst=root/'assets/ilot_le_back/textures'
source=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Documents/Downloads/c88018b6-c528-448c-92d1-e23ddf70fd0f.png'
photo=np.asarray(Image.open(source).convert('RGB'))
rng=np.random.default_rng(42)
def texture(name,base,grout):
    w,h=768,384
    grain=np.asarray(Image.open(root/'assets/facade_kit/textures/enduit_albedo.jpg').convert('L').resize((w,h)),float)
    grain=(grain-grain.mean())*.16
    tex=np.empty((h,w,3))
    for row in range(4):
        offset=(row%2)*96
        for x in range(-192,w,192):
            a=max(0,x+offset);b=min(w,x+offset+192)
            if b<=a:continue
            z=row*96;e=z+96
            tex[z:e,a:b]=np.array(base)+rng.uniform(-2.2,2.2)+grain[z:e,a:b,None]
            if x+offset>=0:tex[z:e,a]=grout
        tex[row*96,:]=grout
    Image.fromarray(np.uint8(np.clip(tex,0,255))).save(dst/(name+'.jpg'),quality=92)
dst.mkdir(parents=True,exist_ok=True)
texture('calcaire',np.median(photo[277:304,530:579],axis=(0,1)),(207,185,158))
texture('basalte',(57,55,54),(82,78,73))

# (2026-12-04, Claude) relief : normal map tirée de l'albedo (joints en creux, grain léger) -> <nom>_normal.jpg
from PIL import ImageFilter
def normale(name, force=3.0):
    g = np.asarray(Image.open(dst / (name + '.jpg')).convert('L').filter(ImageFilter.GaussianBlur(1.2)), float) / 255
    dx = np.roll(g, -1, 1) - np.roll(g, 1, 1); dy = np.roll(g, -1, 0) - np.roll(g, 1, 0)
    n = np.dstack([-dx * force, dy * force, np.ones_like(g)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(np.uint8((n * .5 + .5) * 255)).save(dst / (name + '_normal.jpg'), quality=92)
normale('calcaire'); normale('basalte', 2.0)
