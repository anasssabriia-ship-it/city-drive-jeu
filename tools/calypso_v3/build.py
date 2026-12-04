"""Refine the user's Calypso V2 GLB, preserving its actual architectural mesh."""
import sys,json,math
from pathlib import Path
from collections import defaultdict
import bpy,bmesh
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/calypso_v3';TEX=OUT/'textures'
SOURCE=ROOT/'assets/image_models_20261025/buildings_3d_v2/complexe_calypso/complexe_calypso_3d_v2.glb'
sys.path.insert(0,str(ROOT/'tools/hotel_suisse_v3'))
from building_3d_common import Building
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(SOURCE))
b=Building.__new__(Building);b.key='calypso_affine';b.out=OUT;b.groups=defaultdict(list);b.checks=[]
for o in list(bpy.context.scene.objects):
 if o.type!='MESH':continue
 if o.name in {'Parvis','Bardage_peint_3D','Terrasse_rouge','Enseignes'}:
  bpy.data.objects.remove(o,do_unlink=True);continue
 world=o.matrix_world.copy();o.parent=None;o.data.transform(world);o.matrix_world=Matrix.Identity(4)
 b.groups[o.name].append(o)
def lin(rgb):return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
front=b.mat('Fresque Calypso avant complète',(1,1,1),.82,image=TEX/'mural_front.jpg')
side=b.mat('Fresque roses latérale complète',(1,1,1),.82,image=TEX/'mural_side.jpg')
white=b.mat('Enduit photo ivoire',(1,1,1),.87,image=TEX/'white_plaster.jpg')
steel=b.mat('Menuiserie anthracite',lin((32,36,38)),.5,.18)
roof=b.mat('Tôle gris beige',(1,1,1),.72,.12,image=TEX/'roof_sheet.jpg')
blue=b.mat('Bandeau bleu fidèle',lin((32,94,129)),.54,.08)
red=b.mat('Toile rouge des terrasses',lin((181,20,36)),.86)
glass=b.mat('Vitrage sombre intérieur',lin((17,24,29)),.42,.08)
lower=b.mat('Peinture basse Calypso',(1,1,1),.87,image=TEX/'lower_front.jpg')
# A continuous painted cladding with shallow physical seams, rather than
# excessively deep slats interrupting the flowers and the lettering.
for i in range(12):
 z0=3.3+i*(4.54/12);h=4.54/12-.012
 ob=b.box('Bardage peint avant',(13.6,-.045,z0+h/2),(27.2,.06,h),front,'Fresques_3D');b.painted_uv(ob,'X',0,27.2,3.3,7.84)
 ob=b.box('Bardage peint latéral',(28.045,9.4,z0+h/2),(.06,17.2,h),side,'Fresques_3D');b.painted_uv(ob,'Y',.8,18,3.3,7.84)
# Preserve every existing opening, canopy surface and roof-light aperture.
for group,obs in list(b.groups.items()):
 if group=='Fresques_3D':continue
 for ob in obs:
  for slot in ob.material_slots:
   name=slot.material.name if slot.material else ''
   if group in {'Marquises','Nervures_marquises'}:slot.material=roof
   elif group in {'Bandeaux_bleus','Stores_commerces'}:slot.material=blue
   elif name.startswith('Enduit ivoire') or name.startswith('Beton peint clair'):slot.material=white
   elif name.startswith('Vitrage fume'):slot.material=glass
   elif name.startswith('Acier peint'):slot.material=steel
# Mural colour continues on the lower wall and solid door/piers, without
# filling or covering the real modeled glazing apertures.
for ob in b.groups.get('Murs',[]):
 idx=len(ob.data.materials);ob.data.materials.append(lower)
 uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
 for face in ob.data.polygons:
  coords=[ob.data.vertices[i].co for i in face.vertices]
  isfront=all(abs(v.y-.02)<.4 for v in coords) and max(v.x for v in coords)<28.1
  isside=all(abs(v.x-27.85)<.4 for v in coords) and max(v.y for v in coords)<18
  if not (isfront or isside):continue
  if min(v.z for v in coords)>3.3:continue
  face.material_index=idx
  for li in face.loop_indices:
   v=ob.data.vertices[ob.data.loops[li].vertex_index].co
   uv.data[li].uv=((v.x/27.2 if isfront else v.y/18),max(0,min(1,v.z/3.3)))
# The low front doors are painted in the photograph. Apply their local
# mural on the actual inset leaves, retaining the frames and depth.
for ob in b.groups.get('Vitrages',[]):
 idx=len(ob.data.materials);ob.data.materials.append(lower)
 uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
 for face in ob.data.polygons:
  coords=[ob.data.vertices[i].co for i in face.vertices]
  if max(v.z for v in coords)>3.05 or max(v.y for v in coords)>.65:continue
  if max(v.x for v in coords)>27.4:continue
  face.material_index=idx
  for li in face.loop_indices:
   v=ob.data.vertices[ob.data.loops[li].vertex_index].co;uv.data[li].uv=(v.x/27.2,.08+.82*max(0,min(1,v.z/2.85)))
# In the reference the front canopy starts after the leftmost painted bay.
for group in ('Marquises','Bandeaux_bleus'):
 for ob in b.groups.get(group,[]):
  for v in ob.data.vertices:
   if v.co.y<.01 and v.co.x<2: v.co.x=2
for group in ('Nervures_marquises','Poteaux_marquises'):
 for ob in b.groups.get(group,[]):
  bm=bmesh.new();bm.from_mesh(ob.data);remove=[v for v in bm.verts if v.co.x<1.99 and v.co.y<.01]
  if remove:bmesh.ops.delete(bm,geom=remove,context='VERTS')
  bm.to_mesh(ob.data);bm.free()
# The front canopy is cantilevered in the visible reference.
for ob in b.groups.get('Poteaux_marquises',[]):
 bm=bmesh.new();bm.from_mesh(ob.data)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y<0],context='VERTS');bm.to_mesh(ob.data);bm.free()
for ob in b.groups.pop('Stores_commerces',[]):bpy.data.objects.remove(ob,do_unlink=True)
for y0,y1 in ((18.4,25.1),(25.5,27.4),(28.1,30.6),(31.1,33.5)):
 b.mesh('Store bleu restaurant et boutiques',[(31.8,y0,2.9),(33.1,y0,2.6),(33.1,y1,2.6),(31.8,y1,2.9)],[(0,1,2,3)],blue,'Stores_commerces',.025)
 b.box('Lambrequin bleu',(33.1,(y0+y1)/2,2.54),(.04,y1-y0,.13),blue,'Stores_commerces')
# Street-facing shops: white restaurant, long blue awning, red terrace
# umbrellas, blue neighbour and coral/grey inset panels seen in the photo.
def panel_side(name,y0,y1,z0,z1,material,x=31.91):
 return b.mesh(name,[(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)],[(0,1,2,3)],material,'Détails_commerces',uv=[(0,0),(1,0),(1,1),(0,1)])
restaurant=b.mat('Lettres restaurant extraites',(1,1,1),.8,image=TEX/'restaurant_letters.jpg')
shop=b.mat('Affiche boutique bleue',(1,1,1),.8,image=TEX/'blue_shop_sign.jpg')
# Light, thin sign panels are fixed above the existing bays.
panel_side('Panneau blanc du restaurant',18.05,24.8,6.55,9.8,white)
panel_side('Partie visible des lettres restaurant',18.7,23.5,7.35,9.1,restaurant,31.93)
panel_side('Trumeau commercial bleu',25.1,27.1,3.3,9.8,blue)
panel_side('Affiche verticale bleue',25.15,27.05,2.9,4.7,shop,31.95)
coral=b.mat('Panneau corail',lin((185,111,94)),.85)
for y0,y1,mat in [(28,30.2,coral),(30.3,32.6,steel)]:panel_side('Panneau coloré sous fenêtres',y0,y1,6.55,7.1,mat)
# Roof canvas is concentrated over the restaurant, as in the reference.
for y in (20.5,23.7,26.9):
 b.umbrella(28.7,y,10.05,2.25,red,steel,square=True,group='Terrasses_rouges')
 for dx in (-1.45,1.45):
  for dy in (-1.45,1.45):b.box('Pied de tonnelle',(28.7+dx,y+dy,10.95),(.045,.045,1.8),steel,'Terrasses_rouges')
# Projecting balcony and umbrellas above the nearest shops.
b.box('Dalle balcon restaurant',(32.30,21.9,6.05),(1.0,7.5,.14),white,'Balcon_restaurant')
b.railing((32.85,18.2),(32.85,25.6),6.15,steel,height=.9,horizontal=4,group='Balcon_restaurant')
for y in (19.5,22.2,24.9):b.umbrella(32.4,y,6.15,1.85,red,steel,square=True,group='Terrasses_rouges')
# Add thin blue storefront pilasters and individual door handles.
for y in (18.6,21.1,25.1,27.5):b.box('Pilastre bleu boutique',(31.91,y,1.5),(.10,.13,2.9),blue,'Détails_commerces')
for y in (19.7,22.9,26.1,29.3,32.5):b.rod('Poignée boutique',(32.02,y,1.0),(32.02,y,1.5),.018,steel,'Poignées',8)
# Roof parapet on the left return of the restaurant.
b.box('Acrotère haut blanc',(24.2,18.12,11.35),(4.4,.22,2.7),white,'Acrotères')
# Rebuild vertical sign so all seven characters remain above the canopy.
for o in list(b.groups.get('Totem_Calypso',[])):bpy.data.objects.remove(o,do_unlink=True)
b.groups.pop('Totem_Calypso',None)
b.box('Totem vertical',(27.73,.23,5.4),(1.05,.28,5.45),steel,'Totem_Calypso',.025,math.pi/4)
for i,ch in enumerate('CALYPSO'):b.text('Lettre Calypso',ch,(27.86,.10,7.65-i*.67),.58,white,'Totem_Calypso',angle=math.pi/4)
for ob in b.groups['Totem_Calypso']:ob.location+=Vector((.45,-.45,0))
for material in (front,side,lower):material.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.08
b.export([32,35.4,12.7],['reference','three_quarter','clay'],
 'Existing Calypso V2 architectural geometry refined with rectified local mural textures, satin canopy materials, complete vertical sign, painted lower walls, restaurant signs and red awnings; no street, cars or palms.')
info=json.loads((OUT/'model_info.json').read_text());info['source_glb']=str(SOURCE);info['limitations']='Single-image reference, hidden parts and occluded restaurant details estimated. Original main dimensions preserved; no claim of exact geometric equivalence.';(OUT/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
