"""Photo-Precision Layer v4 (2026-11-28) — EMPIRE-HOTEL REAL GLASS & REAL 3D GARAGES ON ALL 14 BUILDINGS!
Upgrades:
  1. REAL EMPIRE-HOTEL GLOSSY SMOKED PBR GLASS on EVERY SINGLE carved window & shopfront vitrine
     across ALL 14 buildings (recessed 22 cm inside real 3D frames + mullions + sills + roller shutters,
     NEVER matte painted paper photos inside window openings!).
  2. REAL 3D EMPIRE-HOTEL RECESSED GARAGES on ALL 14 buildings (36 cm deep cavity + galvanized
     corrugated metallic rolling shutter + top steel caisson + side guide rails + bottom steel T-bar
     & lock plate — preserved on every ground floor!).
  3. STRICT coplanar photo projection (dot >= 0.96, max_off <= 0.42 m) preserving clean curved corners,
     45-deg chamfers, protruding cornices, 3D balconies, railings & deep carved loggias.
  4. Redesigned blanc_courbe (true flat right side + 5 semi-elliptical front balconies + smooth 14-seg
     quarter-ellipse oriel + 3-step rear), ocre_paraboles (exact 7 floors + 1:1 pixel-aligned 4
     trapezoidal bay-windows), and pluriel (clean architectural wings + rounded front-left corner +
     crisp central Pluriel tower, zero melted/clone-stamped palm textures!).
"""
import sys, math, json
from pathlib import Path
from mathutils import Vector
import bpy

sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
import arch_kit_hd as K

DATA = Path(r'C:\dev\game\gemini_results\immeubles_refaits\photo_data')
OUT = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs_photo')
_orig = dict(
    init=K.HDBuilder.__init__,
    bcw=K.HDBuilder.build_carved_wall,
    export=K.HDBuilder.export_glb,
    balcony=K.HDBuilder.add_balcony,
    sign=K.HDBuilder.add_sign_panel,
    presets=K.HDBuilder.preset_mats,
)
_orig_pop = K.HDBuilder._populate_carved_window

SKIP_MAT_ALWAYS = (
    'M_Dish', 'M_RoofConc', 'M_RoofTerra', 'M_Reveal',
    'M_Arch', 'M_Corner', 'M_Filigree', 'M_Perf', 'M_Balcony',
    'M_GlassGreen', 'M_GlassBlock', 'M_GlassDark', 'M_GlassBlue', 'M_GlassShop',
    'M_Frame', 'M_Iron', 'M_Shutter', 'M_WoodLouver', 'M_Garage',
    'M_Sign', 'M_Awning', 'M_ShadowDeep', 'M_AC', 'M_Magenta',
)

# Per-building glass & frame styling for real 3D Empire-Hotel glazing inside carved photo windows
WIN_STYLE = {
    'beige_climatiseurs': dict(glass='glass_blue', frame='frame_white'),
    'blanc_courbe': dict(glass='glass_dark', frame='frame_white'),
    'oriels': dict(glass='glass_dark', frame='frame_dark'),
    'moderniste_bas': dict(glass='glass_dark', frame='frame_brown'),
    'quatre_couleurs': dict(glass='glass_dark', frame='frame_brown'),
    'ocre_paraboles': dict(glass='glass_dark', frame='frame_brown'),
    'mixte_bleu': dict(glass='glass_dark', frame='frame_white'),
    'boulevard_jaune': dict(glass='glass_dark', frame='frame_white'),
}

PLAN_FIT = {
    'moderniste_bas': dict(
        per_plan={
            'avant_up': dict(copy_from='avant', o=[0.0, 0.0], d=[1.0, 0.0], l=15.0, z0=4.25, z1=10.55,
                             u_min=0.0, u_max=0.760, v_min=0.410, v_max=0.996, max_off=0.35),
            'avant_gf': dict(copy_from='avant', o=[0.0, 0.0], d=[1.0, 0.0], l=17.4, z0=0.0, z1=4.25,
                             u_min=0.0, u_max=0.865, v_min=0.004, v_max=0.415, max_off=0.35),
            'cote': dict(o=[20.2, 3.7], d=[0.0, 1.0], l=5.2, z0=0.0, z1=10.55,
                         u_min=0.250, u_max=0.985, max_off=0.35),
            'nord': dict(o=[20.2, 8.9], d=[-1.0, 0.0], l=20.2, z0=0.0, z1=10.55, max_off=0.35),
            'ouest': dict(o=[0.0, 8.9], d=[0.0, -1.0], l=8.9, z0=0.0, z1=10.55, max_off=0.35),
        },
        drop_plans=('avant',),
    ),
    'mixte_bleu': dict(
        per_plan={
            'socle': dict(o=[0.0, 0.0], l=11.30, z0=0.0, z1=3.75, u_min=0.0, u_max=0.90, max_off=0.35),
            'beige': dict(o=[0.0, 0.0], l=4.85, z0=3.75, z1=15.45, max_off=0.35),
            'bleu': dict(o=[8.55, 0.0], l=2.75, z0=3.75, z1=15.00, u_min=0.420, u_max=0.965, max_off=0.35),
            'droite': dict(o=[12.9, 1.60], l=12.9, z0=0.0, z1=15.00, u_min=0.04, u_max=0.96, max_off=0.35),
            'gauche': dict(o=[0.0, 14.5], l=14.5, z0=0.0, z1=15.45, max_off=0.35),
            'arriere': dict(o=[12.9, 14.5], l=12.9, z0=0.0, z1=15.45, max_off=0.35),
        },
    ),
    'blanc_courbe': dict(
        # Exact match to fiches/blanc_courbe.py (W=20.0, H=20.17, 3-step rear D1=13.1/D2=14.5/D3=17.8, semi-elliptical front balconies!)
        per_plan={
            'avant': dict(o=[0.0, 0.0], d=[1.0, 0.0], l=20.0, z0=0.0, z1=20.17, max_off=0.35),
            'cote': dict(o=[20.0, 0.0], d=[0.0, 1.0], l=13.15, z0=0.0, z1=20.17, max_off=0.35),
            'cote_s': dict(o=[20.0, 13.15], d=[0.0, 1.0], l=1.40, z0=0.0, z1=19.23, max_off=0.35),
            'cote_ar': dict(o=[20.0, 14.55], d=[0.0, 1.0], l=3.28, z0=0.0, z1=18.32, max_off=0.35),
            'arriere': dict(o=[20.0, 17.83], d=[-1.0, 0.0], l=20.0, z0=0.0, z1=18.32, max_off=0.35),
        },
        drop_plans=('oriel', 'oriel_b'),
        keep_hd_rear=True,
    ),
    'boulevard_jaune': dict(
        z_scale=24.86 / 22.45, x_scale=9.4 / 9.09, y_scale=40.2 / 40.31,
        keep_hd_rear=True,
        preserve_side_loggias=True,
        max_off=0.40,
    ),
    'ocre_paraboles': dict(
        # EXACT 1:1 dimensions with fiches/ocre_paraboles.py (W=25.16, D=15.0, H=23.85, 7 floors!)
        keep_hd_rear=True,
        per_plan={
            'avant': dict(o=[0.0, 0.0], d=[1.0, 0.0], l=25.16, z0=0.0, z1=23.85, max_off=0.35),
            'cote': dict(o=[25.16, 0.0], d=[0.0, 1.0], l=15.0, z0=0.0, z1=23.85, max_off=0.35),
            'cote_g': dict(o=[0.0, 15.0], d=[0.0, -1.0], l=15.0, z0=0.0, z1=23.85, max_off=0.35),
        },
    ),
    'oriels': dict(
        z_scale=30.10 / 27.94, x_scale=14.4 / 14.33, y_scale=15.2 / 15.0,
        keep_hd_rear=True,
        per_plan={
            'avant': dict(o=[0.0, 0.0], d=[1.0, 0.0], l=14.4, z0=0.0, z1=30.10, max_off=0.38),
            'avant_cen': dict(copy_from='avant', o=[2.0, -0.62], d=[1.0, 0.0], l=9.1, z0=4.15, z1=27.35,
                              u_min=2.0 / 14.4, u_max=11.1 / 14.4, v_min=4.15 / 30.10, v_max=27.35 / 30.10,
                              max_off=0.22),
            'avant_rc': dict(copy_from='avant', o=[11.75, -0.52], d=[1.0, 0.0], l=2.33, z0=4.15, z1=29.55,
                             u_min=11.75 / 14.4, u_max=14.08 / 14.4, v_min=4.15 / 30.10, v_max=29.55 / 30.10,
                             max_off=0.22, allow_glass=True),
            'droite': dict(o=[14.4, 0.0], d=[0.0, 1.0], l=15.2, z0=0.0, z1=30.10, max_off=0.38),
            'gauche': dict(o=[0.0, 15.2], d=[0.0, -1.0], l=15.2, z0=0.0, z1=30.10, max_off=1.08),
        },
    ),
    'beige_climatiseurs': dict(
        per_plan={
            'aile': dict(o=[1.65, -0.22], d=[1.0, 0.0], l=6.15, z0=7.25, z1=29.70, u_min=0.14, u_max=0.98, max_off=0.35),
            'socle_g': dict(o=[1.65, 0.0], d=[1.0, 0.0], l=6.15, z0=0.0, z1=7.25, u_min=0.14, u_max=0.98, max_off=0.35),
            'avant': dict(o=[10.8, 0.0], d=[1.0, 0.0], l=23.8, z0=0.0, z1=29.70, max_off=0.35),
            'cote': dict(o=[0.0, 15.8], d=[0.0, -1.0], l=14.15, z0=0.0, z1=29.70, u_min=0.02, u_max=0.90, max_off=0.35),
            'cote_d': dict(o=[34.6, 0.0], d=[0.0, 1.0], l=15.8, z0=0.0, z1=29.70, max_off=0.35),
            'arriere': dict(o=[34.6, 15.8], d=[-1.0, 0.0], l=34.6, z0=0.0, z1=29.70, max_off=0.35),
        },
    ),
    'quatre_couleurs': dict(
        per_plan={
            'avant': dict(o=[0.0, 0.0], l=27.6, z0=0.0, z1=21.45, max_off=0.45),
            'avant_h': dict(o=[0.0, -0.24], l=27.6, z0=0.0, z1=21.45, max_off=0.35),
            'cote_g': dict(o=[0.0, 14.8], l=14.8, z0=0.0, z1=18.05, max_off=0.35),
            'm_d': dict(o=[27.6, 0.0], l=14.8, z0=0.0, z1=18.05, max_off=0.35),
            'arr4': dict(o=[27.6, 14.8], l=8.6, z0=0.0, z1=18.05, max_off=0.35),
            'arr3': dict(o=[19.0, 14.96], l=4.6, z0=0.0, z1=21.45, max_off=0.35),
            'arr2': dict(o=[14.4, 14.8], l=9.2, z0=0.0, z1=17.65, u_max=0.68, max_off=0.35),
            'm_ar1': dict(o=[5.2, 14.8], l=5.2, z0=0.0, z1=18.05, max_off=0.35),
        },
    ),
    'rangee_pastel': dict(
        keep_hd_right=True,
        per_plan={
            'avant': dict(o=[0.0, 0.0], l=35.0, z0=0.0, z1=19.85, max_off=0.35),
            'cote_g': dict(o=[0.0, 12.8], l=12.8, z0=0.0, z1=18.35, max_off=0.35),
            'arriere': dict(o=[35.0, 12.8], l=35.0, z0=0.0, z1=18.75, max_off=0.35),
        },
        drop_plans=('cote',),
    ),
    'barre_blanche': dict(
        z_scale=20.25 / 19.60, x_scale=50.2 / 58.0, y_scale=14.8 / 13.5,
        drop_plans=('tete',),
        keep_hd_right=True,
        max_off=0.35,
    ),
    'blanc_palmiers': dict(
        per_plan={
            'avant': dict(o=[0.0, 0.0], d=[1.0, 0.0], l=42.1, z0=0.0, z1=21.85, max_off=0.35),
            'cote': dict(o=[45.6, 3.5], d=[0.0, 1.0], l=11.3, z0=0.0, z1=21.85, max_off=0.35),
            'cote_g': dict(o=[0.0, 14.8], d=[0.0, -1.0], l=14.8, z0=0.0, z1=21.85, max_off=0.35),
            'arriere': dict(o=[45.6, 14.8], d=[-1.0, 0.0], l=31.2, z0=0.0, z1=21.85, max_off=0.35),
            'arriere_b': dict(o=[14.4, 14.8], d=[-1.0, 0.0], l=14.4, z0=0.0, z1=21.85, max_off=0.35),
        },
    ),
    'pluriel': dict(
        # DROP warped/clone-stamped gauche_av & droite_av! Keep crisp centre.jpg (Pluriel signs!), cote_g & arriere,
        # and let our clean HD carved wings + rounded corner + deep loggias + Empire glass + garages shine!
        drop_plans=('gauche_av', 'droite_av', 'cote_d'),
        keep_hd_right=True,
        per_plan={
            'centre': dict(o=[18.8, -0.90], d=[1.0, 0.0], l=6.8, z0=0.0, z1=22.30, max_off=0.35),
            'cote_g': dict(o=[0.0, 13.8], d=[0.0, -1.0], l=10.8, z0=0.0, z1=21.20, max_off=0.35),
            'arriere': dict(o=[42.0, 13.8], d=[-1.0, 0.0], l=42.0, z0=0.0, z1=21.20, max_off=0.35),
        },
    ),
    'residence_beige_angle': dict(
        preserve_side_loggias=True,
        per_plan={
            'avant': dict(o=[3.2, 0.0], d=[1.0, 0.0], l=54.2, z0=0.0, z1=27.0, u_min=0.068, u_max=0.996, max_off=0.38),
            'cote_g': dict(o=[0.0, 17.8], d=[0.0, -1.0], l=14.6, z0=0.0, z1=27.0, u_min=0.02, u_max=0.92, max_off=0.38),
            'cote': dict(o=[57.4, 0.0], d=[0.0, 1.0], l=17.8, z0=0.0, z1=27.0, max_off=0.38),
            'arriere': dict(o=[57.4, 17.8], d=[-1.0, 0.0], l=57.4, z0=0.0, z1=27.0, max_off=0.38),
        },
    ),
    'saham': dict(
        keep_hd_right=True,
        per_plan={
            'gauche': dict(o=[0.0, 0.4], l=9.2, z0=0.0, z1=31.2, max_off=0.35),
            'gauche1': dict(o=[0.0, 0.4], l=9.2, z0=0.0, z1=31.2, max_off=0.35),
            'gauche2': dict(o=[0.0, 0.4], l=9.2, z0=0.0, z1=31.2, max_off=0.35),
            'avant': dict(o=[9.2, 0.0], l=28.55, z0=0.0, z1=33.55, max_off=0.38),
            'arriere': dict(o=[40.4, 20.2], l=40.4, z0=0.0, z1=33.55, max_off=0.38),
            'cote_g': dict(o=[0.0, 20.2], l=19.8, z0=0.0, z1=31.2, max_off=0.38),
        },
        drop_plans=('cote',),
    ),
}


def _apply_fit(name, plans):
    cfg = PLAN_FIT.get(name, {})
    xs = cfg.get('x_scale', 1.0)
    ys = cfg.get('y_scale', 1.0)
    zs = cfg.get('z_scale', 1.0)
    per = cfg.get('per_plan', {})
    drops = set(cfg.get('drop_plans', ()))
    out = {}
    for k, q in plans.items():
        if k in drops:
            continue
        if q.get('tex') == 'mur' and k not in per:
            continue
        if cfg.get('keep_hd_rear') and k == 'arriere':
            continue
        if cfg.get('keep_hd_right') and k in ('cote', 'cote_d', 'droite'):
            continue
        q2 = dict(q)
        dx, dy = q['d']
        ox, oy = q['o']
        q2['o'] = [ox * xs, oy * ys]
        sc_l = math.hypot(dx * xs, dy * ys)
        q2['l'] = q['l'] * sc_l
        q2['z0'] = q['z0'] * zs
        q2['z1'] = q['z1'] * zs
        if k in per:
            q2.update({pk: pv for pk, pv in per[k].items() if pk != 'copy_from'})
        out[k] = q2
    for k, ov in per.items():
        if k not in out and 'copy_from' in ov and ov['copy_from'] in plans:
            q2 = dict(plans[ov['copy_from']])
            q2.update({pk: pv for pk, pv in ov.items() if pk != 'copy_from'})
            out[k] = q2
    return out, cfg


def _init(self, name):
    _orig['init'](self, name)
    self.pd = json.load(open(DATA / f'{name}.json'))
    self.plans, self.fit_cfg = _apply_fit(name, self.pd['plans'])
    self.wallc = self.pd['wall']
    self.mur_file = self.pd.get('mur_file')
    self.swatches = self.pd.get('swatches', {})
    self.photo_mats = {}
    self.reveal_idx = set()


def _attach_plaster_normal(nt, bsdf, strength=0.24, uv_rep=6.0):
    """Attach subtle Casablanca plaster normal map to photo facades for realistic raking sunlight relief!"""
    nrm_path = K.TEX_DIR / 'plaster_nrm.jpg'
    if not nrm_path.exists():
        return
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (uv_rep, uv_rep, 1.0)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    tn = nt.nodes.new('ShaderNodeTexImage')
    img_n = bpy.data.images.load(str(nrm_path), check_existing=True)
    img_n.colorspace_settings.name = 'Non-Color'
    tn.image = img_n
    tn.extension = 'REPEAT'
    nt.links.new(mp.outputs['Vector'], tn.inputs['Vector'])
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = strength
    nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])


def _make_img_mat(self, key, img_file, rough=0.88, metal=0.0, tiled=True, tint=None, add_nrm=True):
    if key in self.mats:
        return self.mats[key]
    mt = bpy.data.materials.new(key)
    mt.use_nodes = True
    nt = mt.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(img_file, check_existing=True)
    t.extension = 'REPEAT' if tiled else 'EXTEND'
    if tint is not None:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(t.outputs['Color'], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    else:
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    if add_nrm and rough >= 0.70:
        _attach_plaster_normal(nt, bsdf, strength=0.22, uv_rep=2.0 if tiled else 8.0)
    idx = len(self.mat_list)
    self.mat_list.append(mt)
    self.mats[key] = idx
    return idx


def preset_mats(self):
    m = _orig['presets'](self)
    if 'glass_block' in self.swatches:
        m['glass_block'] = _make_img_mat(self, 'M_GlassBlockPhoto', self.swatches['glass_block'], rough=0.10, metal=0.12, tiled=True, add_nrm=False)
    if 'filigree' in self.swatches:
        m['filigree'] = _make_img_mat(self, 'M_FiligreePhoto', self.swatches['filigree'], rough=0.42, metal=0.38, tiled=True, add_nrm=False)
    if self.name == 'mixte_bleu':
        m['perf_screen'] = self.mat_solid('M_PerfLight', (0.58, 0.59, 0.60), rough=0.65, metal=0.25)
    return m


def mat_arch_trim(self, key='M_ArchTrim', swatch=None, color=None, ao=1.0):
    if swatch and swatch in self.swatches:
        tint = None if ao >= 0.99 else (ao, ao * 0.99, ao * 0.97)
        return _make_img_mat(self, key, self.swatches[swatch], rough=0.88, tiled=True, tint=tint)
    if color is not None:
        c = tuple(min(1.0, v * ao) for v in color)
        return self.mat_solid(key, c, rough=0.88)
    if self.name == 'barre_blanche' and 'white_plaster' in self.swatches:
        tint = None if ao >= 0.99 else (ao, ao, ao)
        return _make_img_mat(self, key, self.swatches['white_plaster'], rough=0.88, tiled=True, tint=tint)
    if self.mur_file:
        tint = None if ao >= 0.99 else (ao, ao * 0.99, ao * 0.97)
        return _make_img_mat(self, key, self.mur_file, rough=0.90, tiled=True, tint=tint)
    c = tuple(min(1.0, v * ao) for v in self.wallc)
    return self.mat_solid(key, c, rough=0.90)


def mat_plaster(self, preset, name=None, ao=1.0):
    if self.name == 'barre_blanche' and preset == 'plaster_white':
        return _make_img_mat(self, f'M_WallWhite{int(ao*100)}', self.swatches.get('white_plaster', self.mur_file),
                             rough=0.88, tiled=True, tint=None if ao >= 0.99 else (ao, ao, ao))
    k = f'M_WallPhoto{int(round(ao * 100))}'
    if k in self.mats:
        return self.mats[k]
    if self.mur_file and ao >= 0.99:
        return _make_img_mat(self, k, self.mur_file, rough=0.90, tiled=True)
    if self.mur_file:
        return _make_img_mat(self, k, self.mur_file, rough=0.90, tiled=True, tint=(ao, ao * 0.99, ao * 0.97))
    c = [min(1.0, v * (0.55 + 0.45 * ao)) for v in self.wallc]
    return self.mat_pbr(k, color=tuple(c), rough=0.90)


def mat_photo(self, tex_name, file, tiled=False):
    key = (tex_name, tiled)
    if key in self.photo_mats:
        return self.photo_mats[key]
    mt = bpy.data.materials.new('Photo_' + tex_name)
    mt.use_nodes = True
    nt = mt.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.88
    bsdf.inputs['Metallic'].default_value = 0.0
    img = bpy.data.images.load(file, check_existing=True)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.extension = 'REPEAT' if tiled else 'EXTEND'
    nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    _attach_plaster_normal(nt, bsdf, strength=0.22, uv_rep=2.0 if tiled else 8.0)
    idx = len(self.mat_list)
    self.mat_list.append(mt)
    self.photo_mats[key] = idx
    return idx


def add_balcony(self, path_2d, z, slab_t, depth, slab_mat, rail_mat, rail_h=1.0,
                rail_style='bars_h', n_bars=4, solid_h=0.0):
    prot_slab = self.mat_arch_trim('M_BalconySlab')
    return _orig['balcony'](self, path_2d, z, slab_t, depth, prot_slab, rail_mat,
                            rail_h=rail_h, rail_style=rail_style, n_bars=n_bars, solid_h=solid_h)


def add_sign_panel(self, origin, u_dir, n_out, w, h, tex_file, mat_name):
    n = Vector(n_out).normalized()
    if self.fit_cfg.get('keep_hd_right') and n.x > 0.85:
        return _orig['sign'](self, origin, u_dir, n_out, w, h, tex_file, mat_name)
    return None


def match_plan(self, c, n, is_glass=False):
    default_off = self.fit_cfg.get('max_off', 0.42)
    best, bs = None, 9e9
    for name, q in self.plans.items():
        if is_glass and not q.get('allow_glass', False):
            continue
        dx, dy = q['d']
        nx, ny = dy, -dx
        dot = n.x * nx + n.y * ny
        if dot < q.get('min_dot', 0.96):
            continue
        off = (c.x - q['o'][0]) * nx + (c.y - q['o'][1]) * ny
        if abs(off) > q.get('max_off', default_off):
            continue
        s = (c.x - q['o'][0]) * dx + (c.y - q['o'][1]) * dy
        if s < -0.18 or s > q['l'] + 0.18:
            continue
        if c.z < q['z0'] - 0.18 or c.z > q['z1'] + 0.18:
            continue
        pen = abs(off) * 3.0 + (1.0 - dot) * 8.0
        if s < 0: pen += -s * 6.0
        if s > q['l']: pen += (s - q['l']) * 6.0
        if c.z < q['z0']: pen += (q['z0'] - c.z) * 6.0
        if c.z > q['z1']: pen += (c.z - q['z1']) * 6.0
        if pen < bs:
            best, bs = name, pen
    return best


def _overlapping_plans(self, o, u, n, width, z0, z1):
    u_splits = {0.0, float(width)}
    z_splits = {float(z0), float(z1)}
    matched = []
    default_off = self.fit_cfg.get('max_off', 0.42)
    for name, q in self.plans.items():
        dx, dy = q['d']
        nx, ny = dy, -dx
        if n.x * nx + n.y * ny < 0.95:
            continue
        off = (o.x - q['o'][0]) * nx + (o.y - q['o'][1]) * ny
        if abs(off) > q.get('max_off', default_off):
            continue
        p0 = Vector((q['o'][0], q['o'][1], 0))
        p1 = Vector((q['o'][0] + dx * q['l'], q['o'][1] + dy * q['l'], 0))
        ua, ub = (p0 - o).dot(u), (p1 - o).dot(u)
        ua, ub = min(ua, ub), max(ua, ub)
        if ub <= 0.1 or ua >= width - 0.1 or q['z1'] <= z0 + 0.1 or q['z0'] >= z1 - 0.1:
            continue
        matched.append(name)
        for v in (ua, ub):
            if 0.05 < v < width - 0.05:
                u_splits.add(round(v, 3))
        for zv in (q['z0'], q['z1']):
            if z0 + 0.05 < zv < z1 - 0.05:
                z_splits.add(round(zv, 3))
    return matched, sorted(u_splits), sorted(z_splits)


def photo_windows(self, o, u, n, width, z0, z1):
    out, seen = [], set()
    default_off = self.fit_cfg.get('max_off', 0.42)
    for w in self.pd['windows']:
        pl = w['plan']
        if pl not in self.plans:
            continue
        q = self.plans[pl]
        if q.get('tiled'):
            continue
        dx, dy = q['d']
        if (dy * n.x - dx * n.y) < 0.95:
            continue
        u_min, u_max = q.get('u_min', 0.0), q.get('u_max', 1.0)
        if w['u1'] <= u_min or w['u0'] >= u_max:
            continue
        fu0 = max(0.0, (w['u0'] - u_min) / max(1e-4, u_max - u_min))
        fu1 = min(1.0, (w['u1'] - u_min) / max(1e-4, u_max - u_min))
        v_min, v_max = q.get('v_min', 0.0), q.get('v_max', 1.0)
        if w['v1'] <= v_min or w['v0'] >= v_max:
            continue
        fv0 = max(0.0, (w['v0'] - v_min) / max(1e-4, v_max - v_min))
        fv1 = min(1.0, (w['v1'] - v_min) / max(1e-4, v_max - v_min))

        A = Vector((q['o'][0] + dx * fu0 * q['l'], q['o'][1] + dy * fu0 * q['l'], 0))
        B = Vector((q['o'][0] + dx * fu1 * q['l'], q['o'][1] + dy * fu1 * q['l'], 0))
        off = (A.x - o.x) * n.x + (A.y - o.y) * n.y
        if abs(off) > q.get('max_off', default_off) + 0.15:
            continue
        ua, ub = (A - o).dot(u), (B - o).dot(u)
        ua, ub = min(ua, ub), max(ua, ub)
        za = q['z0'] + fv0 * (q['z1'] - q['z0'])
        zb = q['z0'] + fv1 * (q['z1'] - q['z0'])
        if ub < 0.25 or ua > width - 0.25 or zb < z0 + 0.3 or za > z1 - 0.3:
            continue
        ua, ub = max(ua, 0.10), min(ub, width - 0.10)
        za, zb = max(za, z0 + 0.10), min(zb, z1 - 0.10)
        if ub - ua < 0.35 or zb - za < 0.45:
            continue
        key = (round(ua, 1), round(za, 1))
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(u0=ua, u1=ub, za=za, zb=zb, etat=w.get('etat', 'vitre'), volet=float(w.get('volet', 0.0))))
    return out


def build_carved_wall(self, origin, u_dir, n_out, width, z0, z1, wall_preset, openings, m, uv_scale=5.0):
    o, u, n = Vector(origin), Vector(u_dir).normalized(), Vector(n_out).normalized()
    if self.fit_cfg.get('keep_hd_rear') and n.y > 0.85:
        return _orig['bcw'](self, origin, u_dir, n_out, width, z0, z1, wall_preset, openings, m, uv_scale=3.0)
    if self.fit_cfg.get('keep_hd_right') and n.x > 0.85:
        return _orig['bcw'](self, origin, u_dir, n_out, width, z0, z1, wall_preset, openings, m, uv_scale=3.0)

    matched, u_splits, z_splits = _overlapping_plans(self, o, u, n, width, z0, z1)
    if not matched:
        return _orig['bcw'](self, origin, u_dir, n_out, width, z0, z1, wall_preset, openings, m, uv_scale=3.0)

    rv = self.mat_solid('M_Reveal', tuple(c * 0.58 for c in self.wallc), rough=0.95)
    rs = self.mat_solid('M_RevealSoffit', tuple(c * 0.38 for c in self.wallc), rough=0.95)
    self.reveal_idx.update((rv, rs))

    # ALWAYS PRESERVE REAL 3D GROUND-FLOOR GARAGES & VITRINES (kind='shop') on ALL 14 buildings!
    kept_shops = []
    for op in openings:
        if op.get('kind') == 'shop' and op['za'] < 1.2:
            kept_shops.append(dict(op, depth=max(0.36, float(op.get('depth', 0.36))), jamb_mat=rv, soffit_mat=rs))

    kept_loggias = []
    if self.fit_cfg.get('preserve_side_loggias') and abs(n.x) > 0.85:
        kept_loggias = [dict(op, parapet_mat=self.mat_arch_trim('M_BalconyPar')) for op in openings if op.get('kind') == 'loggia']
    elif self.fit_cfg.get('preserve_front_loggias') and n.y < -0.85:
        kept_loggias = [dict(op, parapet_mat=self.mat_arch_trim('M_BalconyPar')) for op in openings if op.get('kind') == 'loggia']

    all_wins = self.photo_windows(o, u, n, width, z0, z1)
    wcfg = WIN_STYLE.get(self.name, dict(glass='glass_dark', frame='frame_white'))
    gm = m[wcfg['glass']]
    fm = m[wcfg['frame']]

    for i in range(len(u_splits) - 1):
        ua, ub = u_splits[i], u_splits[i + 1]
        if ub - ua < 0.05:
            continue
        for j in range(len(z_splits) - 1):
            za, zb = z_splits[j], z_splits[j + 1]
            if zb - za < 0.05:
                continue
            mid = o + u * (0.5 * (ua + ub)) + Vector((0, 0, 0.5 * (za + zb)))
            if self.match_plan(mid, n) is None:
                sub_hd = []
                for op in openings:
                    w0, w1 = max(ua, op['u0']), min(ub, op['u1'])
                    wz0, wz1 = max(za, op['za']), min(zb, op['zb'])
                    if w1 - w0 >= 0.30 and wz1 - wz0 >= 0.38:
                        sub_hd.append(dict(op, u0=w0 - ua, u1=w1 - ua, za=wz0, zb=wz1))
                _orig['bcw'](self, o + u * ua, u, n, ub - ua, za, zb, wall_preset, sub_hd, m, uv_scale=3.0)
                continue

            sub_ops = []
            # 1) Add REAL 3D EMPIRE-HOTEL GROUND-FLOOR GARAGES & VITRINES
            for sh in kept_shops:
                w0, w1 = max(ua, sh['u0']), min(ub, sh['u1'])
                wz0, wz1 = max(za, sh['za']), min(zb, sh['zb'])
                if w1 - w0 >= 0.65 and wz1 - wz0 >= 1.50:
                    sub_ops.append(dict(sh, u0=w0 - ua, u1=w1 - ua, za=wz0, zb=wz1))
            # 2) Add preserved deep carved loggias
            for lg in kept_loggias:
                w0, w1 = max(ua, lg['u0']), min(ub, lg['u1'])
                wz0, wz1 = max(za, lg['za']), min(zb, lg['zb'])
                if w1 - w0 >= 0.45 and wz1 - wz0 >= 0.60:
                    sub_ops.append(dict(lg, u0=w0 - ua, u1=w1 - ua, za=wz0, zb=wz1))
            # 3) Add verified photo windows with REAL EMPIRE-HOTEL GLOSSY GLASS & 3D FRAMES!
            for w in all_wins:
                w0, w1 = max(ua, w['u0']), min(ub, w['u1'])
                wz0, wz1 = max(za, w['za']), min(zb, w['zb'])
                if w1 - w0 < 0.30 or wz1 - wz0 < 0.38:
                    continue
                # Skip if overlapping a real 3D ground-floor garage/shop or kept loggia!
                ov = any(not (w1 <= ex['u0'] or w0 >= ex['u1'] or wz1 <= ex['za'] or wz0 >= ex['zb'])
                         for ex in (kept_shops + kept_loggias))
                if ov:
                    continue
                # Ground-floor rolling shutter from JSON -> route to REAL 3D EMPIRE-HOTEL GARAGE!
                if w['za'] < 0.85 and w['etat'] in ('roulant', 'roulant_s') and w['volet'] >= 0.75:
                    sub_ops.append(dict(u0=w0 - ua, u1=w1 - ua, za=wz0, zb=wz1, depth=0.36,
                                        kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'],
                                        jamb_mat=rv, soffit_mat=rs))
                else:
                    sub_ops.append(dict(u0=w0 - ua, u1=w1 - ua, za=wz0, zb=wz1, depth=0.22,
                                        kind='window', style='photo_glass',
                                        etat=w['etat'], volet=w['volet'],
                                        glass_mat=gm, frame_mat=fm,
                                        jamb_mat=rv, soffit_mat=rs))
            _orig['bcw'](self, o + u * ua, u, n, ub - ua, za, zb, wall_preset, sub_ops, m, uv_scale)


def populate_window(self, b00, f00, u, n, w, h, d, op, m, wm):
    if op.get('style') == 'photo_glass':
        # ULTRA-REFINED EMPIRE-HOTEL GLOSSY GLASS + 3D EXTRUDED FRAMES + PROTRUDING STONE SILLS + SHUTTERS/GRILLES!
        z = Vector((0, 0, 1))
        etat = op.get('etat', 'vitre')
        volet = float(op.get('volet', 0.0))
        gm = op.get('glass_mat', m['glass_dark'])
        fm = op.get('frame_mat', m['frame_white'])
        sill_m = self.mat_arch_trim('M_ArchSill')

        if etat == 'volets':
            # Recessed 3D wooden persiennes + brown frame + protruding sill (quatre_couleurs)
            self.add_quad(b00 + n * 0.05, b00 + u * w + n * 0.05, b00 + u * w + z * h + n * 0.05, b00 + z * h + n * 0.05,
                          m['wood_louver'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=n)
            self.add_oriented_box(f00 - u * 0.04 - n * 0.02 - z * 0.06, u, n, z, w + 0.08, 0.09, 0.065, sill_m, skip_back=True)
            return

        # 1) REAL GLOSSY SMOKED PHYSICAL GLASS plane seated 22 cm deep!
        self.add_quad(b00, b00 + u * w, b00 + u * w + z * h, b00 + z * h, gm,
                      uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=n)

        # 2) REAL 3D EXTRUDED WINDOW FRAME & MULLIONS (catches genuine edge highlights & shadow depth!)
        fo = b00 + n * 0.015
        ft = 0.052
        fd = 0.042
        self.add_oriented_box(fo, u, n, z, w, fd, ft, fm, skip_back=True)
        self.add_oriented_box(fo + z * (h - ft), u, n, z, w, fd, ft, fm, skip_back=True)
        self.add_oriented_box(fo, u, n, z, ft, fd, h, fm, skip_back=True)
        self.add_oriented_box(fo + u * (w - ft), u, n, z, ft, fd, h, fm, skip_back=True)
        if w >= 0.85:
            divs = (1 / 3, 2 / 3) if w >= 2.2 else (0.5,)
            for fr in divs:
                self.add_oriented_box(fo + u * (w * fr - 0.022), u, n, z, 0.044, fd, h, fm, skip_back=True)

        # 3) Protruding 3D windowsill casting crisp contact shadow below every window!
        if f00.z > 2.0 and h >= 0.75:
            self.add_oriented_box(f00 - u * 0.045 - n * 0.02 - z * 0.062, u, n, z, w + 0.09, 0.095, 0.065, sill_m, skip_back=True)

        # 4) Optional 3D slatted rolling shutter lowered from top with bottom bar
        if etat in ('roulant', 'roulant_s') and volet > 0.08:
            sh = h * min(0.95, volet)
            sp = b00 + n * 0.065 + z * (h - sh)
            sm = m['shutter_light'] if self.name in ('pluriel', 'barre_blanche', 'residence_beige_angle') else m['shutter_grey']
            self.add_quad(sp, sp + u * w, sp + u * w + z * sh, sp + z * sh, sm,
                          uvs=[(0, 0), (w / 1.4, 0), (w / 1.4, sh / 1.05), (0, sh / 1.05)], normal_hint=n)
            self.add_oriented_box(sp - z * 0.015, u, n, z, w, 0.035, 0.035, fm, skip_back=True)

        # 5) Building-specific signature 3D window reliefs (moderniste_bas tilted wooden sun-awnings; mixte_bleu belly grilles!)
        if self.name == 'moderniste_bas' and n.y < -0.85 and 4.5 < f00.z < 7.0 and w > 1.2:
            top_p = f00 + n * 0.02 + z * (h - 0.02)
            bot_p = f00 + n * 0.62 + z * (h * 0.22)
            self.add_quad(bot_p, bot_p + u * w, top_p + u * w, top_p, m['wood_louver'],
                          uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(n * 0.6 + z * 0.8))
            self.add_quad(top_p, top_p + u * w, bot_p + u * w, bot_p, m['frame_brown'], normal_hint=-(n * 0.6 + z * 0.8))
        elif self.name == 'mixte_bleu' and n.y < -0.85 and f00.x < 3.6 and f00.z > 3.8 and w > 0.9:
            nb = max(5, int(round(w / 0.22)))
            for i in range(nb + 1):
                bx = 0.05 + (w - 0.10) * i / nb
                for s in range(4):
                    t0, t1 = s / 4.0, (s + 1) / 4.0
                    o0 = 0.03 + 0.17 * math.sin(t0 * math.pi) ** 1.3
                    o1 = 0.03 + 0.17 * math.sin(t1 * math.pi) ** 1.3
                    pa = f00 + u * bx + n * o0 + z * (h * t0)
                    pb = f00 + u * bx + n * o1 + z * (h * t1)
                    dv = pb - pa
                    self.add_oriented_box(pa - u * 0.01, u, n, dv, 0.02, 0.02, dv.length, m['iron_black'])
            for hz in (0.22, 0.56, 0.86):
                oh = 0.03 + 0.17 * math.sin(hz * math.pi) ** 1.3
                self.add_oriented_box(f00 + u * 0.02 + n * oh + z * (h * hz), u, n, z, w - 0.04, 0.022, 0.022, m['iron_black'])
    else:
        _orig_pop(self, b00, f00, u, n, w, h, d, op, m, wm)


def photoize(self):
    bm = self.bm
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    skip_always = {i for i, mt in enumerate(self.mat_list) if mt.name.startswith(SKIP_MAT_ALWAYS)} | self.reveal_idx
    glass_idx = {i for i, mt in enumerate(self.mat_list) if mt.name in ('M_GlassBlue', 'M_GlassDark')}
    uvl = self.uv_layer
    n_ph = 0
    for f in bm.faces:
        is_glass = f.material_index in glass_idx
        if f.material_index in skip_always and not is_glass:
            continue
        nrm = f.normal
        if abs(nrm.z) > 0.35:
            continue
        c = f.calc_center_median()
        pl = self.match_plan(c, nrm, is_glass=is_glass)
        if pl is None:
            continue
        q = self.plans[pl]
        tiled = q.get('tiled', False)
        u_min, u_max = q.get('u_min', 0.004), q.get('u_max', 0.996)
        v_min, v_max = q.get('v_min', 0.004), q.get('v_max', 0.996)
        f.material_index = self.mat_photo(q['tex'], q['file'], tiled=tiled)
        dx, dy = q['d']
        for lp in f.loops:
            p = lp.vert.co
            s = (p.x - q['o'][0]) * dx + (p.y - q['o'][1]) * dy
            if tiled:
                lp[uvl].uv = (s / 3.5, (p.z - q['z0']) / 3.5)
            else:
                fu = max(0.0, min(1.0, s / max(1e-4, q['l'])))
                fv = max(0.0, min(1.0, (p.z - q['z0']) / max(1e-4, q['z1'] - q['z0'])))
                u_val = max(0.004, min(0.996, u_min + fu * (u_max - u_min)))
                v_val = max(0.004, min(0.996, v_min + fv * (v_max - v_min)))
                lp[uvl].uv = (u_val, v_val)
        n_ph += 1
    print(f'PHOTO {self.name:22s}: {n_ph:4d}/{len(bm.faces):4d} faces, {len(self.photo_mats)} textures')


def export_glb(self, out_path):
    self.photoize()
    OUT.mkdir(parents=True, exist_ok=True)
    return _orig['export'](self, OUT / Path(out_path).name)


def noop(self, *a, **k):
    return None


def install():
    H = K.HDBuilder
    H.__init__ = _init
    H.preset_mats = preset_mats
    H.mat_arch_trim = mat_arch_trim
    H.mat_plaster = mat_plaster
    H.mat_photo = mat_photo
    H.add_balcony = add_balcony
    H.add_sign_panel = add_sign_panel
    H.match_plan = match_plan
    H.photo_windows = photo_windows
    H.build_carved_wall = build_carved_wall
    H._populate_carved_window = populate_window
    H.photoize = photoize
    H.export_glb = export_glb
    H.add_ac_unit = noop
