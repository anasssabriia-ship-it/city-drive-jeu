"""Apply reference-specific kit and face paint to a copy of the playable GLB."""
import bpy, json, math
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT=Path(r"C:\dev\game")
OUT=ROOT/"resultats_codex"/"personnage_reference_match_20261203"
SRC=ROOT/"assets"/"characters"/"morocco"/"morocco.glb"
DST=OUT/"morocco_reference_refined.glb"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
mesh=next(o for o in bpy.context.scene.objects if o.type=="MESH")
mat=next(m for m in mesh.data.materials if m and m.use_nodes)
nodes=mat.node_tree.nodes
base=next(n for n in nodes if n.type=="TEX_IMAGE" and "diffuse" in n.image.name.lower())
img=base.image
W,H=img.size
src=np.array(img.pixels[:],dtype=np.float32).reshape(H,W,4)
all_images=[n.image for n in nodes if n.type=="TEX_IMAGE" and n.image]
mr_img=next(i for i in all_images if "metallic" in i.name.lower())
normal_img=next(i for i in all_images if "normal" in i.name.lower())
mr=np.array(mr_img.pixels[:],dtype=np.float32).reshape(H,W,4)
normal_pixels=np.array(normal_img.pixels[:],dtype=np.float32).reshape(H,W,4)
uvlayer=mesh.data.uv_layers.active.data
decals={n:np.array(bpy.data.images.load(str(OUT/n),check_existing=False).pixels[:],dtype=np.float32).reshape(1024,1024,4) for n in ["decal_maillot_face.png","decal_maillot_dos.png"]}
glasses_img=bpy.data.images.load(str(OUT/"decal_lunettes.png"),check_existing=False)
g=np.array(glasses_img.pixels[:],dtype=np.float32).reshape(384,512,4)

def decal_sample(arr,x,z):
    # Shirt decals were authored in x [-.32,.32], z [.95,1.65], image y is top-down.
    ix=np.clip(((x+.32)/.64*1023).astype(np.int32),0,1023)
    iy=np.clip(((z-.95)/.70*1023).astype(np.int32),0,1023)
    return arr[iy,ix]

def blend(dst,over):
    if dst.shape[:2]!=over.shape[:2]:
        raise ValueError(f"overlay mismatch dst={dst.shape} over={over.shape}")
    a=over[...,3:4]
    dst[...,:3]=dst[...,:3]*(1-a)+over[...,:3]*a

def tri_pixels(uvs):
    q=np.array([[p.x*W,p.y*H] for p in uvs],dtype=np.float64)
    x0=max(0,int(np.floor(q[:,0].min())));x1=min(W-1,int(np.ceil(q[:,0].max())))
    y0=max(0,int(np.floor(q[:,1].min())));y1=min(H-1,int(np.ceil(q[:,1].max())))
    if x1<x0 or y1<y0:return
    xs,ys=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
    den=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
    if abs(den)<1e-8:return
    a=((q[1,1]-q[2,1])*(xs-q[2,0])+(q[2,0]-q[1,0])*(ys-q[2,1]))/den
    b=((q[2,1]-q[0,1])*(xs-q[2,0])+(q[0,0]-q[2,0])*(ys-q[2,1]))/den
    c=1-a-b
    mask=(a>=-1e-4)&(b>=-1e-4)&(c>=-1e-4)
    if not mask.any():return
    return x0,x1,y0,y1,mask,a,b,c

changed={"front":0,"back":0,"side_green":0,"glasses":0,"scalp":0}
for poly in mesh.data.polygons:
    if len(poly.vertices)!=3: continue
    ids=list(poly.vertices); pts=[mesh.matrix_world@mesh.data.vertices[i].co for i in ids]
    center=sum(pts,Vector())/3
    normal=mesh.matrix_world.to_3x3()@poly.normal
    uvs=[uvlayer[l].uv.copy() for l in poly.loop_indices]
    # Only existing red jersey faces, keeping skin, jeans and green trim intact.
    uvcenter=sum(uvs,Vector((0,0)))/3
    ix=max(0,min(W-1,int(uvcenter.x*W))); iy=max(0,min(H-1,int(uvcenter.y*H)))
    col=src[iy,ix,:3]
    is_red=col[0]>col[1]*1.45 and col[0]>col[2]*1.25 and col[0]>.08
    z=center.z
    if is_red and 1.02<z<1.59:
        pix=tri_pixels(uvs)
        if pix:
            x0,x1,y0,y1,mask,a,b,c=pix
            X=(a*pts[0].x+b*pts[1].x+c*pts[2].x)
            Z=(a*pts[0].z+b*pts[1].z+c*pts[2].z)
            target=src[y0:y1+1,x0:x1+1]
            if normal.y<-.3 and abs(center.x)<.35:
                over=decal_sample(decals["decal_maillot_face.png"],X,Z)
                over[~mask,3]=0
                glyph=over[...,3]>.25
                mr_patch=mr[y0:y1+1,x0:x1+1]
                mr_patch[glyph,1]=.9;mr_patch[glyph,2]=0.0
                n_patch=normal_pixels[y0:y1+1,x0:x1+1]
                n_patch[glyph,:3]=np.array([.5,.5,1.0],dtype=np.float32)
                blend(target,over);changed["front"]+=int(np.sum((over[...,3]>.05)))
            elif normal.y>.3 and abs(center.x)<.35:
                # Back-facing UVs reverse the horizontal axis in the model's rest frame.
                over=decal_sample(decals["decal_maillot_dos.png"],-X,Z)
                over[~mask,3]=0
                blend(target,over);changed["back"]+=int(np.sum(over[...,3]>.05))
            if normal.y<-.3 and abs(center.x)<.35:
                # Flatten the old embossed metallic numeral under the new white print.
                center_zone=mask&(np.abs(X)<.085)&(Z>1.18)&(Z<1.43)
                mr_patch=mr[y0:y1+1,x0:x1+1]
                mr_patch[center_zone,1]=.88
                mr_patch[center_zone,2]=.0
                n_patch=normal_pixels[y0:y1+1,x0:x1+1]
                n_patch[center_zone,:3]=np.array([.5,.5,1.0],dtype=np.float32)
    # Shaved scalp: recolor only the dark curly cap at the crown. Leave brows/beard alone.
    if center.z>1.745 and abs(center.x)<.16 and center.y<.03 and is_red is False and max(col)<.13:
        pix=tri_pixels(uvs)
        if pix:
            x0,x1,y0,y1,mask,*_=pix
            target=src[y0:y1+1,x0:x1+1]
            # Warm skin tint; a small luminance lift removes the dark hair pattern.
            target[mask,:3]=np.clip(target[mask,:3]*np.array([1.62,1.36,1.19],np.float32)+np.array([.105,.075,.052],np.float32),0,1)
            changed["scalp"]+=int(mask.sum())

# Project the supplied glasses image into the front face UVs.
# Apply glasses only where front-facing skin texture on the head is present.
for poly in mesh.data.polygons:
    if len(poly.vertices)!=3:continue
    ids=list(poly.vertices);pts=[mesh.matrix_world@mesh.data.vertices[i].co for i in ids]
    center=sum(pts,Vector())/3; normal=mesh.matrix_world.to_3x3()@poly.normal
    if not (1.59<center.z<1.75 and center.y<-.025 and abs(center.x)<.14 and normal.y<-.25):continue
    uv=[uvlayer[l].uv.copy() for l in poly.loop_indices];pix=tri_pixels(uv)
    if not pix:continue
    x0,x1,y0,y1,mask,a,b,c=pix
    X=(a*pts[0].x+b*pts[1].x+c*pts[2].x); Z=(a*pts[0].z+b*pts[1].z+c*pts[2].z)
    ix=np.clip(((X+.16)/.32*511).astype(int),0,511); iy=np.clip(((Z-1.48)/.30*383).astype(int),0,383)
    over=g[iy,ix].copy(); over[~mask,3]=0
    target=src[y0:y1+1,x0:x1+1]; blend(target,over)
    changed["glasses"]+=int(np.sum(over[...,3]>.1))

img.pixels.foreach_set(src.ravel())
img.filepath_raw=str(OUT/"texture_diffuse_refined.png");img.file_format="PNG";img.save()
img.pack()
mr_img.pixels.foreach_set(mr.ravel());mr_img.pack()
normal_img.pixels.foreach_set(normal_pixels.ravel());normal_img.pack()
# The model exports one shared material for skin, kit and accessories; keep it non-metallic.
principled=next((n for n in nodes if n.type=="BSDF_PRINCIPLED"),None)
if principled:
    principled.inputs["Metallic"].default_value=0.0
    principled.inputs["Roughness"].default_value=.78
bpy.ops.export_scene.gltf(filepath=str(DST),export_format="GLB",export_animations=True,export_image_format="AUTO")
(OUT/"retouches_appliquees.json").write_text(json.dumps({"source":str(SRC),"candidate":str(DST),"modified_texture_pixels":changed},indent=2),encoding="utf-8")
print("CANDIDATE",DST,"CHANGES",changed,flush=True)
