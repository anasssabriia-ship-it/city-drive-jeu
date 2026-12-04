"""Refine Claude's existing lite taxis, preserving their texture atlases,
wheels, markings and node transforms. White taxi: clean, fitted window panes
replace the ragged AI glass. No dense replacement model is introduced.
"""
from pathlib import Path
import sys,json,io
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from glb_edit import Glb,trs

ROOT=Path(__file__).resolve().parents[2]
BEFORE=ROOT/'render-backups/vehicle_refine_20261110/before'

def decoded(g,ai):
    a=g.json['accessors'][ai];v=g.accessor(ai).astype(float)
    if a.get('normalized'):
        dtype=g.accessor(ai).dtype
        v/=np.iinfo(dtype).max
        if np.issubdtype(dtype,np.signedinteger):v=np.maximum(-1,v)
    return v

def replace(g,prim,attrs,indices):
    for name,array in attrs.items():
        ai=prim['attributes'][name];a=g.json['accessors'][ai]
        dtype=g.accessor(ai).dtype
        if a.get('normalized'):array=np.rint(np.clip(array,-1,1)*np.iinfo(dtype).max)
        values=np.asarray(array,dtype=dtype)
        prim['attributes'][name]=g.add_accessor(values,{'componentType':a['componentType'],'type':a['type'],**({'normalized':True} if a.get('normalized') else {})},name=='POSITION',target=34962)
    large=max(np.asarray(indices).reshape(-1),default=0)>65535
    prim['indices']=g.add_accessor(np.asarray(indices,dtype=np.uint32 if large else np.uint16).reshape(-1),{'componentType':5125 if large else 5123,'type':'SCALAR'},False,target=34963)

def polygon_volume(polygon,axis,side=1):
    # polygon is counterclockwise in the chosen 2D projection.
    a=np.array(polygon,float)
    area=np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1))
    if area<0:a=a[::-1]
    planes=[]
    for p,q in zip(a,np.roll(a,-1,axis=0)):
        direction=q-p
        def plane(v,p=p,d=direction):
            u=v[list(axis)];return d[0]*(u[1]-p[1])-d[1]*(u[0]-p[0])
        planes.append(plane)
    planes.append((lambda v:side*v[0]-.50) if axis==(2,1) else ((lambda v:v[2]-.70) if side>0 else (lambda v:-v[2]-1.75)))
    return planes

def clip(poly,plane,inside):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da=plane(a[:3])*(1 if inside else -1);db=plane(b[:3])*(1 if inside else -1)
        if da>=-1e-8:out.append(a)
        if (da>=-1e-8)!=(db>=-1e-8):out.append(a+(b-a)*da/(da-db))
    return out

def refine_white_windows(g):
    # Stations measured on this exact Claude Lodgy (gltf +Y up, +Z front).
    side_polys=[[(1.10,1.075),(.53,1.515),(-.25,1.535),(-.26,1.095)],
                [(-.32,1.098),(-.31,1.535),(-1.18,1.535),(-1.22,1.13)],
                [(-1.29,1.135),(-1.25,1.535),(-1.72,1.495),(-1.91,1.18)]]
    panes=[];volumes=[];frames=[]
    outline=[(1.25,1.065),(.59,1.60),(-1.80,1.60),(-2.08,1.17)]
    for side in [1,-1]:
        volumes.append(polygon_volume(outline,(2,1),side))
        frame=[np.array([side*(.735-(y-1.08)*.24),y,z]) for z,y in outline]
        fragments=[frame]
        for poly in side_polys:
            panes.append(np.array([[side*(.735-(y-1.08)*.24),y,z] for z,y in poly]))
            next_fragments=[]
            for polygon in fragments:
                inside=polygon
                for plane in polygon_volume(poly,(2,1),side)[:-1]:
                    outside=clip(inside,plane,False)
                    if len(outside)>=3:next_fragments.append(outside)
                    inside=clip(inside,plane,True)
                    if len(inside)<3:break
            fragments=next_fragments
        frames.extend(fragments)
    front=np.array([[-.655,1.065,1.405],[.655,1.065,1.405],[.575,1.535,.605],[-.575,1.535,.605]])
    rear=np.array([[-.64,1.205,-2.10],[.64,1.205,-2.10],[.56,1.50,-1.93],[-.56,1.50,-1.93]])
    for pane,side in [(front,1),(rear,-1)]:
        panes.append(pane)
        center=pane.mean(0);frame=list(center+(pane-center)*1.10)
        volumes.append(polygon_volume([(p[0],p[1]) for p in frame],(0,1),side))
        inside=frame
        for plane in polygon_volume([(p[0],p[1]) for p in pane],(0,1),side)[:-1]:
            outside=clip(inside,plane,False)
            if len(outside)>=3:frames.append(outside)
            inside=clip(inside,plane,True)
            if len(inside)<3:break
    glass=next(i for i,m in enumerate(g.json['materials']) if m['name']=='Window_Glass')
    removed=0
    for node in g.json['nodes'][:]:
        if 'mesh' not in node or node.get('name','').startswith('Wheel'):continue
        matrix=trs(node);inverse=np.linalg.inv(matrix)
        for prim in g.json['meshes'][node['mesh']]['primitives']:
            if prim['material']==glass:
                prim['indices']=g.add_accessor(np.array([0,0,0],np.uint16),{'componentType':5123,'type':'SCALAR'},False,target=34963)
                continue
            attrs={k:decoded(g,v) for k,v in prim['attributes'].items()};keys=list(attrs)
            pos=attrs['POSITION']@matrix[:3,:3].T+matrix[:3,3]
            columns=[pos]+[attrs[k] for k in keys if k!='POSITION'];vertices=np.concatenate(columns,axis=1)
            output=[]
            for tri in g.indices(prim).reshape(-1,3):
                points=vertices[tri]
                if points[:,1].max()<1.03 or points[:,1].min()>1.62:
                    output.extend(points);continue
                fragments=[list(points)]
                for volume in volumes:
                    next_fragments=[]
                    for polygon in fragments:
                        if any(all(plane(v[:3])<0 for v in polygon) for plane in volume):next_fragments.append(polygon);continue
                        inside=polygon
                        for plane in volume:
                            outside=clip(inside,plane,False)
                            if len(outside)>=3:next_fragments.append(outside)
                            inside=clip(inside,plane,True)
                            if len(inside)<3:break
                        if len(inside)>=3:removed+=len(inside)-2
                    fragments=next_fragments
                for polygon in fragments:
                    for i in range(1,len(polygon)-1):output.extend([polygon[0],polygon[i],polygon[i+1]])
            output=np.array(output);new={'POSITION':output[:,:3]@inverse[:3,:3].T+inverse[:3,3]};offset=3
            for key in keys:
                if key=='POSITION':continue
                size=attrs[key].shape[1];new[key]=output[:,offset:offset+size];offset+=size
            # Weld full vertices including UVs/normals; keep the seams.
            all_values=np.concatenate([new[k] for k in keys],axis=1)
            _,unique,indices=np.unique(np.round(all_values,6),axis=0,return_index=True,return_inverse=True)
            replace(g,prim,{k:v[unique] for k,v in new.items()},indices)
    positions=[];normals=[];uv=[]
    for pane in panes:
        # Reverse-winding rendering is enabled on these eight simple panes.
        n=np.cross(pane[1]-pane[0],pane[2]-pane[0]);n/=np.linalg.norm(n)
        for i in [0,1,2,0,2,3]:positions.append(pane[i]);normals.append(n);uv.append([0,0])
    attrs={}
    for name,data,kind in [('POSITION',positions,'VEC3'),('NORMAL',normals,'VEC3'),('TEXCOORD_0',uv,'VEC2')]:
        attrs[name]=g.add_accessor(np.array(data,np.float32),{'componentType':5126,'type':kind},name=='POSITION',target=34962)
    mesh=len(g.json['meshes']);g.json['meshes'].append({'name':'Vitres_contours_nets','primitives':[{'attributes':attrs,'material':glass}]})
    index=len(g.json['nodes']);g.json['nodes'].append({'name':'Vitres_contours_nets','mesh':mesh});g.json['scenes'][g.json.get('scene',0)]['nodes'].append(index)
    g.json['materials'][glass]['doubleSided']=True
    positions=[];normals=[]
    for polygon in frames:
        for i in range(1,len(polygon)-1):
            tri=np.array([polygon[0],polygon[i],polygon[i+1]]);n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);length=np.linalg.norm(n)
            if length<1e-8:continue
            positions.extend(tri);normals.extend([n/length]*3)
    material=len(g.json['materials']);g.json['materials'].append({'name':'taxi_montants_peinture','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.80,.82,.81,1],'roughnessFactor':.32,'metallicFactor':.04}})
    attrs={name:g.add_accessor(np.array(data,np.float32),{'componentType':5126,'type':'VEC3'},name=='POSITION',target=34962) for name,data in [('POSITION',positions),('NORMAL',normals)]}
    mesh=len(g.json['meshes']);g.json['meshes'].append({'name':'Montants_contours_nets','primitives':[{'attributes':attrs,'material':material}]})
    index=len(g.json['nodes']);g.json['nodes'].append({'name':'Montants_contours_nets','mesh':mesh});g.json['scenes'][g.json.get('scene',0)]['nodes'].append(index)
    return removed

if __name__=='__main__':
    report={}
    for name in ['petit_taxi','grand_taxi']:
        path=Path('assets/traffic')/(name+'_lite.glb');g=Glb(BEFORE/path);info={'before_bytes':(BEFORE/path).stat().st_size}
        for m in g.json['materials']:
            pbr=m.get('pbrMetallicRoughness',{})
            if m['name']=='body_paint':
                pbr['roughnessFactor']=.31;pbr['metallicFactor']=.18 if name=='petit_taxi' else .04
                # Conventional PBR paint: no additional transmission/render pass.
            if m['name']=='Window_Glass':
                pbr['baseColorFactor']=[.018,.025,.031,.66 if name=='grand_taxi' else .50];pbr['roughnessFactor']=.18;pbr['metallicFactor']=0
        if name=='grand_taxi':info['replaced_window_triangles']=refine_white_windows(g)
        # Smooth only the paint's tiny decimation dents (bounded to 6/12 mm).
        for node in g.json['nodes']:
            if 'mesh' not in node or node.get('name','').startswith(('Wheel','LOD')):continue
            matrix=trs(node)
            for prim in g.json['meshes'][node['mesh']]['primitives']:
                if g.json['materials'][prim['material']]['name']!='body_paint':continue
                attrs={k:decoded(g,v) for k,v in prim['attributes'].items()};pos=attrs['POSITION']@matrix[:3,:3].T+matrix[:3,3];original=pos.copy()
                unique,inv=np.unique(np.round(pos,4),axis=0,return_inverse=True);tri=inv[g.indices(prim).reshape(-1,3)]
                edges=np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]);edges=np.unique(np.sort(edges,axis=1),axis=0)
                current=unique.copy()
                for iteration in range(3):
                    sums=np.zeros_like(current);counts=np.zeros(len(current))
                    for a,b in [(edges[:,0],edges[:,1]),(edges[:,1],edges[:,0])]:np.add.at(sums,a,current[b]);np.add.at(counts,a,1)
                    current+=(sums/np.maximum(1,counts[:,None])-current)*.20
                delta=current[inv]-original;limit=.006 if name=='petit_taxi' else .012;delta*=np.minimum(1,limit/np.maximum(1e-9,np.linalg.norm(delta,axis=1)))[:,None]
                pos=original+delta;inverse=np.linalg.inv(matrix);attrs['POSITION']=pos@inverse[:3,:3].T+inverse[:3,3];replace(g,prim,attrs,g.indices(prim))
        g.json['asset']['extras']={'refinement':'2026-11-10: original Claude lite taxi, paint/glass, bounded panel smoothing; white taxi fitted glass panes'}
        g.save(ROOT/path);info['after_bytes']=(ROOT/path).stat().st_size;report[name]=info
    (ROOT/'comparaisons/vehicle_refine_20261110/taxis.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
