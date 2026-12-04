"""Reproject each original DFF/TXD look onto the existing crowd geometry.
Each pedestrian has its own UV layout: never assume identical texture crops.
Nearest surface samples preserve the actual painted face/clothing regions.
"""
from pathlib import Path
import struct,json
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
from PIL import Image
from vice_textures import ROOT,OUT,PEOPLE,chunks

SOURCE=ROOT/'render-backups/vehicle_refine_20261110/vice_source'

def geometry(data):
    clump=next(payload for kind,payload in chunks(data) if kind==0x10)
    listing=next(payload for kind,payload in chunks(clump) if kind==0x1a)
    geo=next(payload for kind,payload in chunks(listing) if kind==0xf)
    blob=next(payload for kind,payload in chunks(geo) if kind==1)
    flags,nt,nv,nm=struct.unpack_from('<4I',blob);offset=28
    if flags&8:offset+=nv*4
    uv=np.frombuffer(blob,'<f4',nv*2,offset).reshape(-1,2);offset+=nv*8
    tri=np.frombuffer(blob,'<u2',nt*4,offset).reshape(-1,4)[:,[1,0,3]];offset+=nt*8+24
    points=np.frombuffer(blob,'<f4',nv*3,offset).reshape(-1,3)
    return points,uv,tri

def uv_positions(g,size=128):
    pos=np.array(g['position']).reshape(-1,3);uv=np.array(g['uv']).reshape(-1,2);idx=np.array(g['index']).reshape(-1,3)
    result=np.zeros((size,size,3));filled=np.zeros((size,size),bool)
    for tri in idx:
        t=uv[tri]*size;low=np.maximum(0,np.floor(t.min(0)).astype(int));high=np.minimum(size-1,np.ceil(t.max(0)).astype(int))
        if np.any(low>high):continue
        x,y=np.meshgrid(np.arange(low[0],high[0]+1),np.arange(low[1],high[1]+1));q=np.c_[x.ravel()+.5,y.ravel()+.5]
        m=np.column_stack((t[1]-t[0],t[2]-t[0]))
        if abs(np.linalg.det(m))<1e-7:continue
        b=(q-t[0])@np.linalg.inv(m).T;weights=np.c_[1-b.sum(1),b];good=(weights>=-.001).all(1)
        xx=x.ravel()[good];yy=size-1-y.ravel()[good]
        result[yy,xx]=weights[good]@pos[tri];filled[yy,xx]=True
    nearest=distance_transform_edt(~filled,return_distances=False,return_indices=True)
    result[~filled]=result[nearest[0][~filled],nearest[1][~filled]]
    return result

def target_to_source(part,p,source):
    q=p.copy();lo=source.min(0);hi=source.max(0);height=hi[1]-lo[1];scale=height/1.90
    if part in ['head','hair']:
        # The supplied DFFs already face +Z, like our crowd. Their origin is at
        # the pelvis. Align eyes below the existing hair shell's lower edge.
        q[:,:,0]=p[:,:,0]*1.15
        q[:,:,1]=.65+(p[:,:,1]-.0)/.28*(hi[1]-.65)
        head=source[(source[:,1]>.64)&(np.abs(source[:,0])<.18)]
        center=(head[:,2].min()+head[:,2].max())*.5
        q[:,:,2]=center+(p[:,:,2]-.01)*.83
        if part=='hair':q[:,:,1]=np.clip(.85+(p[:,:,1]-.15)*.4,.85,hi[1])
        # These heights already use this person's measured head top. Applying
        # the body scale again would move a shorter person's face to the neck.
        return q
    elif part=='torso':q=p*np.array([1.05,1.0,1.25]);q[:,:,1]-=.015
    elif part in ['leg','hips']:
        q=p*np.array([1.15,1.0,1.2]);q[:,:,0]+=.11
        if part=='hips':q[:,:,1]-=.015
    elif part=='arm':
        q[:,:,0]=.235-p[:,:,1]*1.04;q[:,:,1]=.54+p[:,:,0];q[:,:,2]=p[:,:,2]-.045
    elif part=='hand':q=p*np.array([1.1,1.1,1.1]);q+=np.array([.87,.54,-.045])
    elif part=='neck':q=p.copy();q[:,:,1]+=.60
    elif part=='shoe':q=p*np.array([1.2,1,1.1]);q+=np.array([.11,lo[1]+.015,.015])
    q*=scale
    return q

if __name__=='__main__':
    geometries=json.loads((ROOT/'render-backups/vehicle_refine_20261110/pedestrian-geometries.json').read_text())
    names=['head','torso','hips','leg','arm','hand','neck','hair','shoe']
    maps={name:uv_positions(geometries[name]) for name in names}
    atlases={name:Image.new('RGBA',(512,256)) for name in names}
    for i,name in enumerate(PEOPLE):
        pos,uv,tri=geometry((SOURCE/(name+'.dff')).read_bytes());texture=np.array(Image.open(SOURCE/(name+'.png')))
        xyz=[];tex=[]
        # Dense barycentric samples avoid bleeding across UV seams and keep
        # reprojection stable on the deliberately simple target geometry.
        for u in np.linspace(0,1,7):
            for v in np.linspace(0,1-u,max(1,round((1-u)*6)+1)):
                weights=np.array([u,v,1-u-v]);xyz.append((pos[tri]*weights[None,:,None]).sum(1));tex.append((uv[tri]*weights[None,:,None]).sum(1))
        xyz=np.concatenate(xyz);tex=np.concatenate(tex);tree=cKDTree(xyz)
        for part in names:
            target=target_to_source(part,maps[part],pos);_,nearest=tree.query(target.reshape(-1,3));coords=tex[nearest]%1
            x=np.clip((coords[:,0]*texture.shape[1]).astype(int),0,texture.shape[1]-1);y=np.clip((coords[:,1]*texture.shape[0]).astype(int),0,texture.shape[0]-1)
            image=Image.fromarray(texture[y,x].reshape(128,128,4));atlases[part].paste(image,(i%4*128,i//4*128))
        print(name,'surface samples',len(xyz),flush=True)
    for part,atlas in atlases.items():atlas.save(OUT/(part+'_atlas.png'),optimize=True)
    meta=json.loads((OUT/'sources.json').read_text());meta['adaptation']='Per-person original DFF UVs and TXD pixels reprojected by nearest surface samples onto existing crowd geometry';(OUT/'sources.json').write_text(json.dumps(meta,indent=2))
