"""Per-reference local measurements for the remaining buildings.

Image points are TL,TR,BR,BL in the explicitly recorded working image size.
World bounds designate existing architectural glazing, never wall billboards.
Unseen elevations retain their previous material and inferred construction.
"""
SPECS={}
def spec(key,size,direction=(1,-1.8,.6),note=''):
 s=dict(key=key,image_size=size,direction=direction,patches=[],note=note,geometry_fixes=[]);SPECS[key]=s;return s
def patch(s,name,group,axis,fixed,bounds,q,**kw):
 s['patches'].append(dict(name=name,group=group,axis=axis,fixed=fixed,bounds=bounds,quad=q,**kw))
def rect(x,y,r,b):return [(x,y),(r,y),(r,b),(x,b)]
# Distinct atrium photo vs the previous shared central texture.
s=spec('aksal_mall',[1672,941],(.8,-1.6,.65),'Deux atriums vitrés différenciés, photographies locales et arêtes des menuiseries adoucies ; coque et coupoles conservées.')
patch(s,'atrium_gauche','Vitrages',0,12.18,[3.04,26.96,.29,20.66],[(491,231),(533,239),(533,341),(491,332)])
patch(s,'atrium_central_gauche','Vitrages',0,7.18,[80.04,92.96,.39,21.96],[(828,228),(911,230),(911,341),(828,339)])
patch(s,'atrium_central_droit','Vitrages',0,7.18,[93.04,105.96,.39,21.96],[(915,230),(1001,232),(1001,342),(915,341)])
# Calypso: the murals are already local maps on ribbed geometry. The adjacent
# commercial glazing was still a uniform dark material and now has own crops.
s=spec('calypso_v3',[2048,1143],(1.2,-1.5,.7),'Vitrages du restaurant et des boutiques différenciés ; fresques et ouvertures des marquises conservées. Aucune rue, voiture ni palmier ajouté.')
for n,(a,b,q) in enumerate([(18.64,21.06,[(1634,531),(1682,540),(1682,573),(1634,563)]),(21.84,24.26,[(1701,547),(1743,556),(1743,586),(1701,577)]),(25.04,27.46,[(1785,427),(1808,427),(1808,465),(1785,466)]),(28.24,30.66,[(1825,439),(1843,442),(1843,478),(1825,475)]),(31.44,33.86,[(1862,450),(1875,452),(1875,485),(1862,483)])]):
 patch(s,'boutique_etage_%d'%n,'Vitrages',1,31.62,[a,b,4.09,6.11],q)
# Police station, actual inset glazing behind the modelled grilles.
s=spec('commissariat_3d_v2',[2048,1143],(1,-1.9,.7),'Vitrages frontaux et latéral issus de trois zones distinctes ; grilles, portes et caméras 3D conservées.')
patch(s,'vitre_porche','Vitrages_en_retrait',0,1.59,[4.35,5.2,1.45,2.93],[(737,534),(775,536),(775,638),(737,636)])
patch(s,'vitre_angle','Vitrages_en_retrait',0,.19,[10.1,11.92,1.45,2.7],[(1237,527),(1335,530),(1335,612),(1237,612)])
patch(s,'vitre_laterale','Vitrages_en_retrait',1,11.81,[.065,7.815,1.44,2.71],[(1338,530),(1800,589),(1800,664),(1338,611)])
# Roof dome: front photograph matches individual existing panes. Erroneous
# diagonal canopy consoles are replaced separately by correctly sized rods.
s=spec('dome_contemporain_v2',[1448,1086],(-1.5,-1,.8),'Dix vitrages frontaux individualisés et consoles de marquise corrigées ; toiture percée et oculus conservés.')
for n in range(10):
 a=-19.96+4*n;b=a+3.92;x=114+n*25.1
 patch(s,'baie_pignon_%02d'%n,'Vitrages',0,-55.82,[a,b,.24,5.51],rect(x,974,x+24,1005))
s['geometry_fixes']=['dome_consoles']
# Eurolux: keep actual louvers, photo glazing only on the two storefront planes.
s=spec('eurolux',[2400,1792],(1,-1.8,.65),'Deux vitrines photographiques dédiées au rez-de-chaussée ; lames du brise-soleil et profondeur des baies conservées.')
patch(s,'vitrine_avant','Vitrages',0,.18,[4.04,23.21,.22,3.96],[(330,1235),(1197,1270),(1197,1524),(330,1487)])
patch(s,'vitrine_laterale','Vitrages',1,23.82,[.79,18.68,.22,3.96],[(1210,1268),(2232,1179),(2232,1431),(1210,1523)])
# Suisse gets its 45 measured loggia crops from the saved reference camera.
s=spec('hotel_suisse_v3',[2048,1143],(-.3,-1.7,.4),'Vitrages des 45 loggias recalés : extractions locales de verre sans les garde-corps peints ; zones occultées estimées à partir d’une baie visible. Profils mesurés conservés.')
s['geometry_fixes']=['suisse_individual_windows']
# Arched glazing: real silhouettes and carved surrounds are kept.
s=spec('mediatheque_hassan_ii',[1774,887],(-1.4,-1.7,.7),'Portes cintrées et grande baie de la tour différenciées par quatre extractions locales, sans recouvrir les sculptures ni combler les arcs.')
for n,(cx,w,q) in enumerate([(4.2,3.27,rect(109,260,143,333)),(10,4.02,rect(164,253,203,333)),(15.8,3.27,rect(219,260,253,333))]):
 patch(s,'porte_tour_%d'%n,'Vitrages_arques',0,.31,[cx-w/2,cx+w/2,.35,9.7 if n==1 else 8.5],q)
patch(s,'baie_tour_haute','Vitrages_arques',0,.31,[7.62,12.38,15.3,24.4],rect(167,71,204,148))
# Louvers villa: separate curtain, return and low door rather than stretching
# the same small picture on every window, including the hidden elevations.
s=spec('villa_louvers',[1672,941],(-1,-1.6,.65),'Quatre vitrages de façade individualisés et veinage du bois recalé à l’échelle ; brise-soleil et portiques conservés en 3D.')
patch(s,'rideau_balcon_gauche','Vitrages',0,4.18,[1.04,7.51,3.74,6.41],[(513,255),(640,267),(640,320),(513,340)])
patch(s,'rideau_derriere_lames','Vitrages',0,1.38,[9.14,15.31,3.84,8.71],[(1174,290),(1203,295),(1203,313),(1174,309)])
patch(s,'porte_basse_gauche','Vitrages',0,.88,[5.44,7.61,.19,2.71],[(726,423),(842,438),(842,470),(726,450)])
patch(s,'fenetre_retour','Vitrages',1,8.12,[2.44,3.31,4.04,6.26],[(848,229),(873,224),(873,322),(848,327)])
# Tropical villa: foliage occludes the lower half; only unobstructed glass is
# used, and the existing garden masks its inferred lower portion in the GLB.
s=spec('villa_tropicale',[1774,887],(.7,-1.8,.3),'Baie principale découpée en six panneaux photographiques distincts ; porte du jardin et vitrage latéral différenciés. Végétation 3D conservée.')
for n,(a,b) in enumerate(zip([12.74,15,17.2,19.4,21.6,23.8],[15,17.2,19.4,21.6,23.8,26.16])):
 x=512+n*27
 patch(s,'baie_panorama_%d'%n,'Vitrages',0,5.18,[a,b,1.49,4.11],rect(x,197,x+26,224))
patch(s,'baie_laterale','Vitrages',1,30.82,[7.04,9.76,1.44,3.86],[(1456,154),(1491,149),(1491,185),(1456,190)])
# West LA restaurant: independent storefront glazing and upper flat window.
# Showroom uses a continuous front glazing strip to avoid duplicated cars.
s=spec('west_la_complex',[1672,941],(.7,-1.8,.65),'Vitrines du restaurant individualisées, bande vitrée Auto Nejma recalée ; deux bâtiments et leurs fichiers séparés conservés.')
frontquad=[(181,339),(672,359),(672,403),(181,382)]
def bil(q,u,v):return [(1-v)*((1-u)*q[0][i]+u*q[1][i])+v*((1-u)*q[3][i]+u*q[2][i]) for i in range(2)]
for n in range(6):
 a=.54+n*3.5;b=a+3.07;u=n/6;v=(n+1)/6;q=[bil(frontquad,u,0),bil(frontquad,v,0),bil(frontquad,v,1),bil(frontquad,u,1)]
 patch(s,'restaurant_vitrine_%d'%n,'R_Vitrages',0,3.38,[a,b,1.49,4.61],q)
patch(s,'showroom_vitrine','S_Vitrages_courbes',0,None,[31,58,.25,4.25],[(963,386),(1545,376),(1545,458),(963,481)],normal_limit=.35,secondary_bounds=[-1,10.4])
# Hi3D local panels. Target points measured on the saved source GLB preview;
# ray intersections recover the actual surface plane. No scene-wide projection.
def hi(key,size,note):
 s=spec(key,size,(4,-1.8,.65),note);s['preview_camera']='measurement_camera.json';s['hi_panels']=[];return s
def panel(s,name,target,source,kind='glass',**kw):s['hi_panels'].append(dict(name=name,target_quad=target,quad=source,kind=kind,**kw))
s=hi('bab_atlas',[900,900],'Panneau publicitaire, enseignes et trois baies supérieures recalés sur leurs plans réels ; verres aplanis localement et cadres ajoutés. Socle ramené à Z=0.')
panel(s,'publicite',[(400,98),(818,78),(841,316),(413,334)],[(249,33),(686,85),(706,299),(277,297)],'sign')
panel(s,'baie_haut_gauche',[(464,485),(583,480),(583,564),(464,574)],[(349,482),(451,474),(451,555),(349,575)])
panel(s,'porte_haut',[(642,483),(693,482),(693,558),(642,565)],[(518,471),(567,468),(567,546),(518,554)])
panel(s,'baie_haut_droite',[(735,480),(817,477),(817,553),(735,558)],[(631,462),(713,455),(713,528),(631,540)])
panel(s,'enseigne_restalis',[(389,613),(544,604),(544,640),(389,652)],[(224,648),(437,620),(437,676),(224,714)],'sign')
panel(s,'enseigne_bab_atlas',[(699,592),(837,586),(837,630),(699,643)],[(617,601),(753,575),(753,629),(617,671)],'sign')
s['geometry_fixes']=['ground_origin']
s=hi('azur_hotel_v3',[1600,1600],'Vitrines des boutiques et panneau hôtel haute résolution recalés sur les baies existantes ; cadres en relief, aucune projection sur les murs.')
panel(s,'smoke_vitrine',[(288,526),(374,523),(374,609),(288,614)],rect(451,1017,622,1245))
panel(s,'mobile_vitrine',[(875,504),(953,499),(953,589),(875,596)],[(1318,1017),(1418,1013),(1418,1169),(1318,1188)])
panel(s,'hotel_lettres',[(357,355),(872,336),(872,367),(357,387)],[(627,648),(1382,733),(1382,804),(627,723)],'sign',relief='white')
s=hi('opra',[1200,600],'Deux enseignes nettes et quatre vitrages de façade sur leurs plans physiques ; lettres dorées extrudées depuis la référence. Origine au sol corrigée.')
panel(s,'enseigne_opra',[(341,312),(559,299),(559,372),(341,386)],[(388,125),(700,176),(700,285),(388,251)],'sign',relief='gold')
panel(s,'enseigne_arabe',[(706,311),(822,310),(822,381),(706,378)],[(853,250),(982,269),(982,338),(853,320)],'sign',relief='gold')
for n,(a,b,x0,x1) in enumerate([(426,453,524,565),(489,513,610,644),(551,574,691,722),(602,620,768,792)]):
 panel(s,'fente_%d'%n,[(a,414),(b,412),(b,505),(a,508)],[(x0,350),(x1,354),(x1,469),(x0,468)])
s['geometry_fixes']=['ground_origin']
s=hi('pershing_hi3d_affine',[1200,586],'Vitrages supérieurs et vitrine Oliver recalés ; enseigne LE PERSHING convertie en lettres blanches en relief sur son panneau existant.')
panel(s,'vitrage_lounge',[(370,450),(695,444),(695,481),(370,491)],[(263,260),(668,260),(668,291),(263,292)])
panel(s,'vitrage_intermediaire',[(372,526),(697,516),(697,558),(372,571)],[(264,335),(667,336),(667,377),(264,374)])
panel(s,'vitrine_oliver',[(570,625),(698,615),(698,677),(570,683)],[(483,434),(672,434),(672,512),(483,512)])
panel(s,'pershing_lettres',[(485,403),(631,398),(631,422),(485,427)],rect(376,202,597,236),'sign',relief='white')
# Orange reconstructed with the existing native builder, correcting three
# generated levels to the reference's two. Every front opening gets own crop.
s=spec('commercial_orange',[1678,937],(-.7,-1.7,.5),'Deux niveaux reconstruits conformément à l’image, douze baies et portes avec textures propres, enseignes et bandeaux orange en relief.')
s['geometry_fixes']=['orange_two_storeys']
ground=[(-11.45,-9.45,.42,4.05),(-1.05,.45,.42,4.05),(3.45,6.85,.40,3.72),(7.35,10.7,.40,3.72),(11.15,14.25,.40,3.72)]
upper=[(-12.05,-10.15,6.15,8.35),(-7.2,-1.65,6.05,8.32),(.45,2.35,6.1,8.32),(3.25,6.75,5.95,8.27),(7.05,10.3,5.85,8.2),(10.65,13.95,5.65,8.1),(14.25,15,5.5,7.6)]
source_ground=[[(258,635),(328,638),(328,800),(258,800)],[(896,661),(943,662),(943,798),(896,797)],[(1114,627),(1207,641),(1207,769),(1114,766)],[(1269,650),(1360,659),(1360,769),(1269,769)],[(1415,664),(1492,674),(1492,772),(1415,770)]]
source_upper=[[(230,346),(322,355),(322,471),(230,465)],[(538,371),(787,397),(787,502),(538,481)],[(860,404),(961,415),(961,513),(860,505)],[(1042,424),(1206,450),(1206,544),(1042,526)],[(1270,468),(1362,486),(1362,559),(1270,550)],[(1411,494),(1493,510),(1493,579),(1411,570)],[(1559,510),(1580,514),(1580,584),(1559,580)]]
for row,holes,qs in [('rdc',ground,source_ground),('haut',upper,source_upper)]:
 for n,(bounds,q) in enumerate(zip(holes,qs)):
  a,b,z,c=bounds;patch(s,'orange_%s_%d'%(row,n),'Vitrages',0,-4.46,[a+.04,b-.04,z+.04,c-.04],q)
# Coordinates corrected after inspecting the actual reference (working 2048).
p=SPECS['commissariat_3d_v2']['patches']
p[0]['quad']=[(752,605),(782,605),(782,743),(752,743)]
p[1]['quad']=[(1224,650),(1385,652),(1385,763),(1224,760)]
p[2]['quad']=[(1396,652),(1776,665),(1776,765),(1396,765)]
p=SPECS['eurolux']['patches'];p[0]['quad']=[(570,1233),(1050,1233),(1050,1506),(570,1506)];p[1]['quad']=[(1350,1233),(2080,1270),(2080,1468),(1350,1506)]

# Opra: remove the Hi3D pseudo-lettering across the upper cladding; retain
# only the source glyphs as cutout texture plus actual extruded outlines.
SPECS['opra']['clear_upper_cladding']=[[(214,292),(640,286),(640,410),(214,431)],[(640,300),(875,303),(875,409),(640,410)],[(875,316),(1108,330),(1108,429),(875,411)]]
for p in SPECS['opra']['hi_panels']:
 if p.get('relief'):p['glyph_only']=True
 if p['name']=='enseigne_opra':
  p['target_quad']=[(338,302),(560,290),(560,397),(338,410)]
  p['quad']=[(380,125),(702,176),(702,310),(380,257)]
