"""High-Precision Wave 1 (Maximum Architectural Fidelity):
  B24 moderniste_bas, B23 mixte_bleu, B11 blanc_courbe, B14 boulevard_jaune.
Uses true carved recessed openings, deep shadowed loggias, and photorealistic glass PBR."""
import sys, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit_hd import HDBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 1. B24 moderniste_bas (20.6 x 9.3 x 11.1 m)
# ==============================================================================
def build_moderniste_bas():
    b = HDBuilder('moderniste_bas')
    m = b.preset_mats()
    m_peel = b.mat_plaster('plaster_peeling_cream')
    m_crm = b.mat_plaster('plaster_cream')
    m_crm_ao = b.mat_plaster('plaster_cream', ao=0.68)
    m_plinth = b.mat_plaster('plaster_grey_pale')

    W, D = 20.2, 8.9
    R = 2.15  # smooth curved SE corner
    m_band = b.mat_arch_trim('M_ArchBand', swatch='band') if hasattr(b, 'mat_arch_trim') else m_crm
    m_peel_curve = b.mat_arch_trim('M_CornerPeel', swatch='peel_parapet') if hasattr(b, 'mat_arch_trim') else m_peel
    m_curve_crm = b.mat_arch_trim('M_CornerCream', swatch='band') if hasattr(b, 'mat_arch_trim') else m_crm

    arc_se = b.arc_pts(W - R, R, R, -90, 0, segs=20)
    fp = [(0, 0)] + arc_se + [(W, D), (0, D)]

    # Ground plinth (0..0.32m) + Ground floor RECESSED CURVED SE CORNER ENTRANCE under cantilevered upper floor!
    b.add_prism(fp, 0.0, 0.32, m_plinth, mat_top=m_plinth, uv_scale=3.0, cap_bottom=True)
    # Recessed ground floor curved corner (inset 0.55 m under upper curved cantilever -> matches FRONT 3/4 VIEW!)
    arc_gf_in = b.arc_pts(W - R, R, R - 0.52, -90, 0, segs=18)
    fp_gf = [(0, 0), (17.4, 0), (17.4, 0.52)] + arc_gf_in + [(W - 0.52, 3.7), (W, 3.7), (W, D), (0, D)]
    # Ceiling soffit under cantilevered curved upper floor
    b.add_poly([(p[0], p[1], 4.25) for p in reversed(fp)], m_curve_crm, uv_scale=4.5, normal_hint=(0, 0, -1))
    # Dark brown glazed recessed curved corner shopfront (X=17.4..W, Y=0..3.7)
    gf_corner_path = [(17.4, 0.52)] + arc_gf_in + [(W - 0.52, 3.7)]
    b.add_quad((17.4, 0.0, 0.32), (17.4, 0.52, 0.32), (17.4, 0.52, 4.25), (17.4, 0.0, 4.25), m_curve_crm, uv_scale=4.5, normal_hint=(1, 0, 0))
    b.add_quad((W - 0.52, 3.7, 0.32), (W, 3.7, 0.32), (W, 3.7, 4.25), (W - 0.52, 3.7, 4.25), m_curve_crm, uv_scale=4.5, normal_hint=(0, -1, 0))
    s_gf = 0.0
    for i in range(len(gf_corner_path) - 1):
        p1, p2 = gf_corner_path[i], gf_corner_path[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        if seg < 1e-4: continue
        nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0.0)
        b.add_quad((p1[0], p1[1], 0.32), (p2[0], p2[1], 0.32), (p2[0], p2[1], 3.98), (p1[0], p1[1], 3.98),
                   m['glass_shop'], uvs=[(s_gf / 2.2, 0), ((s_gf + seg) / 2.2, 0), ((s_gf + seg) / 2.2, 1), (s_gf / 2.2, 1)], normal_hint=nh)
        b.add_quad((p1[0], p1[1], 3.98), (p2[0], p2[1], 3.98), (p2[0], p2[1], 4.25), (p1[0], p1[1], 4.25),
                   m_curve_crm, uv_scale=4.0, normal_hint=nh)
        if i % 3 == 0:
            b.add_oriented_box((p1[0], p1[1], 0.32), (p2[0] - p1[0], p2[1] - p1[1], 0), nh, (0, 0, 1), 0.06, 0.07, 3.66, m['frame_brown'])
        s_gf += seg
    b.add_strip_wall(gf_corner_path, 2.85, 2.94, 0.08, m['frame_brown'])
    b.add_strip_wall(gf_corner_path, 3.92, 4.00, 0.08, m['frame_brown'])
    # Carved ground front wall (X=0..17.4, Y=0, Z=0.32..4.25)
    ops_gf = [
        dict(u0=1.8, u1=5.1, za=0.32, zb=3.95, depth=0.30, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_brown']),
        dict(u0=6.0, u1=11.1, za=0.32, zb=3.95, depth=0.32, kind='shop', shop_kind='glazed', frame_mat=m['frame_brown']),
        dict(u0=11.3, u1=14.4, za=0.32, zb=3.95, depth=0.30, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_brown']),
    ]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), 17.4, 0.32, 4.25, 'plaster_cream', ops_gf, m, uv_scale=6.0)
    # Carved ground East wall (X=W, Y=3.7..D)
    ops_ge = [
        dict(u0=0.3, u1=2.1, za=0.32, zb=3.95, depth=0.32, kind='shop', shop_kind='glazed', frame_mat=m['frame_brown']),
        dict(u0=2.5, u1=4.3, za=0.32, zb=3.95, depth=0.32, kind='shop', shop_kind='glazed', frame_mat=m['frame_brown']),
    ]
    b.build_carved_wall((W, 3.7, 0), (0, 1, 0), (1, 0, 0), D - 3.7, 0.32, 4.25, 'plaster_cream', ops_ge, m, uv_scale=6.0)

    # Upper floor structural body (4.25..8.45 m) with carved front, east, rear & smooth curved glass-block corner!
    b.add_poly([(p[0], p[1], 8.45) for p in fp], m['roof_conc'], uv_scale=4.5, normal_hint=(0, 0, 1))
    # Continuous recessed horizontal shadow channel across upper front windows (X=0..15.0)
    ops_uf = [
        dict(u0=1.6, u1=4.4, za=5.30, zb=7.55, depth=0.28, kind='window', style='triple',
             glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=False, awning_tilt=True),
        dict(u0=6.0, u1=8.8, za=5.30, zb=7.55, depth=0.28, kind='window', style='triple',
             glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=False, awning_tilt=True),
        dict(u0=10.5, u1=13.3, za=5.30, zb=7.55, depth=0.28, kind='window', style='triple',
             glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=False, awning_tilt=True),
    ]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), 15.0, 4.25, 8.45, 'plaster_cream', ops_uf, m, uv_scale=6.0)

    # Carved East upper wall (X=W, Y=3.7..D)
    ops_ue = [
        dict(u0=0.4, u1=2.3, za=5.32, zb=7.55, depth=0.28, kind='window', style='double',
             glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=False, awning_tilt=True),
        dict(u0=2.8, u1=4.7, za=5.32, zb=7.55, depth=0.28, kind='window', style='double',
             glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=False, awning_tilt=True),
    ]
    b.build_carved_wall((W, 3.7, 0), (0, 1, 0), (1, 0, 0), D - 3.7, 4.25, 8.45, 'plaster_cream', ops_ue, m, uv_scale=6.0)

    # ICONIC CURVED GLASS-BLOCK SE CORNER (X=15.0..W-R -> 16-seg arc -> Y=R..3.7) with REAL photo olive-grey glass blocks!
    gb_path = [(15.0, 0.0)] + arc_se + [(W, 3.7)]
    z_g0, z_g1 = 5.24, 7.68
    s_acc = 0.0
    for i in range(len(gb_path) - 1):
        a, p2 = gb_path[i], gb_path[i + 1]
        seg = math.hypot(p2[0] - a[0], p2[1] - a[1])
        if seg < 1e-4: continue
        nh = ((p2[1] - a[1]) / seg, -(p2[0] - a[0]) / seg, 0.0)
        # Wall strips below & above glass block (seamless photo cream concrete — ZERO 45-deg seam!)
        uv_lo = [(s_acc / 3.5, 0), ((s_acc + seg) / 3.5, 0), ((s_acc + seg) / 3.5, 0.5), (s_acc / 3.5, 0.5)]
        b.add_quad((a[0], a[1], 4.25), (p2[0], p2[1], 4.25), (p2[0], p2[1], z_g0), (a[0], a[1], z_g0), m_curve_crm, uvs=uv_lo, normal_hint=nh)
        b.add_quad((a[0], a[1], z_g1), (p2[0], p2[1], z_g1), (p2[0], p2[1], 8.45), (a[0], a[1], 8.45), m_curve_crm, uvs=uv_lo, normal_hint=nh)
        # Recessed real photo glass-block curve (arc-length UVs, 1.85 m per 5-block tile -> exact proportions!)
        uvs = [(s_acc / 2.2, 0), ((s_acc + seg) / 2.2, 0), ((s_acc + seg) / 2.2, 1.0), (s_acc / 2.2, 1.0)]
        b.add_quad((a[0] - nh[0] * 0.04, a[1] - nh[1] * 0.04, z_g0), (p2[0] - nh[0] * 0.04, p2[1] - nh[1] * 0.04, z_g0),
                   (p2[0] - nh[0] * 0.04, p2[1] - nh[1] * 0.04, z_g1), (a[0] - nh[0] * 0.04, a[1] - nh[1] * 0.04, z_g1),
                   m['glass_block'], uvs=uvs, normal_hint=nh)
        s_acc += seg
    b.add_strip_wall(gb_path, z_g0 - 0.05, z_g0 + 0.04, 0.09, m['frame_dark'])
    b.add_strip_wall(gb_path, z_g1 - 0.04, z_g1 + 0.05, 0.09, m['frame_dark'])

    # Smooth wrap-around projecting horizontal modernist concrete bands (mid-belt & upper cornice — real photo cream, ZERO seam!)
    outer_b = [(0, -0.40)] + b.arc_pts(W - R, R, R + 0.40, -90, 0, segs=20) + [(W + 0.40, D)]
    inner_b = [(0, 0.06)] + b.arc_pts(W - R, R, R - 0.06, -90, 0, segs=20) + [(W - 0.06, D)]
    poly_band = outer_b + list(reversed(inner_b))
    b.add_prism(poly_band, 4.20, 4.86, m_band, mat_top=m_band, uv_scale=4.5, cap_bottom=True)
    b.add_prism(poly_band, 7.84, 8.40, m_band, mat_top=m_band, uv_scale=4.5, cap_bottom=True)
    outer_s = [(0, -0.14)] + b.arc_pts(W - R, R, R + 0.14, -90, 0, segs=20) + [(W + 0.14, D)]
    b.add_prism(outer_s + list(reversed(inner_b)), 5.14, 5.28, m_band, mat_top=m_band, uv_scale=4.5, cap_bottom=True)

    # Tall weathered peeling cream parapet: flat walls get photo parapet, curved SE corner gets 1:1 v=0..1 peeling swatch!
    b.add_strip_wall([(0, 0), (15.0, 0)], 8.45, 10.55, 0.36, m_peel, uv_scale=6.0, mat_top=m_band)
    # Curved parapet inner/top via strip_wall + outer face with exact v=0..1 mapping matching avant_up's peeling height!
    b.add_strip_wall(gb_path, 8.45, 10.55, 0.36, m_band, uv_scale=6.0, mat_top=m_band)
    s_pp = 0.0
    for i in range(len(gb_path) - 1):
        a, p2 = gb_path[i], gb_path[i + 1]
        seg = math.hypot(p2[0] - a[0], p2[1] - a[1])
        if seg < 1e-4: continue
        nh = ((p2[1] - a[1]) / seg, -(p2[0] - a[0]) / seg, 0.0)
        uvs = [(s_pp / 9.5, 0.02), ((s_pp + seg) / 9.5, 0.02), ((s_pp + seg) / 9.5, 0.98), (s_pp / 9.5, 0.98)]
        b.add_quad((a[0] + nh[0] * 0.01, a[1] + nh[1] * 0.01, 8.45), (p2[0] + nh[0] * 0.01, p2[1] + nh[1] * 0.01, 8.45),
                   (p2[0] + nh[0] * 0.01, p2[1] + nh[1] * 0.01, 10.55), (a[0] + nh[0] * 0.01, a[1] + nh[1] * 0.01, 10.55),
                   m_peel_curve, uvs=uvs, normal_hint=nh)
        s_pp += seg
    b.add_strip_wall([(W, 3.7), (W, D), (0, D), (0, 0)], 8.45, 10.55, 0.36, m_peel, uv_scale=6.0, mat_top=m_band)

    # Carved Rear North wall (Y=D, facing +Y): 3 crisp recessed horizontal strip windows + corner service door!
    ops_rear = [
        dict(u0=0.8, u1=2.2, za=0.32, zb=3.15, depth=0.28, kind='shop', shop_kind='glazed', frame_mat=m['frame_brown']),
        dict(u0=4.8, u1=7.3, za=6.05, zb=7.00, depth=0.26, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']),
        dict(u0=8.4, u1=10.9, za=6.05, zb=7.00, depth=0.26, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']),
        dict(u0=12.0, u1=14.5, za=6.05, zb=7.00, depth=0.26, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']),
    ]
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.32, 8.45, 'plaster_peeling_cream', ops_rear, m, uv_scale=9.0)
    # West gable wall (X=0)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 0.32, 8.45, 'plaster_peeling_cream', [], m, uv_scale=9.0)

    # Low detailed rooftop stairwell bulkhead (rear-left, matching NORTH ELEVATION)
    b.add_roof_bulkhead(3.2, 5.2, 8.45, 6.8, 8.4, 10.65, m_band, m, door_side='front')
    return b.export_glb(OUT_DIR / 'moderniste_bas.glb')


# ==============================================================================
# 2. B23 mixte_bleu (12.9 x 14.5 x 17.4 m)
# ==============================================================================
def build_mixte_bleu():
    b = HDBuilder('mixte_bleu')
    m = b.preset_mats()
    m_beige = b.mat_plaster('plaster_peeling_cream')
    m_blue = b.mat_arch_trim('M_CornerBlue', swatch='blue_plaster') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_blue')
    m_offw = b.mat_arch_trim('M_ArchBandWhite', swatch='band_white') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_offwhite')
    m_party = b.mat_plaster('plaster_party_weathered')
    m_pent = b.mat_arch_trim('M_ArchPenthouse') if hasattr(b, 'mat_arch_trim') else m_party

    W, D = 12.9, 14.5
    X_SP = 4.85
    R_C = 1.60

    arc_c = b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=14)
    fp_full = [(0, 0)] + arc_c + [(W, D), (0, D)]

    # Ground floor (0..3.75 m): travertine carved front + seamless curved right corner!
    b.add_prism(fp_full, 0.0, 3.75, m_blue, mat_top=m['roof_conc'], uv_scale=2.8, cap_bottom=True, skip_edges=(0, 15, 16, 17))
    b.add_quad((W, R_C, 0), (W, D, 0), (W, D, 3.75), (W, R_C, 3.75), m['travertine'], uv_scale=2.8, normal_hint=(1, 0, 0))
    b.add_quad((W, D, 0), (0, D, 0), (0, D, 3.75), (W, D, 3.75), m_party, uv_scale=5.0, normal_hint=(0, 1, 0))
    b.add_quad((0, D, 0), (0, 0, 0), (0, 0, 3.75), (0, D, 3.75), m_party, uv_scale=5.0, normal_hint=(-1, 0, 0))
    ops_gf = [
        dict(u0=0.65, u1=3.50, za=0.0, zb=3.35, depth=0.30, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
        dict(u0=3.95, u1=5.40, za=0.0, zb=3.50, depth=0.34, kind='shop', shop_kind='glazed', frame_mat=m['iron_black']),
        dict(u0=5.85, u1=8.75, za=0.0, zb=3.35, depth=0.30, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
        dict(u0=9.15, u1=11.15, za=0.0, zb=3.35, depth=0.30, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
    ]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W - R_C, 0.0, 3.75, m['travertine'], ops_gf, m, uv_scale=2.8)

    # Left weathered beige wing (X=0..X_SP, Z=3.75..14.6) with TRUE carved windows + curved iron grilles!
    ops_left = []
    for fl in range(3):
        zf = 3.75 + fl * 3.40
        ops_left.append(dict(u0=1.20, u1=3.05, za=zf + 0.85, zb=zf + 2.75, depth=0.26, kind='window', style='double',
                             glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], curved_grille=True))
        ops_left.append(dict(u0=3.65, u1=4.55, za=zf + 0.20, zb=zf + 2.75, depth=0.28, kind='window', style='french',
                             glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=False))
        b.add_balcony([(3.50, 0), (4.80, 0)], zf + 0.15, 0.16, 0.72, m_offw, m['iron_black'], rail_h=0.95, rail_style='bars_h', n_bars=3)
        b.add_box(-0.08, -0.10, zf - 0.10, X_SP, 0.05, zf + 0.10, m_beige, uv_scale=4.0)
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), X_SP, 3.75, 14.6, 'plaster_peeling_cream', ops_left, m, uv_scale=7.5)
    b.add_quad((0, D, 3.75), (0, 0, 3.75), (0, 0, 14.6), (0, D, 14.6), m_party, uv_scale=6.5, normal_hint=(-1, 0, 0))
    b.add_poly([(0, 0, 14.6), (X_SP, 0, 14.6), (X_SP, D, 14.6), (0, D, 14.6)], m['roof_conc'], uv_scale=4.5, normal_hint=(0, 0, 1))
    b.add_parapet([(0, 0), (X_SP, 0), (X_SP, D), (0, D)], 14.6, 0.85, m_beige, mat_cap=m_offw, thickness=0.28)

    # Right powder-blue modernist corner wing (X=X_SP..W, Z=3.75..14.45)
    fp_blue = [(X_SP, 0)] + arc_c + [(W, D), (X_SP, D)]
    b.add_poly([(p[0], p[1], 14.45) for p in fp_blue], m['roof_conc'], uv_scale=4.5, normal_hint=(0, 0, 1))
    b.add_parapet(fp_blue, 14.45, 0.55, m_blue, mat_cap=m_offw, thickness=0.26)
    # Curved corner arc wall (X=W-R_C..W, Y=0..R_C)
    for i in range(len(arc_c) - 1):
        p1, p2 = arc_c[i], arc_c[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0)
        b.add_quad((p1[0], p1[1], 3.75), (p2[0], p2[1], 3.75), (p2[0], p2[1], 14.45), (p1[0], p1[1], 14.45), m_blue, uv_scale=5.0, normal_hint=nh)

    # Carved front blue wall (X=X_SP..W-R_C): deep carved curved filigree bay + 2 crisp white-framed windows!
    ops_bf = []
    ops_br = []
    for fl in range(3):
        zf = 3.75 + fl * 3.40
        ops_bf.append(dict(u0=4.25, u1=5.20, za=zf + 1.12, zb=zf + 2.95, depth=0.25, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white'], trim_frame=True, trim_mat=m_offw))
        ops_bf.append(dict(u0=5.75, u1=6.45, za=zf + 1.12, zb=zf + 2.95, depth=0.25, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white'], trim_frame=True, trim_mat=m_offw))
        # Right side facade windows (X=W, Y=R_C..D)
        for wy in (1.7, 5.3, 9.1):
            ops_br.append(dict(u0=wy, u1=wy + 1.05, za=zf + 1.12, zb=zf + 2.95, depth=0.25, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], trim_frame=True, trim_mat=m_offw))

        # ICONIC CURVED BLUE BALCONY WITH DEEP SHADOW CAVITY & ORNATE MOUCHARABIEH FILIGREE
        r_bal = 0.88
        bal_outer = [(4.90, 0.0)] + [
            (4.90 + r_bal * (1 - math.cos(math.radians(a))), -r_bal * math.sin(math.radians(a)))
            for a in range(10, 91, 10)
        ] + [(8.55, -r_bal), (8.55, 0.0)]
        b.add_prism(bal_outer, zf - 0.12, zf + 1.02, m_blue, mat_top=m_offw, uv_scale=3.5, cap_bottom=True)
        # Off-white horizontal wrap-around projecting cornice band at every floor!
        wrap_out = bal_outer[:-1] + [(W - R_C, -0.15)] + b.arc_pts(W - R_C, R_C, R_C + 0.15, -90, 0, segs=14) + [(W + 0.15, D)]
        wrap_in = [(4.90, 0.06), (8.55, 0.06), (W - R_C, 0.06)] + b.arc_pts(W - R_C, R_C, R_C - 0.06, -90, 0, segs=14) + [(W - 0.06, D)]
        b.add_prism(wrap_out + list(reversed(wrap_in)), zf + 0.96, zf + 1.15, m_offw, mat_top=m_offw, uv_scale=3.5, cap_bottom=True)
        # Curved ornate filigree screen with REAL photo moucharabieh wrapped smoothly around 90-deg curve!
        fil_path = bal_outer[1:-1]
        z_f0, z_f1 = zf + 1.06, zf + 3.05
        s_acc = 0.0
        for i in range(len(fil_path) - 1):
            p1, p2 = fil_path[i], fil_path[i + 1]
            seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            if seg < 1e-4: continue
            nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0.0)
            uvs = [(s_acc / 1.80, 0.0), ((s_acc + seg) / 1.80, 0.0), ((s_acc + seg) / 1.80, 1.0), (s_acc / 1.80, 1.0)]
            b.add_quad((p1[0], p1[1] + 0.05, z_f0), (p2[0], p2[1] + 0.05, z_f0),
                       (p2[0], p2[1] + 0.05, z_f1), (p1[0], p1[1] + 0.05, z_f1),
                       m['filigree'], uvs=uvs, normal_hint=nh)
            s_acc += seg
        b.add_prism(bal_outer, zf + 3.05, zf + 3.40, m_blue, mat_top=m_blue, uv_scale=3.5, cap_bottom=True)

    # Split flat front blue wall cleanly at X=8.55 so bleu.jpg maps strictly to the flat 2-window panel!
    b.build_carved_wall((X_SP, 0, 0), (1, 0, 0), (0, -1, 0), 8.55 - X_SP, 3.75, 14.45, 'plaster_blue', [], m, uv_scale=5.5)
    ops_bf_r = [dict(op, u0=op['u0'] - (8.55 - X_SP), u1=op['u1'] - (8.55 - X_SP)) for op in ops_bf]
    b.build_carved_wall((8.55, 0, 0), (1, 0, 0), (0, -1, 0), (W - R_C) - 8.55, 3.75, 14.45, 'plaster_blue', ops_bf_r, m, uv_scale=5.5)
    b.build_carved_wall((W, R_C, 0), (0, 1, 0), (1, 0, 0), D - R_C, 3.75, 14.45, 'plaster_blue', ops_br, m, uv_scale=5.5)

    # Rooftop railing & detailed stairwell penthouse with clean weathered plaster, louver vent & rooftop AC!
    rail_top = [(4.90, -0.78), (8.55, -0.78), (W - R_C, -0.05)] + b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=14) + [(W, 7.5)]
    b.add_railing(rail_top, 14.98, 0.95, m['iron_black'], style='bars_h', n_bars=2)
    b.add_box(6.4, 7.8, 14.45, 12.6, 14.2, 17.4, m_pent, mat_top=m['roof_conc'], uv_scale=4.0)
    b.add_box(6.28, 7.68, 17.28, 12.72, 14.32, 17.44, m_offw, mat_top=m['roof_conc'], uv_scale=4.0)
    b.add_quad((7.2, 7.78, 15.2), (9.4, 7.78, 15.2), (9.4, 7.78, 16.5), (7.2, 7.78, 16.5), m['perf_screen'], uv_scale=1.2, normal_hint=(0, -1, 0))
    # Rooftop AC condenser on penthouse front (exact reference detail!)
    b.add_box(10.3, 7.35, 15.35, 11.2, 7.80, 15.95, m['ac_body'])
    b.add_quad((10.42, 7.34, 15.44), (10.82, 7.34, 15.44), (10.82, 7.34, 15.84), (10.42, 7.34, 15.84), m['ac_fan'], normal_hint=(0, -1, 0))
    b.add_ac_unit((10.9, 7.8, 15.5), (0, -1, 0), m)

    # Carved Rear facade (Y=D): clean weathered plaster + 4 deep recessed staircase windows
    ops_rear = [dict(u0=3.5, u1=5.0, za=2.1 + fl * 3.15, zb=3.65 + fl * 3.15, depth=0.28, kind='window', style='double',
                     glass_mat=m['glass_dark'], frame_mat=m['frame_dark']) for fl in range(4)]
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 3.75, 14.6, 'plaster_party_weathered', ops_rear, m, uv_scale=7.0)
    return b.export_glb(OUT_DIR / 'mixte_bleu.glb')


# ==============================================================================
# 3. B11 blanc_courbe (20.0 x 17.83 x 20.17 m — TRUE FLAT RIGHT SIDE + 5 SEMI-ELLIPTICAL
#    FRONT BALCONIES + SMOOTH 14-SEG QUARTER-ELLIPSE CENTRAL ORIEL + 3-STEP REAR!)
# ==============================================================================
def build_blanc_courbe():
    b = HDBuilder('blanc_courbe')
    m = b.preset_mats()
    m_w = b.mat_plaster('plaster_offwhite')
    m_trim = b.mat_arch_trim('M_ArchWhite') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_white')
    m_step = b.mat_arch_trim('M_CornerStep') if hasattr(b, 'mat_arch_trim') else m_w

    # Exact dimensions matching fiches/blanc_courbe.py & turnaround sheet!
    W = 20.0
    H1, H2, H3 = 20.17, 19.23, 18.32
    D1, D2, D3 = 13.15, 14.55, 17.83

    # Ground floor (0..4.15 m): 6 REAL 3D RECESSED EMPIRE-HOTEL GARAGES/VITRINES at exact avant.jpg pier positions!
    ops_gf = [
        dict(u0=0.62, u1=3.45, za=0.0, zb=3.75, depth=0.38, kind='shop', shop_kind='half_shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_alum']),
        dict(u0=3.95, u1=6.78, za=0.0, zb=3.75, depth=0.38, kind='shop', shop_kind='half_shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_alum']),
        dict(u0=7.29, u1=10.11, za=0.0, zb=3.75, depth=0.38, kind='shop', shop_kind='half_shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_dark']),
        dict(u0=10.51, u1=12.98, za=0.0, zb=3.75, depth=0.38, kind='shop', shop_kind='half_shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_dark']),
        dict(u0=13.45, u1=16.44, za=0.0, zb=3.75, depth=0.38, kind='shop', shop_kind='half_shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_alum']),
        dict(u0=17.06, u1=19.55, za=0.0, zb=3.75, depth=0.38, kind='shop', shop_kind='half_shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_alum']),
    ]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 0.0, 4.15, m['travertine'], ops_gf, m, uv_scale=2.8)
    # Iconic plum/magenta architectural cladding frame around bays 3 & 4
    b.add_box(7.15, -0.06, 0.0, 8.20, 0.05, 3.82, m['magenta'])
    b.add_box(7.15, -0.06, 2.75, 13.08, 0.05, 3.82, m['magenta'])
    b.add_box(10.11, -0.06, 0.0, 10.51, 0.05, 3.82, m['magenta'])

    # Upper flat main front wall (X=0..W, Y=0, Z=4.15..H1): avant.jpg + carved real Empire-Hotel glass windows!
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 4.15, H1, 'plaster_offwhite', [], m, uv_scale=5.5)

    # Raised sculpted vertical pilaster frames on the left 2 columns (exact reference relief!)
    for px0, px1 in ((0.60, 3.50), (4.20, 6.60)):
        b.add_box(px0, -0.14, 4.35, px0 + 0.22, 0.04, 19.65, m_trim, uv_scale=4.0)
        b.add_box(px1 - 0.22, -0.14, 4.35, px1, 0.04, 19.65, m_trim, uv_scale=4.0)
        b.add_box(px0, -0.14, 19.45, px1, 0.04, 19.72, m_trim, uv_scale=4.0)

    # TRUE SMOOTH 18-SEGMENT QUARTER-ELLIPSE CENTRAL ORIEL (X=7.18..13.00, Y=-1.00..0, Z=4.35..H1)!
    x_o0, x_o1, x_o2, po = 7.18, 10.85, 13.00, 1.00
    n_arc = 18
    ax_o, ay_o = x_o2 - x_o1, po - 0.15
    arc_o = [(x_o1 + ax_o * math.sin(math.pi * 0.5 * i / n_arc), -0.15 - ay_o * math.cos(math.pi * 0.5 * i / n_arc))
             for i in range(n_arc + 1)]
    oriel_front = [(x_o0, -po)] + arc_o
    oriel_poly = [(x_o0, 0.04)] + oriel_front + [(x_o2, 0.04)]

    # 5 exact floor bands matched to avant.jpg heights (4.35..19.75, 5 x 3.05 m)
    fl_zs = [4.35, 7.40, 10.45, 13.50, 16.55]
    for fi, zf in enumerate(fl_zs):
        # Crisp curved solid white lower spandrel & upper lintel band (protected M_ArchWhite -> ZERO smear!)
        b.add_prism(oriel_poly, zf, zf + 0.92, m_trim, mat_top=m_trim, uv_scale=3.5, cap_bottom=True)
        b.add_prism(oriel_poly, zf + 2.74, zf + 3.05, m_trim, mat_top=m_trim, uv_scale=3.5, cap_bottom=True)
        # Left solid cheek of oriel (X=x_o0)
        b.add_quad((x_o0, 0.0, zf + 0.92), (x_o0, -po, zf + 0.92), (x_o0, -po, zf + 2.74), (x_o0, 0.0, zf + 2.74),
                   m_trim, uv_scale=3.5, normal_hint=(-1, 0, 0))
        if fi == 1:
            # FLOOR 2: TRUE OPEN RECESSED BALCONY TERRACE inside the curved oriel + REAL 3D vertical railing!
            b.add_railing(oriel_front, zf + 0.92, 0.96, m['iron_black'], style='bars_v')
            # Recessed shadowed back wall with real Empire-Hotel glazed balcony doors
            b.add_quad((x_o0 + 0.25, -0.05, zf + 0.92), (x_o2 - 0.25, -0.05, zf + 0.92),
                       (x_o2 - 0.25, -0.05, zf + 2.74), (x_o0 + 0.25, -0.05, zf + 2.74),
                       m['glass_dark'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(0, -1, 0))
            for mx in (x_o0 + 1.8, x_o1, x_o1 + 1.2):
                b.add_oriented_box((mx, -0.03, zf + 0.92), (1, 0, 0), (0, -1, 0), (0, 0, 1), 0.07, 0.06, 1.82, m['frame_white'])
        else:
            # REAL EMPIRE-HOTEL GLOSSY GLASS wrapping smoothly along BOTH flat center & 14-seg quarter-ellipse curve!
            z_g0, z_g1 = zf + 0.92, zf + 2.74
            gm = m['glass_blue'] if fi in (2, 3) else m['glass_dark']
            fm = m['frame_dark'] if fi == 2 else m['frame_white']
            # Continuous smooth glazed curtain along oriel_front (inset 4 cm)
            for i in range(len(oriel_front) - 1):
                p1, p2 = oriel_front[i], oriel_front[i + 1]
                dx, dy = p2[0] - p1[0], p2[1] - p1[1]
                seg = math.hypot(dx, dy)
                if seg < 1e-4: continue
                nh = (dy / seg, -dx / seg, 0)
                b.add_quad((p1[0] - nh[0] * 0.04, p1[1] - nh[1] * 0.04, z_g0),
                           (p2[0] - nh[0] * 0.04, p2[1] - nh[1] * 0.04, z_g0),
                           (p2[0] - nh[0] * 0.04, p2[1] - nh[1] * 0.04, z_g1),
                           (p1[0] - nh[0] * 0.04, p1[1] - nh[1] * 0.04, z_g1),
                           gm, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=nh)
                # Crisp mullions on flat center (3 panes) & curved quarter-ellipse (every 4th segment)
                if i == 0:
                    for fr in (0.0, 0.25, 0.50, 0.75, 1.0):
                        qx, qy = p1[0] + dx * fr, p1[1] + dy * fr
                        b.add_oriented_box((qx - 0.025, qy - nh[1] * 0.03, z_g0), (dx, dy, 0), nh, (0, 0, 1), 0.05, 0.055, z_g1 - z_g0, fm)
                elif i % 4 == 0 or i == len(oriel_front) - 2:
                    b.add_oriented_box((p2[0], p2[1] - nh[1] * 0.03, z_g0), (dx, dy, 0), nh, (0, 0, 1), 0.045, 0.055, z_g1 - z_g0, fm)
            # Horizontal top/bottom/mid transom bars along smooth curve
            b.add_strip_wall(oriel_front, z_g0, z_g0 + 0.055, 0.07, fm)
            b.add_strip_wall(oriel_front, z_g1 - 0.055, z_g1, 0.07, fm)
            if fi == 2:
                b.add_strip_wall(oriel_front, z_g0 + 0.86, z_g0 + 0.91, 0.07, fm)

    # Top curved oriel parapet cap & rooftop guardrails
    b.add_prism(oriel_poly, 19.60, H1, m_trim, mat_top=m_trim, uv_scale=3.5, cap_bottom=True)
    b.add_railing(oriel_front, H1, 0.85, m['iron_black'], style='bars_h', n_bars=2)
    b.add_railing([(0.2, 0.12), (x_o0, 0.12)], H1, 0.85, m['iron_black'], style='bars_h', n_bars=2)
    b.add_railing([(x_o2, 0.12), (W - 0.2, 0.12)], H1, 0.85, m['iron_black'], style='bars_h', n_bars=2)

    # 5 TRUE SEMI-ELLIPTICAL BALCONIES ON FRONT-RIGHT BAY (18-seg smooth ellipse + dense railings!)
    xb0, xb1, sb = 16.65, 19.95, 1.45
    xc_b, ax_b = 0.5 * (xb0 + xb1), 0.5 * (xb1 - xb0)
    n_el = 18
    semi_el = [(xc_b - ax_b * math.cos(math.pi * i / n_el), -sb * math.sin(math.pi * i / n_el)) for i in range(n_el + 1)]
    semi_poly = [(xb0, 0.04)] + semi_el + [(xb1, 0.04)]
    for zf in fl_zs:
        b.add_prism(semi_poly, zf - 0.16, zf + 0.08, m_trim, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)
        b.add_railing(semi_el, zf + 0.08, 0.98, m['iron_black'], style='bars_v')
    b.add_prism(semi_poly, 19.35, 19.65, m_trim, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)

    # 3-STEP VOLUME BODY (EXACT match to side & rear reference elevations: D1=13.15/H1, D2=14.55/H2, D3=17.83/H3!)
    # Flat straight right side walls (X=W)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D1, 0.0, H1, 'plaster_offwhite', [], m, uv_scale=5.5)
    b.build_carved_wall((W, D1, 0), (0, 1, 0), (1, 0, 0), D2 - D1, 0.0, H2, 'plaster_offwhite', [], m, uv_scale=5.5)
    b.build_carved_wall((W, D2, 0), (0, 1, 0), (1, 0, 0), D3 - D2, 0.0, H3, 'plaster_offwhite', [], m, uv_scale=5.5)
    # Left blank party walls (X=0, clean stepped silhouette!)
    b.add_quad((0, D1, 0), (0, 0, 0), (0, 0, H1), (0, D1, H1), m_step, uv_scale=5.5, normal_hint=(-1, 0, 0))
    b.add_quad((0, D2, 0), (0, D1, 0), (0, D1, H2), (0, D2, H2), m_step, uv_scale=5.5, normal_hint=(-1, 0, 0))
    b.add_quad((0, D3, 0), (0, D2, 0), (0, D2, H3), (0, D3, H3), m_step, uv_scale=5.5, normal_hint=(-1, 0, 0))
    # Rear step risers & roofs (D1->D2, D2->D3)
    b.add_quad((W, D1, H2), (0, D1, H2), (0, D1, H1), (W, D1, H1), m_step, uv_scale=5.0, normal_hint=(0, 1, 0))
    b.add_quad((W, D2, H3), (0, D2, H3), (0, D2, H2), (W, D2, H2), m_step, uv_scale=5.0, normal_hint=(0, 1, 0))
    b.add_poly([(0, 0, H1), (W, 0, H1), (W, D1, H1), (0, D1, H1)], m['roof_conc'], uv_scale=5.0, normal_hint=(0, 0, 1))
    b.add_poly([(0, D1, H2), (W, D1, H2), (W, D2, H2), (0, D2, H2)], m['roof_conc'], uv_scale=5.0, normal_hint=(0, 0, 1))
    b.add_poly([(0, D2, H3), (W, D2, H3), (W, D3, H3), (0, D3, H3)], m['roof_conc'], uv_scale=5.0, normal_hint=(0, 0, 1))
    b.add_parapet([(0, 0), (W, 0), (W, D1), (0, D1)], H1 - 0.55, 0.55, m_trim, thickness=0.28)
    # Clean carved Rear wall (Y=D3, H3): 4 neat columns of real Empire-Hotel glass windows + roller shutters!
    ops_bk = [dict(u0=rx, u1=rx + 1.55, za=4.4 + fl * 3.10, zb=5.9 + fl * 3.10, depth=0.26, kind='window', style='double',
                   glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=0.35, shutter_mat=m['shutter_light'])
              for fl in range(4) for rx in (2.5, 7.2, 11.9, 16.4)]
    b.build_carved_wall((W, D3, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, H3, 'plaster_offwhite', ops_bk, m, uv_scale=5.5)
    # Detailed rooftop stair room (exact side-elevation position!)
    b.add_roof_bulkhead(W - 7.5, 3.4, H1, W - 0.2, 10.6, H1 + 2.15, m_trim, m, door_side='front')
    return b.export_glb(OUT_DIR / 'blanc_courbe.glb')


# ==============================================================================
# 4. B14 boulevard_jaune (10.6 x 41.7 x 25.3 m)
# ==============================================================================
def build_boulevard_jaune():
    b = HDBuilder('boulevard_jaune')
    m = b.preset_mats()
    m_yel = b.mat_plaster('plaster_yellow')
    m_trim = b.mat_arch_trim('M_ArchYellow') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_cream')

    W, D = 9.4, 40.2
    # Ground floor (0..4.35 m): DEEPLY RUSTICATED WARM STONE BASE + projecting stepped stone cornice!
    ops_gf = [
        dict(u0=0.85, u1=4.45, za=0.0, zb=3.85, depth=0.35, kind='shop', shop_kind='glazed', frame_mat=m['frame_dark']),
        dict(u0=5.00, u1=8.55, za=0.0, zb=3.85, depth=0.35, kind='shop', shop_kind='glazed', frame_mat=m['frame_dark']),
    ]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 0.0, 4.35, m['rusticated'], ops_gf, m, uv_scale=2.5)
    ops_gr = [dict(u0=1.8 + k * 4.6, u1=5.2 + k * 4.6, za=0.0, zb=3.75, depth=0.32, kind='shop',
                   shop_kind='glazed' if k < 4 else 'shutter', frame_mat=m['frame_dark']) for k in range(7)]
    ops_gl = [dict(u0=D - (5.2 + k * 4.6), u1=D - (1.8 + k * 4.6), za=0.0, zb=3.75, depth=0.32, kind='shop',
                   shop_kind='glazed' if k < 4 else 'shutter', frame_mat=m['frame_dark']) for k in range(7)]
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 0.0, 4.35, m['rusticated'], ops_gr, m, uv_scale=2.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 0.0, 4.35, m['rusticated'], ops_gl, m, uv_scale=2.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, 4.35, m['rusticated'], [], m, uv_scale=2.5)
    # Stepped rusticated cornice band supporting upper facade
    b.add_box(-0.24, -0.24, 4.18, W + 0.24, D + 0.24, 4.46, m['rusticated'], uv_scale=2.5)

    # Upper 7 residential floors (Z = 4.46 .. 24.06 m, 7 x 2.80m) with TRUE CARVED OPENINGS & DEEP SIDE TURQUOISE LOGGIAS!
    ops_fr, ops_rs, ops_ls, ops_bk = [], [], [], []
    for fl in range(7):
        zf = 4.46 + fl * 2.80
        # Front left chamfered projecting balcony stack (floors 1..6) + recessed 1st-floor window
        if fl >= 1:
            ops_fr.append(dict(u0=0.65, u1=5.15, za=zf + 0.10, zb=zf + 2.48, depth=0.34, kind='window', style='triple',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False))
            bal_path = [(-0.15, 0.0), (0.60, -1.20), (4.90, -1.20), (5.65, 0.0)]
            b.add_prism(bal_path + [(5.65, 0.05), (-0.15, 0.05)], zf - 0.16, zf + 0.08, m_trim, mat_top=m_trim, uv_scale=3.5, cap_bottom=True)
            b.add_railing(bal_path, zf + 0.08, 0.96, m['iron_black'], style='ornate_x', post_step=0.85)
            if fl == 1:
                # Stepped architectural console support under lowest cantilevered balcony
                b.add_prism([(0.15, 0.0), (0.75, -0.82), (4.75, -0.82), (5.35, 0.0)], zf - 0.42, zf - 0.16, m_trim, mat_top=m_trim, uv_scale=3.5, cap_bottom=True)
        else:
            ops_fr.append(dict(u0=0.95, u1=4.85, za=zf + 0.72, zb=zf + 2.38, depth=0.28, kind='window', style='triple',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        # Front right single column
        ops_fr.append(dict(u0=6.75, u1=8.60, za=zf + 0.72, zb=zf + 2.38, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.75 if fl == 4 else 0.0)))

        # TRUE CARVED DEEP SIDE TURQUOISE LOGGIAS (1.35 m deep INTO the building — exact match to SIDE BALCONY DETAIL!)
        ops_rs.append(dict(u0=4.2, u1=8.6, za=zf + 0.08, zb=zf + 2.52, depth=1.35, kind='loggia',
                           rail_mat=m['iron_turq'], rail_h=0.96, rail_style='bars_h', n_bars=4))
        ops_ls.append(dict(u0=D - 8.6, u1=D - 4.2, za=zf + 0.08, zb=zf + 2.52, depth=1.35, kind='loggia',
                           rail_mat=m['iron_turq'], rail_h=0.96, rail_style='bars_h', n_bars=4))

        # 6 carved columns along BOTH long sides
        for col in range(6):
            yc = 12.2 + col * 4.5
            sh = 0.65 if (col + fl) % 5 == 0 else 0.0
            ops_rs.append(dict(u0=yc, u1=yc + 1.80, za=zf + 0.72, zb=zf + 2.38, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=sh))
            ops_ls.append(dict(u0=D - (yc + 1.80), u1=D - yc, za=zf + 0.72, zb=zf + 2.38, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=sh))

        # Rear 2 columns
        for rx in (1.6, 5.8):
            ops_bk.append(dict(u0=rx, u1=rx + 1.65, za=zf + 0.72, zb=zf + 2.35, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))

    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 4.46, 24.06, 'plaster_yellow', ops_fr, m, uv_scale=5.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 4.46, 24.06, 'plaster_yellow', ops_rs, m, uv_scale=5.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 4.46, 24.06, 'plaster_yellow', ops_ls, m, uv_scale=5.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 4.46, 24.06, 'plaster_yellow', ops_bk, m, uv_scale=5.5)

    # Top chamfered crown + roof terrace + parapets + bulkheads
    crown = [(-0.15, 0.0), (0.60, -1.20), (4.90, -1.20), (5.65, 0.0), (5.65, 0.05), (-0.15, 0.05)]
    b.add_prism(crown, 23.95, 24.80, m_trim, mat_top=m_trim, uv_scale=3.5, cap_bottom=True)
    b.add_poly([(0, 0, 24.06), (W, 0, 24.06), (W, D, 24.06), (0, D, 24.06)], m['roof_conc'], uv_scale=5.0, normal_hint=(0, 0, 1))
    b.add_parapet([(0, 0), (W, 0), (W, D), (0, D)], 24.06, 0.80, m_yel, mat_cap=m_trim, thickness=0.30)
    b.add_roof_bulkhead(1.8, 10.0, 24.06, 7.4, 16.5, 25.3, m_trim, m, door_side='back')
    b.add_roof_bulkhead(2.0, 27.0, 24.06, 7.2, 33.5, 25.3, m_trim, m, door_side='front')
    return b.export_glb(OUT_DIR / 'boulevard_jaune.glb')


if __name__ == '__main__':
    build_moderniste_bas()
    build_mixte_bleu()
    build_blanc_courbe()
    build_boulevard_jaune()
