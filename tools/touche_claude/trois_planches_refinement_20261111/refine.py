"""Local refinements of the three completed Claude GLBs, without regeneration.
Originals remain unchanged. Output: assets/models_touche_claude/<key>_refine/.
"""
from pathlib import Path
import sys,json,math,hashlib,struct
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'render-backups/trois_batiments_refinement_20261111/before'
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_base import Model,linear

def drop(prefix):
    for ob in list(bpy.context.scene.objects):
        if ob.type=='MESH' and ob.name.startswith(prefix):bpy.data.objects.remove(ob,do_unlink=True)

def mapped_material(source,name,path):
    material=source.copy();material.name=name;nodes=material.node_tree.nodes;shader=nodes.get('Principled BSDF')
    for link in list(shader.inputs['Base Color'].links):material.node_tree.links.remove(link)
    texture=nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(path),check_existing=True);texture.image.pack()
    material.node_tree.links.new(texture.outputs['Color'],shader.inputs['Base Color']);return material,texture

def arc_s(x,y,glass=False):
    r=2.9 if glass else 4.05;cx=10.5;cy=2.4;xb=-8.6
    if x<=cx:return max(0,x-xb)
    if x>=cx+r-.06 and y>=cy:return cx-xb+r*math.pi/2+y-cy
    angle=math.atan2(y-cy,x-cx);return cx-xb+r*(max(-math.pi/2,min(0,angle))+math.pi/2)

def glazing(key,out):
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or not any('Verre bleu sombre' in s.material.name for s in ob.material_slots if s.material):continue
        if not any(k in ob.name for k in ['Vitrage','Vitrages']):continue
        source=ob.material_slots[0].material
        name='Refine Verre bleu nuance';material=bpy.data.materials.get(name)
        if not material:material,_=mapped_material(source,name,out/'textures/vitrage_nuances.jpg');material.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.23
        ob.data.materials.clear();ob.data.materials.append(material)
        uv=ob.data.uv_layers.active or ob.data.uv_layers.new(name='UVMap')
        for face in ob.data.polygons:
            center=ob.matrix_world@face.center
            if key=='hotel_balcons_reference':
                floor=max(-1,min(5,int((center.z-4.2)/3.3)))
                if 'facade' in ob.name:
                    axis=0;centers=[-9.05,-3.02,3.02,9.05];half=2.36;zbase=4.2+max(0,floor)*3.3+.26;height=2.62
                else:
                    axis=1 if 'laterales' in ob.name else 0;centers=[4.3,10.7] if axis==1 else [-7.4,0,7.4];half=1.01;zbase=(.8 if center.z<4.2 else 4.2+max(0,floor)*3.3)+.69;height=1.52
                col=min(range(len(centers)),key=lambda i:abs(center[axis]-centers[i]));variant=(col+floor*3)%4
                for li in face.loop_indices:
                    p=ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co
                    u=(p[axis]-centers[col]+half)/(2*half);v=(p.z-zbase)/height
                    uv.data[li].uv=((variant+max(.003,min(.997,u)))/4,max(.003,min(.997,v)))
            elif key=='immeuble_courbe_contemporain' and ob.name.startswith('Vitrages_courbes'):
                floor=max(0,min(4,int((center.z-.4)/3.5)));bottom=[.4,4.1,7.6,11.1,14.6][floor]
                for li in face.loop_indices:
                    p=ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co
                    uv.data[li].uv=(arc_s(p.x,p.y,True)/8+floor*.13,(p.z-bottom)/3.05)
            else:
                axis=0 if abs(face.normal.y)>.4 else 1
                for li in face.loop_indices:
                    p=ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co;uv.data[li].uv=(p[axis]/6,p.z/2.8)

def canopy(m,root,height,small=False):
    """Separate tapered, bent leaflets; no large flat fan-shaped leaf plates."""
    rng=m.rng;root=Vector(root);leaf=bpy.data.materials.get('Feuillage vert');dark=bpy.data.materials.get('Feuillage ombre');trunk=bpy.data.materials.get('Ecorce palmier')
    fronds=22 if small else 26;stations=20 if small else 26
    for j in range(fronds):
        angle=j*2.399963;direction=Vector((math.cos(angle),math.sin(angle),0));side=Vector((-direction.y,direction.x,0));length=(height*.30 if not small else 1.38)*rng.uniform(.85,1.15)
        elevation=.72 if j<5 else .36 if j<15 else .12;droop=.34 if j<5 else .70 if j<15 else .82
        def point(t):return root+direction*length*t+Vector((0,0,length*(elevation*t-droop*t*t)))
        last=root
        for k in range(1,stations+1):
            t=k/stations;at=point(t);m.rod('Refine_Palmes_rachis',trunk,last,at,.009*(1-t)+.003,5)
            for sign in [-1,1]:
                reach=length*(.22 if small else .26)*math.sin(math.pi*t)**.65;tip=at+side*reach*sign+direction*length*.10+Vector((0,0,-reach*.42));width=(.018 if small else .035)*math.sin(math.pi*t)**.45
                v=[]
                for l in range(4):
                    u=l/3;p=at.lerp(tip,u)+Vector((0,0,reach*.14*math.sin(math.pi*u)));w=width*math.sin(math.pi*u+.08)
                    v.extend([tuple(p-direction*w),tuple(p+direction*w)])
                m.mesh('Refine_Palmes_folioles',leaf if (j+k)%4 else dark,v,[(2*l,2*l+1,2*l+3,2*l+2) for l in range(3)],smooth=True)
            last=at

def shrub(m,center,radii):
    center=Vector(center);rng=m.rng;leaf=bpy.data.materials.get('Feuillage vert');dark=bpy.data.materials.get('Feuillage ombre');vertices=[];faces=[];n=10;rows=7
    for j in range(rows+1):
        phi=math.pi*j/rows
        for i in range(n):
            theta=math.tau*i/n;r=1+rng.uniform(-.11,.11)
            vertices.append(tuple(center+Vector((math.sin(phi)*math.cos(theta)*radii[0]*r,math.sin(phi)*math.sin(theta)*radii[1]*r,math.cos(phi)*radii[2]*r))))
    for j in range(rows):
        for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    m.mesh('Refine_Haies_volumes',dark,vertices,faces,smooth=True)
    for i in range(90):
        a=rng.random()*math.tau;b=math.acos(rng.uniform(-1,1));normal=Vector((math.sin(b)*math.cos(a),math.sin(b)*math.sin(a),math.cos(b)));p=center+Vector((normal.x*radii[0],normal.y*radii[1],normal.z*radii[2]));u=Vector((-math.sin(a),math.cos(a),.2))*rng.uniform(.045,.085);v=normal.cross(u)*.55
        m.mesh('Refine_Haies_feuilles',leaf if i%4 else dark,[tuple(p-u),tuple(p-v),tuple(p+u),tuple(p+v)],[(0,1,2),(0,2,3)],smooth=True)

def rect_frame(m,material,cx,y,z0,z1,width,t=.055):
    for x in [cx-width/2,cx+width/2]:m.box('Refine_Encadrements',material,(x,y,(z0+z1)/2),(t,.13,z1-z0))
    for z in [z0,z1]:m.box('Refine_Encadrements',material,(cx,y,z),(width,.13,t))

def hotel(m,out):
    drop('Palmes_rachis');drop('Palmes_folioles')
    for x in [-11.6,11.6]:canopy(m,(x+.10,-.1,4.98),3.3,True)
    dark=bpy.data.materials.get('Metal anthracite');gold=bpy.data.materials.get('Metal champagne');stone=bpy.data.materials.get('Pierre beige');warm=bpy.data.materials.get('Spots chauds')
    # Top coping and anchor plates follow the existing six balcony levels.
    for level in [4.26,7.56,10.86,14.16,17.46,20.76,24.06]:
        m.box('Refine_Couvertines_balcons',stone,(0,-1.88,level+.56),(24.65,.24,.055))
        for x in [-12.0,-6.0,0,6.0,12.0]:m.box('Refine_Platines_garde_corps',dark,(x,-1.885,level+.47),(.13,.055,.12))
    # Keep Claude's measured HOTEL/H lettering, clean only the Arabic plaque.
    for ob in bpy.context.scene.objects:
        if ob.name.startswith('Plaque_enseigne_reference'):
            material,_=mapped_material(ob.material_slots[0].material,'Refine Arabe original net',out/'textures/arabe_net.png');ob.data.materials.clear();ob.data.materials.append(material)
            uv=ob.data.uv_layers.active
            for face in ob.data.polygons:
                for li in face.loop_indices:
                    p=ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co;uv.data[li].uv=((p.x-1.45)/4.35,(p.z-3.58)/1.07)
    rect_frame(m,gold,0,-.12,.80,3.40,3.5,.065)
    for x in [-.20,.20]:m.rod('Refine_Poignees_portes',gold,(x,-.25,1.66),(x,-.25,2.29),.023,9)
    m.box('Refine_Lumiere_hall',warm,(0,1.05,3.80),(3.1,.12,.025))
    for z in [3.87,4.70]:m.box('Refine_Profiles_enseigne',dark,(0,-2.756,z),(12.62,.045,.035))
    # Separate dark expansion joints and drip grooves under the marquise.
    m.box('Refine_Larmier_marquis',dark,(0,-2.49,3.52),(24.8,.055,.045))
    m.features.update({'copings_and_rail_anchors':True,'palm_canopies_rebuilt':2,'arabic_glyphs_from_reference_cleaned':True,'glazing_variations':True,'gold_entry_portal':True})

def ibeams(m,material,a,b,width=.42,depth=.28,flange=.043,web=.027):
    a=Vector(a);b=Vector(b);d=(b-a).normalized();u=Vector((0,1,0));v=d.cross(u).normalized()
    # I-profile cross section, extruded along the original diagonal brace.
    w=width/2;h=depth/2;t=web/2;f=flange
    section=[(-w,-h),(w,-h),(w,-h+f),(t,-h+f),(t,h-f),(w,h-f),(w,h),(-w,h),(-w,h-f),(-t,h-f),(-t,-h+f),(-w,-h+f)]
    vertices=[tuple(p+u*x+v*y) for p in [a,b] for x,y in section];n=len(section)
    m.mesh('Refine_Poutres_I',material,vertices,[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])

def chantier(m,out):
    steel=bpy.data.materials.get('Acier brut rouille');alum=bpy.data.materials.get('Aluminium satine');dark=bpy.data.materials.get('Metal anthracite')
    # The old window grid sat behind the wrapped uprights. Align the actual
    # openings with the three H interiors, preserving those existing uprights.
    drop('Mur_beton_etages');drop('Fenetres_etages');holes=[]
    glass=bpy.data.materials.get('Refine Verre bleu nuance')
    for k in range(3):
        x0=-22.3+k*13.1/3;x1=x0+13.1/3-1.0
        for z0,z1 in [(5.35,7.70),(8.70,11.05)]:
            a=x0+.69;b=x1-.69;holes.append((a,b,z0,z1))
            m.window('Refine_Fenetres_etages','X',.18,a,b,z0,z1,dark,glass,-1,1)
            m.checks.append({'name':f'fenetre_H_{k}_{z0}', 'origin':[(a+b)/2,-.5,(z0+z1)/2], 'direction':[0,1,0], 'max_distance':1.0, 'expect':'clear_structure'})
    m.wall('Mur_beton_etages',bpy.data.materials.get('Beton brut'),'X',.30,-23.2,-9.2,5.2,12.3,holes,.30)
    # Keep the three insulation Hs and their geometry. Remove baked window
    # fragments from the local wrap tile, retaining its original blue print.
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH':continue
        for slot in ob.material_slots:
            if slot.material and slot.material.name=='Isolant imprime de reference':
                material=bpy.data.materials.get('Refine Isolant imprime propre')
                if not material:material,_=mapped_material(slot.material,'Refine Isolant imprime propre',out/'textures/isolant_sans_fenetre.png')
                slot.material=material
    drop('Poutre_diagonale')
    for y in [-.15,16.9]:
        a=Vector((20.6,y,12.1));b=Vector((29.6,y,5.1));ibeams(m,steel,a,b)
        for t in [.06,.45,.94]:
            pos=a.lerp(b,t);m.box('Refine_Platines_charpente',steel,(pos.x,y-.17,pos.z),(.65,.055,.52))
            for dx in [-.21,.21]:
                for dz in [-.15,.15]:m.rod('Refine_Boulons_charpente',alum,(pos.x+dx,y-.22,pos.z+dz),(pos.x+dx,y-.25,pos.z+dz),.031,6)
    # Fasteners and the panel joints give scale to the large sign cassette.
    for x in [-8.95,-5.95,-2.95,.05,3.05,6.05,9.05,12.05,14.75]:
        for z in [5.38,10.77]:m.rod('Refine_Fixations_enseigne',alum,(x,-.625,z),(x,-.65,z),.022,7)
    for x in [-21,-17,-13,-8,-3,2,7,12,16]:
        for z in [11.55,12.03]:m.rod('Refine_Trous_banches_front',dark,(x,.13,z),(x,.11,z),.024,7)
    # Service louvres and pull handle on the back, visible in the supplied rear view.
    for x in [8.6,-14.4]:
        for i in range(9):m.box('Refine_Lames_grilles_arriere',dark,(x,17.025,2.29+i*.077),(1.0,.048,.022))
    m.rod('Refine_Poignee_service',alum,(2.9,17.025,1.4),(2.9,17.025,1.63),.018,8)
    m.features.update({'insulation_print_cleaned':True,'windows_aligned_inside_H':6,'diagonal_I_section_beams':2,'bolted_splices':True,'sign_fasteners':True,'rear_louvres':True,'glazing_variations':True})

def courbe(m,out):
    dark=bpy.data.materials.get('Metal anthracite');white=bpy.data.materials.get('Enduit blanc chaud');alum=bpy.data.materials.get('Aluminium satine')
    # Refine Claude's continuous blade without replacing its mesh topology.
    for ob in list(bpy.context.scene.objects):
        if ob.type!='MESH':continue
        if ob.name.startswith('Lame_blanche_sculptee'):
            inverse=ob.matrix_world.inverted()
            for vertex in ob.data.vertices:
                p=ob.matrix_world@vertex.co;t=max(0,min(1,1-p.z/19.3));old=-8.6+10.5*t**2.2;new=-8.6+5.4*t**2.0;p.x=new+(p.x-old)*.84;vertex.co=inverse@p
            ob.data.update()
        elif ob.name.startswith('Lame_blanche_pied'):
            # Claude's sliced foot also had an internal cap at every slice.
            # Keep its profile, but make one closed sweep without those caps.
            vertices=[];flat=[];top=[];n=24
            for i in range(n+1):
                t=i/n;x=-3.94+5.64*t;y=-1.95+.15*t;h=2.6*(1-t)**1.6+.25
                vertices.extend([(x,y,0),(x,y,h),(x,y+.45,h),(x,y+.45,0)])
            for i in range(n):
                a=4*i;b=4*(i+1)
                for j in range(4):
                    face=(a+j,b+j,b+(j+1)%4,a+(j+1)%4)
                    (top if j==1 else flat).append(face)
            flat.extend([(0,1,2,3),(4*n+3,4*n+2,4*n+1,4*n)])
            material=bpy.data.materials.get('Lame blanche lisse')
            m.mesh('Refine_Lame_pied_continu',material,vertices,flat,smooth=False)
            m.mesh('Refine_Lame_pied_continu',material,vertices,top,smooth=True)
            bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.name.startswith('Vegetation_retombante'):
            for vertex in ob.data.vertices:
                if vertex.co.z<2.15:vertex.co.z=2.15-(2.15-vertex.co.z)*.65
        elif ob.name.startswith('Etancheite_toit'):
            uv=ob.data.uv_layers.active
            for face in ob.data.polygons:
                for li in face.loop_indices:
                    p=ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co;uv.data[li].uv=(p.x/2,p.y/2)
        elif ob.name.startswith('Garde_corps_perfores'):
            material,texture=mapped_material(ob.material_slots[0].material,'Refine Aluminium perfore',out/'textures/perforations_regulieres.png');shader=material.node_tree.nodes['Principled BSDF'];material.node_tree.links.new(texture.outputs['Alpha'],shader.inputs['Alpha']);material.surface_render_method='DITHERED';ob.data.materials.clear();ob.data.materials.append(material)
            uv=ob.data.uv_layers.active
            for face in ob.data.polygons:
                for li in face.loop_indices:
                    p=ob.matrix_world@ob.data.vertices[ob.data.loops[li].vertex_index].co;uv.data[li].uv=(arc_s(p.x,p.y)/2,p.z/2)
    # Mid-height glazing profiles follow the existing straight + curved front.
    path=[(-8.6+19.1*i/40,-.5) for i in range(41)]
    for i in range(1,25):
        a=-math.pi/2+i*math.pi/48;path.append((10.5+2.9*math.cos(a),2.4+2.9*math.sin(a)))
    path.extend([(13.4,2.4+(8.0-2.4)*i/10) for i in range(1,11)])
    for floor,base in enumerate([4.1,7.6,11.1,14.6]):
        z=base+1.88;m.strip('Refine_Traverses_intermediaires',dark,path,z-.022,z+.022)
    # Fasten each staggered perforated span to the slab with actual clips.
    spans=[(4.1,8.0,31.0),(7.6,2.5,17.0),(11.1,11.0,31.0),(14.6,4.0,31.0),(18.1,.6,31.0)]
    def point(s):
        if s<=19.1:return Vector((-8.6+s,-1.65,0)),Vector((1,0,0))
        if s<=19.1+4.05*math.pi/2:
            a=-math.pi/2+(s-19.1)/4.05;return Vector((10.5+4.05*math.cos(a),2.4+4.05*math.sin(a),0)),Vector((-math.sin(a),math.cos(a),0))
        return Vector((14.55,2.4+s-19.1-4.05*math.pi/2,0)),Vector((0,1,0))
    for z,a,b in spans:
        for i in range(math.ceil((b-a)/1.8)+1):
            s=a+(b-a)*i/math.ceil((b-a)/1.8);p,d=point(s);m.box('Refine_Attaches_garde_corps',alum,(p.x,p.y,z+.09),(.065,.10,.18),math.atan2(d.y,d.x))
    m.box('Refine_Couvre_joint_angle',white,(-15.015,-.42,9.75),(.40,.43,19.5))
    for i in range(17):shrub(m,(-15.0+i*.46,-1.9,2.38),(.41,.39,.40))
    drop('Palmes_rachis');drop('Palmes_folioles');canopy(m,(-2.85,-3.2,12.7),12.5);canopy(m,(10.65,-3.2,11.2),11.0)
    m.features.update({'blade_sweep_ground_to_top_m':5.4,'blade_foot_continuous_no_internal_caps':True,'curved_glazing_transoms':True,'continuous_perforated_UV':True,'roof_UV_corrected':True,'palm_canopies_rebuilt':2,'hedge_volume_enriched':True})

def realize(m):
    for (group,name),part in m.parts.items():
        me=bpy.data.meshes.new(group);me.from_pydata(part['v'],[],part['f']);me.update();uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',[value for pair in part['uv'] for value in pair])
        for face,smooth in zip(me.polygons,part['smooth']):face.use_smooth=smooth
        ob=bpy.data.objects.new(group+'__'+name,me);bpy.context.collection.objects.link(ob);me.materials.append(part['material'])
        if group in ['Refine_Couvre_joint_angle','Refine_Couvertines_balcons','Refine_Encadrements']:
            bpy.context.view_layer.objects.active=ob;mod=ob.modifiers.new('Aretes_fines','BEVEL');mod.width=.014;mod.segments=2;bpy.ops.object.modifier_apply(modifier=mod.name)

def alpha_mask(path):
    raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);rest=raw[20+n:]
    for mat in j.get('materials',[]):
        if mat.get('name') in ['Refine Aluminium perfore','Aluminium perfore blanc']:mat['alphaMode']='MASK';mat['alphaCutoff']=.5;mat['doubleSided']=True
    data=json.dumps(j,separators=(',',':')).encode();data+=b' '*(-len(data)%4)
    path.write_bytes(struct.pack('<III',0x46546c67,2,20+len(data)+len(rest))+struct.pack('<II',len(data),0x4e4f534a)+data+rest)

def refine(key):
    original=SOURCE/key/(key+'_claude.glb');hash_before=hashlib.sha256(original.read_bytes()).hexdigest();info=json.loads((SOURCE/key/'model_info.json').read_text())
    m=Model(key);m.out=ROOT/'assets/models_touche_claude'/(key+'_refine');m.tex=m.out/'textures';m.features=info['features'].copy();m.checks=info['ray_checks'].copy()
    bpy.ops.import_scene.gltf(filepath=str(original));bpy.context.view_layer.update()
    glazing(key,m.out)
    {'hotel_balcons_reference':hotel,'go_deep_chantier':chantier,'immeuble_courbe_contemporain':courbe}[key](m,m.out)
    realize(m);bpy.context.view_layer.update()
    for image in bpy.data.images:
        # Blender 5 re-packing an embedded GLB image can discard its pixels.
        # Imported images are already packed; pack only genuinely external data.
        if image.type=='IMAGE' and not image.packed_file:image.pack()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];points=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    path=m.out/(key+'_refine.glb');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(m.out/(key+'_refine.blend')))
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_apply=True,export_cameras=False,export_lights=False)
    if key=='immeuble_courbe_contemporain':alpha_mask(path)
    info.update({'description':info['description']+' — refinement Codex sur la version Claude.','source_claude_sha256':hash_before,'source_claude_bytes':original.stat().st_size,'features':m.features,'triangles':sum(len(face.vertices)-2 for o in meshes for face in o.data.polygons),'vertices':sum(len(o.data.vertices) for o in meshes),'mesh_objects':len(meshes),'materials':len([mat for mat in bpy.data.materials if mat.users]),'bytes':path.stat().st_size,'bounds_blender':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],'source_preserved':hash_before==hashlib.sha256(original.read_bytes()).hexdigest()})
    info['ray_checks']=m.checks
    (m.out/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False));print('REFINED',key,info['triangles'],info['bytes'],flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for key in args:refine(key)
