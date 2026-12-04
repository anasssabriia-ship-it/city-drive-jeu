import bpy, json
import numpy as np
from mathutils import Vector
from pathlib import Path

path = r"C:\dev\game\assets\characters\morocco\morocco.glb"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
mesh = next(o for o in bpy.context.scene.objects if o.type == "MESH")
images = [n.image for m in mesh.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
diffuse = next(i for i in images if "diffuse" in i.name.lower())
pixels = diffuse.pixels[:]
w, h = diffuse.size
uv = mesh.data.uv_layers.active.data
rows = {"bounds": [list(mesh.matrix_world @ Vector(c)) for c in mesh.bound_box], "zones": {}}
zones = {
    "head_top": lambda p: p.z > 1.48,
    "head_front": lambda p: 1.34 < p.z < 1.73 and p.y < -.02 and abs(p.x) < .24,
    "shirt_front": lambda p: 1.03 < p.z < 1.58 and p.y < -.04 and abs(p.x) < .43,
    "shirt_back": lambda p: 1.03 < p.z < 1.58 and p.y > .04 and abs(p.x) < .43,
    "shirt_sides": lambda p: 1.03 < p.z < 1.58 and abs(p.x) > .27 and abs(p.x) < .49,
    "skin_arms": lambda p: .87 < p.z < 1.51 and abs(p.x) > .26 and abs(p.x) < .65,
}
for name in zones:
    rows["zones"][name] = {"total": 0, "red": 0, "dark": 0, "skin": 0, "samples": [], "bounds": [1e9,1e9,1e9,-1e9,-1e9,-1e9], "uv_bounds": [1e9,1e9,-1e9,-1e9]}
mask_names = ["head_top_dark", "shirt_front_red", "shirt_back_red", "shirt_side_red"]
masks = {name: np.zeros((h,w),dtype=np.uint8) for name in mask_names}

def fill_triangle(mask, uvs):
    q=np.array([[p.x*w,p.y*h] for p in uvs],dtype=np.float64)
    x0=max(0,int(np.floor(q[:,0].min())));x1=min(w-1,int(np.ceil(q[:,0].max())))
    y0=max(0,int(np.floor(q[:,1].min())));y1=min(h-1,int(np.ceil(q[:,1].max())))
    if x1<x0 or y1<y0:return
    xs,ys=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
    den=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
    if abs(den)<1e-8:return
    a=((q[1,1]-q[2,1])*(xs-q[2,0])+(q[2,0]-q[1,0])*(ys-q[2,1]))/den
    b=((q[2,1]-q[0,1])*(xs-q[2,0])+(q[0,0]-q[2,0])*(ys-q[2,1]))/den
    c=1-a-b
    sub=mask[y0:y1+1,x0:x1+1]
    sub[(a>=-1e-4)&(b>=-1e-4)&(c>=-1e-4)]=255
for face in mesh.data.polygons:
    pts = [mesh.matrix_world @ mesh.data.vertices[i].co for i in face.vertices]
    center = sum(pts, Vector()) / len(pts)
    normal = mesh.matrix_world.to_3x3() @ face.normal
    uvs = [uv[i].uv for i in face.loop_indices]
    u = sum(p.x for p in uvs)/len(uvs); v=sum(p.y for p in uvs)/len(uvs)
    x = max(0,min(w-1,int(u*w))); y=max(0,min(h-1,int(v*h)))
    ix=4*(y*w+x); color=[pixels[ix+k] for k in range(3)]
    is_red=color[0]>color[1]*1.35 and color[0]>color[2]*1.2 and color[0]>.08
    is_dark=max(color)<.10
    is_skin=color[0]>color[1]*1.08 and color[1]>color[2]*1.08 and color[1]>.08 and color[0]<.95
    if center.z>1.58 and abs(center.x)<.22 and max(color)<.10:
        fill_triangle(masks["head_top_dark"],uvs)
    if 1.03<center.z<1.58 and abs(center.x)<.34 and is_red:
        if normal.y<-.3:fill_triangle(masks["shirt_front_red"],uvs)
        elif normal.y>.3:fill_triangle(masks["shirt_back_red"],uvs)
        elif abs(normal.x)>.3:fill_triangle(masks["shirt_side_red"],uvs)
    for name,predicate in zones.items():
        z=rows["zones"][name]
        if predicate(center):
            z["total"]+=1; z["red"]+=int(is_red); z["dark"]+=int(is_dark); z["skin"]+=int(is_skin)
            if len(z["samples"])<8:z["samples"].append({"p":[round(a,3) for a in center],"n":[round(a,2) for a in normal],"uv":[round(u,3),round(v,3)],"rgb":[round(c,2) for c in color]})
            b=z["bounds"]
            for j,a in enumerate((center.x,center.y,center.z)): b[j]=min(b[j],a); b[j+3]=max(b[j+3],a)
            ub=z["uv_bounds"]
            ub[0]=min(ub[0],min(p.x for p in uvs));ub[1]=min(ub[1],min(p.y for p in uvs));ub[2]=max(ub[2],max(p.x for p in uvs));ub[3]=max(ub[3],max(p.y for p in uvs))
out=Path(r"C:\dev\game\resultats_codex\personnage_reference_match_20261203\region_samples.json")
out.write_text(json.dumps(rows,indent=2),encoding="utf-8")
for name,array in masks.items():
    image=bpy.data.images.new(name,width=w,height=h,alpha=False,float_buffer=False)
    rgba=np.empty((h,w,4),dtype=np.float32);gray=array.astype(np.float32)/255.0
    rgba[:,:,:3]=gray[:,:,None];rgba[:,:,3]=1.0
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw=str(out.parent/(name+".png"));image.file_format="PNG";image.save()
print("Wrote",out)
