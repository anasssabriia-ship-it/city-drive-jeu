"""Pershing V3: calibrated image-based architectural reconstruction."""
import json, os, sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/image_models_20261026/pershing_v3'
os.environ.setdefault('BUILDING_V2_OUTPUT_ROOT',str(OUT))
sys.path.insert(0,str(ROOT/'tools/hotel_suisse_v3'))
from building_3d_common import Building
from architectural_profiles import ReferenceProfiles


def build():
    b=Building('pershing')
    folder=b.out; tex=folder/'textures'; p=ReferenceProfiles(b,folder/'camera_reference.json')
    def lin(rgb):
        return tuple((v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4) for v in rgb)
    stone=b.mat('Pierre calcaire ivoire photo',lin((225,216,200)),.87,image=tex/'plaster.jpg')
    cream=b.mat('Enduit ivoire',lin((232,224,208)),.84)
    dark=b.mat('Panneau facade anthracite',lin((25,28,31)),.46,.12)
    black=b.mat('Structure enseignes noire',lin((17,19,22)),.35,.3)
    frame=b.mat('Menuiserie aluminium sombre',lin((28,35,41)),.32,.45)
    glass=b.mat('Vitrage bleu fonce',(.085,.13,.17),.3,.12)
    glass_dark=b.mat('Vitrage ombre',(.065,.095,.12),.36,.15)
    steel=b.mat('Acier galvanise',lin((88,94,99)),.42,.65)
    gold=b.mat('Laiton des enseignes',lin((192,153,83)),.35,.52)
    red=b.mat('Panneau rouge change',lin((193,20,30)),.52,.05)
    blue=b.mat('Bache bleu turquoise',lin((0,157,211)),.55,.02)
    warm=b.mat('Lumiere boutique',lin((245,174,73)),.45,.02)
    sign_main=b.mat('Photo enseigne Pershing',(.9,.9,.9),.58,image=tex/'pershing_sign.jpg')
    ad_main=b.mat('Photo panneau Toyota C-HR',(.9,.9,.9),.7,image=tex/'billboard_main.jpg')
    ad_tower=b.mat('Photo affiche laterale Toyota',(.9,.9,.9),.7,image=tex/'billboard_tower.jpg')
    logo_m=b.mat('Photo medaillon M',(.9,.9,.9),.58,image=tex/'medallion.jpg')
    sign_exchange=b.mat('Photo bureau de change',(.9,.9,.9),.65,image=tex/'exchange.jpg')
    sign_elly=b.mat('Photo enseigne Ellys',(.9,.9,.9),.58,image=tex/'ellys.jpg')
    sign_oliver=b.mat('Photo enseigne Oliver',(.9,.9,.9),.58,image=tex/'oliver.jpg')
    sign_croisette=b.mat('Photo enseigne Croisette',(.9,.9,.9),.58,image=tex/'croisette.jpg')
    def rect(x0,y0,x1,y1):return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    def photo(name,q,y,mat,group='Enseignes'):
        return p.surface(name,q,y,mat,group)
    def panel(name,q,y,depth,mat,group='Facade'):
        return p.panel(name,q,y,depth,mat,group)
    def photo_rect(name,xyxy,y,mat,group='Enseignes'):
        return photo(name,rect(*xyxy),y,mat,group)
    def window(name,q,y=-.38,mat=glass,mullions=1,group='Vitrages'):
        p.ring(name+' dormant',q,p.rounded(.025,.035,.975,.965,.002,.002,corners=(0,0,0,0)),y,.18,frame,'Huisseries')
        pts=[p.point(v,y+.14) for v in q]
        b.mesh(name+' vitrage',pts,[(0,3,2,1)],mat,group,uv=[(0,1),(1,1),(1,0),(0,0)])
        for i in range(1,mullions+1):
            u=i/(mullions+1); a=p.bilinear(q,(u-.008,.02));c=p.bilinear(q,(u+.008,.98))
            panel(name+' meneau',[a,p.bilinear(q,(u+.008,.02)),c,p.bilinear(q,(u-.008,.98))],y-.025,.11,frame,'Huisseries')
        for v in (.025,.975):
            a=p.bilinear(q,(.02,v-.008));c=p.bilinear(q,(.98,v+.008))
            panel(name+' traverse',[a,p.bilinear(q,(.98,v-.008)),c,p.bilinear(q,(.02,v+.008))],y-.025,.11,frame,'Huisseries')
    def rodpix(name,a,c,y,r,mat=steel,group='Ferronnerie'):
        return b.rod(name,p.point(a,y),p.point(c,y),r,mat,group,8)
    def rail(a,c,y=-.42,height=.85,label='Garde corps'):
        A=p.point(a,y);C=p.point(c,y);n=max(2,int((C-A).length/1.1))
        for i in range(n+1):
            v=A.lerp(C,i/n)
            b.rod(label+' montant',v,v+Vector((0,0,height)),.025,steel,'Garde_corps',8)
        for k in range(4):
            dz=Vector((0,0,height*k/3))
            b.rod(label+' lisse',A+dz,C+dz,.018,steel,'Garde_corps',8)
    # Main volumes (front along y=0, sides/back simplified from the Hi3D mesh).
    b.box('Volume Pershing',(12,4.25,7),(24,8.5,14),cream,'Volumes')
    b.box('Bloc commercial La Croisette',(33.5,4.8,4.25),(19,9.6,8.5),stone,'Volumes')
    b.box('Tour enseigne et affiche',(-3.8,4.0,8.2),(7.6,8.0,16.4),stone,'Volumes')
    b.box('Socle annexe gauche',(-6.4,3.0,1.5),(5.2,6.0,3.0),cream,'Volumes')
    # Tower and ventilated dark screen at the left of the main facade.
    panel('Panneau vertical tour',rect(193,258,303,1000),-.28,.36,stone)
    panel('Grille technique tour',rect(205,349,288,872),-.46,.18,black,'Brise_soleil')
    for yy in range(0): pass
    for i in range(23):
        ypx=356+i*22
        rodpix('Lame grille technique',(210,ypx),(284,ypx),-.51,.018,steel,'Brise_soleil')
    panel('Muret gauche bas',[(15,867),(193,872),(221,997),(15,997)],-.35,.48,stone)
    photo('Affiche laterale Toyota',[(62,439),(190,347),(190,870),(16,868)],-.58,ad_tower,'Panneaux_publicitaires')
    # Large roof billboard: rectified artwork on a framed, raised plane.
    qboard=[(194,152),(501,17),(502,261),(194,258)]
    panel('Panneau porteur billboard',qboard,-.46,.28,black,'Panneaux_publicitaires')
    photo('Panneau publicitaire Toyota',qboard,-.64,ad_main,'Panneaux_publicitaires')
    for a,c in zip(qboard,qboard[1:]+qboard[:1]):rodpix('Cadre billboard',a,c,-.72,.09,black,'Panneaux_publicitaires')
    # Steel lattice beneath the sign and stabilizing diagonal braces.
    for a,c in [((210,260),(350,392)),((292,258),(390,392)),((400,258),(465,402)),((492,259),(548,413)),
                ((230,286),(485,286)),((276,321),(514,321)),((318,354),(534,354)),
                ((210,260),(480,354)),((490,260),(290,354)),((350,286),(390,392)),((450,286),(490,392))]:
        rodpix('Treillis billboard',a,c,-.52,.065,steel,'Panneaux_publicitaires')
    # Main Pershing upper facade: stone piers, wide glazing and black sign band.
    panel('Façade centrale haute',[(302,389),(982,416),(982,552),(302,531)],-.24,.34,stone)
    for q in [rect(319,422,380,526),rect(389,433,505,533),rect(517,438,642,537),
              rect(653,442,771,542),rect(783,447,882,547),rect(893,450,969,550)]:
        window('Baie étage Pershing',q,-.40,glass,1)
    panel('Bandeau enseigne Pershing',rect(574,391,888,472),-.52,.32,black,'Enseignes')
    photo_rect('Logo photo Pershing', (584,394,884,470),-.72,sign_main)
    # Deep dark commercial fascia and the central M medallion.
    panel('Panneau anthracite central',[(379,537),(978,555),(978,703),(379,684)],-.36,.34,dark)
    photo('Medallion M',[(654,587),(794,581),(796,641),(652,646)],-.80,logo_m)
    for q in [rect(391,559,536,669),rect(542,559,666,677),rect(676,564,818,681),rect(827,568,965,688)]:
        panel('Panneau sombre facade',q,-.52,.12,dark,'Facade_details')
    # Ground floor shopfronts, local source textures and a real fabric awning.
    panel('Linteau boutiques',[(380,689),(980,710),(980,800),(380,783)],-.42,.30,black,'Enseignes')
    photo_rect('Bureau de change', (395,703,559,779),-.72,sign_exchange)
    photo_rect('Enseigne Ellys', (559,707,739,778),-.73,sign_elly)
    photo_rect('Enseigne Oliver', (739,705,968,792),-.74,sign_oliver)
    # Door/window openings with inset glazing and metal frames.
    window('Vitrine gauche',rect(401,790,525,966),-.42,glass,1)
    window('Porte entree centrale',rect(529,800,574,966),-.45,glass_dark,0)
    window('Vitrine centrale',rect(575,811,733,964),-.44,glass,2)
    window('Vitrine restaurant',rect(751,815,963,964),-.45,glass,3)
    # Cyan awning and step assembly at the main entrance.
    panel('Auvent bleu auvent',[(548,774),(753,782),(773,842),(570,830)],-.68,.52,blue,'Auvents')
    for i in range(4):
        yy=968+i*7
        panel('Marche entree Pershing',[(555-i*3,yy),(741+i*2,yy),(744+i*2,yy+7),(555-i*3,yy+7)],-.70-i*.18,.42,stone,'Escaliers')
    # Right wing: limestone block, upper terrace, railings and Croisette frontage.
    panel('Façade aile droite',[(973,634),(1518,637),(1518,1000),(973,1000)],-.22,.34,stone)
    panel('Parapet terrasse aile droite',[(984,628),(1514,625),(1518,675),(984,682)],-.44,.35,stone,'Terrasses')
    rail((1137,627),(1505,650),-.60,.82,'Garde corps terrasse')
    rail((1125,704),(1510,735),-.56,.82,'Garde corps balcon')
    # A short external stair from the terrace down to the shop level.
    for i in range(9):
        x0=1012+i*13;y0=682+i*14
        panel('Marche escalier aile droite',[(x0,y0),(x0+23,y0+1),(x0+23,y0+8),(x0,y0+7)],-.55-i*.12,.32,stone,'Escaliers')
    rail((1015,683),(1125,812),-.70,.80,'Rampe escalier')
    for q in [rect(1175,750,1235,827),rect(1280,756,1340,830),rect(1390,763,1450,835),rect(1460,766,1506,837)]:
        window('Fenetre aile Croisette',q,-.38,glass,1)
    panel('Enseigne Croisette fond',rect(1296,822,1494,895),-.50,.24,stone,'Enseignes')
    photo_rect('Enseigne photo Croisette',(1304,828,1492,892),-.68,sign_croisette)
    for q in [rect(1041,859,1155,975),rect(1170,859,1291,975),rect(1310,897,1405,978),rect(1414,897,1508,978)]:
        window('Vitrine Croisette',q,-.42,glass,2)
    # Terrace planters, umbrellas and a few warm interior lamps.
    for xpix,ypix in [(705,955),(850,953),(1095,956),(1458,954)]:
        pos=p.point((xpix,ypix),-.9);b.box('Jardiniere terrasse',pos,(.85,.55,.52),stone,'Mobilier')
        for j in range(4):
            a=pos+Vector(((j-1.5)*.14,0,.25));c=a+Vector(((j-1.5)*.15,.02,.65+(j%2)*.2))
            b.rod('Feuillage jardiniere',a,c,.035,steel,'Mobilier',6)
    for pix in [(783,892),(897,897),(1294,902),(1415,903)]:
        top=p.point(pix,-1.2)
        b.umbrella(top.x,top.y,top.z-2.1,1.35,red,steel,group='Parasols')
    # Simple off-camera side/rear windows and roof decks, estimated from Hi3D shape.
    b.wall('X',8.35,0,24,0,14,[(2,5,5,9),(10,13,5,9),(17,21,5,9)],stone,.22,'Retours')
    for a,c,z0,z1 in [(2,5,5,9),(10,13,5,9),(17,21,5,9)]:b.window('Fenetre retour','X',8.5,a,c,z0,z1,frame,glass_dark,1)
    b.wall('X',9.35,24,43,0,8.5,[(27,30,3,6),(35,38,3,6)],stone,.22,'Retours')
    for a,c,z0,z1 in [(27,30,3,6),(35,38,3,6)]:b.window('Fenetre retour Croisette','X',9.5,a,c,z0,z1,frame,glass_dark,1)
    # Rooftop ledges and foundations close the visible building shell.
    b.box('Toit terrasse centrale',(12,4.25,14.0),(24.4,8.7,.24),stone,'Toitures')
    b.box('Toit annexe Croisette',(33.5,4.8,8.5),(19.4,9.8,.22),stone,'Toitures')
    b.box('Fondation centrale',(12,4.25,.18),(24.2,8.5,.36),stone,'Fondations')
    b.box('Fondation Croisette',(33.5,4.8,.18),(19.2,9.6,.36),stone,'Fondations')
    b.export((50,10,30),['front three-quarter','calibrated image view'],
      'Pershing mixed-use commercial complex reconstructed with Hotel Suisse V3 methods: calibrated image camera, rectified local signs and glass crops, measured openings, modeled billboard truss, storefronts, terrace rails and stair. The supplied Hi3D GLB was used only as a secondary volume reference; hidden elevations remain estimates.')
    info=json.loads((folder/'model_info.json').read_text())
    info.update({'pipeline_version':'3.0','reference_image':'../reference/pershing.png',
      'hi3d_geometry_reference':'/home/videtics/Images/3DGenerator-hi3d-image-2026-10-26-2-png.glb',
      'camera_rms_pixels':json.loads((folder/'camera_reference.json').read_text())['rms_pixels'],
      'textures_embedded':True,'limitations':'The image is a single synthetic perspective view; unseen rear surfaces are simplified estimates.'})
    (folder/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
    print('PERSHING_BUILT',info['triangles'],flush=True)
if __name__=='__main__':build()
