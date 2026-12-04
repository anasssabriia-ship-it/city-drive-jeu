"""Casablanca Architectural PBR Kit (Blender bmesh) — 2026-11-28.
Builds crisp, watertight, realistic architectural 3D geometry with true curves,
deep recessed windows, shutters, railings, shopfronts, AC units, 3D satellite dishes,
and clean tileable PBR materials so every GLB stays sharp and compact (< 1 MB, < 25k tris).

Coordinate convention (matches tools/zerktouni/batir.py & bourgogne4/placer.py):
  Blender: X = width along front facade (0 .. W), Y = depth toward rear (0 = front facing -Y, +Y = rear), Z = up (0 .. H)
  glTF export (Y-up): X = 0..W, Y = 0..H, Z = -D..0 (front faces +Z).
"""
import bpy
import bmesh
import math
from pathlib import Path
from mathutils import Vector, Matrix

TEX_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\textures_pbr')


class BuildingBuilder:
    def __init__(self, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name = name
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new('UVMap')
        self.mats = {}
        self.mat_list = []

    # ------------------------------------------------------------------ PBR Materials
    def _tex_node(self, nt, filename, non_color=False):
        img = bpy.data.images.load(str(TEX_DIR / filename), check_existing=True)
        if non_color:
            img.colorspace_settings.name = 'Non-Color'
        node = nt.nodes.new('ShaderNodeTexImage')
        node.image = img
        return node

    def mat_pbr(self, name, col_file=None, nrm_file=None, rough_file=None,
                color=(0.8, 0.8, 0.8), rough=0.82, metal=0.0, nrm_str=0.45):
        if name in self.mats:
            return self.mats[name]
        mt = bpy.data.materials.new(name)
        mt.use_nodes = True
        nt = mt.node_tree
        bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Metallic'].default_value = metal
        bsdf.inputs['Roughness'].default_value = rough
        if col_file and (TEX_DIR / col_file).exists():
            t = self._tex_node(nt, col_file, non_color=False)
            nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
        else:
            bsdf.inputs['Base Color'].default_value = (*color, 1.0)
        if rough_file and (TEX_DIR / rough_file).exists():
            tr = self._tex_node(nt, rough_file, non_color=True)
            nt.links.new(tr.outputs['Color'], bsdf.inputs['Roughness'])
        if nrm_file and (TEX_DIR / nrm_file).exists():
            tn = self._tex_node(nt, nrm_file, non_color=True)
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nm.inputs['Strength'].default_value = nrm_str
            nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
        idx = len(self.mat_list)
        self.mat_list.append(mt)
        self.mats[name] = idx
        return idx

    def mat_plaster(self, preset, name=None):
        nm = name or f'M_{preset}'
        if nm in self.mats:
            return self.mats[nm]
        nrm = f'{preset}_nrm.jpg' if (TEX_DIR / f'{preset}_nrm.jpg').exists() else 'plaster_nrm.jpg'
        rgh = f'{preset}_rough.jpg' if (TEX_DIR / f'{preset}_rough.jpg').exists() else None
        return self.mat_pbr(nm, col_file=f'{preset}_col.jpg', nrm_file=nrm, rough_file=rgh, rough=0.86, nrm_str=0.35)

    def mat_solid(self, name, color, rough=0.5, metal=0.0):
        return self.mat_pbr(name, color=color, rough=rough, metal=metal)

    def preset_mats(self):
        """Common Casablanca architectural materials (returns dict of material indices)."""
        return dict(
            glass_dark=self.mat_solid('M_GlassDark', (0.07, 0.11, 0.16), rough=0.07, metal=0.18),
            glass_blue=self.mat_solid('M_GlassBlue', (0.10, 0.22, 0.36), rough=0.06, metal=0.22),
            glass_green=self.mat_solid('M_GlassGreen', (0.05, 0.30, 0.22), rough=0.07, metal=0.20),
            glass_shop=self.mat_solid('M_GlassShop', (0.08, 0.10, 0.12), rough=0.08, metal=0.15),
            frame_white=self.mat_solid('M_FrameWhite', (0.86, 0.86, 0.84), rough=0.35, metal=0.10),
            frame_dark=self.mat_solid('M_FrameDark', (0.14, 0.15, 0.17), rough=0.35, metal=0.45),
            frame_alum=self.mat_solid('M_FrameAlum', (0.64, 0.66, 0.68), rough=0.28, metal=0.65),
            frame_brown=self.mat_solid('M_FrameBrown', (0.26, 0.15, 0.10), rough=0.55, metal=0.05),
            iron_black=self.mat_solid('M_IronBlack', (0.09, 0.10, 0.11), rough=0.42, metal=0.68),
            iron_white=self.mat_solid('M_IronWhite', (0.90, 0.90, 0.89), rough=0.35, metal=0.35),
            iron_turq=self.mat_solid('M_IronTurq', (0.16, 0.56, 0.52), rough=0.38, metal=0.45),
            shutter_grey=self.mat_pbr('M_ShutterGrey', 'shutter_grey_col.jpg', 'shutter_nrm.jpg', rough=0.52, metal=0.42, nrm_str=0.6),
            shutter_brown=self.mat_pbr('M_ShutterBrown', 'shutter_brown_col.jpg', 'shutter_nrm.jpg', rough=0.55, metal=0.30, nrm_str=0.6),
            shutter_light=self.mat_pbr('M_ShutterLight', 'shutter_light_col.jpg', 'shutter_nrm.jpg', rough=0.58, metal=0.15, nrm_str=0.55),
            wood_louver=self.mat_pbr('M_WoodLouver', 'wood_louver_col.jpg', 'wood_louver_nrm.jpg', rough=0.62, metal=0.0, nrm_str=0.65),
            travertine=self.mat_pbr('M_Travertine', 'travertine_col.jpg', 'travertine_nrm.jpg', rough=0.68, metal=0.0, nrm_str=0.45),
            roof_conc=self.mat_pbr('M_RoofConc', 'roof_concrete_col.jpg', 'roof_concrete_nrm.jpg', rough=0.90, metal=0.0, nrm_str=0.4),
            roof_terra=self.mat_pbr('M_RoofTerra', 'roof_terracotta_col.jpg', 'roof_terracotta_nrm.jpg', rough=0.80, metal=0.0, nrm_str=0.65),
            glass_block=self.mat_pbr('M_GlassBlock', 'glass_block_col.jpg', 'glass_block_nrm.jpg', rough=0.14, metal=0.08, nrm_str=0.55),
            filigree=self.mat_pbr('M_Filigree', 'filigree_col.jpg', 'filigree_nrm.jpg', rough=0.48, metal=0.55, nrm_str=0.75),
            ac_body=self.mat_solid('M_ACBody', (0.84, 0.83, 0.80), rough=0.48, metal=0.20),
            ac_fan=self.mat_solid('M_ACFan', (0.12, 0.13, 0.14), rough=0.65, metal=0.25),
            dish_white=self.mat_solid('M_DishWhite', (0.86, 0.87, 0.88), rough=0.35, metal=0.25),
            awning_red=self.mat_solid('M_AwningRed', (0.64, 0.22, 0.17), rough=0.82, metal=0.0),
            awning_yellow=self.mat_solid('M_AwningYellow', (0.76, 0.56, 0.18), rough=0.82, metal=0.0),
            awning_blue=self.mat_solid('M_AwningBlue', (0.16, 0.26, 0.42), rough=0.82, metal=0.0),
            magenta=self.mat_solid('M_Magenta', (0.42, 0.14, 0.28), rough=0.40, metal=0.10),
            concrete_trim=self.mat_solid('M_ConcTrim', (0.76, 0.74, 0.69), rough=0.84, metal=0.0),
        )

    # ------------------------------------------------------------------ Geometry Helpers
    def add_quad(self, p0, p1, p2, p3, mat_idx, uvs=None, uv_scale=4.0, normal_hint=None):
        pts = [Vector(p0), Vector(p1), Vector(p2), Vector(p3)]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.length < 1e-8:
            return None
        if normal_hint is not None and n.dot(Vector(normal_hint)) < 0:
            pts = pts[::-1]
            if uvs is not None:
                uvs = uvs[::-1]
            n = -n
        verts = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = mat_idx
        if uvs is None:
            ax = max(range(3), key=lambda i: abs(n[i]))
            if ax == 0:
                uvs = [(p.y / uv_scale, p.z / uv_scale) for p in pts]
            elif ax == 1:
                uvs = [(p.x / uv_scale, p.z / uv_scale) for p in pts]
            else:
                uvs = [(p.x / uv_scale, p.y / uv_scale) for p in pts]
        for loop, uv in zip(f.loops, uvs):
            loop[self.uv_layer].uv = uv
        return f

    def add_poly(self, pts, mat_idx, uv_scale=4.0, normal_hint=None):
        if len(pts) < 3:
            return None
        vpts = [Vector(p) for p in pts]
        n = (vpts[1] - vpts[0]).cross(vpts[2] - vpts[0])
        if normal_hint is not None and n.dot(Vector(normal_hint)) < 0:
            vpts = vpts[::-1]
            n = -n
        verts = [self.bm.verts.new(p) for p in vpts]
        try:
            f = self.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = mat_idx
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            p = loop.vert.co
            if ax == 0:
                loop[self.uv_layer].uv = (p.y / uv_scale, p.z / uv_scale)
            elif ax == 1:
                loop[self.uv_layer].uv = (p.x / uv_scale, p.z / uv_scale)
            else:
                loop[self.uv_layer].uv = (p.x / uv_scale, p.y / uv_scale)
        return f

    def add_box(self, x0, y0, z0, x1, y1, z1, mat_idx, uv_scale=4.0, mat_top=None, mat_sides=None, skip_bottom=False):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        ms = mat_sides if mat_sides is not None else mat_idx
        mt = mat_top if mat_top is not None else mat_idx
        # Front (-Y), Back (+Y), Left (-X), Right (+X), Top (+Z), Bottom (-Z)
        self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), ms, uv_scale=uv_scale, normal_hint=(0, -1, 0))
        self.add_quad((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), ms, uv_scale=uv_scale, normal_hint=(0, 1, 0))
        self.add_quad((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), ms, uv_scale=uv_scale, normal_hint=(-1, 0, 0))
        self.add_quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), ms, uv_scale=uv_scale, normal_hint=(1, 0, 0))
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), mt, uv_scale=uv_scale, normal_hint=(0, 0, 1))
        if not skip_bottom:
            self.add_quad((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), ms, uv_scale=uv_scale, normal_hint=(0, 0, -1))

    def add_oriented_box(self, origin, u_dir, v_dir, w_dir, su, sv, sw, mat_idx, uv_scale=4.0, skip_back=False):
        """Box spanned by origin + [0..su]*u_dir + [0..sv]*v_dir + [0..sw]*w_dir."""
        o = Vector(origin)
        u = Vector(u_dir).normalized() * su
        v = Vector(v_dir).normalized() * sv
        w = Vector(w_dir).normalized() * sw
        p000 = o
        p100 = o + u
        p110 = o + u + v
        p010 = o + v
        p001 = o + w
        p101 = o + u + w
        p111 = o + u + v + w
        p011 = o + v + w
        nu = u.normalized(); nv = v.normalized(); nw = w.normalized()
        if not skip_back:
            self.add_quad(p000, p100, p101, p001, mat_idx, uv_scale=uv_scale, normal_hint=-nv)
        self.add_quad(p110, p010, p011, p111, mat_idx, uv_scale=uv_scale, normal_hint=nv)
        self.add_quad(p010, p000, p001, p011, mat_idx, uv_scale=uv_scale, normal_hint=-nu)
        self.add_quad(p100, p110, p111, p101, mat_idx, uv_scale=uv_scale, normal_hint=nu)
        self.add_quad(p001, p101, p111, p011, mat_idx, uv_scale=uv_scale, normal_hint=nw)
        self.add_quad(p010, p110, p100, p000, mat_idx, uv_scale=uv_scale, normal_hint=-nw)

    def add_prism(self, poly_2d, z0, z1, mat_side, mat_top=None, uv_scale=4.0, cap_bottom=False):
        """Extrude a CCW 2D polygon [(x, y), ...] from z0 to z1 with clean arc-length UVs."""
        mt = mat_top if mat_top is not None else mat_side
        n = len(poly_2d)
        s_acc = 0.0
        for i in range(n):
            a = poly_2d[i]
            b = poly_2d[(i + 1) % n]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            if seg < 1e-5:
                continue
            # Outward normal for CCW polygon is (dy, -dx)
            nh = ((b[1] - a[1]) / seg, -(b[0] - a[0]) / seg, 0.0)
            uvs = [(s_acc / uv_scale, z0 / uv_scale), ((s_acc + seg) / uv_scale, z0 / uv_scale),
                   ((s_acc + seg) / uv_scale, z1 / uv_scale), (s_acc / uv_scale, z1 / uv_scale)]
            self.add_quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1),
                          mat_side, uvs=uvs, normal_hint=nh)
            s_acc += seg
        self.add_poly([(p[0], p[1], z1) for p in poly_2d], mt, uv_scale=uv_scale, normal_hint=(0, 0, 1))
        if cap_bottom:
            self.add_poly([(p[0], p[1], z0) for p in reversed(poly_2d)], mat_side, uv_scale=uv_scale, normal_hint=(0, 0, -1))

    def add_strip_wall(self, path_2d, z0, z1, thickness, mat_idx, uv_scale=4.0, mat_top=None):
        """Thick wall/parapet/band following an open 2D polyline (thickness pushed inward to left of path)."""
        if len(path_2d) < 2:
            return
        mt = mat_top if mat_top is not None else mat_idx
        inner = []
        n = len(path_2d)
        for i in range(n):
            p = Vector((path_2d[i][0], path_2d[i][1]))
            if i == 0:
                d = (Vector(path_2d[1]) - p).normalized()
                in_n = Vector((-d.y, d.x))
            elif i == n - 1:
                d = (p - Vector(path_2d[n - 2])).normalized()
                in_n = Vector((-d.y, d.x))
            else:
                d1 = (p - Vector(path_2d[i - 1])).normalized()
                d2 = (Vector(path_2d[i + 1]) - p).normalized()
                n1 = Vector((-d1.y, d1.x))
                n2 = Vector((-d2.y, d2.x))
                bis = (n1 + n2)
                if bis.length < 1e-5:
                    in_n = n1
                else:
                    bis.normalize()
                    scale = 1.0 / max(0.35, bis.dot(n1))
                    in_n = bis * scale
            q = p + in_n * thickness
            inner.append((q.x, q.y))
        poly = list(path_2d) + list(reversed(inner))
        self.add_prism(poly, z0, z1, mat_idx, mat_top=mt, uv_scale=uv_scale, cap_bottom=True)

    @staticmethod
    def arc_pts(cx, cy, r, a0_deg, a1_deg, segs=14):
        return [(cx + r * math.cos(math.radians(a0_deg + (a1_deg - a0_deg) * i / segs)),
                 cy + r * math.sin(math.radians(a0_deg + (a1_deg - a0_deg) * i / segs)))
                for i in range(segs + 1)]

    # ------------------------------------------------------------------ Architectural Components
    def add_window(self, origin, u_dir, n_out, w, h, m, style='double',
                   wall_mat=None, depth=0.22, shutter_frac=0.0, shutter_mat=None,
                   glass_mat=None, frame_mat=None, sill=True, lintel=False,
                   curved_grille=False, awning_tilt=False):
        """Build a crisp 3D recessed architectural window flush on a wall at `origin` (bottom-left of opening).
        `origin` lies on the outer wall surface; the opening cuts inward along `-n_out` by `depth`
        using a clean dark backing + recessed glass + outer frame protruding 3 cm for crisp shadows."""
        o = Vector(origin)
        u = Vector(u_dir).normalized()
        n = Vector(n_out).normalized()
        z = Vector((0, 0, 1))
        fm = frame_mat if frame_mat is not None else m['frame_white']
        gm = glass_mat if glass_mat is not None else m['glass_dark']
        sm = shutter_mat if shutter_mat is not None else m['shutter_light']
        wm = wall_mat if wall_mat is not None else m['concrete_trim']

        # Frame surround slightly proud of wall (+0.03m) and recessed interior box (0.015m -> +0.035m)
        # Note: since main mass is solid, we project the architectural reveal cleanly forward by 0.04m
        # OR seat the glass at +0.015m with deep 0.14m surround casing + lintel/sill so it reads with crisp 3D depth
        # without Z-fighting!
        g_off = 0.020
        c_depth = min(depth, 0.14)
        ft = 0.055  # frame thickness

        # Dark glass pane (slightly proud of wall to prevent z-fighting, framed deeply by casing)
        p0 = o + n * g_off
        self.add_quad(p0, p0 + u * w, p0 + u * w + z * h, p0 + z * h, gm,
                      uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=n)

        # Outer 3D surround casing (jambs + head + sill) — clean lightweight front-facing frame
        jt = 0.075
        self.add_oriented_box(o - u * 0.02, u, n, z, jt, c_depth, h, wm, uv_scale=3.0, skip_back=True)
        self.add_oriented_box(o + u * (w - jt + 0.02), u, n, z, jt, c_depth, h, wm, uv_scale=3.0, skip_back=True)
        lt = 0.09 if lintel else 0.06
        self.add_oriented_box(o - u * 0.03 + z * (h - 0.02), u, n, z, w + 0.06, c_depth + (0.05 if lintel else 0.0), lt, wm, uv_scale=3.0, skip_back=True)
        if sill:
            self.add_oriented_box(o - u * 0.05 - z * 0.06, u, n, z, w + 0.10, c_depth + 0.06, 0.07, wm, uv_scale=3.0, skip_back=True)

        # Inner window frame & mullions (crisp proud front strips — 1/5th the tris of 6-face closed boxes!)
        fo = o + n * (g_off + 0.020)
        def strip(p_orig, sw, sh):
            self.add_quad(p_orig, p_orig + u * sw, p_orig + u * sw + z * sh, p_orig + z * sh, fm, normal_hint=n)
        strip(fo, w, ft)
        strip(fo + z * (h - ft), w, ft)
        strip(fo, ft, h)
        strip(fo + u * (w - ft), ft, h)

        if style == 'double':
            strip(fo + u * (w * 0.5 - 0.024), 0.048, h)
        elif style == 'triple':
            for frac in (1 / 3, 2 / 3):
                strip(fo + u * (w * frac - 0.022), 0.044, h)
        elif style == 'ribbon':
            n_panes = max(2, min(5, int(round(w / 1.15))))
            for i in range(1, n_panes):
                strip(fo + u * (w * i / n_panes - 0.020), 0.040, h)
        elif style == 'french':
            strip(fo + u * (w * 0.5 - 0.024), 0.048, h)
            strip(fo + z * (h * 0.65), w, 0.040)

        # Rolling shutter box / partially closed shutter
        if shutter_frac > 0.02:
            sh = h * min(1.0, shutter_frac)
            sp = o + n * (g_off + 0.045) + z * (h - sh)
            self.add_quad(sp, sp + u * w, sp + u * w + z * sh, sp + z * sh, sm,
                          uvs=[(0, 0), (w / 1.5, 0), (w / 1.5, sh / 1.5), (0, sh / 1.5)], normal_hint=n)
            # Bottom slat bar
            self.add_oriented_box(sp - z * 0.02, u, n, z, w, 0.035, 0.04, fm)

        # Wooden louvered shutters (full closed or half-open)
        if style == 'wood_louver':
            sp = o + n * (g_off + 0.055)
            # Two hinged louvered leaves
            lw = (w - 0.06) * 0.5
            for sx in (0.02, 0.04 + lw):
                self.add_oriented_box(sp + u * sx + z * 0.02, u, n, z, lw, 0.035, h - 0.04, m['wood_louver'], uv_scale=1.2)

        # Tilted louvered sun-awning shutter (moderniste_bas)
        if awning_tilt:
            top_p = o + n * (c_depth + 0.02) + z * (h - 0.02)
            bot_p = o + n * (c_depth + 0.58) + z * (h * 0.22)
            self.add_quad(bot_p, bot_p + u * w, top_p + u * w, top_p, m['wood_louver'],
                          uvs=[(0, 0), (w / 1.2, 0), (w / 1.2, 1.0), (0, 1.0)], normal_hint=(n * 0.6 + z * 0.8))
            self.add_quad(top_p, top_p + u * w, bot_p + u * w, bot_p, m['frame_brown'],
                          uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=-(n * 0.6 + z * 0.8))
            # Side metal struts
            for sx in (0.04, w - 0.06):
                self.add_oriented_box(o + u * sx + n * c_depth + z * (h * 0.20), u, n, z, 0.03, 0.58, 0.03, m['iron_black'])

        # Decorative curved wrought-iron security grille (mixte_bleu left bay)
        if curved_grille:
            n_bars = max(4, int(round(w / 0.16)))
            for i in range(n_bars + 1):
                bx = (w - 0.08) * i / n_bars + 0.04
                # Belly curve bulging outward at bottom
                segs = 5
                for s in range(segs):
                    t0, t1 = s / segs, (s + 1) / segs
                    out0 = c_depth + 0.04 + 0.16 * math.sin(t0 * math.pi) ** 1.4
                    out1 = c_depth + 0.04 + 0.16 * math.sin(t1 * math.pi) ** 1.4
                    p_a = o + u * bx + n * out0 + z * (h * t0)
                    p_b = o + u * bx + n * out1 + z * (h * t1)
                    d_ab = p_b - p_a
                    self.add_oriented_box(p_a - u * 0.01, u, n, d_ab, 0.02, 0.02, d_ab.length, m['iron_black'])
            for hz in (0.18, 0.52, 0.84):
                out_h = c_depth + 0.04 + 0.16 * math.sin(hz * math.pi) ** 1.4
                self.add_oriented_box(o + u * 0.02 + n * out_h + z * (h * hz), u, n, z, w - 0.04, 0.022, 0.022, m['iron_black'])

    def add_shopfront(self, origin, u_dir, n_out, w, h, m, kind='shutter', pier_mat=None,
                      shutter_mat=None, awning_mat=None):
        """Ground-floor commercial bay (roller shutter or glazed shop door + piers + optional fabric awning)."""
        o = Vector(origin)
        u = Vector(u_dir).normalized()
        n = Vector(n_out).normalized()
        z = Vector((0, 0, 1))
        pm = pier_mat if pier_mat is not None else m['concrete_trim']
        sm = shutter_mat if shutter_mat is not None else m['shutter_grey']

        # Frame piers around opening
        pt = 0.16
        self.add_oriented_box(o, u, n, z, pt, 0.16, h, pm, uv_scale=3.0)
        self.add_oriented_box(o + u * (w - pt), u, n, z, pt, 0.16, h, pm, uv_scale=3.0)
        self.add_oriented_box(o + z * (h - 0.18), u, n, z, w, 0.16, 0.18, pm, uv_scale=3.0)

        iw = w - 2 * pt
        ih = h - 0.18
        io = o + u * pt + n * 0.025
        if kind == 'shutter':
            self.add_quad(io, io + u * iw, io + u * iw + z * ih, io + z * ih, sm,
                          uvs=[(0, 0), (iw / 2.2, 0), (iw / 2.2, ih / 2.2), (0, ih / 2.2)], normal_hint=n)
        elif kind == 'glazed':
            self.add_quad(io, io + u * iw, io + u * iw + z * ih, io + z * ih, m['glass_shop'],
                          uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=n)
            # Aluminum shopfront mullions + transom + double door
            fm = m['frame_alum']
            self.add_oriented_box(io + z * (ih * 0.72), u, n, z, iw, 0.05, 0.06, fm)
            for frac in (0.0, 0.33, 0.67, 0.98):
                self.add_oriented_box(io + u * (iw * frac), u, n, z, 0.05, 0.05, ih, fm)
        elif kind == 'half_shutter':
            # Top roller shutter box + glazed shop below
            sh = ih * 0.28
            self.add_quad(io, io + u * iw, io + u * iw + z * (ih - sh), io + z * (ih - sh), m['glass_shop'],
                          uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=n)
            self.add_quad(io + z * (ih - sh) + n * 0.02, io + u * iw + z * (ih - sh) + n * 0.02,
                          io + u * iw + z * ih + n * 0.02, io + z * ih + n * 0.02, sm,
                          uvs=[(0, 0), (iw / 2.2, 0), (iw / 2.2, sh / 2.2), (0, sh / 2.2)], normal_hint=n)
            fm = m['frame_alum']
            self.add_oriented_box(io + u * (iw * 0.5 - 0.025), u, n, z, 0.05, 0.05, ih - sh, fm)

        if awning_mat is not None:
            # Sloped fabric canopy awning
            az = h - 0.16
            aw_d = 0.85
            aw_h = 0.45
            p_tl = o + u * 0.05 + n * 0.14 + z * az
            p_tr = o + u * (w - 0.05) + n * 0.14 + z * az
            p_bl = o + u * 0.05 + n * (0.14 + aw_d) + z * (az - aw_h)
            p_br = o + u * (w - 0.05) + n * (0.14 + aw_d) + z * (az - aw_h)
            self.add_quad(p_bl, p_br, p_tr, p_tl, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=n + z)
            # Valance skirt
            self.add_quad(p_bl - z * 0.18, p_br - z * 0.18, p_br, p_bl, awning_mat, normal_hint=n)

    def add_railing(self, path_2d, z_base, height, rail_mat, style='bars_h', n_bars=4, post_step=1.6,
                    solid_mat=None):
        """Railing along an open 2D polyline at height z_base..z_base+height."""
        if len(path_2d) < 2:
            return
        if style == 'solid':
            self.add_strip_wall(path_2d, z_base, z_base + height, 0.14, solid_mat or rail_mat, uv_scale=3.0)
            return
        # Compute segment lengths
        segs = []
        total = 0.0
        for i in range(len(path_2d) - 1):
            a = Vector((path_2d[i][0], path_2d[i][1]))
            b = Vector((path_2d[i + 1][0], path_2d[i + 1][1]))
            L = (b - a).length
            if L > 1e-4:
                segs.append((a, b, L))
                total += L
        if total < 1e-4:
            return

        # Horizontal rails (top handrail + intermediate bars)
        bar_zs = [z_base + height]
        if style == 'bars_h':
            for k in range(1, n_bars + 1):
                bar_zs.append(z_base + height * k / (n_bars + 1))
        elif style in ('bars_v', 'ornate_x'):
            bar_zs.append(z_base + 0.08)

        for bz in bar_zs:
            th = 0.045 if abs(bz - (z_base + height)) < 0.01 else 0.025
            for a, b, L in segs:
                d = (b - a) / L
                nout = Vector((d.y, -d.x, 0))
                self.add_oriented_box((a.x, a.y, bz - th * 0.5), (d.x, d.y, 0), nout, (0, 0, 1), L, th, th, rail_mat)

        # Posts along path
        if style == 'bars_v':
            step = 0.36
        elif style == 'ornate_x':
            step = 1.05
        else:
            step = post_step

        for a, b, L in segs:
            d = (b - a) / L
            nout = Vector((d.y, -d.x, 0))
            n_sub = max(1, int(round(L / step)))
            for j in range(n_sub + 1):
                t = j / n_sub
                p = a.lerp(b, t)
                pt_w = 0.022 if style == 'bars_v' else 0.038
                self.add_oriented_box((p.x - d.x * pt_w * 0.5, p.y - d.y * pt_w * 0.5, z_base),
                                      (d.x, d.y, 0), nout, (0, 0, 1), pt_w, pt_w, height, rail_mat)
                if style == 'ornate_x' and j < n_sub:
                    # X diagonals inside each bay (classic Casablanca wrought-iron balcony!)
                    p2 = a.lerp(b, (j + 1) / n_sub)
                    bl = Vector((p.x, p.y, z_base + 0.08))
                    br = Vector((p2.x, p2.y, z_base + 0.08))
                    tl = Vector((p.x, p.y, z_base + height - 0.04))
                    tr = Vector((p2.x, p2.y, z_base + height - 0.04))
                    for pa, pb in ((bl, tr), (br, tl)):
                        dv = pb - pa
                        self.add_oriented_box(pa, dv, nout, dv.cross(nout), dv.length, 0.022, 0.026, rail_mat)

    def add_balcony(self, path_2d, z, slab_t, depth, slab_mat, rail_mat, rail_h=1.0,
                    rail_style='bars_h', n_bars=4, solid_h=0.0):
        """Cantilevered balcony slab extending OUTWARD (right of CCW path_2d) by `depth`, plus railing."""
        if len(path_2d) < 2:
            return
        outer = []
        n = len(path_2d)
        for i in range(n):
            p = Vector((path_2d[i][0], path_2d[i][1]))
            if i == 0:
                d = (Vector(path_2d[1]) - p).normalized()
                out_n = Vector((d.y, -d.x))
            elif i == n - 1:
                d = (p - Vector(path_2d[n - 2])).normalized()
                out_n = Vector((d.y, -d.x))
            else:
                d1 = (p - Vector(path_2d[i - 1])).normalized()
                d2 = (Vector(path_2d[i + 1]) - p).normalized()
                n1 = Vector((d1.y, -d1.x))
                n2 = Vector((d2.y, -d2.x))
                bis = n1 + n2
                out_n = n1 if bis.length < 1e-5 else bis.normalized() * (1.0 / max(0.35, bis.normalized().dot(n1)))
            q = p + out_n * depth
            outer.append((q.x, q.y))
        poly = list(outer) + list(reversed(path_2d))
        self.add_prism(poly, z - slab_t, z, slab_mat, mat_top=slab_mat, uv_scale=3.0, cap_bottom=True)
        # Full perimeter outer rail path (including side returns)
        rail_path = [path_2d[0]] + outer + [path_2d[-1]]
        if solid_h > 0.02:
            self.add_strip_wall(rail_path, z, z + solid_h, 0.14, slab_mat, uv_scale=3.0)
            if rail_h > solid_h + 0.08:
                self.add_railing(rail_path, z + solid_h, rail_h - solid_h, rail_mat, style=rail_style, n_bars=max(1, n_bars - 2))
        else:
            self.add_railing(rail_path, z, rail_h, rail_mat, style=rail_style, n_bars=n_bars)

    def add_ac_unit(self, pos, n_out, m):
        """Crisp wall-mounted split AC condenser unit."""
        p = Vector(pos)
        n = Vector(n_out).normalized()
        z = Vector((0, 0, 1))
        u = z.cross(n).normalized()
        w, d, h = 0.78, 0.30, 0.54
        self.add_oriented_box(p - u * (w * 0.5), u, n, z, w, d, h, m['ac_body'])
        # Dark fan grille on front face
        fp = p - u * (w * 0.40) + n * (d + 0.01) + z * 0.08
        self.add_quad(fp, fp + u * 0.38, fp + u * 0.38 + z * 0.38, fp + z * 0.38, m['ac_fan'], normal_hint=n)
        # L-brackets underneath
        for sx in (-0.26, 0.26):
            self.add_oriented_box(p + u * sx - z * 0.12, u, n, z, 0.04, d * 0.9, 0.04, m['iron_black'])

    def add_satellite_dish(self, x, y, z, az_deg, m, radius=0.48):
        """True 3D concave parabolic rooftop satellite dish on tripod mast + LNB arm."""
        # Vertical mast
        self.add_box(x - 0.03, y - 0.03, z, x + 0.03, y + 0.03, z + 0.72, m['iron_black'])
        # Dish center facing (az_deg, elev=36 deg)
        az = math.radians(az_deg)
        el = math.radians(36.0)
        fwd = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
        right = fwd.cross(Vector((0, 0, 1))).normalized()
        up = right.cross(fwd).normalized()
        dc = Vector((x, y, z + 0.76)) + fwd * 0.12
        segs = 10
        rim = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            pt = dc + (right * math.cos(a) + up * math.sin(a)) * radius + fwd * 0.13
            rim.append(pt)
        center = dc
        for i in range(segs):
            p1, p2 = rim[i], rim[(i + 1) % segs]
            # Concave front + convex back
            self.add_poly([center, p1, p2], m['dish_white'], normal_hint=fwd)
            self.add_poly([center - fwd * 0.03, p2 - fwd * 0.03, p1 - fwd * 0.03], m['dish_white'], normal_hint=-fwd)
        # LNB arm
        lnb = dc + fwd * (radius * 0.95) - up * (radius * 0.20)
        arm = lnb - dc
        self.add_oriented_box(dc, right, up, arm, 0.025, 0.025, arm.length, m['iron_black'])
        self.add_box(lnb.x - 0.04, lnb.y - 0.04, lnb.z - 0.04, lnb.x + 0.04, lnb.y + 0.04, lnb.z + 0.04, m['iron_black'])

    def add_sign_panel(self, origin, u_dir, n_out, w, h, tex_file, mat_name):
        """Crisp dedicated signage board (e.g. SAHAM, Pluriel) protruding 6 cm from facade."""
        o = Vector(origin)
        u = Vector(u_dir).normalized()
        n = Vector(n_out).normalized()
        z = Vector((0, 0, 1))
        ms = self.mat_pbr(mat_name, col_file=tex_file, rough=0.35, metal=0.05)
        mf = self.mat_solid('M_SignFrame', (0.20, 0.22, 0.25), rough=0.45, metal=0.4)
        self.add_oriented_box(o, u, n, z, w, 0.06, h, mf)
        fp = o + n * 0.065
        self.add_quad(fp, fp + u * w, fp + u * w + z * h, fp + z * h, ms,
                      uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=n)

    def add_parapet(self, poly_2d, z_roof, h_parapet, mat_wall, mat_cap=None, thickness=0.28):
        """Perimeter rooftop parapet wall around a CCW 2D footprint."""
        closed = list(poly_2d) + [poly_2d[0]]
        self.add_strip_wall(closed, z_roof, z_roof + h_parapet, thickness, mat_wall,
                            uv_scale=4.0, mat_top=mat_cap or mat_wall)

    def add_pitched_perimeter_roof(self, x0, y0, x1, y1, z_base, h_ridge, mat_tile, inset=2.6):
        """Classic Moroccan terracotta hipped perimeter roof band around a flat central terrace."""
        # Four sloped skirts around the perimeter + central recessed roof
        xi0, xi1 = x0 + inset, x1 - inset
        yi0, yi1 = y0 + inset, y1 - inset
        if xi1 <= xi0 + 1.0 or yi1 <= yi0 + 1.0:
            return
        # Front slope
        self.add_quad((x0, y0, z_base), (x1, y0, z_base), (xi1, yi0, z_base + h_ridge), (xi0, yi0, z_base + h_ridge),
                      mat_tile, uv_scale=2.5, normal_hint=(0, -1, 1))
        # Back slope
        self.add_quad((x1, y1, z_base), (x0, y1, z_base), (xi0, yi1, z_base + h_ridge), (xi1, yi1, z_base + h_ridge),
                      mat_tile, uv_scale=2.5, normal_hint=(0, 1, 1))
        # Left slope
        self.add_quad((x0, y1, z_base), (x0, y0, z_base), (xi0, yi0, z_base + h_ridge), (xi0, yi1, z_base + h_ridge),
                      mat_tile, uv_scale=2.5, normal_hint=(-1, 0, 1))
        # Right slope
        self.add_quad((x1, y0, z_base), (x1, y1, z_base), (xi1, yi1, z_base + h_ridge), (xi1, yi0, z_base + h_ridge),
                      mat_tile, uv_scale=2.5, normal_hint=(1, 0, 1))

    # ------------------------------------------------------------------ Finalize & Export
    def export_glb(self, out_path):
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.002)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for mt in self.mat_list:
            me.materials.append(mt)
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(obj)
        tris = len(me.polygons)

        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(out),
            export_format='GLB',
            export_image_format='JPEG',
            export_image_quality=76,
            export_normals=True,
            export_tangents=False,
            export_texcoords=True,
            export_materials='EXPORT',
        )
        kb = out.stat().st_size / 1024.0
        # Compute exported Blender bounds
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        print(f'BUILT {self.name:22s} | {tris:5d} tris | {kb:6.1f} KB | '
              f'W={max(xs)-min(xs):.1f}m D={max(ys)-min(ys):.1f}m H={max(zs)-min(zs):.1f}m '
              f'(X:[{min(xs):.1f},{max(xs):.1f}] Y:[{min(ys):.1f},{max(ys):.1f}] Z:[{min(zs):.1f},{max(zs):.1f}])')
        return tris, kb
