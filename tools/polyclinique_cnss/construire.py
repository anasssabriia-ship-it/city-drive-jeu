"""Reconstruction de l'enveloppe visible sur la planche CNSS."""
import math
import sys
from pathlib import Path
import bpy

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root / "tools/facade_kit"))
from kit import Kit

out = root / "resultats_codex/polyclinique_cnss"
k = Kit("Polyclinique CNSS Ziraoui")
for name, color in {
    "Pierre": (.69,.65,.59), "Parement": (.76,.72,.65), "Tableaux": (.47,.44,.38),
    "Toit": (.36,.38,.38), "Aluminium": (.31,.35,.37), "Profil": (.076,.096,.11),
    "CNSS": (.014,.12,.34), "Azur": (.06,.39,.61), "Acier": (.43,.47,.49),
    "Plafonnier": (.94,.86,.63), "Groupe": (.63,.63,.59)
}.items():
    k.couleur(name,color,.44,metal=.35 if name in ("Aluminium","Profil","Acier","CNSS") else 0)
for i,color in enumerate([(.076,.124,.16),(.11,.17,.19),(.07,.105,.15)]):
    k.verre("Verre"+str(i), color)
for name in ("enseigne","admission"):
    k.image(name,str(here/(name+".jpg")),.6)
F=(1,0)
def box(a,b,c,d,z,h,m):
    k.boite((0,0),F,a,z,b,h,-d,-c,m)
def panel(a,b,y,z,h,mat):
    k.quad((0,0),F,a,z,b,h,-y,mat,[(0,0),(1,0),(1,1),(0,1)])
def windows(origin,direction,length,z,h,cuts):
    k.mur_perce(origin,direction,length,z,h,cuts,"Pierre")
    for j,(a,b,c,d) in enumerate(cuts):
        k.fenetre(origin,direction,a,b,c,d,"Tableaux",prof=.29,cadre="Aluminium",
                  verre="Verre"+str(j%3),nv=max(1,round((c-a)/1.4)-1),nh=0,ep=.055,appui=True)
width,depth,pitch=46,16,4.35
roof=4*pitch
for row in range(4):
    z=row*pitch
    cols=[(.95+i*2.88,3.54+i*2.88) for i in range(15)]
    cuts=[(a,z+(1.08 if row else .52),b,z+3.03) for a,b in cols]
    if row==0: cuts=[p for p in cuts if p[2]<15 or p[0]>30]+[(15,.08,30,3.52)]
    windows((0,0),F,width,z,z+pitch,cuts)
    windows((width,depth),(-1,0),width,z,z+pitch,[(1+i*3.65,z+1.23,3.7+i*3.65,z+2.94) for i in range(12)])
    for origin,direction in [((0,depth),(0,-1)),((width,0),(0,1))]:
        windows(origin,direction,depth,z,z+pitch,[(1,z+1.28,4.5,z+2.9),(7.2,z+1.28,9.3,z+2.9),(11.3,z+1.28,14.4,z+2.9)])
    box(0,width,-.24,.04,z+3.24,z+3.52,"Parement")
    box(width,width+2.7,.3,7,z+3.65,z+3.92,"Tableaux")
    box(width,width+2.74,.22,.46,z+3.65,z+4.86,"Parement")
    box(width+2.54,width+2.74,.46,7,z+3.65,z+4.86,"Parement")
for i in range(16):
    x=.56+i*2.88
    box(x,x+.22,-.38,.03,.18,roof+.12,"Parement")
for x in (0,width-.42):box(x,x+.42,-.33,.16,0,roof+.5,"Parement")
box(0,width,0,depth,roof,roof+.18,"Toit")
for y in (0,depth-.18):box(0,width,y,y+.18,roof,roof+.60,"Parement")
for x in (0,width-.18):box(x,x+.18,0,depth,roof,roof+.60,"Parement")
for x,y,w,d,h in [(7,6,6,4,1.3),(25,8,7,4,1.15),(40,3,3.8,5,1.3)]:
    box(x,x+w,y,y+d,roof+.18,roof+h,"Pierre")
    box(x-.08,x+w+.08,y-.08,y+d+.08,roof+h,roof+h+.15,"Parement")
# The canopy projects towards the gate, independently of the upper sign.
box(10,36,-5.7,.20,4.03,4.42,"Tableaux")
box(10,36,-5.72,-5.45,4.03,5.61,"Parement")
for x in (10,35.73):box(x,x+.27,-5.7,0,4.03,5.61,"Parement")
for x in (13.7,31.9):
    for y in (-4.65,-1.15):box(x,x+.69,y,y+.69,0,4.04,"Parement")
for x in (17,26):box(x,x+3,-4,-3.74,4.01,4.03,"Plafonnier")
box(14.03,34.65,-.87,-.33,8.85,11.86,"CNSS")
panel(14.07,34.61,-.876,9.52,11.82,"enseigne")
box(14.03,34.65,-.88,-.33,8.85,9.43,"Azur")
box(19.35,27.75,-5.81,-5.49,4.04,6.12,"Parement")
panel(19.38,27.72,-5.82,4.07,6.09,"admission")
def disc(x,y,z,r,mat):
    k.face([(x+r*math.cos(t*math.tau/24),y,z+r*math.sin(t*math.tau/24)) for t in range(24)],mat)
for x,z in [(1.4,14.2),(11.8,14.3),(19.3,14.3),(8.65,10.05),(8.65,5.72),(39.5,5.75)]:
    box(x,x+.94,-.66,-.16,z,z+.65,"Groupe")
    disc(x+.35,-.67,z+.32,.225,"Profil")
    for j in range(4):box(x+.13,x+.57,-.686,-.67,z+.18+j*.085,z+.198+j*.085,"Acier")
# Blue perimeter railings and sliding entrance gate.
for a,b in [(-3,16),(30,49.5)]:
    box(a,b,-8.12,-7.76,0,.49,"Pierre")
for a,b in [(-3,16),(16,23),(23,30),(30,49.5)]:
    for z in (.48,1.74,2.13):box(a,b,-8.05,-7.98,z,z+.062,"CNSS")
    for j in range(round((b-a)/.33)):
        x=a+.12+j*.33
        box(x,x+.057,-8.09,-7.99,.23 if 16<=a<30 else .49,2.39+.08*(j%2),"CNSS")
    for j in range(round((b-a)/4.4)):
        x=a+(j+.5)*(b-a)/round((b-a)/4.4)
        disc(x,-8.105,1.64,.42,"Azur")
        disc(x,-8.12,1.64,.34,"CNSS")
for x in (-3,9,16,30,39,49.25):
    box(x,x+.27,-8.23,-7.75,0,2.48,"Parement")
# The reception booth is visible in the aerial and entrance views.
box(-1,4.2,-6.8,-3.3,0,2.64,"Parement")
k.fenetre((0,-6.81),F,-.42,.84,3.65,2.12,"Tableaux",prof=0,cadre="Profil",verre="Verre1",nv=2,nh=0)
box(-1.3,4.5,-7.12,-3,2.63,2.99,"Azur")
k.exporter(str(out/"polyclinique_cnss_ziraoui.glb"))
