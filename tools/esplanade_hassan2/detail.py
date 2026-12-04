"""Small reconstructed stone/grout detail, independent of the aerial layout.

The original photo atlas is never enlarged, sharpened or rewritten here.
The 8-point motif is an interpretation for close views, not recovered pixels.
"""
import json
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'assets/textures/esplanade_hassan2'

def build():
    n, metres = 1024, 4
    rng = np.random.default_rng(2030)
    # Draw beyond all four edges, then fold to retain identical repeat seams.
    lines = np.zeros((n*3,n*3),np.uint8)
    cell=n/5
    for row in range(-1,17):
        for col in range(-1,17):
            cx,cy=(col+.5)*cell,(row+.5)*cell
            points=[]
            for i in range(16):
                radius=cell*(.44 if i%2==0 else .30)
                a=i*np.pi/8
                points.append((round(cx+radius*np.cos(a)),round(cy+radius*np.sin(a))))
            cv2.polylines(lines,[np.array(points,np.int32)],True,255,2,cv2.LINE_AA)
            for dx,dy in [(1,0),(0,1)]:
                a=(round(cx+dx*cell*.44),round(cy+dy*cell*.44))
                b=(round(cx+dx*cell*.56),round(cy+dy*cell*.56))
                cv2.line(lines,a,b,255,2,cv2.LINE_AA)
    joint=lines[n:2*n,n:2*n].astype(np.float32)/255
    # Microscopic mineral variation, with periodic low-frequency variation.
    noise=rng.normal(0,1,(n,n)).astype(np.float32)
    fine=cv2.GaussianBlur(noise,(0,0),.55)
    yy,xx=np.mgrid[:n,:n].astype(np.float32)/n
    stone=.008*np.sin(2*np.pi*xx*8)*np.cos(2*np.pi*yy*7)
    grey=np.clip(.5+fine*.023+stone-joint*.34,0,1)
    grey += .5-grey.mean() # neutral mean: preserve the photographed colours
    cv2.imwrite(str(OUT/'detail.png'),np.uint8(np.clip(grey,0,1)*255))
    # 2 mm recessed joints; derivatives in metres, OpenGL normal convention.
    height=-cv2.GaussianBlur(joint,(0,0),.65)*.002+fine*.00012
    dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))/(2*metres/n)
    dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))/(2*metres/n)
    normal=np.dstack([-dx,dy,np.ones_like(dx)])
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    normal=np.uint8(np.clip((normal*.5+.5)*255,0,255))
    cv2.imwrite(str(OUT/'detail_n.jpg'),normal[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,97])
    orm=np.zeros((n,n,3),np.uint8)
    orm[:,:,1]=np.uint8(np.clip(.86+joint*.10+fine*.02,0,1)*255)
    orm[:,:,2]=np.uint8((1-joint*.05)*255)
    cv2.imwrite(str(OUT/'detail_orm.jpg'),cv2.resize(orm,(256,256),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,95])
    p=OUT/'layout.json';layout=json.loads(p.read_text())
    layout['pbr']={'normal':.65,'detail':'assets/textures/esplanade_hassan2/detail',
        'repeat':[128,128], 'anisotropy':16,
        'colorDetail':'assets/textures/esplanade_hassan2/detail.png',
        'colorDetailStrength':.85,'colorDetailFade':[12,60]}
    p.write_text(json.dumps(layout,ensure_ascii=False,indent=2)+'\n')
    print('Paving close detail: 256 pixels/metre; photo layout unchanged.')

if __name__=='__main__':build()
