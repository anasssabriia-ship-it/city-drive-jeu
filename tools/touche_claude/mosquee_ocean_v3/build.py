"""Claude's touch on Codex's tools/mosquee_ocean_v3/build.py (copied, original untouched):
the minaret follows the AI model the user supplied (base.obj, minaret = 210 m, 183 m/unit):
free-standing on the forecourt, its centre 27 m in front of the hall face, square turned
-37.5 deg about Z, 31 m shaft on a stepped plinth, wider 19 m lantern and dome. The terrace
is lengthened forward so the minaret stands on it; railings and lamps follow its edge.

V3 reconstruction of the user's ocean-front mosque reference.

Measured silhouette first, real recessed portals/arcades next. Existing Hassan
II geometry helpers are reused as functions, not its scene, dimensions or atlas.
The placed hybrid model and all map files are left untouched.
"""
import ast,json,math,sys,os
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix

ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tools'))
import silhouette_kit as kit
SRC=ROOT/'assets/image_models_20261030/mosquee_ocean_v3'
OUT=ROOT/'assets/models_touche_claude/mosquee_ocean_v3'
STAGE=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'final'
assert STAGE in ['silhouette','final']
DATA=json.loads((SRC/'silhouette.json').read_text())
K=DATA['frame']['metres_per_pixel'];PXC=724;PYB=781.5
fx=lambda px:(px-PXC)*K
fz=lambda py:(PYB-py)*K
bpy.ops.wm.read_factory_settings(use_empty=True)

# Load only the existing analytic geometry functions. Never execute the old
# builder (which would overwrite its GLB and bring its old measurements back).
tree=ast.parse((ROOT/'tools/mosquee_ocean_v3/geometry_helpers.py').read_text())
functions=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[])
ns=dict(bpy=bpy,bmesh=bmesh,math=math,json=json,os=os,Vector=Vector,Matrix=Matrix,
        XF=Matrix.Identity(4),meshes={},MATS={},TEX=str(SRC/'textures'),K=K,PXC=PXC,PYB=PYB,
        PROJ=(200,580,1245,783),TH=math.radians(26.8),NR=8,NT=16)
exec(compile(functions,'hassan2_geometry_helpers','exec'),ns)

PROJECTIONS={'front':(200,580,1245,783),'min_front':(669,194,778,649),'lantern':(689,103,757,195)}
def face(key,pts,want,uv='planar',tile=3.0):
    bm=ns['bm_of'](key);xf=ns['XF'];local=[Vector(p) for p in pts]
    vs=[bm.verts.new(xf@p) for p in local]
    try:f=bm.faces.new(vs)
    except ValueError:return
    f.normal_update()
    if f.normal.dot(xf.to_3x3()@Vector(want))<0:f.normal_flip();f.normal_update()
    layer=bm.loops.layers.uv.verify()
    for loop in f.loops:
        i=vs.index(loop.vert);p=local[i]
        if uv=='proj' and key in PROJECTIONS:
            l,t,r,b=PROJECTIONS[key];px=PXC+p.x/K;py=PYB-p.z/K
            loop[layer].uv=((px-l)/(r-l),1-(py-t)/(b-t))
        elif isinstance(uv,(list,tuple)):
            loop[layer].uv=uv[i]
        else:
            p=loop.vert.co;n=f.normal
            a,c=(p.x,p.y) if abs(n.z)>.7 else ((p.y,p.z) if abs(n.x)>abs(n.y) else (p.x,p.z))
            loop[layer].uv=(a/tile,c/tile)
    return f
ns['face']=face
box=ns['box'];wall=ns['wall'];ring=ns['ring'];sphere=ns['sphere'];dome=ns['dome'];mat=ns['mat'];srgb=ns['srgb']

def flush(tag):
    for key,bm in list(ns['meshes'].items()):
        if not bm.faces:bm.free();continue
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00005)
        bm.normal_update();me=bpy.data.meshes.new(tag+'_'+key);bm.to_mesh(me);bm.free();me.update()
        ob=bpy.data.objects.new(tag+'_'+key,me);bpy.context.scene.collection.objects.link(ob)
        me.materials.append(ns['MATS'][key])
        if key in ['gold','dome']:
            for p in me.polygons:p.use_smooth=True
    ns['meshes'].clear()

def tube(key,a,b,r=.12,n=10):
    a,b=Vector(a),Vector(b);d=b-a
    if d.length<1e-5:return
    direction=d.normalized();u=direction.cross(Vector((0,0,1)))
    if u.length<1e-5:u=Vector((1,0,0))
    u.normalize();v=direction.cross(u).normalized()
    for i in range(n):
        q0=u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n)
        q1=u*math.cos((i+1)*math.tau/n)+v*math.sin((i+1)*math.tau/n)
        face(key,[a+q0*r,a+q1*r,b+q1*r,b+q0*r],(q0+q1).normalized())
    # End caps; needed at lamp tops/finial/handrails, never open tubes.
    for center,sign in [(a,-1),(b,1)]:
        pts=[center+(u*math.cos(i*math.tau/n)+v*math.sin(i*math.tau/n))*r for i in range(n)]
        face(key,pts,direction*sign)

def roof(x0,x1,y0,y1,z0,ix0,ix1,iy0,iy1,z1,details=True):
    base=[Vector((x0,y0,z0)),Vector((x1,y0,z0)),Vector((x1,y1,z0)),Vector((x0,y1,z0))]
    top=[Vector((ix0,iy0,z1)),Vector((ix1,iy0,z1)),Vector((ix1,iy1,z1)),Vector((ix0,iy1,z1))]
    for i in range(4):
        j=(i+1)%4;e0,e1,t0,t1=base[i],base[j],top[i],top[j]
        along=(e1-e0).normalized();length=(e1-e0).length
        normal=(e1-e0).cross(t0-e0).normalized()
        if normal.z<0:normal=-normal
        up=normal.cross(along)
        if up.z<0:up=-up
        T=(t0-e0).dot(up);s0=(t0-e0).dot(along);s1=(t1-e0).dot(along)
        pts=[e0,e1,t1,t0]
        face('roof',pts,normal,[((p-e0).dot(along)/3,(p-e0).dot(up)/2) for p in pts])
        drop=Vector((0,0,-1.0))
        face('eave',[e0+drop,e1+drop,e1,e0],Vector((normal.x,normal.y,0)))
        if details:
            s=.3
            while s<length-.2:
                limit=T if s0<=s<=s1 else (T*s/max(s0,1e-4) if s<s0 else T*(length-s)/max(length-s1,1e-4))
                if limit>.3:
                    a=e0+along*s+normal*.025;b=a+up*limit
                    face('roof',[a-along*.10,a+normal*.10,b+normal*.10,b-along*.10],normal-along*.3)
                    face('roof',[a+normal*.10,a+along*.10,b+along*.10,b+normal*.10],normal+along*.3)
                s+=.65
            # Corbels under the deep eave, genuinely projecting below it.
            outward=Vector((normal.x,normal.y,0)).normalized()
            for k in range(1,int(length/3.2)):
                a=e0+along*(k*3.2)+drop
                inn=-outward*1.8
                face('eave',[a-along*.22,a+along*.22,a+along*.22+inn-Vector((0,0,.6)),a-along*.22+inn-Vector((0,0,.6))],Vector((0,0,-1)))
        tube('ridge',base[i]+Vector((0,0,.15)),top[i]+Vector((0,0,.15)),.22,8)
        tube('ridge',top[i]+Vector((0,0,.15)),top[j]+Vector((0,0,.15)),.18,8)
    # Flat part of the truncated roof, from which the upper hip rises.
    face('roof',top,(0,0,1),[(p.x/3,p.y/2) for p in top])

def framed_openings(key,y,x0,x1,z0,z1,ops,tag,proud=.3):
    wall(key,y,x0,x1,z0,z1,ops,side='stone')
    for o in ops:
        zj=o['top']-.912*o['w'];zc=zj+.56*o['w']*math.sin(ns['TH'])
        runs,_,_=ns['arch'](o['xc'],zj,o['w'])
        curve=runs[0]+runs[1][1:]+runs[2][1:]
        for a,b in zip(curve,curve[1:]):
            def outer(p):
                d=Vector((p[0]-o['xc'],p[1]-zc)).normalized()*.42
                return (p[0]+d.x,p[1]+d.y)
            ao,bo=outer(a),outer(b)
            face(key,[(a[0],y-proud,a[1]),(ao[0],y-proud,ao[1]),(bo[0],y-proud,bo[1]),(b[0],y-proud,b[1])],(0,-1,0),'proj')
            for p,q,sign in [(a,b,-1),(ao,bo,1)]:
                normal=Vector(((p[0]+q[0])/2-o['xc'],0,(p[1]+q[1])/2-zc))*sign
                face('stone',[(p[0],y,p[1]),(q[0],y,q[1]),(q[0],y-proud,q[1]),(p[0],y-proud,p[1])],normal)
        # Raised jambs connect to the curved archivolt.
        for side in [-1,1]:
            x=o['xc']+side*o['w']/2
            box('stone',x-.16,x+.16,y-proud,y,o.get('zb',z0),zj,back=False,bottom=True)

mat('front',tex='front',normal='front_n',nstrength=.32,rough=.83)
mat('min_front',tex='min_front',normal='min_front_n',nstrength=.55)
mat('lantern',tex='lantern',normal='lantern_n',nstrength=.5)
mat('stone',tex='stone',normal='stone_n',nstrength=.35)
mat('column',srgb((214,192,156)),rough=.78)
mat('stone_d',srgb((118,103,79)),rough=.9)
mat('roof',tex='roof_tiles',normal='roof_tiles_n',nstrength=.65,rough=.38)
mat('ridge',srgb((23,92,66)),rough=.4)
mat('eave',srgb((63,48,29)),rough=.85)
mat('dark',srgb((29,28,24)),rough=.88)
mat('green',srgb((14,89,67)),rough=.4)
mat('gold',srgb((195,151,59)),rough=.28,metal=.7)
mat('dome',srgb((222,207,176)),rough=.72)
mat('iron',srgb((34,39,36)),rough=.5,metal=.5)
mat('damp',srgb((68,66,49)),rough=.95)
mat('paving',srgb((202,185,155)),rough=.8)

# ---------------- Stage 1: measured massing ----------------
HX0,HX1=fx(205),fx(1239);HY=-7.5;BACK=100.5;H=fz(637)
UX0,UX1=fx(263),fx(1181);UY=.5;UH=fz(587)
half=31/2;MIN_Y=-7.5-27;MIN_ROT=-37.5;shaft_top=fz(194);shaft_start=fz(646)
platform=(fx(36),fx(1411),-74,119);bottom=fz(870)
kit.prism('Terrasse_dalle',kit.rr_loop(platform[0],platform[2],platform[1],platform[3],{}),-2,0,ns['MATS']['paving'])
kit.cornice('Terrasse_rive',kit.rr_loop(platform[0],platform[2],platform[1],platform[3],{}),-2,ns['MATS']['stone'],overhang=.25,height=1.2)

if STAGE=='silhouette':
    box('stone',HX0,HX1,HY,BACK,0,H,bottom=True)
    box('stone',UX0,UX1,UY,93,H,UH,bottom=True)
    box('stone',fx(475),fx(976),-24,HY,0,fz(707),bottom=True)
    # The isolated piles already affect the silhouette at sea level.
    count=76;bay=(platform[1]-platform[0])/count
    for i in range(count+1):
        x=platform[0]+i*bay;box('stone',x-.85,x+.85,-38,-30,bottom,-2,bottom=True)
else:
    # Main hall shell has no opaque front plane behind its recessed openings.
    face('stone',[(HX0,HY,H),(HX1,HY,H),(HX1,BACK,H),(HX0,BACK,H)],(0,0,1))
    portals=next(p for p in DATA['points'] if p['id']=='grands_portails')
    centers=portals['centres_px'];bounds=[HX0]+[(fx(a)+fx(b))/2 for a,b in zip(centers,centers[1:])]+[HX1]
    for i,(px,wp,py) in enumerate(zip(centers,portals['width_px'],portals['arch_top_px'])):
        op=dict(xc=fx(px),w=wp*K,top=fz(py),zb=0,depth=2.7,back=None,margin=1.2)
        framed_openings('front',HY,bounds[i],bounds[i+1],0,H,[op],'portal')
        # A separately cut door is inside the large recessed arch; its dark
        # panel is another 1.4 m behind the niche, with actual return surfaces.
        door=dict(xc=fx(px),w=26*K,top=fz(733 if i not in [2,3] else 729),zb=0,depth=1.4,back='dark',margin=.7)
        framed_openings('front',HY+2.7,bounds[i],bounds[i+1],0,H,[door],'door',.18)
    for px in [211,346,477,621,826,943,1078,1227]:
        x=fx(px);box('stone',x-.55,x+.55,HY-.6,HY,0,H-.7,front='front',bottom=True)
    kit.cornice('Corniche_salle',kit.rr_loop(HX0,HY,HX1,BACK,{}),H-.7,ns['MATS']['stone'],overhang=.65,height=.7)
    flush('Salle_portails')

    # Side and rear walls: proper openings on every view, estimated repeats.
    def secondary_face(length,xstart):
        n=max(4,round(length/14));bay=length/n
        ops=[dict(xc=xstart+(i+.5)*bay,w=min(6,bay*.6),top=22,zb=0,depth=1.5,back='dark',margin=.5) for i in range(n)]
        framed_openings('stone',0,xstart,xstart+length,0,H,ops,'secondary')
        box('stone',xstart,xstart+length,0,1,H-.6,H,back=False,bottom=True)
    for xf,length,xstart in [
        (Matrix.Translation((HX0,0,0))@Matrix.Rotation(-math.pi/2,4,'Z'),BACK-HY,-BACK),
        (Matrix.Translation((HX1,0,0))@Matrix.Rotation(math.pi/2,4,'Z'),BACK-HY,HY),
        (Matrix.Translation((0,BACK,0))@Matrix.Rotation(math.pi,4,'Z'),HX1-HX0,-HX1),
    ]:
        ns['XF']=xf;secondary_face(length,xstart)
    ns['XF']=Matrix.Identity(4);flush('Facades_estimees')

    # Upper gallery, with small real keyhole openings at the photographed
    # medallions. Its carved blind arc panels remain photographic relief.
    med=[339,438,539,611,828,916,998,1097]
    ops=[dict(xc=fx(px),w=2.5,top=fz(611),zb=H,depth=.9,back='green',margin=.4) for px in med]
    wall('front',UY,UX0,UX1,H,UH,ops)
    box('stone',UX0,UX1,UY,93,H,UH,back=True,nofront=True)
    for i in range(34):
        x=UX0+(i+.5)*(UX1-UX0)/34
        box('stone',x-.38,x+.38,UY-.05,UY+1,UH,UH+.5)
        sphere('stone',(x,UY+.4,UH+.5),.4,8,5)
    # The photo atlas painted the old minaret onto the hall face behind it:
    # plain stone facings now cover that strip on both storeys.
    box('stone',fx(663),fx(783),HY-.35,HY,0,H-.7,front='stone',bottom=True)
    box('stone',fx(669),fx(778),UY-.35,UY,H,UH,front='stone',bottom=True)
    flush('Galerie_superieure')

# Clerestory behind the deep roof eave, deliberately dark in the reference.
box('dark',fx(321),fx(1124),3,92,UH,fz(573),bottom=True)
roof(fx(317),fx(1128),5,92,fz(573),fx(393),fx(1056),25,72,fz(525),STAGE=='final')
box('dark',fx(531),fx(913),23,76,fz(552),fz(532),bottom=True)
roof(fx(521),fx(923),20,79,fz(531),fx(571),fx(873),34,65,fz(494),STAGE=='final')
flush('Toits_verts')

# ---------------- Signature: the minaret ----------------
# Built about its own axis as in Codex's script, then moved/turned as a whole.
before_minaret=set(bpy.data.objects.keys())
if STAGE=='silhouette':box('stone',-half,half,-half,half,0,shaft_top,bottom=True)
for h,z0,z1 in [(half+2.6,0,.8),(half+1.4,.8,1.6)]:box('stone',-h,h,-h,h,z0,z1,bottom=True)
if STAGE=='final':
    # Frame pilasters and a panel inset by 70 cm. Real arched niches cut
    # through the panel and terminate in a darker backing, rather than a decal.
    for angle in [0,math.pi/2,math.pi,3*math.pi/2]:
        ns['XF']=Matrix.Rotation(angle,4,'Z');yf=-half+.7
        ops=[]
        for px,py,w,zb in [(724,613,3.2,fz(644)),(699,628,2.0,fz(644)),(749,628,2.0,fz(644)),
                            (709,427,2.5,fz(444)),(739,427,2.5,fz(444)),
                            (696,336,2.1,fz(354)),(711,336,2.1,fz(354)),(725,336,2.1,fz(354)),(740,336,2.1,fz(354)),(754,336,2.1,fz(354))]:
            ops.append(dict(xc=fx(px),w=w,top=fz(py),zb=zb,depth=1.1,back='dark',margin=.18))
        # Distinct height bands keep vertically aligned windows from trying
        # to share a single horizontal wall partition.
        for z0,z1,rows in [(shaft_start,fz(452),ops[:3]),(fz(452),fz(371),ops[3:5]),(fz(371),fz(274),ops[5:])]:
            wall('min_front',yf,-half,half,z0,z1,rows,side='stone')
        upper=[dict(xc=x,w=1.5,top=fz(258),zb=fz(273),depth=1.1,back='dark',margin=.12) for x in [-8,-4,0,4,8]]
        wall('min_front',yf,-half,half,fz(274),shaft_top,upper,side='stone')
        for x0,x1 in [(-half,-half+2.4),(half-2.4,half)]:
            box('stone',x0,x1,-half,-half+1,shaft_start,shaft_top,front='min_front',bottom=True)
    ns['XF']=Matrix.Identity(4)
    # The foot extends down behind the porch, with its own recessed portal.
    for angle in [0,math.pi/2,math.pi,3*math.pi/2]:
        ns['XF']=Matrix.Rotation(angle,4,'Z')
        op=dict(xc=0,w=4.8,top=fz(690),zb=0,depth=2,back='dark',margin=.5)
        # Free-standing now: the photo atlas (porch arcades) would show, plain stone instead.
        wall('stone',-half,-half,half,0,shaft_start,[op])
    ns['XF']=Matrix.Identity(4)
    for py in [646,599,452,371,274,256,252,194]:
        z=fz(py)
        kit.cornice('Filet_minaret',kit.rr_loop(-half,-half,half,half,{}),z,ns['MATS']['stone'],overhang=.25,height=.25)
    flush('Minaret_panneaux_et_baies')

# Crown merlons affect the silhouette and belong in both stages.
def pointed_merlon(cx,cy,angle,z,width=3.4,height=6):
    u=Vector((math.cos(angle),math.sin(angle),0));n=Vector((math.sin(angle),-math.cos(angle),0));c=Vector((cx,cy,z))
    profile=[(-width/2,0),(width/2,0),(width/2,height*.42),(0,height),(-width/2,height*.42)]
    a=[c+u*x+Vector((0,0,h)) for x,h in profile];b=[p-n*.8 for p in a]
    face('stone',a,n);face('stone',list(reversed(b)),-n)
    for i in range(5):
        j=(i+1)%5;face('stone',[a[i],a[j],b[j],b[i]],u*((profile[i][0]+profile[j][0])/2)+Vector((0,0,1)))
for i in range(4):
    angle=i*math.pi/2;u=Vector((math.cos(angle),math.sin(angle),0));n=Vector((math.sin(angle),-math.cos(angle),0))
    for j in range(5):
        p=u*(-half+(j+.5)*2*half/5)+n*(half+.25)
        pointed_merlon(p.x,p.y,angle,shaft_top,width=3.7,height=5.9)

lanhalf=9.6;lan0=shaft_top+1.0;lan1=fz(104)
if STAGE=='silhouette':box('stone',-lanhalf,lanhalf,-lanhalf,lanhalf,lan0,lan1,bottom=True)
else:
    for angle in [0,math.pi/2,math.pi,3*math.pi/2]:
        ns['XF']=Matrix.Rotation(angle,4,'Z');y=-lanhalf
        a,b=fx(707),fx(741);z0,z1=fz(161),fz(119)
        box('stone',-lanhalf,a,y,y+1,lan0,lan1,front='lantern',bottom=True)
        box('stone',b,lanhalf,y,y+1,lan0,lan1,front='lantern',bottom=True)
        box('stone',a,b,y,y+1,lan0,z0,front='lantern',bottom=True)
        box('stone',a,b,y,y+1,z1,lan1,front='lantern',bottom=True)
        face('dark',[(a,y+2,z0),(b,y+2,z0),(b,y+2,z1),(a,y+2,z1)],(0,-1,0))
        # Clipped diagonal bars leave true holes in all four lantern screens.
        for slope in [-1,1]:
            c0=z0-(b-a) if slope>0 else z0
            c1=z1 if slope>0 else z1+(b-a)
            c=c0
            while c<c1:
                lo=max(a,a+(z0-c)/slope) if slope>0 else max(a,a+(z1-c)/slope)
                hi=min(b,a+(z1-c)/slope) if slope>0 else min(b,a+(z0-c)/slope)
                if hi>lo:
                    tube('stone',(lo,y+.55,c+slope*(lo-a)),(hi,y+.55,c+slope*(hi-a)),.13,6)
                c+=1.45
    ns['XF']=Matrix.Identity(4)
    kit.cornice('Couronne_lanternon',kit.rr_loop(-lanhalf,-lanhalf,lanhalf,lanhalf,{}),lan1-.3,ns['MATS']['green'],overhang=.55,height=.6)

dome('dome',(0,0,lan1+.3),9.6,48,16)
if STAGE=='final':
    for i in range(20):
        angle=i*math.tau/20
        for j in range(13):
            a0=j/13*math.pi/2;a1=(j+1)/13*math.pi/2
            a=(9.66*math.cos(a0)*math.cos(angle),9.66*math.cos(a0)*math.sin(angle),lan1+.3+9.66*math.sin(a0))
            b=(9.66*math.cos(a1)*math.cos(angle),9.66*math.cos(a1)*math.sin(angle),lan1+.3+9.66*math.sin(a1))
            tube('gold',a,b,.07,6)
tube('gold',(0,0,lan1+9.5),(0,0,210),.15,10)
for z,r in [(198.5,1.55),(202.6,1.10),(206.3,.60)]:sphere('gold',(0,0,z),r,20,12)
flush('Couronnement_minaret')
MXF=Matrix.Translation((0,MIN_Y,0))@Matrix.Rotation(math.radians(MIN_ROT),4,'Z')
for name in set(bpy.data.objects.keys())-before_minaret:
    ob=bpy.data.objects[name];ob.data.transform(MXF);ob.data.update()

if STAGE=='final':
    # Forward colonnades and the two tiled pavilion portals.
    for a,b,centres,widths in [(476,584,[497,532,566],[24,25,25]),
                               (858,975,[877,911,946],[25,24,25])]:
        ops=[dict(xc=fx(px),w=w*K,top=fz(724),zb=0,depth=1.4,back=None,margin=.35) for px,w in zip(centres,widths)]
        wall('front',-24,fx(a),fx(b),0,fz(707),ops,rear='stone')
        face('stone_d',[(fx(a),-22.6,fz(724)+.9),(fx(b),-22.6,fz(724)+.9),(fx(b),HY,fz(724)+.9),(fx(a),HY,fz(724)+.9)],(0,0,-1))
        face('stone',[(fx(a),-24,fz(707)),(fx(b),-24,fz(707)),(fx(b),HY,fz(707)),(fx(a),HY,fz(707))],(0,0,1))
        for px in [a]+[(u+v)/2 for u,v in zip(centres,centres[1:])]+[b]:
            ns['column'](fx(px),-24.45,fz(724)-.912*25*K)
    for a,b,px in [(584,663,621),(783,858,820)]:
        op=dict(xc=fx(px),w=34*K,top=fz(719),zb=0,depth=2.3,back=None,margin=.5)
        framed_openings('front',-24.8,fx(a),fx(b),0,fz(707),[op],'pavilion')
        wall('front',-20.8,fx(a),fx(b),0,fz(707),[dict(xc=fx(px),w=7.5,top=fz(739),zb=0,depth=.7,back='front',margin=.3)])
        box('green',fx(a),fx(b),-24.9,HY,fz(709),fz(707),bottom=True)
        box('stone',fx(a)-.2,fx(b)+.2,-25.2,HY,fz(707),fz(705),bottom=True)
    flush('Galerie_avant_ouverte')

    # Open foundation arcades: no box or photograph fills the water gaps.
    def foundation_face(x0,x1,y,count):
        bay=(x1-x0)/count
        ops=[dict(xc=x0+(i+.5)*bay,w=bay*.61,top=-4.6,zb=bottom,depth=5,back=None,margin=.15) for i in range(count)]
        wall('stone',y,x0,x1,bottom,-1.8,ops,side='stone')
        for i in range(count+1):
            x=x0+i*bay
            box('stone',x-.30,x+.30,y-.23,y+.9,bottom,-3.1,bottom=True)
            box('damp',x-.31,x+.31,y-.25,y+.95,bottom,bottom+3.0,bottom=True)
    foundation_face(platform[0],platform[1],platform[2],76)
    ns['XF']=Matrix.Translation((0,platform[3],0))@Matrix.Rotation(math.pi,4,'Z')
    foundation_face(-platform[1],-platform[0],0,76)
    ns['XF']=Matrix.Translation((platform[0],0,0))@Matrix.Rotation(-math.pi/2,4,'Z')
    foundation_face(-platform[3],-platform[2],0,32)
    ns['XF']=Matrix.Translation((platform[1],0,0))@Matrix.Rotation(math.pi/2,4,'Z')
    foundation_face(platform[2],platform[3],0,32)
    ns['XF']=Matrix.Identity(4);flush('Fondations_sur_piles')

    # Railings and individual lamps, never baked street props in the atlas.
    for x0,x1,y in [(platform[0]+1,platform[1]-1,platform[2]+1.5),(platform[0]+1,platform[1]-1,117.5)]:
        for z in [1.0,1.8]:tube('iron',(x0,y,z),(x1,y,z),.055,6)
        for i in range(int((x1-x0)/1.5)+1):
            x=x0+i*1.5;tube('iron',(x,y,.2),(x,y,1.9),.055,6)
    for px in [66,129,185,1262,1318,1375]:
        x=fx(px);y=platform[2]+3
        box('stone',x-.7,x+.7,y-.7,y+.7,0,.55,bottom=True)
        tube('iron',(x,y,.55),(x,y,10.7),.12,10)
        sphere('gold',(x,y,11.15),.35,10,6)
        for z,r in [(10.3,.4),(10.5,.65),(11,.45)]:
            box('iron',x-r,x+r,y-r,y+r,z,z+.12,bottom=True)
    flush('Garde_corps_et_lampadaires')

flush('Masse')
# User 2026-10-30: the whole mosque turned 180 deg (front <-> back), as in the AI model/game.
for ob in bpy.context.scene.objects:
    if ob.type=='MESH':ob.data.transform(Matrix.Rotation(math.pi,4,'Z'));ob.data.update()
scene=bpy.context.scene
lo,hi=kit.bounds();tris=sum(len(p.vertices)-2 for o in scene.objects if o.type=='MESH' for p in o.data.polygons)
stats={'stage':STAGE,'bounds_blender':{'min':list(lo),'max':list(hi)},'triangles':tris,
       'mesh_objects':sum(o.type=='MESH' for o in scene.objects),'materials':len(bpy.data.materials),
       'axes':'Blender X horizontal, Y profondeur, Z haut ; GLB X horizontal, Y haut, Z arrière',
       'basis':'silhouette.json, nouvelle référence frontale ; faces cachées et dimensions estimées'}
(OUT/(STAGE+'_stats.json')).write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')

if STAGE=='final':
    for image in bpy.data.images:
        if image.source=='FILE':image.pack()
    bpy.ops.object.select_all(action='DESELECT')
    for ob in scene.objects:
        if ob.type=='MESH':ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT/'mosquee_ocean_v3_claude.glb'),export_format='GLB',use_selection=True,
                              export_image_format='AUTO',export_texcoords=True,export_normals=True,export_yup=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(STAGE+'.blend')))
print('MOSQUE_COMPLETE',json.dumps(stats),flush=True)
