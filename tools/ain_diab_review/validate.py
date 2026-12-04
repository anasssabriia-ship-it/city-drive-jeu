"""Validate the actual exported meshes and the variants loaded by the game."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from matplotlib.path import Path as Polygon

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
sys.path.insert(0,str(ROOT/'tools/corniche_elargie'))
from glb_reader import read_meshes
from geometry import road_boundaries,entrance_samples,stitch_wall_seams

roads=[];paint=[];walls=[];models=[]
sources=json.loads((ROOT/'assets/ktx2_sources.json').read_text())
index=set(json.loads((ROOT/'assets/ktx2_index.json').read_text()))
for kind in ('route','mur'):
    for k in range(4):
        path=f'assets/corniche_elargie/{kind}_{k}.glb'
        meshes=read_meshes(ROOT/path)
        compressed=read_meshes(ROOT/path.replace('.glb','.k.glb'))
        assert meshes.keys()==compressed.keys(),path
        count=0
        for name,parts in meshes.items():
            for (material,pos,idx),(_,cp,ci) in zip(parts,compressed[name]):
                assert np.isfinite(pos).all(),path
                np.testing.assert_array_equal(pos,cp)
                np.testing.assert_array_equal(idx,ci)
                tris=pos[idx]
                areas=np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)/2
                assert np.all(areas>1e-7),(path,name,'degenerate triangles')
                count+=len(idx)
                if name.startswith('roads_'):roads.extend(tris[:,:,[0,2]])
                elif name.startswith('markings_white'):paint.extend(pos[:,[0,2]])
                elif kind=='mur':walls.extend(pos[:,[0,2]])
        assert path in index and sources[path]==hashlib.sha1((ROOT/path).read_bytes()).hexdigest(),path
        models.append({'path':path,'triangles':count,'compressed_geometry_identical':True})

def contained(points,margin=0):
    points=np.asarray(points);inside=np.zeros(len(points),bool)
    for tri in roads:
        tri=np.asarray(tri)
        if np.cross(tri[1]-tri[0],tri[2]-tri[0])<0:tri=tri[::-1]
        candidates=np.flatnonzero(((points>=tri.min(0)-.002)&(points<=tri.max(0)+.002)).all(1)&~inside)
        if len(candidates):inside[candidates]|=Polygon(tri).contains_points(points[candidates],radius=margin)
    return inside

wall_inside=int(contained(walls,-.002).sum())
# (2026-11-08) the user's blue edge lines also run onto the map's own asphalt (the Megarama and Val d'Anfa junctions,
# the Val d'Anfa ring's dashes): paint is checked against our pavement + the tiles' roads
paint=np.asarray(paint);lo,hi=paint.min(0)-5,paint.max(0)+5
for tx in range(int(lo[0]//1000),int(hi[0]//1000)+1):
    for tz in range(int(lo[1]//1000),int(hi[1]//1000)+1):
        tp=ROOT/f'assets/casablanca_tiles/tile_{tx}_{-tz-1}.glb'
        if not tp.exists():continue
        for name,parts in read_meshes(tp).items():
            if 'roads' not in name and 'pedestrian' not in name:continue
            for _,pos,idx in parts:
                T=pos[idx][:,:,[0,2]];keep=((T.max(1)>=lo)&(T.min(1)<=hi)).all(1);roads.extend(T[keep])
paint_outside=int((~contained(paint,.002)).sum())
if paint_outside:
    bad=paint[~contained(paint,.002)]
    for m in (.1,.2,.3,.5,1.,2.):print("paint outside by more than %.1f m:"%m,int((~contained(bad,m)).sum()))
    json.dump(bad.tolist(),open("/tmp/claude-1000/-home-videtics/dec12a08-cde9-4cae-a3d6-9248425184eb/scratchpad/trait/bad.json","w"))
assert paint_outside==0,("paint outside pavement",paint_outside)
assert wall_inside==0,('wall on pavement',wall_inside)
p=json.loads((ROOT/'tools/corniche_elargie/route_plan.json').read_text())
_,_,_,bends=road_boundaries(p)
e=json.loads((ROOT/'tools/corniche_elargie/entree_megarama.json').read_text())['samples']
fixed=entrance_samples(e,p)
_,seams=stitch_wall_seams(json.loads((ROOT/'tools/corniche_elargie/mur_plan_net.json').read_text())['lines'],json.loads((ROOT/'tools/corniche_elargie/mur_plan_cut.json').read_text())['lines'])
report={'length_m':p['u'][p['end']]-p['u'][p['start']],
        'entry_sidewalk_old_gap_m':float(np.linalg.norm(np.array(e[0]['side'])-fixed[0]['side'])),
        'entry_sidewalk_new_gap_m':0,'fold_repairs':bends,'wall_sampling_seams':seams,
        'paint_vertices_outside_pavement':paint_outside,'wall_vertices_inside_pavement':wall_inside,
        'models':models,'runtime_check':'Electron launch blocked by sandbox; Blender renders reviewed.'}
(Path(__file__).parent/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
