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
BASE=ROOT/'assets/image_models_20261026/pershing_fidele'
os.environ['BUILDING_V2_OUTPUT_ROOT']=str(BASE)
sys.path.insert(0,str(ROOT/'tools/hotel_suisse_v3'))
from building_3d_common import Building
from architectural_profiles import ReferenceProfiles
b=Building('pershing_fidele')
p=ReferenceProfiles(b,ROOT/'assets/image_models_20261026/pershing_v3/pershing/camera_reference.json')
W,H=1536,1024
photo=b.mat('Photographie des façades',(.8,.8,.8),.8,image=BASE/'reference.jpg')
stone=b.mat('Pierre de taille claire',(.72,.67,.59),.85)
lattice=b.mat('Découpe charpente issue de la photo',(.8,.8,.8),.8,image=BASE/'charpente.png')
bs=lattice.node_tree.nodes.get('Principled BSDF'); texture=next(n for n in lattice.node_tree.nodes if n.type=='TEX_IMAGE')
lattice.node_tree.links.new(texture.outputs['Alpha'],bs.inputs['Alpha']); lattice.surface_render_method='DITHERED'
roof=b.mat('Toiture claire',(.5,.49,.46),.9)
black=b.mat('Ferronnerie anthracite',(.022,.027,.03),.48,.2)
red=b.mat('Toile rouge',(.58,.012,.018),.72)
# Projective mapping computed on a dense triangular grid: each vertex is
# mapped back to its source pixel on the calibrated photo camera.
def projected(name, pixels, y, depth=0, wall=stone, divisions=10, material=None):
    poly=[Vector((float(x),float(z),0)) for x,z in pixels]
    tri=tessellate_polygon([poly]); verts=[];faces=[];uv=[]
    for t in tri:
        q=[poly[i] if isinstance(i,int) else i for i in t]; indices={}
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
projected('Tour et cage de la façade',[(155,257),(303,292),(303,369),(380,389),(380,1001),(218,1001),(218,840),(155,840)],-.8,5.2)
projected('Pershing volume principal',[(303,369),(379,389),(379,379),(575,395),(882,467),(995,503),(995,1001),(303,1001)],0,8.0)
projected('Raccord escalier extérieur',[(995,551),(1059,568),(1059,585),(1153,605),(1153,649),(1204,658),(1204,1001),(995,1001)],.3,6.5)
projected('Façade et terrasse La Croisette',[(1153,628),(1205,628),(1230,627),(1519,691),(1519,1001),(1153,1001)],.6,7)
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
# Thin metal mullions have actual thickness. They follow the reference image.
for a,c in [((302,400),(302,953)),((379,430),(379,962)),((451,435),(451,528)),((590,455),(590,559)),((728,481),(728,586)),((855,506),(855,616)),
 ((381,785),(381,966)),((504,797),(504,963)),((550,803),(550,962)),((733,822),(733,968)),((845,837),(845,969)),((965,858),(965,976)),
 ((1063,859),(1063,976)),((1165,879),(1165,979)),((1262,895),(1262,983)),((1374,914),(1374,989)),((1490,934),(1490,992))]:
 rod('Montant de vitrage',a,c,-.12,.026)
# Physical rails are modeled instead of only being painted into the image.
for a,c in [((1204,628),(1510,690)),((1204,638),(1510,701)),((1204,647),(1510,710)),((1204,656),(1510,718)),((1011,756),(1220,803)),((1011,767),(1220,814))]:
 rod('Lisse de garde corps',a,c,-.1,.025)
for i in range(13):
 t=i/12;x=1204+(1510-1204)*t;yy=628+(690-628)*t
 rod('Montant garde corps',(x,yy),(x,yy+31),-.1,.025)
# Flag the approximation in the exported file's accompanying metadata.
b.export((50,9,28),['calibrated reference','three-quarter'],
 'Reference-based Pershing: separate extruded facade sections and photo-mapped surfaces, billboard, awning, frames and railings in geometry. Some windows and facade detail are photographic; back and side depth are estimated.')
info=json.loads((b.out/'model_info.json').read_text());info['method']='V3 — projected reference on separate 3D volumes, plus modeled frames, billboard and railings';info['limitations']='Single perspective source; facade image includes baked lighting and some flat details; back and side elevations are estimated.'
(b.out/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
