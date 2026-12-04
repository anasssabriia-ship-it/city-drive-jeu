"""Small seamless technical material maps, authored procedurally for existing furniture colours."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
R=Path(__file__).resolve().parents[2];OUT=R/'assets/textures/mobilier';OUT.mkdir(parents=True,exist_ok=True)
N=256;rng=np.random.default_rng(91426)
def noise(sigma):
 a=gaussian_filter(rng.normal(size=(N,N)),sigma,mode='wrap');return a/max(float(a.std()),1e-6)
report={}
for profile in ['stone','coat','metal','wood']:
 fine=noise(.55);broad=noise(14);height=.12*fine+.08*broad
 if profile=='stone':
  pores=gaussian_filter((rng.random((N,N))>.987).astype(float),.65,mode='wrap');height-=pores*2.8;colour=246+2*fine+.8*broad-pores*27;rough=.96+.025*fine
 elif profile=='coat':
  height=.04*fine+.03*noise(3);colour=249+.7*fine+.4*broad;rough=.93+.025*noise(2)
 elif profile=='metal':
  brushed=gaussian_filter(rng.normal(size=(N,N)),(1,12),mode='wrap');brushed/=max(float(brushed.std()),1e-6);height=.035*brushed+.015*fine;colour=247+.6*fine+1.1*brushed;rough=.90+.035*brushed
 else:
  grain=gaussian_filter(rng.normal(size=(N,N)),(1.2,22),mode='wrap');grain/=max(float(grain.std()),1e-6);height=.12*grain+.03*fine;colour=246+3*grain+.6*fine;rough=.95+.025*grain
 dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*.5;dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*.5
 normal=np.stack([-dx,dy,np.ones_like(dx)],axis=2);normal/=np.linalg.norm(normal,axis=2,keepdims=True)
 albedo=np.repeat(np.clip(colour,220,254).astype(np.uint8)[...,None],3,axis=2)
 normal=np.clip((normal*.5+.5)*255,0,255).astype(np.uint8)
 orm=np.stack([np.full((N,N),255),np.clip(rough*255,0,255),np.full((N,N),255)],axis=2).astype(np.uint8)
 for suffix,array in [('color',albedo),('normal',normal),('orm',orm)]:Image.fromarray(array).save(OUT/f'{profile}_{suffix}.png',optimize=True)
 report[profile]={'size':[N,N],'mean_srgb':float(albedo.mean()),'files':{suffix:(OUT/f'{profile}_{suffix}.png').stat().st_size for suffix in ['color','normal','orm']}}
(OUT/'materials.json').write_text(json.dumps({'authored':'procedural deterministic maps; neutral albedo multiplies the existing material colour; normal/ORM linear','profiles':report},indent=2)+'\n')
print('Texture bytes:',sum(sum(x['files'].values())for x in report.values()))
