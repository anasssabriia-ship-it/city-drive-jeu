"""Kit de façades reconstruites en géométrie propre (2026-12-03), d'après gemini_results/hi3d_immeuble_facade/ALGORITHME.md
(l'utilisateur : « avec gemini on a obtenu de très bons résultats avec cet algo, essaie de faire la même chose avec les
modèles hi3d » ; « la réflexion sur les vitres doit être naturelle » -> vrai verre PBR, plus de reflets peints).
Module Blender (importé par les scripts de chaque modèle) :
  - un seul maillage, un matériau par teinte / rôle, UV « boîte » en mètres (grain identique partout) sauf images ;
  - mur percé : la façade est découpée par la grille des ouvertures, cellules pleines fusionnées en grands rectangles ;
  - fenêtre 3D : tableaux creusés, cadre, meneaux / traverses, vitrage PBR réfléchissant (rugosité 0,05, vernis) ;
  - dalles, garde-corps (barreaux / verre / plein), boîtes, prismes ; enseignes texturées ;
  - patine en couleurs aux sommets (COLOR_0) : poussière en pied de mur, coulures sous l'acrotère ;
  - export glTF 2.0 sans Draco, sans tangentes.
Repère d'une façade : origine o=(x, y) au sol, direction d (unitaire, le long de la façade), normale extérieure = à droite
de d (d=(1,0) -> façade tournée vers -y) ; u le long de d, z vers le haut."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector
TEX = 'C:/dev/game/assets/facade_kit/textures/'

class Kit:
    def __init__(self, nom):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.nom = nom; self.me = bpy.data.meshes.new(nom); self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap'); self.col = self.bm.loops.layers.color.new('Col')
        self.mats = {}; self.echelle = {}; self.patine = {}

    # ------------------------------------------------------------------ matériaux
    def _mat(self, nom):
        m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; return m, b
    def _img(self, m, b, fichier, entree='Base Color', non_couleur=False, mult=None):
        nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(fichier)
        if non_couleur: t.image.colorspace_settings.name = 'Non-Color'
        return t
    def mur(self, nom, teinte, texture='enduit', taille=2.0, patine=True):
        """Mur PBR : albedo de la texture x teinte x couleur aux sommets ; normales ; rugosité (ORM)."""
        m, b = self._mat(nom); nt = m.node_tree
        alb = self._img(m, b, TEX + texture + '_albedo.jpg')
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        nt.links.new(alb.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*teinte, 1)
        ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
        mix2 = nt.nodes.new('ShaderNodeMix'); mix2.data_type = 'RGBA'; mix2.blend_type = 'MULTIPLY'; mix2.inputs['Factor'].default_value = 1
        nt.links.new(mix.outputs['Result'], mix2.inputs['A']); nt.links.new(ca.outputs['Color'], mix2.inputs['B'])
        nt.links.new(mix2.outputs['Result'], b.inputs['Base Color'])
        if os.path.exists(TEX + texture + '_normal.jpg'):
            nm = self._img(m, b, TEX + texture + '_normal.jpg', non_couleur=True); nmn = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(nm.outputs['Color'], nmn.inputs['Color']); nt.links.new(nmn.outputs['Normal'], b.inputs['Normal']); nmn.inputs['Strength'].default_value = 0.45
        if os.path.exists(TEX + texture + '_orm.jpg'):
            orm = self._img(m, b, TEX + texture + '_orm.jpg', non_couleur=True); sp = nt.nodes.new('ShaderNodeSeparateColor')
            nt.links.new(orm.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness'])
        else: b.inputs['Roughness'].default_value = 0.82
        self._ajouter(nom, m, taille, patine)
    def couleur(self, nom, rgb, rough=0.6, metal=0.0, coat=0.0, patine=False):
        m, b = self._mat(nom); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
        self._ajouter(nom, m, 1.0, patine)
    def verre(self, nom='verre', teinte=(0.10, 0.14, 0.17)):
        """Vitrage PBR : reflets naturels (rugosité 0,05 + vernis), aucun reflet peint."""
        self.couleur(nom, teinte, rough=0.06, metal=0.0, coat=0.5)
        self.mats[nom][0].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.5
    def image(self, nom, fichier, rough=0.5, emission=0.0):
        m, b = self._mat(nom); t = self._img(m, b, fichier); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough
        if emission: m.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emission
        self._ajouter(nom, m, None, False)
    def _ajouter(self, nom, m, taille, patine):
        self.mats[nom] = (m, len(self.mats)); self.echelle[nom] = taille; self.patine[nom] = patine; self.me.materials.append(m)

    # ------------------------------------------------------------------ primitives
    def face(self, pts, nom, uvs=None):
        """Polygone (points 3D, sens trigo vu de l'extérieur). UV : données, sinon boîte en mètres (échelle du matériau)."""
        vs = [self.bm.verts.new(p) for p in pts]
        try: f = self.bm.faces.new(vs)
        except ValueError: return None
        f.material_index = self.mats[nom][1]; f.normal_update()
        n = Vector(f.normal) if f.normal.length > 0 else Vector((0, 0, 1))
        s = self.echelle[nom]; su, sv = (s if isinstance(s, tuple) else (s, s)) if s else (1, 1)
        for k, lp in enumerate(f.loops):
            if uvs is not None: lp[self.uv].uv = uvs[k]
            else:
                p = lp.vert.co; ax = max(range(3), key=lambda i: abs(n[i]))
                if ax == 2: lp[self.uv].uv = (p.x / su, p.y / sv)
                elif ax == 0: lp[self.uv].uv = ((p.y if n.x > 0 else -p.y) / su, p.z / sv)
                else: lp[self.uv].uv = ((-p.x if n.y > 0 else p.x) / su, p.z / sv)
            lp[self.col] = (1, 1, 1, 1)
        return f
    @staticmethod
    def P(o, d, u, z, w=0.0):
        """Point de façade : o + d*u + normale*w (w > 0 vers l'extérieur), hauteur z."""
        return (o[0] + d[0] * u + d[1] * w, o[1] + d[1] * u - d[0] * w, z)
    def quad(self, o, d, u0, z0, u1, z1, w, nom, uvs=None):
        P = self.P; return self.face([P(o, d, u0, z0, w), P(o, d, u1, z0, w), P(o, d, u1, z1, w), P(o, d, u0, z1, w)], nom, uvs)
    def boite(self, o, d, u0, z0, u1, z1, w0, w1, nom, faces='tout'):
        """Boîte alignée sur la façade : u0..u1, z0..z1, w0..w1 (w = sortie de la façade)."""
        P = self.P; c = lambda u, z, w: P(o, d, u, z, w)
        F = dict(avant=[c(u0, z0, w1), c(u1, z0, w1), c(u1, z1, w1), c(u0, z1, w1)],
                 arriere=[c(u1, z0, w0), c(u0, z0, w0), c(u0, z1, w0), c(u1, z1, w0)],
                 g=[c(u0, z0, w0), c(u0, z0, w1), c(u0, z1, w1), c(u0, z1, w0)],
                 dr=[c(u1, z0, w1), c(u1, z0, w0), c(u1, z1, w0), c(u1, z1, w1)],
                 haut=[c(u0, z1, w1), c(u1, z1, w1), c(u1, z1, w0), c(u0, z1, w0)],
                 bas=[c(u0, z0, w0), c(u1, z0, w0), c(u1, z0, w1), c(u0, z0, w1)])
        for k, pts in F.items():
            if faces == 'tout' or k in faces: self.face(pts, nom)
    def prisme(self, pts_sol, z0, z1, nom, haut=True, bas=False, nom_haut=None):
        n = len(pts_sol)
        for i in range(n):
            a, b = pts_sol[i], pts_sol[(i + 1) % n]; self.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], nom)
        if haut: self.face([(*p, z1) for p in pts_sol], nom_haut or nom)
        if bas: self.face([(*p, z0) for p in reversed(pts_sol)], nom)

    # ------------------------------------------------------------------ murs percés + fenêtres
    def mur_perce(self, o, d, L, z0, z1, ouvertures, nom, w=0.0):
        """Façade plane (u 0..L, z z0..z1) percée des ouvertures [(u0, z0, u1, z1), ...] : grille irrégulière des bords,
        cellules pleines fusionnées gloutonnement en rectangles maximaux."""
        us = sorted({0.0, L} | {min(max(v, 0), L) for (a, b, c, e) in ouvertures for v in (a, c)})
        zs = sorted({z0, z1} | {min(max(v, z0), z1) for (a, b, c, e) in ouvertures for v in (b, e)})
        nu, nz = len(us) - 1, len(zs) - 1
        plein = np.ones((nz, nu), bool)
        for (a, b, c, e) in ouvertures:
            for j in range(nz):
                for i in range(nu):
                    cu, cz = (us[i] + us[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                    if a < cu < c and b < cz < e: plein[j, i] = False
        vu = np.zeros_like(plein)
        for j in range(nz):
            for i in range(nu):
                if not plein[j, i] or vu[j, i]: continue
                i2 = i
                while i2 + 1 < nu and plein[j, i2 + 1] and not vu[j, i2 + 1]: i2 += 1
                j2 = j
                while j2 + 1 < nz and all(plein[j2 + 1, k] and not vu[j2 + 1, k] for k in range(i, i2 + 1)): j2 += 1
                vu[j:j2 + 1, i:i2 + 1] = True
                self.quad(o, d, us[i], zs[j], us[i2 + 1], zs[j2 + 1], w, nom)
    def fenetre(self, o, d, u0, z0, u1, z1, nom_mur, prof=0.22, cadre='cadre', verre='verre', nv=None, nh=None,
                ep=0.06, appui=True, w=0.0, triangle=False):
        """Fenêtre 3D : tableaux (couleur du mur) creusés de prof, vitrage au fond, cadre + meneaux / traverses en saillie
        légère sur le vitrage, appui saillant. nv / nh = nombre de meneaux verticaux / traverses (auto : ~1,4 m / ~1,6 m)."""
        P = self.P; W, H = u1 - u0, z1 - z0
        c = lambda u, z, ww: P(o, d, u, z, w + ww)
        if triangle:     # ouverture triangulaire (pointe en bas), cadre sombre
            m = (u0 + u1) / 2
            self.face([c(u0, z1, 0), c(m, z0, 0), c(m, z0, -prof), c(u0, z1, -prof)], nom_mur)
            self.face([c(m, z0, 0), c(u1, z1, 0), c(u1, z1, -prof), c(m, z0, -prof)], nom_mur)
            self.face([c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -prof), c(u1, z1, -prof)], nom_mur)
            self.face([c(u0, z1, -prof), c(m, z0, -prof), c(u1, z1, -prof)], verre); return
        self.face([c(u0, z0, 0), c(u1, z0, 0), c(u1, z0, -prof), c(u0, z0, -prof)], nom_mur)      # tableaux
        self.face([c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -prof), c(u1, z1, -prof)], nom_mur)
        self.face([c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -prof), c(u0, z1, -prof)], nom_mur)
        self.face([c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -prof), c(u1, z0, -prof)], nom_mur)
        self.quad(o, d, u0, z0, u1, z1, w - prof, verre)
        wf = w - prof + 0.035
        self.boite(o, d, u0, z0, u1, z0 + ep, -prof + w, wf, cadre, ('avant', 'haut')); self.boite(o, d, u0, z1 - ep, u1, z1, -prof + w, wf, cadre, ('avant', 'bas'))
        self.boite(o, d, u0, z0, u0 + ep, z1, -prof + w, wf, cadre, ('avant', 'dr')); self.boite(o, d, u1 - ep, z0, u1, z1, -prof + w, wf, cadre, ('avant', 'g'))
        nv = max(0, round(W / 1.4) - 1) if nv is None else nv; nh = max(0, round(H / 1.6) - 1) if nh is None else nh
        for k in range(1, nv + 1):
            u = u0 + W * k / (nv + 1); self.boite(o, d, u - ep / 2, z0, u + ep / 2, z1, -prof + w, wf, cadre, ('avant', 'g', 'dr'))
        for k in range(1, nh + 1):
            z = z0 + H * k / (nh + 1); self.boite(o, d, u0, z - ep / 2, u1, z + ep / 2, -prof + w, wf, cadre, ('avant', 'haut', 'bas'))
        if appui: self.boite(o, d, u0 - 0.05, z0 - 0.06, u1 + 0.05, z0, w - 0.02, w + 0.06, cadre, ('avant', 'haut', 'g', 'dr', 'bas'))
    def facade(self, o, d, L, z0, z1, nom_mur, fenetres, w=0.0, **kw):
        """Mur percé + fenêtres 3D. fenetres = [dict(u0, z0, u1, z1, [nv, nh, prof, triangle, ...])]."""
        self.mur_perce(o, d, L, z0, z1, [(f['u0'], f['z0'], f['u1'], f['z1']) for f in fenetres if not f.get('triangle')], nom_mur, w)
        for f in fenetres:
            a = dict(kw); a.update({k: v for k, v in f.items() if k not in ('u0', 'z0', 'u1', 'z1')})
            self.fenetre(o, d, f['u0'], f['z0'], f['u1'], f['z1'], nom_mur, w=w, **a)
    def garde_corps(self, pts, z, h=1.0, style='barreaux', nom='alu', nom_verre='verre_gc'):
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
            if L < 1e-3: continue
            d = (dx / L, dy / L); o = a
            self.boite(o, d, 0, z + h - 0.05, L, z + h, -0.03, 0.03, nom)                   # main courante
            if style == 'verre': self.boite(o, d, 0, z + 0.05, L, z + h - 0.05, -0.01, 0.01, nom_verre, ('avant', 'arriere'))
            elif style == 'barreaux':
                self.boite(o, d, 0, z + 0.05, L, z + 0.09, -0.015, 0.015, nom)
                for k in range(int(L / 0.12) + 1):
                    u = min(L - 0.01, k * 0.12); self.boite(o, d, u, z + 0.09, u + 0.015, z + h - 0.05, -0.008, 0.008, nom, ('avant', 'arriere', 'g', 'dr'))
            for u in (0, L - 0.04) if style != 'barreaux' else ():
                self.boite(o, d, u, z, u + 0.04, z + h, -0.02, 0.02, nom)

    # ------------------------------------------------------------------ patine + export
    def patiner(self, sol=0.0, haut=None, pied=(0.86, 0.9), coulure=0.92):
        """COLOR_0 : poussière en pied (premier mètre, teinte sable), coulures douces sous le haut des murs. Murs seulement."""
        zmax = haut if haut is not None else max(v.co.z for v in self.bm.verts)
        idx = {self.mats[n][1] for n in self.mats if self.patine[n]}
        for f in self.bm.faces:
            if f.material_index not in idx: continue
            for lp in f.loops:
                z = lp.vert.co.z - sol; k = 1.0
                if z < 1.2: k *= pied[0] + (1 - pied[0]) * (z / 1.2)
                t = zmax - lp.vert.co.z
                if t < 2.5: k *= coulure + (1 - coulure) * (t / 2.5)
                lp[self.col] = (k, k * 0.985 + 0.015 * (z < 1.2), k * 0.96 + 0.04 * (z < 1.2), 1)
    def exporter(self, chemin, x_origine=0.0):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-4)
        self.bm.to_mesh(self.me); self.bm.free()
        ob = bpy.data.objects.new(self.nom, self.me); bpy.context.scene.collection.objects.link(ob)
        for p in self.me.polygons: p.use_smooth = False
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        kw = dict(filepath=chemin, export_format='GLB', export_yup=True, export_tangents=False, export_image_format='JPEG')
        try: bpy.ops.export_scene.gltf(**kw, export_vertex_color='ACTIVE')
        except TypeError: bpy.ops.export_scene.gltf(**kw, export_colors=True)
        tri = sum(len(p.vertices) - 2 for p in self.me.polygons)
        print('EXPORT', chemin, tri, 'triangles', os.path.getsize(chemin) // 1024, 'Kio')
        return ob

# ---------------------------------------------------------------------- éléments reconstruits (2026-12-03, v2)
def _lames(self, o, d, u0, z0, u1, z1, w, nom, pas=0.07, ep=0.025):
    """Panneau à lames horizontales (volet persienne / rideau métallique) : fond + lames inclinées en saillie."""
    self.quad(o, d, u0, z0, u1, z1, w, nom)
    z = z0 + pas / 2
    while z < z1 - pas / 2:
        P = self.P; self.face([P(o, d, u0, z - pas * 0.35, w + ep), P(o, d, u1, z - pas * 0.35, w + ep), P(o, d, u1, z + pas * 0.35, w), P(o, d, u0, z + pas * 0.35, w)], nom)
        z += pas
Kit.lames = _lames

def _volets_fermes(self, o, d, u0, z0, u1, z1, nom_mur, nom_volet, prof=0.16):
    """Baie creusée fermée par deux volets persiennes de la couleur relevée (cadre fin + lames)."""
    P = self.P; c = lambda u, z, ww: P(o, d, u, z, ww)
    for q in ([c(u0, z0, 0), c(u1, z0, 0), c(u1, z0, -prof), c(u0, z0, -prof)], [c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -prof), c(u1, z1, -prof)],
              [c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -prof), c(u0, z1, -prof)], [c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -prof), c(u1, z0, -prof)]):
        self.face(q, nom_mur)
    m = (u0 + u1) / 2
    for (a, b) in ((u0, m - 0.005), (m + 0.005, u1)):
        self.lames(o, d, a + 0.04, z0 + 0.04, b - 0.04, z1 - 0.04, -prof + 0.02, nom_volet)
        for (aa, bb, za, zb) in ((a, a + 0.04, z0, z1), (b - 0.04, b, z0, z1), (a, b, z0, z0 + 0.04), (a, b, z1 - 0.04, z1)):
            self.boite(o, d, aa, za, bb, zb, -prof + 0.02, -prof + 0.06, nom_volet, ('avant', 'g', 'dr', 'haut', 'bas'))
    self.boite(o, d, u0 - 0.05, z0 - 0.07, u1 + 0.05, z0, -0.02, 0.07, nom_mur)          # appui
Kit.volets_fermes = _volets_fermes

def _fenetre_volets(self, o, d, u0, z0, u1, z1, nom_mur, nom_volet, cadre='cadre', verre='verre'):
    """Vraie fenêtre (verre) avec deux volets persiennes ouverts rabattus contre le mur, de part et d'autre."""
    self.fenetre(o, d, u0, z0, u1, z1, nom_mur, prof=0.16, cadre=cadre, verre=verre, nv=1, nh=1)
    lv = (u1 - u0) / 2
    for (a, b) in ((u0 - lv - 0.02, u0 - 0.02), (u1 + 0.02, u1 + lv + 0.02)):
        self.lames(o, d, a, z0, b, z1, 0.03, nom_volet)
        self.boite(o, d, a, z0, b, z1, 0.0, 0.03, nom_volet, ('g', 'dr', 'haut', 'bas'))
Kit.fenetre_volets = _fenetre_volets

def _rideau(self, o, d, u0, z0, u1, z1, nom_mur, nom_rideau, prof=0.12):
    """Rideau métallique baissé : caisson en haut, glissières, lames, lame finale."""
    P = self.P; c = lambda u, z, ww: P(o, d, u, z, ww)
    for q in ([c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -prof), c(u1, z1, -prof)], [c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -prof), c(u0, z1, -prof)],
              [c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -prof), c(u1, z0, -prof)]):
        self.face(q, nom_mur)
    zc = z1 - min(0.35, (z1 - z0) * 0.12)
    self.lames(o, d, u0 + 0.05, z0, u1 - 0.05, zc, -prof + 0.02, nom_rideau, pas=0.09, ep=0.015)
    self.boite(o, d, u0, zc, u1, z1, -prof, 0.05, nom_rideau, ('avant', 'bas', 'g', 'dr'))                 # caisson
    for (a, b) in ((u0, u0 + 0.06), (u1 - 0.06, u1)): self.boite(o, d, a, z0, b, zc, -prof, -prof + 0.06, 'alu', ('avant', 'g', 'dr'))
    self.boite(o, d, u0 + 0.05, z0, u1 - 0.05, z0 + 0.06, -prof + 0.02, -prof + 0.06, 'alu', ('avant', 'haut'))
Kit.rideau = _rideau

def _porte(self, o, d, u0, z0, u1, z1, nom_mur, nom_porte, prof=0.2):
    """Porte pleine à panneaux moulurés, dans une baie creusée."""
    P = self.P; c = lambda u, z, ww: P(o, d, u, z, ww)
    for q in ([c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -prof), c(u1, z1, -prof)], [c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -prof), c(u0, z1, -prof)],
              [c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -prof), c(u1, z0, -prof)]):
        self.face(q, nom_mur)
    self.quad(o, d, u0, z0, u1, z1, -prof, nom_porte)
    nv = 2 if u1 - u0 > 1.3 else 1; W = (u1 - u0) / nv
    for i in range(nv):
        a = u0 + i * W
        for (za, zb) in ((z0 + 0.15, z0 + (z1 - z0) * 0.45), (z0 + (z1 - z0) * 0.5, z1 - 0.15)):
            self.boite(o, d, a + 0.12, za, a + W - 0.12, zb, -prof, -prof + 0.03, nom_porte, ('avant', 'g', 'dr', 'haut', 'bas'))
    self.boite(o, d, u0 + 0.05 if nv == 1 else (u0 + u1) / 2 - 0.15, z0 + 1.0, (u0 + 0.12) if nv == 1 else (u0 + u1) / 2 - 0.08, z0 + 1.08, -prof, -prof + 0.07, 'alu')
Kit.porte = _porte

def _loggia(self, o, d, u0, z0, u1, z1, nom_mur, prof=1.2, garde_corps=True, nom_fond=None, porte=True):
    """Loggia : creux de prof (parois, plafond, sol), mur du fond avec porte-fenêtre vitrée, garde-corps à barreaux devant."""
    P = self.P; c = lambda u, z, ww: P(o, d, u, z, ww); nf = nom_fond or nom_mur
    self.face([c(u0, z0, 0), c(u1, z0, 0), c(u1, z0, -prof), c(u0, z0, -prof)], nom_mur)
    self.face([c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -prof), c(u1, z1, -prof)], nom_mur)
    self.face([c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -prof), c(u0, z1, -prof)], nom_mur)
    self.face([c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -prof), c(u1, z0, -prof)], nom_mur)
    if porte:
        W = u1 - u0; pa, pb = u0 + W * 0.2, u1 - W * 0.2
        # fond : mur plein + porte-fenêtre vitrée
        self.quad(o, d, u0, z0, pa, z1, -prof, nf); self.quad(o, d, pb, z0, u1, z1, -prof, nf)
        zt = min(z1 - 0.2, z0 + 2.3); self.quad(o, d, pa, zt, pb, z1, -prof, nf)
        self.quad(o, d, pa, z0, pb, zt, -prof - 0.05, 'verre')
        for (a, b, za, zb) in ((pa, pa + 0.06, z0, zt), (pb - 0.06, pb, z0, zt), (pa, pb, zt - 0.06, zt), ((pa + pb) / 2 - 0.03, (pa + pb) / 2 + 0.03, z0, zt)):
            self.boite(o, d, a, za, b, zb, -prof - 0.05, -prof + 0.01, 'cadre', ('avant',))
    else: self.quad(o, d, u0, z0, u1, z1, -prof, nf)
    if garde_corps: self.garde_corps([P(o, d, u0, 0, 0.04)[:2], P(o, d, u1, 0, 0.04)[:2]], z0, 1.0, 'barreaux', 'alu')
Kit.loggia = _loggia

def _panneau(self, o, d, u0, z0, u1, z1, nom, saillie=0.02):
    """Pan de mur peint d'une autre couleur (soubassement, rez-de-chaussée peint) : boîte très mince."""
    self.boite(o, d, u0, z0, u1, z1, 0, saillie, nom, ('avant', 'g', 'dr', 'haut'))
Kit.panneau = _panneau
