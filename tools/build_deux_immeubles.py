"""Construction des deux immeubles à partir des élévations fournies."""
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
os.environ["BUILDING_V2_OUTPUT_ROOT"] = str(ROOT / "resultats_codex" / "deux_immeubles")
sys.path.insert(0, str(ROOT / "tools"))
from building_3d_common import Building


def build(key, ribbon):
    b = Building(key)
    batches = defaultdict(lambda: ([], []))
    palette = dict(enduit="e5cfad", pierre="d6c4aa", ivoire="f4e4c8", rose="c89480",
                   alu="a3abad", verre="587387", reflet="748795", ombre="454744",
                   volet="827f79", bois="785239", toit="a69e91")
    width, depth, floors = (29, 16, 7) if ribbon else (48, 18, 6)
    base, step = 5.1, 3.05
    top = base + floors * step
    side = 0

    def prism(mat, polygon, z, height):
        verts, faces = batches[mat]
        start, n = len(verts), len(polygon)
        for level in (z, z + height):
            for u, v in polygon:
                xy = ((u, -depth/2-v), (width/2+v, u), (-u, depth/2+v), (-width/2-v, -u))[side]
                verts.append((*xy, level))
        faces.extend([tuple(start+i for i in range(n)), tuple(start+n+i for i in reversed(range(n)))])
        for i in range(n):
            j = (i+1) % n
            faces.append((start+i, start+n+i, start+n+j, start+j))

    def box(mat, x, v, z, w, d, h):
        prism(mat, [(x-w/2,v-d/2),(x+w/2,v-d/2),(x+w/2,v+d/2),(x-w/2,v+d/2)], z,h)

    def window(x, z, w, h, v=0, variant=0):
        box("alu", x,v+.04,z,w,.1,h)
        box("reflet" if variant%4==0 else "verre",x,v+.105,z+.07,w-.14,.045,h-.14)
        for i in range(1, max(2,round(w/1.1))):
            box("alu",x-w/2+w*i/max(2,round(w/1.1)),v+.14,z+.04,.045,.05,h-.08)

    box("enduit",0,-depth/2,0,width,depth,top)
    box("toit",0,-depth/2,top,width-.35,depth-.35,.08)
    box("enduit",2,-depth*.63,top,4,3,1.25)
    for side in range(4):
        span = depth if side%2 else width
        box("ivoire",0,0,top,span,.28,.38)
        bays = (7 if ribbon else 11) if side%2==0 else 4
        pitch = span/bays
        for j in range(bays):
            x = -span/2 + (j+.5)*pitch
            w = pitch-.46
            entrance = j==bays//2 and side in (0,2)
            box("bois" if entrance else "volet",x,.06,0,w,.16,3.45)
            if entrance:
                window(x, .22, w*.75,2.95,.14)
            else:
                for k in range(1,26):
                    box("ombre",x,.15,k*.13,w,.035,.023)
            window(x,3.68,w,1.13)
            for f in range(floors):
                z = base+f*step
                sidewall = side%2==1
                balcony = (side==0 and (j in (0,1) if ribbon else j in (1,2,4,8,9,10))) or (side==2 and j in (1,bays-2))
                if ribbon and side==0 and j==1:
                    balcony=False
                window(x,z+.58,w*(.50 if sidewall else .92),1.53,variant=j+f)
                if balcony:
                    reach=1.12
                    rounded = ribbon and j==0
                    if rounded:
                        radius=w/2
                        outline=[(x-radius,0),(x+radius,0)]+[(x+radius*math.cos(i*math.pi/16),.22+reach*math.sin(i*math.pi/16)) for i in range(17)]
                        prism("ivoire",outline,z,.26)
                        for i in range(17):
                            a=i*math.pi/16
                            box("alu",x+radius*math.cos(a),.22+reach*math.sin(a),z+.26,.045,.045,.85)
                        for k in range(3):
                            arc=outline[2:]
                            prism("alu",arc+[(u,.22+(v-.22)*.95-.025) for u,v in reversed(arc)],z+.48+.29*k,.045)
                    else:
                        box("ivoire",x,.53,z,w,1.22,.28)
                        box("enduit",x,1.1,z+.28,w,.14,.37)
                        for k in range(3):
                            box("alu",x,1.1,z+.7+.18*k,w,.047,.045)
                        for dx in (-.47,0,.47):
                            box("alu",x+w*dx,1.1,z+.63,.047,.047,.49)
                elif side==0:
                    box("pierre" if ribbon else ("rose" if j in (5,6) else "ivoire"),x,.22,z,pitch if ribbon else w,.5,.66)
                if ribbon and side==0 and f>=4 and (j+f)%3:
                    for k in range(12):
                        box("alu",x+w*(k-5.5)/13,.17,z+.6,.033,.035,1.48)
                if (j+2*f+side)%7==2 and not balcony:
                    ax=x+w*.34
                    box("ivoire",ax,.28,z+.22,.77,.45,.53)
                    for k in range(5):
                        box("ombre",ax,.52,z+.29+k*.075,.53,.02,.032)
        box("pierre",0,.1,base-.19,span,.38,.23)
    for name,(verts,faces) in batches.items():
        rgb=bytes.fromhex(palette[name])
        color=tuple(((v/255+.055)/1.055)**2.4 for v in rgb)
        mat=b.mat(name,color,.28 if name in ("verre","reflet") else .78)
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(ob)
        b.add(ob,name,mat,name)
    b.export([width,depth,top+1.25],["face","côtés","arrière"],"Reconstitution procédurale selon la planche de référence.")
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    shading=scene.display.shading
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="WORLD"
    target=Vector((0,0,top*.49))
    bpy.ops.object.camera_add(location=(-width*.88,-width*1.8,top*1.16))
    camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=max(width*1.25,top*1.72)
    scene.camera=camera
    scene.render.resolution_x,scene.render.resolution_y=960,720
    scene.render.resolution_percentage=100
    scene.render.filepath=str(b.out/"apercu.png")
    bpy.ops.render.render(write_still=True)


build("immeuble_balcons_roses",False)
build("immeuble_bandeaux_angle",True)
