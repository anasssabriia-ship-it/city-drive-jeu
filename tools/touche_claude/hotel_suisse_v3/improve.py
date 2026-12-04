"""Touche Claude - hotel_suisse_v3.
Part du GLB Codex v23 et ajoute de la profondeur :
 - loggias : fonds, sous-faces et separatifs en teintes ombrees (lecture des loggias profondes)
 - acroteres courbes : ailettes de toiture remplacees par des cornes concaves hautes
 - bande rouge plus saillante et plus vive, enseigne agrandie et legerement lumineuse
 - aile accueil : sous-face du porte-a-faux sombre + nez de dalle saillant
usage: blender -b -t 4 --python improve.py -- in.glb out.glb"""
import bpy,bmesh,sys,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
O=bpy.data.objects

def mat(name,rgb,rough=.9):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*rgb,1)
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=.1
    return m
M_BACK=mat('Fond de loggia ombre',(0.33,0.335,0.35))
M_CEIL=mat('Sous-face loggia ombre',(0.19,0.19,0.20))
M_SIDE=mat('Joue de loggia ombree',(0.43,0.43,0.44))
M_SOFF=mat('Sous-face porte-a-faux',(0.10,0.10,0.095))

def slot(o,m):
    for i,s in enumerate(o.material_slots):
        if s.material==m: return i
    o.data.materials.append(m); return len(o.material_slots)-1

def in_loggia(c): return 0.2<c.x<46.0 and 8.1<c.z<24.6
counts={}
for nm in ['Murs','Planchers','Separatifs_balcons']:
    o=O[nm]; mw=o.matrix_world; R=mw.to_3x3()
    ib,ic,isd=slot(o,M_BACK),slot(o,M_CEIL),slot(o,M_SIDE); n_=0
    for p in o.data.polygons:
        c=mw@p.center; n=(R@p.normal).normalized()
        if not in_loggia(c): continue
        if nm=='Murs' and 1.6<c.y<2.4 and n.y<-0.7: p.material_index=ib; n_+=1
        elif 0.25<c.y<2.3 and n.z<-0.25 and n.y>-0.7: p.material_index=ic; n_+=1
        elif nm!='Planchers' and 0.25<c.y<2.3 and n.z<0.5 and n.y>-0.7: p.material_index=isd; n_+=1
    counts[nm]=n_
# sous-face du porte-a-faux de l'aile accueil (y -6..-4.5, z ~4)
o=O['Murs']; mw=o.matrix_world; R=mw.to_3x3(); i=slot(o,M_SOFF); k=0
for p in o.data.polygons:
    c=mw@p.center; n=(R@p.normal).normalized()
    if n.z<-0.7 and c.x>29 and -6.3<c.y<-4.3 and 2.5<c.z<5.5: p.material_index=i; k+=1
for nm in ['Entree']:
    o=O[nm]; mw=o.matrix_world; R=mw.to_3x3(); i=slot(o,M_SOFF)
    for p in o.data.polygons:
        c=mw@p.center; n=(R@p.normal).normalized()
        if n.z<-0.7 and c.x>29 and c.y<-4.3 and 2.5<c.z<5.5: p.material_index=i; k+=1
counts['soffite']=k
print('RECOLOR',counts)

coll=bpy.context.scene.collection
def add_mesh(name,verts,faces,m):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(m); ob=bpy.data.objects.new(name,me); coll.objects.link(ob)
    for p in me.polygons: p.use_smooth=False
    return ob
def prism(profile,y0,y1):
    """profile: polygon (x,z) ccw ; extrude y0->y1 ; triangulated caps."""
    n=len(profile); V=[(x,y0,z) for x,z in profile]+[(x,y1,z) for x,z in profile]
    F=[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]
    F.append(list(range(n))[::-1]); F.append([n+i for i in range(n)])
    return V,F

# ---- acroteres courbes : cornes concaves sur chaque nervure
concrete=bpy.data.materials['Beton ivoire des loggias']
old=O['Ailettes_toiture']
XS=[0.0,6.9,12.0,17.1,22.1,26.9,31.7,36.4,41.2,45.9]
BASE,H,HW,TOP=24.55,1.15,1.45,0.26
V=[];F=[]
def horn(x0,left=True,right=True):
    pts=[]; seg=10
    lx=x0-HW if left else x0-TOP; rx=x0+HW if right else x0+TOP
    pts.append((lx,BASE))
    if left:
        for s in range(seg+1):
            t=s/seg; x=(x0-HW)+t*(HW-TOP); pts.append((x,BASE+H*t**3.2))
    else: pts.append((x0-TOP,BASE+H))
    if right:
        for s in range(seg+1):
            t=1-s/seg; x=(x0+TOP)+(1-t)*(HW-TOP); pts.append((x,BASE+H*t**3.2))
    else: pts.append((x0+TOP,BASE+H))
    pts.append((rx,BASE))
    # dedoublonnage
    out=[]
    for p in pts:
        if not out or (abs(p[0]-out[-1][0])>1e-4 or abs(p[1]-out[-1][1])>1e-4): out.append(p)
    return out
for j,x0 in enumerate(XS):
    prof=horn(x0,left=j>0,right=j<len(XS)-1)
    if j==0: prof=[(max(x,-0.1),z) for x,z in prof]
    if j==len(XS)-1: prof=[(min(x,46.1),z) for x,z in prof]
    v,f=prism(prof,-0.12,0.55); off=len(V); V+=v; F+=[[i+off for i in q] for q in f]
horns=add_mesh('Acroteres_courbes',V,F,concrete)
bpy.data.objects.remove(old,do_unlink=True)

# ---- bande rouge : plus saillante, rouge plus vif
br=O['Bande_rouge']; red=br.material_slots[0].material
bsd=red.node_tree.nodes['Principled BSDF']; bsd.inputs['Base Color'].default_value=(0.62,0.015,0.02,1)
bm=bmesh.new(); bm.from_mesh(br.data); mw=br.matrix_world; inv=mw.inverted()
for v in bm.verts:
    w=mw@v.co
    if w.y<-0.3: w.y=-0.95
    if w.x<32.8: w.x-=0.12
    else: w.x+=0.12
    v.co=inv@w
bm.to_mesh(br.data); bm.free()

# ---- enseigne : agrandie (x1.12, z1.10 depuis le bas), avancee, legerement emissive
en=O['Enseigne_hotel']
bm=bmesh.new(); bm.from_mesh(en.data); mw=en.matrix_world; inv=mw.inverted()
cx=(37.89+49.46)/2
for v in bm.verts:
    w=mw@v.co; w.x=cx+(w.x-cx)*1.12; w.z=8.42+(w.z-8.42)*1.10; w.y-=0.06; v.co=inv@w
bm.to_mesh(en.data); bm.free()
em=bpy.data.materials['Enseigne bilingue rectifiee']; nt=em.node_tree; b=nt.nodes['Principled BSDF']
tex=[n for n in nt.nodes if n.type=='TEX_IMAGE'][0]
nt.links.new(tex.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=0.35
# cadre clair autour de l'enseigne (lisible comme sur la reference)
x0,x1=cx-(49.46-37.89)/2*1.12-0.12,cx+(49.46-37.89)/2*1.12+0.12; z0,z1=8.30,8.42+(11.11-8.42)*1.10+0.10
V=[];F=[]
for (a0,a1,b0,b1) in [(x0,x1,z0,z0+0.12),(x0,x1,z1-0.12,z1),(x0,x0+0.12,z0,z1),(x1-0.12,x1,z0,z1)]:
    v,f=prism([(a0,b0),(a1,b0),(a1,b1),(a0,b1)],-6.30,-6.0); off=len(V); V+=v; F+=[[i+off for i in q] for q in f]
add_mesh('Cadre_enseigne',V,F,bpy.data.materials['Garde corps aluminium patine'])

# ---- aile accueil : nez de dalle saillant au-dessus du rez (ligne d'ombre du porte-a-faux)
V=[];F=[]
v,f=prism([(30.0,3.75),(57.3,3.75),(57.3,4.25),(30.0,4.25)],-6.35,-4.6); V+=v; F+=f
add_mesh('Nez_dalle_accueil',V,F,bpy.data.materials['Enduit ivoire photo'])

bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_image_format='AUTO',export_apply=True)
tot=sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=='MESH' for p in o.data.polygons)
print('TRIS',tot)
