"""Plan comparison from the actual GLB paint triangles, not an in-game screenshot."""
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from glb_edit import Glb
OUT = ROOT/'render-backups/road_markings_20261110'
DEST = ROOT/'comparaisons/marquages_20261110'

def draw(ax, file, bounds):
    g = Glb(file)
    for select, color, order in [
        (lambda n:'roads_' in n, '#46494c',1),
        (lambda n:'sidewalks' in n, '#a8a9a4',0),
        (lambda n:n.startswith('markings_'), '#f3f1e7',2)]:
        triangles=[]
        for _,_,tri in g.triangles(select):
            q=tri[:,:,[0,2]]
            keep=(q[:,:,0].max(1)>bounds[0])&(q[:,:,0].min(1)<bounds[1])&(q[:,:,1].max(1)>bounds[2])&(q[:,:,1].min(1)<bounds[3])
            triangles.extend(q[keep])
        ax.add_collection(PolyCollection(triangles,facecolors=color,edgecolors='none',antialiased=False,zorder=order))
    ax.set(xlim=bounds[:2],ylim=bounds[2:],aspect='equal',facecolor='#747b68')
    ax.invert_yaxis(); ax.set_axis_off()

DEST.mkdir(exist_ok=True,parents=True)
views=[('boulevard','tile_-1_0.glb',(-215,-55,-200,-40)),
       ('depart','tile_0_0.glb',(480,640,-457,-297)),
       ('corniche','tile_-4_-1.glb',(-3373,-3213,838,998)),
       ('corniche_detail','assets/corniche_elargie/route_2.glb',(-4210,-4050,960,1120))]
for name,file,bounds in views:
    fig,axes=plt.subplots(1,2,figsize=(16,8),dpi=150,facecolor='#747b68')
    for ax,mode,label in zip(axes,['before','candidate'],['Avant','Après — tracés reconstruits']):
        draw(ax,OUT/mode/file,bounds);ax.set_title(label,fontsize=17)
    fig.suptitle('Vue de plan des vrais maillages — sans les bâtiments ni les ajouts de décor',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.95));fig.savefig(DEST/(name+'.jpg'),bbox_inches='tight');plt.close(fig)
    print(name,flush=True)
