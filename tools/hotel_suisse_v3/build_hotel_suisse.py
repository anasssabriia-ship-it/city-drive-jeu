"""Suisse V3: frozen measured facade profiles and detailed architectural geometry.

Uses the same principle as Megarama and mosquee_quartier: a calibrated reference
camera, hand-measured architectural outlines, solid openings, and local crops.
The reference is synthetic: inferred depths and hidden elevations are estimates.
"""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
from building_3d_common import Building, ROOT
from architectural_profiles import ReferenceProfiles


def build():
    b=Building('hotel_suisse')
    if not (b.out/'camera_reference.json').exists():
        env=os.environ.copy();env['BUILDING_V2_OUTPUT_ROOT']=str(b.out.parent)
        subprocess.run(['python3',str(ROOT/'tools/hotel_suisse_v3/prep_reference.py')],env=env,check=True)
    p=ReferenceProfiles(b,b.out/'camera_reference.json')
    tex=b.out/'textures'
    def linear(rgb):
        return tuple(((v/255)/12.92 if v<=10.31475 else ((v/255+.055)/1.055)**2.4) for v in rgb)
    white=b.mat('Enduit ivoire photo',linear((222,219,209)),.91,image=tex/'plaster.jpg')
    trim=b.mat('Beton ivoire des loggias',linear((220,217,207)),.86)
    frame=b.mat('Menuiserie bronze sombre',linear((30,33,33)),.4,.18)
    glass=[b.mat('Vitrage et rideau photo',(.15,.2,.23),.45,.08,image=tex/'glass_curtain.jpg'),
           b.mat('Vitrage bleu photo',(.10,.15,.18),.34,.12,image=tex/'glass_dark.jpg')]
    steel=b.mat('Garde corps aluminium patine',linear((141,145,141)),.43,.5)
    dark=b.mat('Ombre interieure et auvent',linear((34,33,30)),.91)
    sand=b.mat('Toile taupe',linear((95,91,75)),.96)
    red=b.mat('Rouge hotel et drapeau',linear((194,15,27)),.8)
    green=b.mat('Etoile verte du drapeau',linear((0,91,53)),.83)
    sign=b.mat('Enseigne bilingue rectifiee', (1,1,1),.86,image=tex/'enseigne_hotel.jpg')
    ad=b.mat('Publicite rectifiee', (1,1,1),.8,image=tex/'billboard_hotel.jpg')
    asphalt=b.mat('Asphalte sombre',linear((53,52,48)),.98)
    paving=b.mat('Dalles pierre du trottoir',linear((171,166,153)),.97)
    grout=b.mat('Joint des dalles',linear((129,124,115)),.99)
    # A small existing CC0 normal map gives plaster relief in Godot as well.
    normal_path=ROOT/'assets/textures/pbr/concrete034_n.jpg'
    if normal_path.exists():
        for mat in (white,trim):
            nt=mat.node_tree;im=bpy.data.images.load(str(normal_path),check_existing=True);im.colorspace_settings.name='Non-Color';im.pack()
            t=nt.nodes.new('ShaderNodeTexImage');t.image=im
            nm=nt.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.025
            nt.links.new(t.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],nt.nodes['Principled BSDF'].inputs['Normal'])

    def quad(x0,y0,x1,y1):return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    def sub(q,u0,v0,u1,v1):return [p.bilinear(q,t) for t in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]]
    def window(q,y,material,group='Vitrages',mullions=1):
        p.ring('Dormant et tableaux de baie',q,p.rounded(.025,.035,.975,.965,.001,.001),y,.12,frame,'Huisseries')
        # Oversize the glazing behind the frame, preserving physical x/z
        # coordinates through the wall depth. This closes parallax slits when
        # orbiting the GLB instead of matching only the reference camera.
        points=[p.point(v,y) for v in q]
        center=sum(points,Vector())/4
        for v in points:
            v.x += .12 if v.x>center.x else -.12
            v.z += .12 if v.z>center.z else -.12
            v.y += .13
        b.mesh('Vitrage en retrait',points,[(0,3,2,1)],material,group,
               uv=[(0,1),(1,1),(1,0),(0,0)])
        for i in range(1,mullions+1):
            u=i/(mullions+1)
            p.panel('Meneau vertical',sub(q,u-.008,.02,u+.008,.98),y-.015,.15,frame,'Huisseries')
    def segment_pixels(name,a,c,y,r,mat,group):
        return b.rod(name,p.point(a,y),p.point(c,y),r,mat,group,8)
    def rail_pixels(a,c,y,height=1.0,base=None):
        A=p.point(a,y);C=p.point(c,y)
        n=max(1,int((C-A).length/1.6))
        for i in range(n+1):
            v=A.lerp(C,i/n)
            b.rod('Montant garde corps',v,v+Vector((0,0,height)),.025,steel,'Garde_corps',8)
        for k in range(1,6):
            dz=Vector((0,0,height*k/5))
            b.rod('Lisse horizontale',A+dz,C+dz,.019,steel,'Garde_corps',8)
    # Front-face divisions measured on the reference, not nine identical boxes.
    xs=[175,413,590,752,908,1053,1194,1325,1457,1594]
    xs_bottom=[160,402,583,747,902,1048,1190,1325,1457,1595]
    left=[95,240,354,467,580,695]
    right=[257,356,449,542,634,726]
    def grid(i,j):
        t=j/5;x=xs[i]*(1-t)+xs_bottom[i]*t
        u=(x-xs[0])/(xs[-1]-xs[0])
        return (x,left[j]*(1-u)+right[j]*u)
    for level in range(5):
        for bay in range(9):
            q=[grid(bay,level),grid(bay+1,level),grid(bay+1,level+1),grid(bay,level+1)]
            top=.25 if level==0 else .09
            bottom=.88 if level==0 else .80
            rounded=(bay not in (0,4,5,8) or level in (0,3))
            corners=(0 if bay==0 and level==0 else int(rounded),0 if bay==8 and level==0 else (1 if bay==8 or rounded else 0),0,1 if bay in (0,8) else 0)
            contour=p.rounded(.045,top,.965,bottom,.12,.17,corners)
            p.ring('Facade sculptee loggia %d %d'%(level,bay),q,contour,0,.30,trim,'Murs')
            # A separate room wall, pierced for an inset glazed door.
            u0,u1=(.49,.86) if bay==0 else ((.10,.46) if bay==8 else (.25,.73))
            v0=.49 if level==0 else .28
            backhole=p.rounded(u0,v0,u1,.94,.001,.001,corners=(0,0,0,0))
            p.ring('Fond perce de loggia',q,backhole,1.8,.22,white,'Murs')
            window(sub(q,u0,v0,u1,.94),2.03,glass[(level+bay)%2])
            # Real tunnel side walls and floor; their edges stop inside the front
            # shell so no coincident slab/side-wall faces create black stripes.
            a=p.point(p.bilinear(q,(.05,bottom)),.31)
            c=p.point(p.bilinear(q,(.96,bottom)),.31)
            verts=[a,c,c+Vector((0,1.7,0)),a+Vector((0,1.7,0))]
            p.solid('Plancher loggia',verts,-.12,trim,'Planchers',axis=2)
            for u in (.025,.985):
                aa=p.point(p.bilinear(q,(u,.02)),.31);cc=p.point(p.bilinear(q,(u,.99)),.31)
                p.solid('Separatif profond', [aa,cc,cc+Vector((0,1.7,0)),aa+Vector((0,1.7,0))], .10,white,'Separatifs_balcons',axis=0)
            r0,r1=(.73,.80) if level==0 else (.65,.72)
            p.panel('Lisse beton de balcon',sub(q,.04,r0,.97,r1),-.045,.20,trim,'Garde_corps_balcons')
            for u in (.50,.76):
                p.panel('Support discret balcon',sub(q,u-.007,r1,u+.007,bottom),.01,.09,steel,'Garde_corps_balcons')
            # Small exterior wall fixtures visible on the lower source rows.
            if level in (2,3) and bay in (2,4,6):
                v=p.point(p.bilinear(q,(.52,.04)),-.08)
                b.box('Applique de facade',v,(.15,.12,.18),steel,'Luminaires',.025)
    # Sculpted rooftop fins, tracing the sweeping ends rather than adding black
    # little cubes above each repeated bay.
    fin=[31,45,43,38,34,22,22,22,18,18]
    for i in range(9):
        a=grid(i,0);c=grid(i+1,0);w=c[0]-a[0]
        profile=[(a[0],a[1]),(a[0],a[1]-fin[i]),(a[0]+5,a[1]-fin[i]+1),
                 (a[0]+9,a[1]-14),(a[0]+.12*w,a[1]-3),c]
        p.panel('Acrotere courbe continu',profile,0,.4,trim,'Ailettes_toiture')
    p.panel('Remontee acrotere extremite droite',[(1570,257),(1585,252),(1589,239),(1594,239),(1594,259)],0,.4,trim,'Ailettes_toiture')
    # Shallow vertical fins follow the reference's inter-bay seams.
    for i in range(1,9):
        a=grid(i,0);c=grid(i,5)
        p.panel('Nervure verticale',[(a[0]-2,a[1]),(a[0]+3,a[1]),(c[0]+3,c[1]),(c[0]-2,c[1])],-.06,.12,trim,'Encadrements_loggias')
    # Complete side and back elevations, with physically open windows.
    tl=p.point(grid(0,0));tr=p.point(grid(9,0));bl=p.point(grid(0,5))
    x0,x1=tl.x,tr.x;roof_z=max(tl.z,tr.z);depth=p.camera['side_depth'];base=bl.z
    side_holes=[(2.3+j*4.1,3.3+j*4.1,base+.65+i*3.3,base+2.05+i*3.3) for i in range(5) for j in range(2)]
    side_holes += [(1.6+j*2.7,2.6+j*2.7,4.3,7.5) for j in range(3)]
    for xx,outward in [(x0,-1),(x1,1)]:
        b.wall('Y',xx, .4 if outward<0 else 2.2,depth,0,roof_z,side_holes,white,.22)
        for a,c,z0,z1 in side_holes:b.window('Fenetre pignon','Y',xx+outward*.12,a,c,z0,z1,frame,glass[1],outward)
    rear_holes=[(x0+2+4.3*j,x0+3.5+4.3*j,base+.6+i*3.3,base+2.2+i*3.3) for i in range(5) for j in range(10)]
    b.wall('X',depth,x0,x1,0,roof_z,rear_holes,white)
    for a,c,z0,z1 in rear_holes:b.window('Fenetre arriere','X',depth+.14,a,c,z0,z1,frame,glass[1],outward=1)
    b.box('Toiture etanche',( (x0+x1)/2,(depth+2)/2,min(tl.z,tr.z)-.35),(x1-x0-.4,depth-2,.18),trim,'Toiture')
    for xx,zz in ((x0,tl.z),(x1,tr.z)):
        b.box('Acrotere lateral',(xx,depth/2,zz-.12),(.18,depth,.24),trim,'Toiture')
    # Chimney reconstructed as shaft, open dark cap, and small overhanging hat.
    q=quad(670,72,701,157);pos=p.point((684,102),4)
    shaft=[p.point(v,4) for v in q]
    shaft[2].z=shaft[3].z=min(tl.z,tr.z)-.5
    p.solid('Conduit cheminee',shaft,.65,white,'Equipements_toiture')
    p.panel('Ouverture chapeau cheminee',quad(675,57,695,74),3.98,.65,dark,'Equipements_toiture')
    p.panel('Chapeau cheminee',[(667,56),(680,52),(701,55),(699,60),(669,60)],3.9,.85,trim,'Equipements_toiture')
    p.panel('Bande rouge en saillie',[(1219,283),(1253,287),(1253,611),(1219,613)],-.55,.48,red,'Bande_rouge')
    # Lower left facade: recessed ribbon glazing and a real recessed entrance.
    lower_top=[(159,698),(903,668),(903,797),(155,814)]
    p.ring('Facade basse avec bandeau en retrait',lower_top,p.rounded(.29,.24,.995,.83,.002,.002,corners=(0,0,0,0)),-1,.34,white)
    p.panel('Fond niche aile gauche',[(378,716),(903,696),(903,782),(378,798)],.1,.14,white)
    for a,c in [(487,560),(603,674),(680,752),(757,831),(837,903)]:
        slope=lambda x:741-(x-487)*.027
        q=[(a,slope(a)),(c,slope(c)),(c,slope(c)+38),(a,slope(a)+38)]
        window(q,-.3,glass[1])
    p.panel('Mur bas gauche',[(155,814),(650,802.75),(650,995),(150,993)],-1,.30,white)
    p.panel('Linteau acces bas',[(650,802.75),(903,797),(903,829),(650,839)],-1,.30,white)
    p.panel('Mur interieur acces',[(651,839),(903,829),(903,995),(650,995)],1.2,.25,white)
    p.panel('Porte acces en retrait',quad(655,870,728,994),1.15,.15,dark,'Entree')
    # Central staircase box: its wide visible side and narrow front are distinct
    # planes, inferred from the image. It protrudes past the lower left facade.
    q=[(1042,539),(1160,547),(1185,999),(1054,1010)]
    front=[p.point(v,-5) for v in q]
    backtop=p.point((903,555),front[0].x,axis=0)
    d=max(2,min(11,backtop.y+5))
    p.solid('Cage escalier en saillie',front,d,white,'Cage_escalier')
    # Restaurant upper floor: three facade sections, two tall rounded end bays,
    # and a thin horizontal glazed strip instead of a generic glass rectangle.
    qleft=[(1203,615),(1291,620),(1291,848),(1203,852)]
    qmiddle=[(1291,620),(1934,650),(1934,849),(1291,848)]
    qright=[(1934,650),(1994,656),(1994,854),(1934,849)]
    p.ring('Aile accueil baie arrondie gauche',qleft,p.rounded(.19,.33,.85,.79,.17,.11,(1,0,0,1)),-6,.72,trim)
    p.ring('Aile accueil bandeau vitre',qmiddle,p.rounded(.01,.43,.995,.63,.001,.001,(0,0,0,0)),-6,.72,trim)
    p.ring('Aile accueil baie arrondie droite',qright,p.rounded(.10,.32,.84,.78,.22,.12,(0,1,1,0)),-6,.72,trim)
    for q,uv in [(qleft,(.19,.33,.85,.79)),(qright,(.10,.32,.84,.78))]:
        wq=sub(q,*uv);window(wq,-5.57,glass[1],mullions=0)
        for v in (.33,.66):p.panel('Traverse de baie haute',sub(wq,.02,v-.012,.98,v+.012),-5.60,.10,steel,'Huisseries')
    middle=sub(qmiddle,.01,.43,.995,.63);window(middle,-5.57,glass[1],mullions=8)
    # Ground floor recessed underneath the projecting upper wing.
    p.panel('Sous face sombre de porte a faux',[(1185,835),(1955,852),(1955,883),(1185,869)],-5.6,1.5,dark,'Entree')
    baseq=[(1210,868),(1940,883),(1940,989),(1210,1000)]
    p.panel('Fond accueil sombre',baseq,-4.5,.20,dark,'Entree')
    for a,c in [(1250,1361),(1440,1612),(1634,1748),(1790,1903)]:
        q=[(a,871+(a-1250)*.018),(c,871+(c-1250)*.018),(c,992-(c-1250)*.006),(a,992-(a-1250)*.006)]
        window(q,-4.65,glass[0],mullions=max(1,round((c-a)/42)-1))
        p.panel('Traverse haute vitrine',sub(q,.02,.25,.98,.29),-4.69,.12,frame,'Huisseries')
    for a,c in [(1184,1210),(1361,1397),(1612,1634),(1748,1790),(1903,1934)]:
        p.panel('Poteau accueil',[(a,866),(c,866),(c,994),(a,994)],-4.8,.6,white if a in (1612,1748) else dark,'Entree')
    p.panel('Socle accueil',[(1053,997),(1941,988),(1941,1011),(1053,1028)],-6.05,.7,trim,'Entree')
    for j in range(3):
        p.panel('Marche entree',[(1370-j*4,1000+j*4),(1425+j*4,998+j*4),(1425+j*4,1005+j*4),(1370-j*4,1007+j*4)],-6.15-j*.25,.3,trim,'Entree')
    # Finish the projecting wing in depth (roof deck, rear return, side walls).
    A=p.point((1203,615),-6);C=p.point((1994,656),-6)
    roofz=max(A.z,C.z)
    b.box('Dalle terrasse restaurant',((A.x+C.x)/2,-2.6,roofz+.04),(C.x-A.x,6.8,.20),trim,'Terrasses')
    b.wall('Y',C.x,-5.6,1,0,roofz,[(-4,-1,4.2,5.5)],white,.25)
    b.window('Retour restaurant','Y',C.x+.14,-4,-1,4.2,5.5,frame,glass[1],outward=1)
    # Foundations and returns close the lower shell in off-axis views. Photo
    # bottom edges vary slightly in height, so the plinth joins them to z=0.
    b.box('Socle continu accueil',((A.x+C.x)/2,-4.68,.30),(C.x-A.x,.44,.60),trim,'Fondations')
    b.box('Plancher principal',((x0+x1)/2,depth/2,-.055),(x1-x0,depth,.16),trim,'Fondations')
    left_end=p.point((903,995),-1).x
    b.box('Plancher acces aile gauche',((x0+left_end)/2,-.5,-.04),(left_end-x0,1.5,.16),trim,'Fondations')
    b.box('Plancher aile accueil',((A.x+C.x)/2,-2.65,-.04),(C.x-A.x,7.3,.16),trim,'Fondations')
    b.box('Socle aile gauche',((x0+left_end)/2,-.90,.14),(left_end-x0,.32,.28),trim,'Fondations')
    b.wall('Y',x0,-1,.4,0,base,[],white,.22)
    b.wall('Y',left_end,-1,1.9,0,base,[],white,.22)
    # Lower part of the tower behind the annex, retaining a recessed access.
    door_a=p.point((650,839),.4).x;door_b=p.point((903,829),.4).x
    b.wall('X',.4,x0,x1,0,base,[(door_a,door_b,0,5)],white,.22)
    # Left terrace deck and projecting white parapet panels under metal rails.
    aa=p.point((355,703),-1.5);cc=p.point((904,675),-1.5)
    b.box('Terrasse gauche',((aa.x+cc.x)/2,-.5,(aa.z+cc.z)/2),(cc.x-aa.x,3,.16),trim,'Terrasses')
    for a,c in [(361,467),(482,578),(590,699),(711,820),(833,895)]:
        z=lambda x:657-(x-360)*.048
        p.panel('Panneau plein terrasse',[(a,z(a)),(c,z(c)),(c,z(c)+39),(a,z(a)+39)],-1.6,.18,trim,'Terrasses')
    rail_pixels((355,654),(902,628),-1.7,1.05)
    rail_pixels((1154,619),(1980,655),-6.1,1.05)
    # Parasols are positioned from their visible canopy centres.
    for pix,radius,y in [((681,587),1.5,-.1),((857,577),1.4,-.1),((1279,552),1.65,-3.1),((1422,562),1.6,-2.8),((1590,580),1.7,-3.2),((1816,608),1.5,-3)]:
        top=p.point(pix,y)
        b.umbrella(top.x,top.y,top.z-2.1,radius,sand,steel)
    # Bilingual sign crop is attached only to the separately modelled sign box.
    sq=[(1470,638),(1790,651),(1790,737),(1470,722)]
    p.panel('Caisson enseigne',sq,-6.18,.18,frame,'Enseigne_hotel')
    p.surface('Enseigne photo rectifiee',sub(sq,.006,.015,.994,.985),-6.19,sign,'Enseigne_hotel')
    # Street footprint uses metric dimensions, not ground-plane inversion of
    # the synthetic reference: that inversion created an implausibly deep apron.
    street_left=x0-5.2;street_right=C.x+1.5
    b.box('Trottoir avant',((street_left+street_right)/2,-9.1,-.015),
          (street_right-street_left,5.2,.13),paving,'Voirie')
    b.box('Cour devant aile gauche',((street_left+front[0].x)/2,-3.75,-.015),
          (front[0].x-street_left,5.5,.13),paving,'Voirie')
    b.box('Rue asphaltee',((street_left+street_right)/2,-14.1,-.14),
          (street_right-street_left+1.4,4.7,.14),asphalt,'Voirie')
    b.box('Bordure trottoir',((street_left+street_right)/2,-11.72,-.01),
          (street_right-street_left,.20,.20),trim,'Voirie',.02)
    for i in range(int((street_right-street_left)/6)):
        b.box('Marquage routier',(street_left+2+6*i,-14.3,-.062),(2.2,.10,.012),trim,'Voirie')
    for i in range(int((street_right-street_left)/1.7)+1):
        b.box('Joint dalle trottoir',(street_left+i*1.7,-9.1,.052),(.012,5.15,.005),grout,'Voirie')
    for y in (-7.8,-9.1,-10.4):
        b.box('Joint longitudinal trottoir',((street_left+street_right)/2,y,.052),
              (street_right-street_left,.012,.005),grout,'Voirie')
    # Source's two separate advertising boards.
    for q,material in [([(215,800),(375,810),(375,934),(215,930)],ad),
                       ([(764,776),(883,781),(883,938),(764,936)],trim)]:
        p.panel('Cadre panneau publicitaire',q,-7.2,.22,frame,'Panneau_rue')
        if material==ad:p.surface('Affiche publicitaire',sub(q,.055,.055,.945,.94),-7.21,ad,'Panneau_rue')
        else:p.panel('Face panneau vierge',sub(q,.07,.05,.93,.94),-7.22,.025,trim,'Panneau_rue')
        foot=p.point(p.bilinear(q,(.5,1)),-7.1)
        b.box('Support panneau', (foot.x,foot.y,foot.z/2),(.33,.28,foot.z),frame,'Panneau_rue')
    # Front fence with stone posts and separate steel pickets.
    fA=p.point((159,1014),-4.8);fC=p.point((946,1033),-4.8)
    fA.z=fC.z=.08
    for i in range(7):
        a=fA.lerp(fC,i/7);c=fA.lerp(fC,(i+1)/7)
        b.beam('Muret cloture',a+Vector((0,0,.39)),c+Vector((0,0,.39)),.24,.78,paving,'Cloture')
        b.box('Pilier cloture',a+Vector((0,0,.91)),(.28,.32,1.82),paving,'Cloture')
        for j in range(15):
            v=a.lerp(c,(j+.5)/15)
            b.rod('Barreau cloture',v+Vector((0,0,.79)),v+Vector((0,0,1.65)),.011,steel,'Cloture',6)
        b.rod('Lisse cloture',a+Vector((0,0,1.56)),c+Vector((0,0,1.56)),.023,steel,'Cloture')
    # Street lights at their image positions.
    for footpix,toppix in [((184,1022),(170,610)),((882,1040),(876,617))]:
        base=p.point(footpix,-9.2);base.z=0;top=p.point(toppix,base.y)
        b.rod('Lampadaire mat',base,top,.055,steel,'Mobilier_urbain',12)
        b.beam('Lampadaire bras',top-Vector((.5,0,0)),top+Vector((.65,0,0)),.1,.09,steel,'Mobilier_urbain')
        for s in (-1,1):b.box('Luminaire',top+Vector((s*.65,-.05,0)),(.65,.28,.10),steel,'Mobilier_urbain',.035)
    base=p.point((466,1030),-9.1);base.z=0;top=p.point((466,837),base.y)
    b.rod('Feu mat',base,top,.04,steel,'Mobilier_urbain')
    b.box('Boitier feu',top-Vector((0,0,.5)),(.30,.25,1.1),dark,'Mobilier_urbain',.04)
    for i,col in enumerate([(185,7,8),(49,41,15),(12,34,12)]):
        mat=b.mat('Lentille feu '+str(i),linear(col),.4)
        v=top+Vector((0,-.145,-.17-.31*i))
        disk=[v+Vector((.105*math.cos(j*math.tau/16),0,.105*math.sin(j*math.tau/16))) for j in range(16)]
        b.mesh('Lentille feu',disk,[tuple(range(16))],mat,'Mobilier_urbain')
    # Moroccan flag: cloth and star are separate meshes, so it reads in 3D.
    base=p.point((1657,1022),-9.0);base.z=0;top=p.point((1649,755),base.y)
    b.rod('Mat drapeau',base,top,.024,steel,'Drapeau',12)
    corners=[p.point(v,base.y-.02) for v in [(1645,763),(1580,803),(1593,861),(1648,833)]]
    def cloth(u,v,off=0):
        q=corners[0].lerp(corners[1],u).lerp(corners[3].lerp(corners[2],u),v)
        q.y+=.18*math.sin(u*7+v*2)*u+off
        return q
    verts=[cloth(i/18,j/10) for j in range(11) for i in range(19)]
    b.mesh('Tissu drapeau ondule',verts,[(j*19+i,j*19+i+1,(j+1)*19+i+1,(j+1)*19+i) for j in range(10) for i in range(18)],red,'Drapeau',.004)
    tips=[(.48+.15*math.sin(k*math.tau/5),.5-.20*math.cos(k*math.tau/5)) for k in range(5)]
    for offset in (-.008,.008):
        for i in range(5):
            a=Vector(tips[i]);c=Vector(tips[(i+2)%5]);d=(c-a).normalized();n=Vector((-d.y,d.x))*.007
            vs=[cloth(*(a.lerp(c,j/8)+s*n),off=offset) for j in range(9) for s in (-1,1)]
            b.mesh('Etoile pentagramme',vs,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(8)],green,'Drapeau')
    # Reuse the game's detailed, textured palm instead of sparse procedural fans.
    existing=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/plants/palm_tree_tall.glb'))
    imported=[o for o in bpy.context.scene.objects if o not in existing]
    palm_meshes=[o for o in imported if o.type=='MESH' and o.name.startswith('lod0')]
    for o in palm_meshes:
        transform=o.matrix_world.copy();o.parent=None;o.data.transform(transform);o.matrix_world=Matrix.Identity(4)
    allverts=[v.co for o in palm_meshes for v in o.data.vertices]
    low=min(v.z for v in allverts);high=max(v.z for v in allverts)
    center=Vector(((min(v.x for v in allverts)+max(v.x for v in allverts))/2,(min(v.y for v in allverts)+max(v.y for v in allverts))/2,low))
    for o in palm_meshes:
        for v in o.data.vertices:v.co-=center
    for k,(foot,tip,width) in enumerate([((33,1007),(52,477),1.0),((298,992),(305,613),1.4),((513,1005),(516,608),1.4),((1821,1105),(1837,269),1.15)]):
        base=p.point(foot,-10.1 if k==3 else -6.0);base.z=0;top=p.point(tip,base.y);scale=top.z/(high-low)
        for source in palm_meshes:
            is_crown=source.name.startswith('lod0_Object_4')
            for layer in range(3 if is_crown else 1):
                ob=source.copy();ob.data=source.data.copy();bpy.context.collection.objects.link(ob)
                ob.location=base;ob.scale=(scale*width,scale*width,scale*(1-.045*layer))
                ob.rotation_euler.z=.7*k+layer*math.tau/3
                ob.name='Palmier detaille '+str(k);b.groups['Palmiers'].append(ob)
    for ob in imported:bpy.data.objects.remove(ob,do_unlink=True)
    # Nontrivial geometry check rays pass through real front loggia openings,
    # then encounter the real recessed room wall (or its window aperture).
    q=[grid(2,1),grid(3,1),grid(3,2),grid(2,2)]
    origin=p.point(p.bilinear(q,(.14,.4)),-.4)
    b.checks=[dict(name='loggia_ouverte_sur_1m',origin=list(origin),direction=[0,1,0],length=1.2,hit=False),
              dict(name='fond_loggia_en_retrait',origin=list(origin),direction=[0,1,0],length=2.8,hit=True)]
    b.export([x1-x0,depth+8,roof_z+1.5],dict(direction=[-.5,-1,.32],detail=list(p.point((1430,790),-6)),detail_width=21),
             'V3.0: camera calibree, profils de facade mesures, loggias percees et profondes, acroteres courbes, aile restaurant en porte-a-faux, cage escalier, vitrages et details photo locaux.')
    info=json.loads((b.out/'model_info.json').read_text());info['reference_camera']='camera_reference.json';info['revision']='3.0'
    context={'Voirie','Palmiers','Panneau_rue','Mobilier_urbain','Drapeau','Cloture'}
    points=[ob.matrix_world @ Vector(v) for ob in bpy.context.scene.objects if ob.type=='MESH' and ob.name not in context for v in ob.bound_box]
    low=[min(v[i] for v in points) for i in range(3)];high=[max(v[i] for v in points) for i in range(3)]
    info['dimensions_main_block_estimated']=info['dimensions_metres']
    info['dimensions_metres']=[round(high[i]-low[i],3) for i in range(3)]
    info['building_bounds_blender']={'min':low,'max':high,'excludes':sorted(context)}
    info['reference_limitations']='Single synthetic view; depth and hidden elevations estimated. Facade outlines follow measured image points.'
    (b.out/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
    print('REFERENCE_CAMERA_RMS',p.camera['rms_pixels'],flush=True)


if __name__=='__main__':build()
