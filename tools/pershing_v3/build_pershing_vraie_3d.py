"""Pershing V3: photo surfaces on separated building volumes and modeled reliefs.
The reference is a single image: surfaces viewed from the source camera carry
projected pixels. Side and rear volumes are approximate, and part of the
facade detail is photographic, not recessed geometry.
"""
import json, math, os, sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'assets/image_models_20261026/pershing_vraie_3d'
SOURCE=ROOT/'assets/image_models_20261026/pershing_fidele'
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(BASE)
sys.path.insert(0,str(ROOT/'tools/hotel_suisse_v3'))
from building_3d_common import Building
from architectural_profiles import ReferenceProfiles
b=Building('pershing_vraie_3d')
p=ReferenceProfiles(b,ROOT/'assets/image_models_20261026/pershing_v3/pershing/camera_reference.json')
W,H=1536,1024
photo=b.mat('Photographie des façades',(.8,.8,.8),.8,image=SOURCE/'reference.jpg')
stone=b.mat('Pierre de taille claire',(.72,.67,.59),.85)
lattice=b.mat('Découpe charpente issue de la photo',(.8,.8,.8),.8,image=SOURCE/'charpente.png')
bs=lattice.node_tree.nodes.get('Principled BSDF'); texture=next(n for n in lattice.node_tree.nodes if n.type=='TEX_IMAGE')
lattice.node_tree.links.new(texture.outputs['Alpha'],bs.inputs['Alpha']); lattice.surface_render_method='DITHERED'
roof=b.mat('Toiture claire',(.5,.49,.46),.9)
black=b.mat('Ferronnerie anthracite',(.022,.027,.03),.48,.2)
red=b.mat('Toile rouge',(.58,.012,.018),.72)
# Projective mapping computed on a dense triangular grid: each vertex is
# mapped back to its source pixel on the calibrated photo camera.
def projected(name, pixels, y, depth=0, wall=stone, divisions=10, material=None, holes=()):
    def signed(loop):
        return sum(a[0]*c[1]-c[0]*a[1] for a,c in zip(loop,loop[1:]+loop[:1]))
    loops=[list(pixels)]+[list(h) for h in holes]
    if signed(loops[0])<0: loops[0].reverse()
    for loop in loops[1:]:
        if signed(loop)>0: loop.reverse()
    coords=[Vector((float(x),float(z),0)) for loop in loops for x,z in loop]
    poly=[[Vector((float(x),float(z),0)) for x,z in loop] for loop in loops]
    tri=tessellate_polygon(poly); verts=[];faces=[];uv=[]
    for t in tri:
        q=[coords[i] if isinstance(i,int) else i for i in t]; indices={}
        for i in range(divisions+1):
            for j in range(divisions+1-i):
                pt=q[0]+(q[1]-q[0])*(i/divisions)+(q[2]-q[0])*(j/divisions)
                indices[i,j]=len(verts);verts.append(p.point((pt.x,pt.y),y));uv.append((pt.x/W,1-pt.y/H))
        for i in range(divisions):
            for j in range(divisions-i):
                faces.append((indices[i,j],indices[i+1,j],indices[i,j+1]))
                if i+j<divisions-1:faces.append((indices[i+1,j],indices[i+1,j+1],indices[i,j+1]))
    ob=b.mesh(name,verts,faces,material or photo,'Photographies',uv=uv)
    if depth:
        front=[p.point(v,y) for v in pixels];back=[v+(v-p.loc)*(depth/(v.y-p.loc.y)) for v in front];n=len(front)
        # Real thickness and a closed back; no large rectangular slabs.
        sidefaces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        sidefaces.append(tuple(range(2*n-1,n-1,-1)))
        b.mesh(name+' profondeur',front+back,sidefaces,wall,'Volumes')
    return ob
# The exact silhouette is traced from the supplied image. Each portion is a
# separate volume, so the roof line and terrace no longer produce giant fins.
projected('Affiche latérale Toyota et retour',[(14,638),(62,596),(62,438),(155,369),(190,346),(190,1000),(14,1000)],-1.5,3.6)
projected('Tour et cage de la façade',[(155,257),(303,292),(303,1001),(218,1001),(218,840),(155,840)],-.8,5.2)
# The openings are traced on the original image and cut from their host
# surfaces. Every reveal and every pane is an independent mesh in depth.
MAIN=[
 ('Tour vitrage 1',[(306,411),(372,426),(372,545),(306,531)],'window',1),
 ('Tour vitrage 2',[(306,558),(372,573),(372,685),(306,672)],'window',1),
 ('Tour vitrage 3',[(306,708),(372,720),(372,842),(306,829)],'window',1),
 ('Tour porte',[(306,849),(372,860),(372,954),(306,947)],'door',1),
 ('Baie terrasse haute',[(455,435),(956,534),(956,625),(455,524)],'window',4),
 ('Baie centrale gauche',[(455,603),(586,629),(586,682),(455,661)],'window',1),
 ('Baie centrale milieu',[(606,658),(843,697),(843,724),(606,685)],'window',1),
 ('Baie centrale droite',[(858,683),(956,701),(956,742),(858,725)],'window',1),
 ('Vitrine centre gauche',[(516,807),(548,811),(548,957),(516,957)],'door',1),
 ('Entrée centrale',[(607,858),(641,861),(641,956),(607,956)],'door',1),
 ('Vitrine restaurant gauche',[(768,917),(810,917),(810,962),(768,961)],'window',1),
 ('Vitrine restaurant droite',[(862,921),(904,921),(904,962),(862,962)],'window',1),
]
LINK=[
 ('Raccord fenêtre étage',[(1000,594),(1030,602),(1030,655),(1000,649)],'window',1),
 ('Raccord petite fenêtre',[(1068,639),(1100,645),(1100,681),(1068,675)],'window',1),
 ('Entrée Croisette gauche',[(1078,859),(1150,871),(1150,972),(1078,972)],'door',1),
]
RIGHT=[
 ('Croisette fenêtre 1',[(1273,741),(1319,750),(1319,816),(1273,807)],'window',1),
 ('Croisette fenêtre 2',[(1335,753),(1380,761),(1380,827),(1335,819)],'window',1),
 ('Croisette fenêtre 3',[(1400,766),(1444,774),(1444,839),(1400,831)],'window',1),
 ('Croisette fenêtre 4',[(1464,778),(1504,786),(1504,851),(1464,844)],'window',1),
 ('Croisette porte 1',[(1172,880),(1223,890),(1223,975),(1172,975)],'door',1),
 ('Croisette porte 2',[(1269,895),(1314,903),(1314,979),(1269,978)],'door',1),
 ('Croisette porte 3',[(1339,907),(1383,915),(1383,982),(1339,981)],'door',1),
 ('Croisette porte 4',[(1410,920),(1454,928),(1454,985),(1410,984)],'door',1),
 ('Croisette porte 5',[(1475,933),(1505,940),(1505,987),(1475,986)],'door',1),
]
awning=[(548,774),(728,801),(767,844),(583,832)]
projected('Pershing volume principal',[(303,369),(379,389),(379,379),(575,395),(882,467),(995,503),(995,1001),(303,1001)],0,8.0,holes=[x[1] for x in MAIN]+[awning])
projected('Store bleu en avancée',awning,-.8,.16,black,8)
projected('Raccord escalier extérieur',[(995,551),(1059,568),(1059,585),(1153,605),(1153,649),(1204,658),(1204,1001),(995,1001)],.3,6.5,holes=[x[1] for x in LINK])
projected('Façade et terrasse La Croisette',[(1153,628),(1205,628),(1230,627),(1519,691),(1519,1001),(1153,1001)],.6,7,holes=[x[1] for x in RIGHT])
# Actual reveals connect each front opening to its recessed glazed plane.
# Their texture remains projected from the source image for fidelity.
def opening(name,q,front,kind,mullions):
    recess=.42 if kind=='window' else .30
    inner=front+recess
    frontpts=[p.point(v,front) for v in q]
    innerpts=[p.point(v,inner) for v in q]
    b.mesh(name+' tableau de baie',frontpts+innerpts,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],black,'Tableaux de baies')
    projected(name+' vitrage en retrait',q,inner,divisions=6)
    for i in range(4):
        b.rod(name+' dormant',frontpts[i],frontpts[(i+1)%4],.042,black,'Cadres et portes',8)
    for j in range(1,mullions+1):
        u=j/(mullions+1)
        a=p.bilinear(q,(u,0)); c=p.bilinear(q,(u,1))
        b.rod(name+' meneau',p.point(a,inner-.02),p.point(c,inner-.02),.035,black,'Cadres et portes',8)
    if kind=='door':
        a=p.point(p.bilinear(q,(.82,.52)),inner-.09);c=p.point(p.bilinear(q,(.82,.68)),inner-.09)
        b.rod(name+' poignée',a,c,.025,black,'Cadres et portes',8)
for group,y in [(MAIN,0),(LINK,.3),(RIGHT,.6)]:
    for n,q,kind,number in group: opening(n,q,y,kind,number)
# Fill the exposed narrow return between the left tower and its lower wing.
projected('Retour gauche',[(190,838),(218,838),(218,872),(190,872)],-1.0,.5)
# Lower left guard house is separate in front of the tower.
projected('Socle gauche',[(15,866),(218,870),(218,1001),(15,1001)],-2.0,3.5)
# A masked detail of the lattice preserves the small cross-braces visible
# in the source; it complements the modeled metal rods.
projected('Charpente découpée',[(303,52),(632,52),(632,405),(303,405)],-.5,material=lattice)
# Billboard and its supporting lattice remain independent objects.
projected('Panneau Toyota',[(194,152),(501,17),(501,261),(194,397)],-1.0,.14,black)
def rod(name,a,c,y,r=.025,mat=black,group='Détails en relief'):
    b.rod(name,p.point(a,y),p.point(c,y),r,mat,group,8)
for a,c in [((194,152),(501,17)),((501,17),(501,261)),((501,261),(194,397)),((194,397),(194,152))]:rod('Cadre panneau',a,c,-1.18,.05)
for a,c in [((304,339),(304,390)),((349,320),(349,390)),((402,297),(402,392)),((453,277),(453,397)),((502,261),(502,395)),((304,344),(506,392)),((304,371),(560,404)),((304,339),(402,390)),((349,320),(453,397)),((402,297),(502,395)),((501,53),(574,377)),((501,53),(632,404))]:rod('Charpente publicitaire',a,c,-.65,.045)
# The main lettering remains in the reference texture, avoiding doubled signs
# when the building is viewed obliquely.
# Physical rails are modeled instead of only being painted into the image.
for a,c in [((1204,628),(1510,690)),((1204,638),(1510,701)),((1204,647),(1510,710)),((1204,656),(1510,718)),((1011,756),(1220,803)),((1011,767),(1220,814))]:
 rod('Lisse de garde corps',a,c,-.1,.025)
for i in range(13):
 t=i/12;x=1204+(1510-1204)*t;yy=628+(690-628)*t
 rod('Montant garde corps',(x,yy),(x,yy+31),-.1,.025)
# Flag the approximation in the exported file's accompanying metadata.
b.export((50,9,28),['calibrated reference','three-quarter'],
 'Pershing V3 with actual openings, recessed photo-textured panes, frames and door handles; rails and billboard in geometry. Other facade details are photo-mapped; side and rear are approximate.')
info=json.loads((b.out/'model_info.json').read_text());info['method']='V3 — photo-textured volumes with cut openings, recessed panes, frames and handles';info['limitations']='Windows are not transparent and interior is not modeled; source shadows remain baked; sides and rear are estimates.'
(b.out/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
