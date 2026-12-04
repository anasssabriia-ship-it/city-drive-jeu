from pathlib import Path
import math,sys,bpy
from mathutils import Vector
D=Path(__file__).resolve().parent
R=D.parents[1];out=R/'resultats_codex/hotel_barcelo_casablanca'
sys.path.insert(0,str(R/'tools/facade_kit'));from kit import Kit
k=Kit('Barceló Casablanca')
for name,col,r,m in [('Porcelaine',(.85,.86,.90),.42,0),('Joint',(.55,.57,.60),.65,0),('Profil',(.028,.039,.046),.27,.55),('Bleu',(.055,.218,.44),.13,.42),('Balcon',(.064,.27,.54),.12,.4),('Bronze',(.26,.17,.08),.31,.58),('Toiture',(.40,.42,.43),.78,0),('Laiton',(.74,.49,.20),.35,.35),('Lettrage',(.96,.95,.9),.29,.17)]:
 k.couleur(name,col,r,metal=m)
k.couleur('Champagne',(.39,.30,.21),.34,metal=.6)
k.couleur('Spot',(.99,.74,.40),.22)
spot=k.mats['Spot'][0].node_tree.nodes['Principled BSDF']
spot.inputs['Emission Color'].default_value=(1,.52,.18,1)
spot.inputs['Emission Strength'].default_value=4
k.couleur('Verre clair',(.55,.72,.84),.09,coat=.45)
k.mats['Verre clair'][0].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.16
k.mats['Verre clair'][0].surface_render_method='DITHERED'
for n in ('pierre','hall','mezzanine'): k.image(n,str(D/(n+'.jpg')),.66,emission=.24 if n!='pierre' else 0)
k.echelle['pierre']=(4.8,1.05)
UV=[(0,0),(1,0),(1,1),(0,1)]
F=(1,0)
def box(a,b,c,d,z,h,m):k.boite((0,0),F,a,z,b,h,-d,-c,m)
def skin(o,d,L,z,h,holes,mat):
 k.mur_perce(o,d,L,z,h,holes,mat)
def bays(o,d,L,z,h,count,mat='Porcelaine'):
 span=L/count
 cuts=[(i*span+.42,z+.71,(i+1)*span-.42,h-.60) for i in range(count)]
 skin(o,d,L,z,h,cuts,mat)
 for a,lo,b,hi in cuts:k.fenetre(o,d,a,lo,b,hi,mat,prof=.27,cadre='Profil',verre='Bleu',nv=2,nh=0,appui=False)
def slab(x1,x2,y1,y2,z,h,m):box(x1,x2,y1,y2,z,h,m)
# Podium: open bays with reveals and a photographic backdrop behind the entrance geometry.
lo,hi=-15,15
openings=[(-6.8,0,6.8,5.6),(-6.8,6.8,6.8,10.45)]
skin((lo,-2),F,30,0,11,[(a-lo,b,c-lo,d) for a,b,c,d in openings],'pierre')
for a,z,b,h in openings:
 for x in (a,b):box(x-.075,x+.075,-2.16,-.6,z,h,'Profil')
 k.quad((0,0),F,a,z,b,h,.63,'hall' if z==0 else 'mezzanine',UV)
 for x in (a,b-.12):box(x,x+.12,-2.14,-.59,z,h,'Champagne')
 box(a,b,-2.14,-.59,h-.12,h,'Champagne')
 if z==0:box(a,b,-2.13,-.59,z,z+.055,'Toiture')
 box(a,b,-2,-1.82,h-.10,h,'Profil')
for x in (-15,14.8):box(x,x+.2,-2,15,0,11,'pierre')
box(-15,15,14.8,15,0,11,'pierre')
box(-15,15,-2,15,10.65,11,'Porcelaine')
box(-16,16,-4.8,15,10.96,11.50,'Porcelaine')
# Revolving door with curved bronze header and fixed sidelights.
for i in range(24):
 a=i*math.tau/24;b=(i+1)*math.tau/24
 def pt(t,z):return (2.25*math.cos(t),-1.6+1.50*math.sin(t),z)
 k.face([pt(a,3.8),pt(b,3.8),pt(b,4.14),pt(a,4.14)],'Bronze')
 if i%4==0:
  x,y,_=pt(a,0);box(x-.04,x+.04,y-.04,y+.04,0,3.8,'Profil')
for angle in (0,120,240):
 t=math.radians(angle+18)
 end=(2.12*math.cos(t),-1.6+1.40*math.sin(t))
 k.face([(0,-1.6,.08),(*end,.08),(*end,3.8),(0,-1.6,3.8)],'Verre clair')
box(-.045,.045,-1.645,-1.555,0,3.80,'Bronze')
box(-16,16,-4.8,0,10.91,10.96,'Champagne')
for x in (-12.5,-8.4,-3.3,3.3,8.4,12.5):
 for radius,z,mat in ((.17,10.898,'Bronze'),(.115,10.895,'Spot')):
  k.face([(x+radius*math.cos(-a*math.tau/16),-3.85+radius*math.sin(-a*math.tau/16),z) for a in range(16)],mat)
# Sixteen slender ribbon windows and recessed glazed loggias. Each ribbon cuts through the front face.
base=14.1;pitch=2.62;roof=base+16*pitch
box(-11.8,11.8,-.4,14,11.50,base,'Porcelaine')
for row in range(16):
 z=base+row*pitch;h=z+pitch
 cut=(2.65,z+.88,15.0,z+1.90)
 skin((-5,0),F,16.9,z,h,[cut],'Porcelaine')
 k.fenetre((-5,0),F,*cut,'Porcelaine',prof=.36,cadre='Profil',verre='Bleu',nv=10,nh=0,appui=False,ep=.055)
 for x in (-3.73,-.60,2.50,5.60,8.70,10.94):
  for bot,cap in [(z,z+.88),(z+1.90,h)] if -2.35<x<10 else [(z,h)]:
   box(x,x+.023,-.012,0,bot,cap,'Joint')
 box(-5,11.9,-.009,0,z,z+.012,'Joint')
 bays((11.9,0),(0,1),14,z,h,3)
 bays((11.9,14),(-1,0),23.55,z,h,5)
for row in range(13):
 balcony_pitch=(roof-base)/13
 z=base+row*balcony_pitch;h=z+balcony_pitch
 box(-12,-5,-.62,12.6,z,z+.55,'Porcelaine')
 box(-11.98,-5,-.605,12.57,z-.065,z,'Champagne')
 k.quad((0,1.24),F,-11.65,z+.28,-5,h,0,'Balcon')
 for x in (-11.65,-8.45,-5.06):box(x,x+.07,1.14,1.24,z+.28,h,'Profil')
 k.garde_corps([(-11.82,1.20),(-11.82,-.36),(-5.03,-.36)],z+.55,.85,'verre','Profil','Verre clair')
 bays((-11.65,14),(0,-1),12.76,z,h,3)
box(-11.9,12,-.1,14.1,roof,roof+.24,'Porcelaine')
for x in (-11.34,-5.30):box(x,x+.16,.90,2,roof+.24,roof+1.8,'Profil')
box(-12.15,-4.85,-.76,8,roof+1.80,roof+2.10,'Porcelaine')
for x1,x2,y,z in [(-12,-5,-.56,roof+2.10),(-5,11.8,.12,roof+.24)]:
 box(x1,x2,y,y+.036,z+.32,z+.36,'Profil')
 for i in range(7):
  x=x1+(x2-x1)*i/6;box(x,x+.026,y,y+.04,z,z+.35,'Profil')
def letters(x,y,z,width):
 c=bpy.data.curves.new('Enseigne','FONT');c.body='Barceló Casablanca';c.align_x='CENTER';c.extrude=.023;c.bevel_depth=.006
 ob=bpy.data.objects.new(c.body,c);bpy.context.scene.collection.objects.link(ob);c.materials.append(k.mats['Lettrage'][0]);ob.rotation_euler.x=math.pi/2;ob.location=(x,y,z)
 bpy.context.view_layer.update();scale=width/ob.dimensions.x;ob.scale=(scale,scale,scale)
 bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH')
box(-11.8,11.8,-.46,-.39,11.50,13.99,'Champagne')
letters(0,-.60,11.85,21.5);letters(10.65,-2.18,4.76,6.1)
k.exporter(str(out/'hotel_barcelo_casablanca.glb'))
