"""Relevés de deux planches, dans le repère des modules Zerktouni."""
import math


def configure(f, key, w, d, h, crops):
    rose = key == "balcons_saumon"
    tex, plans, relief = {}, {}, {}
    for name, origin, direction, length in [
        ("avant",(0,0),(1,0),w), ("droite",(w,0),(0,1),d),
        ("arriere",(w,d),(-1,0),w), ("gauche",(0,d),(0,-1),d)]:
        crop = crops[name]
        tex[name] = {"quad" if isinstance(crop[0],tuple) else "rect":crop,"l":length,"h":h}
        plans[name] = dict(o=origin,d=direction,l=length,z0=0,z1=h)
        relief[name] = []
    tex["mur"] = dict(rect=crops["mur"],l=2,h=2)
    slabs, objects = [], []
    def rect(face,left,top,right,bottom,depth):
        x,y,r,b=crops[face]
        length=plans[face]["l"]
        relief[face].append(((left-x)*length/(r-x),(b-bottom)*h/(b-y),
                             (right-x)*length/(r-x),(b-top)*h/(b-y),depth))
    if rose:
        for y in (646,673,699,725,751,777):
            for a,b in ((248,297),(298,331),(350,375),(411,444),(446,484),(548,577),(599,622)):
                rect("avant",a,y-2,b,y+4,.53 if a in (411,446) else .87)
        rect("avant",421,799,461,826,-.85)
        for a,b in ((979,1041),(1138,1199),(1240,1280)):
            rect("arriere",a,889,b,1055,.65)
        for y in (910,932,954,976,998,1020):
            rect("arriere",1296,y,1339,y+4,.8)
        objects.append(("boite",w*.43,d*.7,3.2,2.7,h-.32,.95,"mur"))
    else:
        for y in (49,75,104,139,174,209,248):
            rect("avant",1131,y,1410,y+5,.35)
        rect("avant",1260,306,1295,346,-.68)
        for a,b in ((1065,1111),(1183,1235),(1302,1343)):
            rect("arriere",a,807,b,1052,.72)
        objects.append(("boite",w*.39,d*.67,4.1,2.6,h-.32,.87,"mur"))
    # Le soubassement est relevé séparément sur la grande perspective, en 720 unités.
    base_h=4.10 if rose else 6.25
    plans["socle"]=dict(o=(0,0),d=(1,0),l=w,z0=0,z1=base_h)
    relief["socle"]=[]
    fronts = ([(0,48),(75,117),(135,185),(199,269),(283,332),(342,376),
               (391,451),(464,505),(517,546),(574,616),(628,646),(658,691)] if rose
              else [(4,41),(71,160),(185,289),(316,388),(413,495),(515,616),(634,698)])
    door_index=6 if rose else 4
    for i,(a,b) in enumerate(fronts):
        relief["socle"].append((w*a/720,0,w*b/720,base_h*(.59 if rose else .55),
                                -.85 if i==door_index else -.17,"f"))
    loggias=[]
    if rose:
        for y in (646,673,699,725,751,777):
            for a,b in ((250,297),(492,518),(550,575)):
                rect("avant",a,y-15,b,y-2,-.66)
                loggias.append(((a-182)*w/478,(b-182)*w/478,(827-y+2)*h/213))
        for a,b in ((1052,1075),(1099,1136),(1296,1335)):
            rect("arriere",a,901,b,1024,-.52)
    else:
        # Les deux champs de bandeaux n'ont pas la même profondeur.
        rect("avant",1133,29,1247,267,.27)
        for y in (49,75,104,139,174,209,248):
            rect("avant",1133,y,1247,y+5,.6)
    # Balcons à nez courbe. Le bord intérieur pénètre le plan de la façade.
    x0,x1=(39.6,42.6) if rose else (0,1.55)
    heights=([5.0+2.59*i for i in range(6)] if rose else [5.35+2.94*i for i in range(7)])
    for z in heights:
        path=[(x0+(x1-x0)*i/16,.05-.75*math.sin(math.pi*i/16)) for i in range(17)]
        slabs.append(dict(chemin=path,z=z,ep=.22,saillie=.19,plan="avant"))
        # Full-depth slab joins the bowed nose to the supporting wall.
    def extra(k):
        import numpy as np
        for z in heights:
            for i in range(16):
                a,b=path[i:i+2]
                pts=[(a[0],.1,z),(b[0],.1,z),(*b,z),(*a,z)]
                k["face"](pts,"beton",None,np.array([0,0,1]))
                k["face"]([(x,y,zz-.22) for x,y,zz in pts],"beton",None,np.array([0,0,-1]))
            for dz in (.45,.76,.98):
                for a,b in zip(path,path[1:]):
                    k["boite_axe"](a,b,z+dz,z+dz+.032,.036)
            for i in (0,4,8,12,16):
                x,y=path[i]
                k["boite_axe"]((x-.019,y),(x+.019,y),z,z+1,.04)

    import json
    from pathlib import Path
    directory = Path(__file__).resolve().parents[2]/"assets/immeubles_planches/textures"/key
    poses = {}
    frames = []
    for name,plan in plans.items():
        file=directory/(name+".ouv.json")
        if name=="socle" or not file.exists():
            continue
        candidates=json.loads(file.read_text())
        if name=="avant":
            # Relevés sur les élévations rectifiées (580 x 257 et 322 x 337).
            if rose:
                columns=[(7,30),(57,70),(91,138),(146,172),(183,200),(212,232),
                         (243,266),(278,310),(332,361),(376,405),(413,439),
                         (447,473),(483,499),(520,535),(541,564)]
                rows=[(28,40),(57,69),(87,98),(117,128),(148,159),(179,190)]
                sx,sy=580,257
            else:
                columns=[(29,68),(82,102),(119,140),(155,178),(195,215),(232,255),(274,308)]
                rows=[(12,21),(39,48),(61,76),(100,111),(132,144),(172,186),(217,232)]
                sx,sy=322,337
            candidates=[]
            for row,(a,b) in enumerate(rows):
                for col,(left,right) in enumerate(columns):
                    shift=0
                    if rose and col in (3,5,6,7,8): shift=-6 if row==0 else -3
                    if rose and col>=13: shift=(13,10,8,6,4,1)[row]
                    if not rose and col>=3 and row<=2: shift=(7,4,6)[row]
                    candidates.append(dict(u0=left/sx,u1=right/sx,v0=1-(b+shift)/sy,
                                           v1=1-(a+shift)/sy,etat="vitre",volet=0))
        for o in candidates:
            za,zb=o["v0"]*h,o["v1"]*h
            if (za+zb)/2<4.2: continue
            l,r=o["u0"]*plan["l"],o["u1"]*plan["l"]
            u,z=(l+r)/2,(za+zb)/2
            base=next((rec[4] for rec in reversed(relief[name]) if rec[0]<=u<=rec[2] and rec[1]<=z<=rec[3]),0)
            level=base-.22
            relief[name].append((l,za,r,zb,level,"f"))
            frames.append((name,l,r,za,zb,level))
            poses.setdefault(name,[]).append(dict(o,plan=name))
    # Décrochements de la ligne de toit et corniche du retour vus sur les planches.
    if rose:
        sections=[(0,4,h),(4,6.5,h),(6.5,12.4,h+.18),(12.4,17,h-.1),(17,32,h),
                  (32,39.9,h-.28),(39.9,w,h-1.68)]
        for level in (4.15,7.0,10.15,13.25,16.35,19.35):
            slabs.append(dict(chemin=[(0,5.7),(0,1.6)],plan="gauche",z=level,
                              ep=.22,saillie=.67,gc=dict(h=.75,style="tubes")))
    else:
        sections=[(0,1.6,h-.85),(1.6,11.5,h+.23),(11.5,w,h-.12)]
        slabs.append(dict(chemin=[(0,d-.45),(0,2.2)],z=h-.88,ep=.20,
                          saillie=.65,plan="gauche"))
    # Appliquer le parement nettoyé après le relevé des fenêtres sur les photos originales.
    plans["avant"]["tex"]="parement"
    def finish(k):
        import numpy as np
        # Construire la peau extérieure et les terrasses à leurs vraies hauteurs.
        for index,(left,right,height) in enumerate(sections):
            crop_height=min(height,h)
            for a,b,plane in [((left,0),(right,0),"avant"),((right,d),(left,d),"arriere")]:
                if plane=="avant":
                    k["facade"](a,b,0,base_h,"socle")
                    k["facade"](a,b,base_h,crop_height,plane)
                else:
                    k["facade"](a,b,0,crop_height,plane)
                if height>h: k["facade"](a,b,h,height,None)
            if index==0: k["facade"]((0,d),(0,0),0,height,"gauche")
            if index==len(sections)-1: k["facade"]((w,0),(w,d),0,height,"droite")
            deck=height-.16
            k["face"]([(left,0,deck),(right,0,deck),(right,d,deck),(left,d,deck)],
                      "toit",None,np.array([0,0,1]))
            for a,b in [((left,0),(right,0)),((right,d),(left,d))]:
                k["boite_axe"](a,b,deck,height,.15,"beton")
            if index and sections[index-1][2]!=height:
                previous=sections[index-1][2]
                k["facade"]((left,d),(left,0),min(previous,height)-.16,max(previous,height),None)
        extra(k)
        beam=k["boite_axe"]
        for left,right,z in loggias:
            k["dalle"]([(left,.64),(right,.64)],z,.19,1.43,"avant")
            for x in (left+.06,right-.06):
                beam((x,-.72),(x,.02),z,z+.76,.06,"profil")
            for dz in (.46,.72):
                beam((left,-.72),(right,-.72),z+dz,z+dz+.035,.032,"profil")
            for x in (left+.04,(left+right)/2,right-.04):
                beam((x-.022,-.72),(x+.022,-.72),z,z+.77,.044,"profil")
        for i,(a,b) in enumerate(fronts):
            l,r=w*a/720,w*b/720
            if i==door_index:
                beam((l,.28),(r,.28),.012,.105,.63,"seuil")
                continue
            # Joues métalliques des rideaux, seuil continu et montants des vitrines.
            for x in (l+.025,r-.025):
                beam((x-.025,.09),(x+.025,.09),.025,base_h*.54,.06,"profil")
            beam((l,.085),(r,.085),.015,.075,.19,"seuil")
        if not rose:
            # Consoles inclinées portant le débord de toiture sur la rue latérale.
            for y in (2.7,5.1,7.6,10.1,12.6,d-.8):
                section=[(-.63,h-.91),(-.04,h-1.7),(.035,h-1.7),(-.39,h-.91)]
                for yy,ny in ((y-.09,-1),(y+.09,1)):
                    k["face"]([(x,yy,z) for x,z in section],"pierre",None,np.array([0,ny,0]))
                for idx in range(4):
                    a,b=section[idx],section[(idx+1)%4]
                    k["face"]([(a[0],y-.09,a[1]),(a[0],y+.09,a[1]),
                               (b[0],y+.09,b[1]),(b[0],y-.09,b[1])],"pierre",None)
            # Grilles de sécurité relevées dans les trois rangées hautes.
            for start,end,low,high in ((29,68,39,48),(155,178,39,48),(195,215,44,53),
                                       (29,68,100,111),(119,140,100,111),(155,178,100,111),
                                       (29,68,132,144),(119,140,132,144)):
                l,r=w*start/322,w*end/322
                za,zb=h*(1-high/337),h*(1-low/337)
                y=-.25 if r<=w*.45 else -.04
                for j in range(1,round((r-l)/.17)):
                    x=l+j*.17
                    beam((x-.011,y),(x+.011,y),za,zb,.022,"profil")
                beam((l,y),(r,y),(za+zb)/2,(za+zb)/2+.027,.028,"profil")
        # Condenseurs aux emplacements visibles, avec carter, ouïe et supports.
        from releve_clim_planches import CLIM
        (sx,sy),units=CLIM[key]
        for px,py in units:
            x,z=w*px/sx,h*(1-py/sy)
            off=.27 if not rose and x<w*.45 else 0
            y=-off-.24
            beam((x-.34,y),(x+.34,y),z-.21,z+.22,.39,"carter")
            pts=[(x+.08+.166*math.cos(j*math.tau/16),y-.20,z+.166*math.sin(j*math.tau/16)) for j in range(16)]
            k["face"](pts,"ventilation",None,np.array([0,-1,0]))
            for dz in (-.09,0,.09):
                beam((x-.054,y-.207),(x+.21,y-.207),z+dz,z+dz+.016,.012,"profil")
            for dx in (-.23,.23):
                beam((x+dx,-off+.025),(x+dx,y-.16),z-.267,z-.218,.04,"profil")
        for name,l,r,za,zb,level in frames:
            p=plans[name]
            along=np.array(p["d"])
            normal=np.array([along[1],-along[0]])
            def pane(left,right,low,high,offset):
                pts=[(*(np.array(p["o"])+along*u+normal*(level+offset)),z)
                     for u,z in ((left,low),(right,low),(right,high),(left,high))]
                k["face"](pts,"profil",None,np.array([*normal,0]))
            # Cadres en retrait, fond photographique conservant rideaux, reflets et volets.
            for x in (l,r-.038):
                pane(x,x+.038,za,zb,.055)
            for z in (za,zb-.038):
                pane(l,r,z,z+.038,.055)
            if r-l>1.55:
                mid=(l+r)/2
                pane(mid-.018,mid+.018,za,zb,.035)
        # Pan coupé de l'immeuble saumon. La déformation locale entraîne aussi les
        # appuis, tableaux et commerces ; la rue et les autres façades restent alignées.
        if rose:
            for i,(x,y,z) in enumerate(k["V"]):
                if x<4 and y<d:
                    k["V"][i]=(x,y+2.05*max(0,1-x/4)*max(0,1-y/d),z)
        (directory/"_fenetres_posees.json").write_text(json.dumps(poses))
    f.update(HEROS="g",TEXTURES=tex,PLANS=plans,MURS=[],RELIEFS=relief,
             DALLES=slabs,OBJETS=objects,EXTRA=finish,COULEURS={"profil":(.38,.4,.4),"seuil":(.42,.39,.34),
             "pierre":(.78,.68,.54),"carter":(.74,.71,.62),"ventilation":(.09,.09,.085)})





