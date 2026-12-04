"""Contrôle (2026-11-16) : longueur de grillage posée sur une chaussée ou un trottoir qui RESTE dans le jeu (tuiles
d'origine, moins la chaussée effacée et ce que vider_tuiles retire dans l'enclos)."""
import json, os, struct, numpy as np, shapely
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
pl=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'plan.json'))); L=LineString(pl['ligne']); Z=Polygon(pl['zone']).buffer(0)
EFF=unary_union([Polygon(p) for p in pl['chaussee_effacee']]).buffer(0)
EXP=r'C:\dev\game\export_unreal'; man=json.load(open(os.path.join(EXP,'manifeste.json'),encoding='utf8'))
G=L.buffer(3); tris=[]
for t in man['tuiles']:
    x0,x1,z0,z1=t['bornes']
    if not Polygon([(x0,z0),(x1,z0),(x1,z1),(x0,z1)]).intersects(G): continue
    F=os.path.join(EXP,t['fichier']); F=F+'.bak-20261114' if os.path.exists(F+'.bak-20261114') else F
    d=open(F,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; J=json.loads(d[20:20+n]); B0=20+n+8
    def vue(i):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; return B0+v.get('byteOffset',0)+a.get('byteOffset',0),a['count'],a['componentType']
    for nd in J['nodes']:
        if 'mesh' not in nd or not nd.get('name','').startswith(('map_5osm_roads','sidewalks')): continue
        me=J['meshes'][nd['mesh']]; po,pc,_=vue(me['primitives'][0]['attributes']['POSITION'])
        P=np.frombuffer(d[po:po+pc*12],'<f4').reshape(-1,3)[:,[0,2]].astype(float)
        for pr in me['primitives']:
            io,ic,it=vue(pr['indices']); I=np.frombuffer(d[io:io+ic*(2 if it==5123 else 4)],'<u2' if it==5123 else '<u4').reshape(-1,3)
            T=P[I]; c=T.mean(1)
            dedans3=shapely.contains_xy(Z,T[:,0,0],T[:,0,1])&shapely.contains_xy(Z,T[:,1,0],T[:,1,1])&shapely.contains_xy(Z,T[:,2,0],T[:,2,1])
            efface=dedans3 if nd['name'].startswith('sidewalks') else shapely.contains_xy(Z,c[:,0],c[:,1])
            k=shapely.contains_xy(G,c[:,0],c[:,1])&~shapely.contains_xy(EFF,c[:,0],c[:,1])&~efface
            tris+=[Polygon(q) for q in T[k] if abs((q[1]-q[0])[0]*(q[2]-q[0])[1]-(q[1]-q[0])[1]*(q[2]-q[0])[0])>1e-4]
x=L.intersection(unary_union(tris))
print('grillage sur rue/trottoir restants : %.1f m' % x.length)
for g in getattr(x,'geoms',[x]):
    if g.length>.5: print('  %.1f m près de'%g.length, np.round(g.centroid.coords[0],1))
