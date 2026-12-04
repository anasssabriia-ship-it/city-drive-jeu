"""Barcelo hotel reconstruction using the project's facade kit and 3D window method."""
from pathlib import Path
import sys,math,bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'resultats_codex/hotel_barcelo_casablanca'
sys.path.insert(0,str(ROOT/'tools/facade_kit'));from kit import Kit
k=Kit('Barceló Casablanca')
# PBR cladding borrowed from the established facade kit.
k.mur('Panneau clair',(.82,.83,.82),texture='panneau_blanc',taille=(1.35,1.35),patine=False)
k.mur('Basalte',(.32,.36,.41),texture='pierre',taille=(2.8,1.15),patine=False)
for n,c,r,m in [('Joints façade',(.52,.54,.55),.68,0),('Cadre',(.024,.043,.063),.31,.45),('Garde corps',(.32,.38,.43),.3,.65),('Sous-face',(.48,.47,.44),.66,0),('Lumière',(1,.64,.20),.35,0),('Entrée métal',(.09,.12,.13),.27,.55)]:k.couleur(n,c,r,metal=m)
k.verre('Verre bleu',(.045,.15,.29));k.verre('Verre hall',(.095,.16,.17))
F=(1,0);o=(0,0)
def box(a,b,y0,y1,z0,z1,n):k.boite(o,F,a,z0,b,z1,-y1,-y0,n)
def panel(a,b,z,t,y,n):k.quad(o,F,a,z,b,t,y,n)
def wall(a,b,z,t,y,n):k.quad(o,F,a,z,b,t,y,n)
def hotel_window(a,b,z,t,glass='Verre bleu'):
 # Wall is continuous and flush. Recess, backing and raised frame produce real legible windows.
 panel(a,b,z,t,.015,'Panneau clair')
 panel(a+.12,b-.12,z+.10,t-.10,-.115,'Verre bleu')
 for x0,x1,z0,z1 in [(a,a+.09,z,t),(b-.09,b,z,t),(a,b,z,z+.09),(a,b,t-.09,t)]:box(x0,x1,-.17,-.09,z0,z1,'Cadre')
 for x in [a+.34+i*.82 for i in range(max(0,int((b-a-.5)/.82)))]:box(x,x+.025,-.18,-.135,z+.1,t-.1,'Cadre')
# Main tower, thirteen compact office levels plus crown.
W=24;z0=12.4;pitch=3.48;levels=13;top=z0+levels*pitch
box(0,W,-.6,0,z0,top,'Panneau clair')
for row in range(levels):
 z=z0+row*pitch;hi=z+1.22
 # Dark recessed ribbon glazing, divided into consistent curtainwall bays.
 box(1.55,W-1.40,.01,.34,z+.72,hi+.09,'Cadre')
 count=17;step=(W-3)/count
 for i in range(count):
  a=1.56+i*step;b=a+step-.045
  panel(a,b,z+.82,hi-.04,-.355,'Verre bleu')
  box(a-.018,a+.026,-.39,-.35,z+.80,hi,'Cadre')
 beam=z+.70
 box(1.05,W-1.0,-.18,.10,beam,beam+.55,'Panneau clair')
 # Narrow ceramic joint grid in the continuous spandrel panels.
 for x in (4.8,9.6,14.4,19.2):box(x,x+.022,-.025,.01,z+.05,beam+.48,'Joints façade')
# Solid central vertical pier and balcony stack on the left side.
box(-.15,3.8,-.4,.15,z0,top,'Panneau clair')
for row in range(levels):
 z=z0+row*pitch
 a=-7.65;b=-.02
 box(a,b,-.88,0,z,z+.21,'Panneau clair')
 panel(a+.12,b-.12,z+.30,z+2.62,-.80,'Verre bleu')
 box(a,a+.075,-.88,-.73,z+.23,z+2.62,'Cadre')
 box(b-.075,b,-.88,-.73,z+.23,z+2.62,'Cadre')
 for x in [a+.30+i*.85 for i in range(9)]:box(x,x+.025,-.91,-.82,z+.25,z+2.60,'Cadre')
 box(a,b,-.94,-.79,z+2.55,z+2.61,'Garde corps')
# Roof penthouse and top cantilever.
box(-8.1,2.4,10.5,15.2,top,top+.48,'Panneau clair')
box(-8.05,2.35,10.5,15.2,top+.48,top+.57,'Garde corps')
for x in [-7.8+i*1.1 for i in range(9)]:box(x,x+.035,10.5,15.2,top+.5,top+.95,'Cadre')
box(-.3,W+.35,-.65,.4,top,top+.38,'Panneau clair')
# Dark stone podium, full-width glazed lobby, and automatic revolving entrance.
box(-3,W+3,-2.05,0,.15,z0,'Basalte')
# Lobby glass with a warm, softly lit interior plane behind it.
panel(4.0,20.0,.62,8.35,-2.16,'Verre hall')
box(4,20,-1.62,-1.51,.7,8.25,'Sous-face')
for x in [4.1+i*1.2 for i in range(14)]:box(x,x+.065,-2.24,-2.14,.6,8.35,'Entrée métal')
for z in (.70,2.35,4.2,6.1,8.30):box(4,20,-2.25,-2.13,z,z+.055,'Entrée métal')
panel(7.7,16.3,.2,3.95,-2.36,'Verre hall')
for x in (7.7,9.8,12,14.2,16.3):box(x,x+.065,-2.42,-2.34,.2,3.95,'Entrée métal')
# Deep white porte-cochère, repeated recessed downlights, hotel title above it.
box(-5.4,27.2,-7.2,.30,8.25,9.05,'Panneau clair')
box(-5.35,27.15,-7.16,.33,8.06,8.29,'Sous-face')
for x in (-3.8,.4,4.6,8.8,13,17.2,21.4,25):
 k.face([(x-.11,-3.0,8.19),(x+.11,-3.0,8.19),(x+.11,-2.96,8.19),(x-.11,-2.96,8.19)],'Lumière')
curve=bpy.data.curves.new('Barceló Casablanca','FONT');curve.body='Barceló Casablanca';curve.align_x='CENTER';curve.size=1.37;curve.extrude=.025;curve.bevel_depth=.008
label=bpy.data.objects.new('Barceló Casablanca',curve);bpy.context.scene.collection.objects.link(label);curve.materials.append(k.mats['Panneau clair'][0]);label.location=(12,-.29,9.2);label.rotation_euler=(math.pi/2,0,0)
# Keep a single editable mesh with the raised hotel lettering.
bmesh.ops.remove_doubles(k.bm,verts=k.bm.verts,dist=.0001);k.bm.to_mesh(k.me);k.bm.free();ob=bpy.data.objects.new('Hôtel Barceló Casablanca',k.me);bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);label.select_set(True);bpy.context.view_layer.objects.active=label;bpy.ops.object.convert(target='MESH');bpy.context.view_layer.objects.active=bpy.context.object;bpy.ops.object.join()
bpy.ops.export_scene.gltf(filepath=str(OUT/'hotel_barcelo_casablanca.glb'),export_format='GLB',export_yup=True,export_animations=False,export_tangents=False)
