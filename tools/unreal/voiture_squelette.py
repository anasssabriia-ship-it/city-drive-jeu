# Voiture du jeu -> maillage à squelette pour Chaos Vehicles (Unreal), 2026-11-12.
# Un os racine (la caisse) et quatre os de roue (wheel_fl, wheel_fr, wheel_rl, wheel_rr) au centre des roues ;
# l'avant de la voiture vers +X de Blender (= +X d'Unreal après l'import glTF), roues à leur place.
#   blender -b -P tools/unreal/voiture_squelette.py -- assets/cars/mercedes_s600_lite.glb sortie.glb
import bpy, sys, os, json
from mathutils import Matrix, Vector

src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
# (2026-11-13, base modulaire) les versions allégées des autres voitures portent aussi leurs LOD1..3 (LOD*_...) : on
# ne garde que le niveau 0 (sinon tout se superpose dans le maillage d'Unreal)
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.upper().startswith('LOD')]:
    bpy.data.objects.remove(o)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']

# avant de la voiture : du côté des roues avant (WheelF*) ; on le tourne vers +X
roues = {o.name.split('.')[0]: o for o in objs if o.name.lower().startswith('wheel')}
def _centre(o): return sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8   # (origines parfois toutes à 0 : taxis)
avant = sum((_centre(o) for n, o in roues.items() if 'F' in n[5:]), Vector()) / 2
arriere = sum((_centre(o) for n, o in roues.items() if 'R' in n[5:6]), Vector()) / 2
d = (avant - arriere); d.z = 0; d.normalize()
import math
ang = math.atan2(d.y, d.x)
rot = Matrix.Rotation(-ang, 4, 'Z')
for o in objs:
    if o.parent is None: o.matrix_world = rot @ o.matrix_world
bpy.context.view_layer.update()

# squelette
arm_data = bpy.data.armatures.new('Armature')
arm = bpy.data.objects.new('Armature', arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
racine = arm_data.edit_bones.new('root'); racine.head = (0, 0, 0); racine.tail = (0, 0, 0.5)
noms = {'WheelFL': 'wheel_fl', 'WheelFR': 'wheel_fr', 'WheelRL': 'wheel_rl', 'WheelRR': 'wheel_rr'}
centres = {}; rayons = {}
for n, o in roues.items():
    # centre de la roue : centre de sa boîte dans le monde
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    c = sum(pts, Vector()) / 8
    b = arm_data.edit_bones.new(noms.get(n, n.lower())); b.head = c; b.tail = c + Vector((0, 0, 0.3)); b.parent = racine
    centres[n] = c
    rayons[n] = (max(p.z for p in pts) - min(p.z for p in pts)) / 2
bpy.ops.object.mode_set(mode='OBJECT')

# roues : un glb chacune, centré sur son centre (posées et tournées par la voiture C++ d'Unreal) ; retirées de la caisse
base = os.path.splitext(os.path.abspath(dst))[0]
for n, o in list(roues.items()):
    # Certains mod?les lient les quatre objets ? un unique datablock mesh.
    # Copier avant transformation ?vite de rebaker leur ?chelle ? chaque roue.
    o.data = o.data.copy()
    o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    o.data.transform(Matrix.Translation(-centres[n]))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath='%s_%s.glb' % (base, noms[n]), export_format='GLB', use_selection=True)
    bpy.data.objects.remove(o)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']

# portière conducteur à part (option --porte, 2026-11-12) : mêmes coupes que la porte temporaire du jeu
# (src/vehicleDoor.js, vehicleEntryPath.js vehicleEntryLayout), exportée en <base>_porte.glb avec son origine sur la
# charnière (avant de la portière) ; ouverte par la voiture C++ pendant l'entrée et la sortie.
porte_info = None
if '--porte' in sys.argv:
    import bmesh
    for o in objs: o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    caisse = bpy.context.active_object
    vs = [v.co for v in caisse.data.vertices]
    s = 1.0 if centres['WheelFL'].y > 0 else -1.0          # côté conducteur (gauche) : celui de la roue avant gauche
    sol = min(c.z - rayons[n] for n, c in centres.items())   # bas des roues (rayon mesuré ; S600 : 0,34 m)
    reglage_porte = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voitures_fiches.json'), encoding='utf8')).get(os.path.splitext(os.path.basename(dst))[0], {})
    xs = [v.x for v in vs]; cx = (max(xs) + min(xs)) / 2; L = (max(xs) - min(xs)) / 2
    W = max(abs(v.y) for v in vs)
    h = min(1.85, max(1.1, max(v.z for v in vs) - sol))
    # (2026-11-30) coupe générique recalée sur les vraies portières (BMW M5 : joint avant x = cx + 0,38 L, montant central
    # cx - 0,13 L ; S600 détectée : + 0,42 L / - 0,12 L) ; avant : + 0,29 L / - 0,20 L, la portière partait 20 cm trop en
    # arrière (morceau de la portière arrière avec elle, siège et joueur décalés vers l'arrière). Coupés (une seule
    # portière longue) : porte_arriere -0.20 dans voitures_fiches.json.
    top, bottom = h * .94, h * .23
    front, rear = L * reglage_porte.get('porte_avant', .37), L * reglage_porte.get('porte_arriere', -.13)
    tf = front * .44
    # plans du jeu dans le repère de la porte q = (latéral vers la porte, hauteur au-dessus du sol, vers l'avant) : a.q + c > 0
    plans = [((1, .24 * W / h, 0), -.89 * W), ((0, 1, 0), -bottom), ((0, -1, 0), top), ((0, 0, 1), -rear), ((0, 0, -1), front),
             ((0, -(front - tf), -(top - .64 * h)), (front - tf) * top + (top - .64 * h) * tf)]
    def vers_blender(a, c):   # q = (s y, z - sol, x - cx)
        n = Vector((a[2], a[0] * s, a[1])); c2 = c - a[1] * sol - a[2] * cx
        return n, c2
    # (2026-11-13, « c'est la portière qui doit s'ouvrir, pas d'autres pièces ») : la portière est DÉTECTÉE sur le modèle
    # détaillé (assets/cars/mercedes_s600.glb, même repère que la version allégée) : ses îlots (peau, vitre, encadrement,
    # joints, poignée, rétroviseur) sont séparés de la caisse par le jointement ; leur silhouette vue de côté donne la
    # forme exacte de la portière, et on prend dans la caisse allégée les faces extérieures qui tombent dedans (sans
    # couper de face : plus de bas de caisse ni de morceau de montant qui partent avec la portière).
    # modèle détaillé : <nom>.glb à côté de <nom>_lite.glb (ou --ref chemin)
    ref = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else os.path.join(os.path.dirname(os.path.abspath(src)), os.path.basename(src).replace('_lite.glb', '.glb'))
    zone = None; charniere_nommee = None
    # (2026-11-13, taxis) réglages de la portière dans tools/unreal/voitures_fiches.json (clé = nom du glb de sortie) :
    #   porte_boite [x0, x1, côté min, z max] : boîte des îlots du modèle détaillé (sans portière nommée) ;
    #   porte_contour [[x, z], ...] : contour de la portière vu de côté (modèle d'un seul tenant : grand taxi)
    reglage = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voitures_fiches.json'), encoding='utf8')).get(os.path.splitext(os.path.basename(dst))[0], {})
    def dans_poly(x, z, poly=None):
        poly = poly or reglage['porte_contour']; r = False
        for (x1, z1), (x2, z2) in zip(poly, poly[1:] + poly[:1]):
            if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1): r = not r
        return r
    # porte_limite [[x, z], ...] : contour (vu de côté) hors duquel rien ne part avec la portière (Lamborghini : l'ailette
    # de l'entrée d'air, derrière et sous la portière nommée)
    limite = reglage.get('porte_limite')
    if 'porte_contour' in reglage:
        poly = reglage['porte_contour']
        zone = {}
        for i in range(int(min(p[0] for p in poly) / 0.01) - 1, int(max(p[0] for p in poly) / 0.01) + 2):
            for k in range(int(min(p[1] for p in poly) / 0.01) - 1, int(max(p[1] for p in poly) / 0.01) + 2):
                if dans_poly((i + .5) * 0.01, (k + .5) * 0.01): zone[(i, k)] = (0.62 * W, W + 0.1)
        haut_cadre = max(p[1] for p in poly)
        print('portière par contour : %d cm2' % len(zone))
    if not zone and os.path.exists(ref) and os.path.abspath(ref) != os.path.abspath(src) and '--porte-plans' not in sys.argv:
        avant_objs = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=ref)
        refs = [o for o in bpy.context.scene.objects if o not in avant_objs and o.type == 'MESH']
        bpy.context.view_layer.update()
        # recalage du modèle détaillé sur l'allégé par les centres des roues (WheelFL/FR/BL/BR) : rotation autour de Z,
        # échelle, translation ; sans roues nommées (S600 détaillée : Object_N), même repère que l'allégée
        rr = {}
        for o in refs:
            nm = o.name
            if nm.lower().startswith('wheel') and len(nm) >= 7:
                k = nm[5:7].upper().replace('B', 'R')
                pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
                rr.setdefault(k, []).append(sum(pts, Vector()) / 8)
        cible = {k[5:7].upper(): centres[k] for k in centres}
        recale = rot
        if all(k in rr for k in ('FL', 'FR', 'RL', 'RR')) and all(k in cible for k in ('FL', 'FR', 'RL', 'RR')):
            R = {k: sum(v, Vector()) / len(v) for k, v in rr.items()}
            def axe(D): return (D['FL'] + D['FR']) / 2 - (D['RL'] + D['RR']) / 2
            ar, al = axe(R), axe(cible)
            e = al.length / ar.length
            ang2 = math.atan2(al.y, al.x) - math.atan2(ar.y, ar.x)
            Rz = Matrix.Rotation(ang2, 4, 'Z') @ Matrix.Scale(e, 4)
            cr = sum((R[k] for k in ('FL', 'FR', 'RL', 'RR')), Vector()) / 4
            cl = sum((cible[k] for k in ('FL', 'FR', 'RL', 'RR')), Vector()) / 4
            recale = Matrix.Translation(cl - Rz @ cr) @ Rz
            print('modèle détaillé recalé : échelle %.3f, rotation %.1f deg' % (e, math.degrees(ang2)))
        G = 0.01; cellules = set(); prof = {}   # profondeur (s.y min, max) de la portière par case
        def iles(o):
            bmr = bmesh.new(); bmr.from_mesh(o.data); bmr.transform(recale @ o.matrix_world); bmr.faces.ensure_lookup_table()
            vu = set()
            for f in bmr.faces:
                if f.index in vu: continue
                pile = [f]; ilot = []; vu.add(f.index)
                while pile:
                    g = pile.pop(); ilot.append(g)
                    for e in g.edges:
                        for hh in e.link_faces:
                            if hh.index not in vu: vu.add(hh.index); pile.append(hh)
                yield ilot
            bmr.free()
        nil = 0; haut_cadre = 0.0
        # portière nommée (detach_door_L_40_pivot_... : Tesla, Ferrari FF, Gallardo, Aventador) : la portière avant du
        # côté conducteur ; sa zone délimite aussi la vitre latérale (autre objet) qui part avec elle
        groupes = {}
        for o in refs:
            nm = o.name.lower()
            if 'door' in nm:
                cle = nm.split('_pivot')[0] if '_pivot' in nm else '_'.join(nm.split('_')[:4])
                groupes.setdefault(cle, []).append(o)
        boite = tuple(reglage.get('porte_boite', (-0.47, 0.87, 0.55, 1.3)))   # S600 : x min, x max, côté (s.y) min, z max
        nommee = None
        if groupes:
            def centre(os_):
                pts = [recale @ o.matrix_world @ Vector(c) for o in os_ for c in o.bound_box]
                return sum(pts, Vector()) / len(pts), pts
            cands = [(centre(g), k, g) for k, g in groupes.items()]
            cands = [c for c in cands if s * c[0][0].y > 0]
            if cands:
                (cc, pts), k, nommee = max(cands, key=lambda c: c[0][0].x)   # la plus en avant : portière avant
                boite = (min(p.x for p in pts) - 0.03, max(p.x for p in pts) + 0.03, min(s * p.y for p in pts) - 0.15, max(p.z for p in pts) + 0.6)
                if '_pivot' in nommee[0].name.lower():
                    charniere_nommee = recale @ nommee[0].matrix_world.translation
                print('portière nommée :', k, 'boîte', [round(v, 3) for v in boite], 'pivot', charniere_nommee)
        for o in refs:
            for ilot in iles(o):
                pts = [v.co for g in ilot for v in g.verts]
                if nommee is not None and o in nommee:
                    pass   # toute la portière nommée
                elif nommee is not None:
                    # vitre latérale : îlot vitré dans la zone de la portière
                    if not any(w in o.name.lower() for w in ('glass', 'vitre', 'window')): continue
                    if not (min(p.x for p in pts) > boite[0] and max(p.x for p in pts) < boite[1] and min(s * p.y for p in pts) > boite[2] and max(p.z for p in pts) < boite[3]):
                        continue
                elif not (min(p.x for p in pts) > boite[0] and max(p.x for p in pts) < boite[1] and min(s * p.y for p in pts) > boite[2] and max(p.z for p in pts) < boite[3]):
                    continue
                nil += 1
                haut_cadre = max(haut_cadre, max(p.z for p in pts if s * p.y > 0.7 * W) if any(s * p.y > 0.7 * W for p in pts) else 0.0)
                for g in ilot:   # silhouette (x, z) des faces tournées vers le côté ; profondeur de toutes les faces
                    xs = [v.co.x for v in g.verts]; zs = [v.co.z for v in g.verts]; ys = [s * v.co.y for v in g.verts]
                    for i in range(int(min(xs) / G), int(max(xs) / G) + 1):
                        for k in range(int(min(zs) / G), int(max(zs) / G) + 1):
                            if abs(g.normal.y) >= 0.3: cellules.add((i, k))
                            a0, b0 = prof.get((i, k), (9, -9)); prof[(i, k)] = (min(a0, min(ys)), max(b0, max(ys)))
        for o in refs: bpy.data.objects.remove(o)
        # on bouche les petits trous de la silhouette (1 cm)
        zone = {}
        for (i, k) in cellules:
            for di in (-1, 0, 1):
                for dk in (-1, 0, 1):
                    q = (i + di, k + dk); pr = prof.get(q) or prof.get((i, k))
                    if pr: a0, b0 = zone.get(q, (9, -9)); zone[q] = (min(a0, pr[0]), max(b0, pr[1]))
        print('portière détectée : %d îlots, silhouette %d cm2' % (nil, len(zone)))
    if zone:
        zx0 = min(i for i, k in zone) * 0.01; zx1 = (max(i for i, k in zone) + 1) * 0.01
        bm = bmesh.new(); bm.from_mesh(caisse.data)
        def dedans(p):
            pr = zone.get((int(p.x / 0.01), int(p.z / 0.01)))
            return pr is not None and s * p.y > 0.5 * W and pr[0] - 0.04 <= s * p.y <= pr[1] + 0.04   # à la profondeur de la portière
        # ni le toit ni ce qui dépasse le haut de l'encadrement de la portière
        for f in bm.faces:
            c = f.calc_center_median()
            # (2026-11-13) et aucune face qui dépasse la portière en longueur (bandes du bas de caisse)
            f.select = dedans(c) and c.z <= haut_cadre + 0.01 and all(zx0 - 0.05 <= v.co.x <= zx1 + 0.05 for v in f.verts)
            if limite and f.select: f.select = dans_poly(c.x, c.z, limite)
        # porte_cloisons : sans les plaques perpendiculaires à la voiture (normale selon x) dans les 20 derniers cm de la
        # portière (Gallardo : cloisons de l'entrée d'air, qui pointaient hors de la portière ouverte)
        if reglage.get('porte_sans_cloisons'):
            xr = min(f.calc_center_median().x for f in bm.faces if f.select)
            for f in bm.faces:
                if f.select and abs(f.normal.x) > 0.75 and f.calc_center_median().x < xr + 0.2: f.select = False
        nporte = sum(f.select for f in bm.faces)
        bm.to_mesh(caisse.data); bm.free()
        bpy.ops.object.select_all(action='DESELECT'); caisse.select_set(True); bpy.context.view_layer.objects.active = caisse
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
        porte = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o is not caisse and o.name.startswith(caisse.name)][0]
        pv = [porte.matrix_world @ v.co for v in porte.data.vertices]
        # charnière : bord avant de la portière, côté extérieur, à mi-hauteur
        xa = max(p.x for p in pv)
        bord = [p for p in pv if p.x > xa - 0.25]   # bord avant, peau extérieure (le rétroviseur, plus en arrière, n'en fait pas partie)
        charniere = Vector((xa - 0.02, s * max(s * p.y for p in bord), (min(p.z for p in pv) + max(p.z for p in pv)) / 2))
        # (le « pivot » des portières nommées est au milieu de la portière, pas sur la charnière : on garde le bord avant)
    else:
        bm = bmesh.new(); bm.from_mesh(caisse.data)
    if not zone:
      # (2026-11-30) sans recoupe des faces (porte_recoupe: true pour l'ancien comportement) : les faces coupées par
      # bisect_plane sortaient trouées / noires dans Unreal (BMW M5 : bande noire entre la portière et le montant)
      if reglage_porte.get('porte_recoupe'):
        for a, c in plans:
          n, c2 = vers_blender(a, c)
          p0 = -c2 * n / n.length_squared
          bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=p0, plane_no=n)
      def dedans(p): return all(n.dot(p) + c2 > 0 for n, c2 in (vers_blender(a, c) for a, c in plans))
      for f in bm.faces: f.select = dedans(f.calc_center_median())
      nporte = sum(f.select for f in bm.faces)
      bm.to_mesh(caisse.data); bm.free()
      bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
      porte = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o is not caisse and o.name.startswith(caisse.name)][0]
      charniere = Vector((cx + front, s * .93 * W, sol + .47 * h))
    arriere_porte = min((porte.matrix_world @ v.co).x for v in porte.data.vertices)   # bord arrière (siège juste derrière)
    porte.data.transform(Matrix.Translation(-charniere))
    bpy.ops.object.select_all(action='DESELECT'); porte.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.splitext(os.path.abspath(dst))[0] + '_porte.glb', export_format='GLB', use_selection=True)
    bpy.data.objects.remove(porte)
    porte_info = {'charniere': [round(v, 4) for v in charniere], 'cote': s, 'faces': nporte,
                  'largeur': round(W, 3), 'longueur': round(L, 3), 'toit': round(h, 3), 'sol': round(sol, 3), 'centre_x': round(cx, 3), 'arriere': round(arriere_porte, 4)}
    print('portière :', porte_info)
    objs = [caisse]
# chaque maillage : groupe de sommets de son os, puis tout fusionné en un seul maillage à squelette
for o in objs:
    nom = noms.get(o.name.split('.')[0], 'root')
    g = o.vertex_groups.new(name=nom); g.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
    o.data.transform(o.matrix_world); o.matrix_world = Matrix()
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.join()
corps = bpy.context.active_object; corps.name = 'carrosserie'
corps.parent = arm
mod = corps.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format='GLB', use_selection=False, export_skins=True, export_animations=False)
import json
info = {noms[n]: [round(v, 4) for v in c] for n, c in centres.items()}
rayons_par_roue = {noms[n]: round(v, 4) for n, v in rayons.items()}
rayon = round(sum(rayons.values()) / len(rayons), 4)
json.dump({'roues': info, 'rayons': rayons_par_roue, 'rayon': rayon, 'porte': porte_info}, open(base + '.json', 'w'), indent=1)
print('voiture squelette ->', dst, 'roues', info)
