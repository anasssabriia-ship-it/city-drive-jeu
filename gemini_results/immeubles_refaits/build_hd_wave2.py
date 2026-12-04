"""High-Precision Wave 2 (Maximum Architectural Fidelity):
  B25 ocre_paraboles, B26 oriels, B08 beige_climatiseurs.
Uses true carved openings, deep shadowed loggias, dark veined marble, 6-pane casements,
slate-blue 3D parabolic dishes, horizontal security grilles, and photorealistic glass PBR."""
import sys, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit_hd import HDBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 5. B25 ocre_paraboles (25.16 x 15.0 x 23.85 m — EXACT 7 FLOORS + 1:1 ALIGNED
#    4 TRAPEZOIDAL BAY-WINDOWS + REAL EMPIRE-HOTEL GLASS + BARRED BASEMENT GARAGES!)
# ==============================================================================
def build_ocre_paraboles():
    b = HDBuilder('ocre_paraboles')
    m = b.preset_mats()
    m_och = b.mat_plaster('plaster_peeling_ochre')
    m_och_trim = b.mat_arch_trim('M_ArchOchre') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_ochre')
    m_plinth = b.mat_plaster('plaster_party_weathered')

    # EXACT 1:1 dimensions with fiches/ocre_paraboles.py & avant.jpg!
    W, D, H, ZB = 25.16, 15.0, 23.85, 1.46
    # Basement plinth (0..1.46 m) with 7 REAL 3D RECESSED BARRED BASEMENT OPENINGS / GARAGE VENTS!
    ops_base = [dict(u0=0.8 + i * 3.45, u1=3.2 + i * 3.45, za=0.18, zb=1.22, depth=0.32, kind='window',
                     style='triple', glass_mat=m['glass_shop'], frame_mat=m['iron_black'], sill=False) for i in range(7)]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 0.0, ZB, 'plaster_party_weathered', ops_base, m, uv_scale=4.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 0.0, ZB, 'plaster_party_weathered', [], m, uv_scale=4.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 0.0, ZB, 'plaster_party_weathered', [], m, uv_scale=4.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, ZB, 'plaster_party_weathered', [], m, uv_scale=4.5)

    # EXACT 7 residential floors (Z = 1.46 .. 23.16 m, 7 x 3.10 m)
    # Flush main front + sides (carved photo windows -> real Empire-Hotel glass!)
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, ZB, H, 'plaster_peeling_ochre', [], m, uv_scale=8.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, ZB, H, 'plaster_peeling_ochre', [], m, uv_scale=8.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, ZB, H, 'plaster_peeling_ochre', [], m, uv_scale=8.5)

    # Clean Rear (Y=D): EXACT 6 columns x 7 floors carved real Empire-Hotel glass windows (matches KEY ELEVATION DIAGRAMS REAR!)
    ops_bk = []
    for fl in range(7):
        zf = ZB + fl * 3.10
        for col in range(6):
            xc = 2.0 + col * 3.95
            ops_bk.append(dict(u0=W - (xc + 1.55), u1=W - xc, za=zf + 0.90, zb=zf + 2.45, depth=0.26, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                               shutter_frac=(0.45 if (col + fl) % 4 == 1 else 0.0), shutter_mat=m['shutter_brown']))
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, ZB, H, 'plaster_peeling_ochre', ops_bk, m, uv_scale=8.5)

    # 4 TRUE TRAPEZOIDAL BAY-WINDOW TOWERS AT EXACT PIXEL-MEASURED X COORDINATES (fiches/ocre_paraboles.py COLS!)
    # (u0, u1, proj, has_left_bevel, has_right_bevel)
    EP = 0.30
    bay_specs = [
        (2.02, 3.62, 0.55, True, True),
        (5.68, 7.93, 0.62, True, True),
        (13.43, 16.24, 0.62, True, True),
        (23.05, 25.16, 0.60, True, False),
    ]
    z_top_bay = 23.16
    for idx, (u0, u1, proj, has_l, has_r) in enumerate(bay_specs):
        x_fl = u0 + (EP if has_l else 0.0)
        x_fr = u1 - (EP if has_r else 0.0)
        fw = x_fr - x_fl
        # Trapezoidal plan outline for floor ledges & roof cap
        trap = [(u0, 0.04), (x_fl, -proj), (x_fr, -proj), (u1, 0.04)]
        # Angled trapezoidal left & right ochre bevel cheeks (clean M_ArchOchre — ZERO double-projected windows!)
        if has_l:
            n_l = Vector((-proj, -EP, 0)).normalized()
            b.add_quad((u0, 0.0, ZB), (x_fl, -proj, ZB), (x_fl, -proj, z_top_bay), (u0, 0.0, z_top_bay), m_och_trim, uv_scale=5.0, normal_hint=n_l)
        if has_r:
            n_r = Vector((proj, -EP, 0)).normalized()
            b.add_quad((x_fr, -proj, ZB), (u1, 0.0, ZB), (u1, 0.0, z_top_bay), (x_fr, -proj, z_top_bay), m_och_trim, uv_scale=5.0, normal_hint=n_r)
        else:
            b.add_quad((u1, -proj, ZB), (u1, 0.0, ZB), (u1, 0.0, z_top_bay), (u1, -proj, z_top_bay), m_och_trim, uv_scale=5.0, normal_hint=(1, 0, 0))
        # Bottom & top trapezoidal caps
        b.add_prism(trap, ZB - 0.08, ZB + 0.14, m_och_trim, mat_top=m_och_trim, uv_scale=4.0, cap_bottom=True)
        b.add_prism(trap, z_top_bay - 0.18, z_top_bay + 0.10, m_och_trim, mat_top=m_och_trim, uv_scale=4.0, cap_bottom=True)

        # Build EXACT 7 floors of carved 6-pane Empire-Hotel glazed bay windows + dense 3D wrought-iron X-railings!
        ops_or = []
        for fl in range(7):
            zf = ZB + fl * 3.10
            b.add_prism(trap, zf - 0.05, zf + 0.14, m_och_trim, mat_top=m_och_trim, uv_scale=4.0, cap_bottom=True)
            rail_pts = []
            if has_l:
                rail_pts.append((u0, -0.02))
            rail_pts.extend([(x_fl, -proj - 0.04), (x_fr, -proj - 0.04)])
            if has_r:
                rail_pts.append((u1, -0.02))
            b.add_railing(rail_pts, zf + 0.14, 0.88, m['iron_black'], style='ornate_x', post_step=0.90)
            ops_or.append(dict(u0=0.06, u1=fw - 0.06, za=zf + 0.14, zb=zf + 1.00, depth=0.34, kind='raw', back_mat=m['shadow_deep']))
            gm = m['glass_blue'] if (fl + idx) % 2 == 0 else m['glass_dark']
            ops_or.append(dict(u0=0.06, u1=fw - 0.06, za=zf + 1.02, zb=zf + 2.82, depth=0.22, kind='window', style='casement_6',
                               glass_mat=gm, frame_mat=m['frame_white'], sill=False))
        b.build_carved_wall((x_fl, -proj, 0), (1, 0, 0), (0, -1, 0), fw, ZB, z_top_bay, m_och_trim, ops_or, m, uv_scale=5.5)

    # Roof terrace + parapet + detailed stairwell bulkhead + 12 REAL 3D SLATE-BLUE PARABOLIC DISHES + 2 TV AERIAL MASTS!
    zt = H - 0.80
    b.add_poly([(0, 0, zt), (W, 0, zt), (W, D, zt), (0, D, zt)], m['roof_conc'], uv_scale=5.0, normal_hint=(0, 0, 1))
    b.add_parapet([(0, 0), (W, 0), (W, D), (0, D)], zt, 0.80, m_och_trim, mat_cap=m_och_trim, thickness=0.30)
    b.add_roof_bulkhead(9.5, 5.5, zt, 14.5, 10.2, zt + 2.1, m_och_trim, m)
    for dx, dy, az in [(1.8, 1.1, -15), (3.8, 1.2, 8), (5.4, 1.1, -20), (8.8, 1.2, 10), (11.2, 1.3, 18), (15.6, 1.1, -10),
                       (17.2, 1.2, 5), (19.5, 1.3, 15), (21.6, 1.2, -12), (23.4, 1.1, -20), (24.2, 1.3, 10), (23.6, 6.2, -15)]:
        b.add_satellite_dish(dx, dy, zt, az, m, radius=0.46, dish_mat=m['dish_slate'])
    # 2 slim rooftop TV aerial masts matching fiches/ocre_paraboles.py
    for ax, ay in ((4.0, 10.0), (14.8, 8.0)):
        b.add_box(ax - 0.03, ay - 0.03, zt, ax + 0.03, ay + 0.03, zt + 3.4, m['iron_black'])
        b.add_box(ax - 0.55, ay - 0.02, zt + 2.85, ax + 0.55, ay + 0.02, zt + 2.90, m['iron_black'])
        b.add_box(ax - 0.38, ay - 0.02, zt + 3.18, ax + 0.38, ay + 0.02, zt + 3.23, m['iron_black'])
    return b.export_glb(OUT_DIR / 'ocre_paraboles.glb')


# ==============================================================================
# 6. B26 oriels (15.5 x 16.1 x 30.1 m)
# ==============================================================================
def build_oriels():
    b = HDBuilder('oriels')
    m = b.preset_mats()
    m_bg = b.mat_plaster('plaster_cream')
    m_tr = b.mat_arch_trim('M_ArchTrim') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_beige')

    W, D = 14.4, 15.2
    # Ground floor (0..4.15 m): RICH DARK VEINED MARBLE CLADDING with deeply carved glazed vitrines!
    ops_gf = [
        dict(u0=0.4, u1=2.9, za=0.0, zb=3.85, depth=0.38, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum']),
        dict(u0=3.3, u1=6.8, za=0.0, zb=3.85, depth=0.38, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum']),
        dict(u0=7.2, u1=10.7, za=0.0, zb=3.85, depth=0.38, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum']),
        dict(u0=11.1, u1=14.0, za=0.0, zb=3.85, depth=0.38, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum']),
    ]
    ops_gr = [
        dict(u0=0.4, u1=3.0, za=0.0, zb=3.85, depth=0.38, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum']),
        dict(u0=3.4, u1=6.0, za=0.0, zb=3.85, depth=0.38, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum']),
    ]
    ops_gb = [
        dict(u0=3.8, u1=5.4, za=0.0, zb=3.10, depth=0.30, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
        dict(u0=7.4, u1=9.2, za=0.0, zb=3.10, depth=0.30, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
    ]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 0.0, 4.15, m['marble_dark'], ops_gf, m, uv_scale=2.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 0.0, 4.15, m['marble_dark'], ops_gr, m, uv_scale=2.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 0.0, 4.15, m['marble_dark'], [], m, uv_scale=2.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, 4.15, m['marble_dark'], ops_gb, m, uv_scale=2.5)

    # Upper 8 floors + penthouse (4.15 .. 29.55 m)
    b.add_poly([(0, 0, 29.55), (W, 0, 29.55), (W, D, 29.55), (0, D, 29.55)], m['roof_conc'], uv_scale=5.0, normal_hint=(0, 0, 1))
    b.add_parapet([(0, 0), (W, 0), (W, D), (0, D)], 29.55, 0.55, m_bg, mat_cap=m_tr, thickness=0.28)

    # Left cascading stepped architectural fins (with real carved windows on EACH stepped outer face!)
    step_fins = [(-0.98, 1.2, 4.4, 28.4), (-0.68, 4.4, 8.2, 27.2), (-0.42, 8.2, 12.2, 26.0)]
    for x_out, y0, y1, z_top in step_fins:
        # Top, bottom, front & back cheeks of stepped fin (protected trim plaster — ZERO ghosted double windows!)
        b.add_box(x_out, y0, 4.15, 0.04, y1, z_top, m_tr, mat_top=m_tr, uv_scale=5.0, skip_left=True)
        ops_fin = []
        n_fl_fin = int((z_top - 4.15) // 2.90)
        for fl in range(n_fl_fin):
            zf = 4.15 + fl * 2.90
            ops_fin.append(dict(u0=0.65, u1=(y1 - y0) - 0.65, za=zf + 0.85, zb=zf + 2.40, depth=0.30,
                                kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        b.build_carved_wall((x_out, y1, 0), (0, -1, 0), (-1, 0, 0), y1 - y0, 4.15, z_top, 'plaster_cream', ops_fin, m, uv_scale=5.5)

    # Central projecting sculpted frame (X=2.0..11.1, forward Y=-0.62) with carved recessed openings!
    ops_cen, ops_side_l, ops_side_r, ops_bk, ops_front_lr = [], [], [], [], []
    # Vertical double pilasters framing the 3 central columns
    for px in (2.0, 4.82, 7.98, 10.65):
        b.add_box(px, -0.82, 4.15, px + 0.44, -0.58, 27.55, m_tr, uv_scale=4.5)
    # Left & right side cheeks of central projecting frame
    b.add_box(2.0, -0.62, 4.15, 2.04, 0.04, 27.35, m_tr, uv_scale=4.5)
    b.add_box(11.06, -0.62, 4.15, 11.10, 0.04, 27.35, m_tr, uv_scale=4.5)
    # Cantilevered horizontal pergola roof canopy + 7 vertical beams (Z=29.55..30.08, overhanging Y=-1.30!)
    b.add_box(1.8, -1.32, 29.68, 11.3, 0.15, 30.02, m_tr, uv_scale=4.0)
    for rx in (2.2, 3.6, 5.0, 6.4, 7.8, 9.2, 10.7):
        b.add_box(rx, -1.18, 28.95, rx + 0.18, 0.05, 29.70, m_tr)

    # Right corner tower framing piers (X=11.35..14.4)
    b.add_box(11.35, -0.58, 4.15, 11.75, 0.04, 29.90, m_tr, uv_scale=4.5)
    b.add_box(14.05, -0.58, 4.15, 14.42, 2.85, 29.90, m_tr, uv_scale=4.5)

    for fl in range(8):
        zf = 4.15 + fl * 2.90
        # 3 sculpted central window bays (alternating projecting geometric box-oriels on upper floors 4..7!)
        for col, (wx, ww) in enumerate([(2.65, 1.98), (5.48, 2.28), (8.62, 1.84)]):
            if fl >= 4 and (fl + col) % 2 == 0:
                b.add_box(wx - 0.12, -1.00, zf + 0.05, wx + ww + 0.12, -0.60, zf + 0.85, m_tr, uv_scale=4.0)
            sh = 0.72 if (fl in (2, 5) and col == 1) else (0.50 if fl == 5 and col == 2 else 0.0)
            gm = m['glass_blue'] if fl == 3 else m['glass_dark']
            ops_cen.append(dict(u0=wx - 2.0, u1=wx - 2.0 + ww, za=zf + 0.84, zb=zf + 2.40, depth=0.30, kind='window',
                                style='double', glass_mat=gm, frame_mat=m['frame_dark'], shutter_frac=sh))

        # Left deep carved narrow balcony stack (X=0.25..1.85) + crisp 3D projecting ledge & black railing!
        ops_front_lr.append(dict(u0=0.25, u1=1.85, za=zf + 0.08, zb=zf + 2.65, depth=1.10, kind='loggia',
                                 rail_mat=m['iron_black'], rail_h=0.92, rail_style='bars_h', n_bars=4))
        b.add_box(0.22, -0.34, zf, 1.88, 0.04, zf + 0.16, m_tr, uv_scale=4.0)
        b.add_railing([(0.26, -0.30), (1.84, -0.30)], zf + 0.16, 0.90, m['iron_black'], style='bars_h', n_bars=4)

        # Right corner tower: alternating deep carved open balconies (fl 0,1,5,6,7) & projecting glass bay windows (fl 2,3,4)!
        if fl in (2, 3, 4):
            b.add_box(11.75, -0.56, zf, 14.08, 0.04, zf + 0.22, m_tr)
            ops_front_lr.append(dict(u0=11.75, u1=14.05, za=zf + 0.22, zb=zf + 2.70, depth=0.35, kind='window', style='triple',
                                     glass_mat=m['glass_blue'], frame_mat=m['frame_white'], sill=False))
            # Projecting glazed bay box out to Y=-0.52
            b.add_quad((11.78, -0.52, zf + 0.22), (14.04, -0.52, zf + 0.22), (14.04, -0.52, zf + 2.68), (11.78, -0.52, zf + 2.68),
                       m['glass_blue'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(0, -1, 0))
            b.add_railing([(11.75, -0.54), (14.05, -0.54)], zf + 0.22, 0.86, m['iron_black'], style='bars_h', n_bars=3)
        else:
            ops_front_lr.append(dict(u0=11.75, u1=14.05, za=zf + 0.10, zb=zf + 2.68, depth=1.25, kind='loggia', proj=0.52,
                                     parapet_mat=m_tr, rail_mat=m['iron_black'], rail_h=0.94, rail_style='bars_h', n_bars=4))
            b.add_box(11.75, -0.54, zf, 14.08, 0.04, zf + 0.18, m_tr, uv_scale=4.0)
            b.add_railing([(11.76, -0.50), (14.04, -0.50)], zf + 0.18, 0.92, m['iron_black'], style='bars_h', n_bars=4)

        # Right side elevation (X=W): 3 deeply carved columns
        for wy in (3.8, 7.6, 11.4):
            ops_side_r.append(dict(u0=wy, u1=wy + 1.65, za=zf + 0.85, zb=zf + 2.38, depth=0.28, kind='window', style='double',
                                   glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        # Left side elevation (X=0): 3 deeply carved columns
        for wy in (2.0, 5.6, 9.4):
            ops_side_l.append(dict(u0=D - (wy + 1.6), u1=D - wy, za=zf + 0.85, zb=zf + 2.38, depth=0.28, kind='window', style='double',
                                   glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        # Clean Rear elevation (Y=D): exact 2 crisp carved columns matching bottom-right Rear reference!
        for rx, rw in ((4.6, 1.75), (7.6, 1.35)):
            ops_bk.append(dict(u0=rx, u1=rx + rw, za=zf + 0.85, zb=zf + 2.38, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_dark'], shutter_frac=(0.60 if fl % 3 == 0 else 0.0)))

    # Penthouse top level behind pergola (fl 8, Z=27.35..29.55): 3 recessed roller-shutter bays
    for wx, ww in [(2.65, 1.98), (5.48, 2.28), (8.62, 1.84)]:
        ops_front_lr.append(dict(u0=wx, u1=wx + ww, za=27.60, zb=29.25, depth=0.35, kind='window', style='double',
                                 glass_mat=m['glass_dark'], frame_mat=m['frame_dark'], shutter_frac=0.82))

    b.build_carved_wall((2.0, -0.62, 0), (1, 0, 0), (0, -1, 0), 9.1, 4.15, 27.35, 'plaster_cream', ops_cen, m, uv_scale=5.5)
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 4.15, 29.55, 'plaster_cream', ops_front_lr, m, uv_scale=5.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 4.15, 29.55, 'plaster_cream', ops_side_r, m, uv_scale=5.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 4.15, 29.55, 'plaster_cream', ops_side_l, m, uv_scale=5.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 4.15, 29.55, 'plaster_cream', ops_bk, m, uv_scale=5.5)
    b.add_roof_bulkhead(4.5, 6.2, 29.55, 9.2, 10.6, 31.30, m_tr, m)
    return b.export_glb(OUT_DIR / 'oriels.glb')


# ==============================================================================
# 7. B08 beige_climatiseurs (34.6 x 16.1 x 31.3 m)
# ==============================================================================
def build_beige_climatiseurs():
    b = HDBuilder('beige_climatiseurs')
    m = b.preset_mats()
    m_bg = b.mat_plaster('plaster_beige')
    m_bg_ao = b.mat_arch_trim('M_CornerSeamAO', ao=0.76) if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_beige', ao=0.62)
    m_tr = b.mat_arch_trim('M_ArchBeige') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_cream')
    m_curve = b.mat_arch_trim('M_CornerBeige') if hasattr(b, 'mat_arch_trim') else m_bg

    W, D = 34.6, 15.8
    R_L = 1.65  # Smooth rounded far-left corner matching VUE TROIS-QUARTS GAUCHE!
    arc_fl_gf = b.arc_pts(R_L, R_L, R_L, 180, 270, segs=16)
    arc_fl_up = b.arc_pts(R_L, R_L - 0.22, R_L, 180, 270, segs=16)

    # Ground floor (0..4.35) + Mezzanine / Entresol (4.35..7.25) with smooth rounded far-left corner!
    ops_gf = []
    for sx in (0.6, 4.1, 7.6, 11.4, 15.0, 18.5, 25.8, 29.6):
        if sx >= R_L:
            ops_gf.append(dict(u0=sx - R_L, u1=sx - R_L + 3.1, za=0.0, zb=3.95, depth=0.34, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']))
    ops_gf.append(dict(u0=22.1 - R_L, u1=25.1 - R_L, za=0.0, zb=3.90, depth=0.45, kind='shop', shop_kind='glazed', frame_mat=m['frame_brown']))
    b.add_box(21.7, -0.30, 3.85, 25.5, 0.04, 4.30, m_tr, uv_scale=3.5)
    b.add_box(21.95, -0.22, 4.30, 25.25, 0.04, 4.44, m_tr, uv_scale=3.5)
    for mx in (4.1, 7.6, 11.4, 15.2, 19.0, 22.8, 26.6, 30.4):
        ops_gf.append(dict(u0=mx - R_L, u1=mx - R_L + 3.1, za=4.70, zb=6.72, depth=0.30, kind='window', style='triple',
                           glass_mat=m['glass_blue'], frame_mat=m['frame_alum'], sill=False))
    ops_gl = []
    for sy in (2.2, 6.6, 10.8):
        ops_gl.append(dict(u0=(D - R_L) - (sy - R_L + 3.4), u1=(D - R_L) - (sy - R_L), za=0.0, zb=3.95, depth=0.32, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']))
        ops_gl.append(dict(u0=(D - R_L) - (sy - R_L + 3.4), u1=(D - R_L) - (sy - R_L), za=4.70, zb=6.72, depth=0.28, kind='window', style='triple',
                           glass_mat=m['glass_blue'], frame_mat=m['frame_alum'], sill=False))
    # Smooth curved ground/mezzanine far-left corner arc wall + CURVED BLUE REFLECTIVE MEZZANINE GLASS!
    s_g = 0.0
    for i in range(len(arc_fl_gf) - 1):
        p1, p2 = arc_fl_gf[i], arc_fl_gf[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0.0)
        b.add_quad((p1[0], p1[1], 0.0), (p2[0], p2[1], 0.0), (p2[0], p2[1], 7.25), (p1[0], p1[1], 7.25), m_curve,
                   uvs=[(s_g / 4.5, 0), ((s_g + seg) / 4.5, 0), ((s_g + seg) / 4.5, 7.25 / 4.5), (s_g / 4.5, 7.25 / 4.5)], normal_hint=nh)
        # Curved blue mezzanine band wrapping around rounded corner (Z=4.72..6.70)
        if 1 <= i <= len(arc_fl_gf) - 3:
            ep = 0.025
            b.add_quad((p1[0] + nh[0] * ep, p1[1] + nh[1] * ep, 4.72), (p2[0] + nh[0] * ep, p2[1] + nh[1] * ep, 4.72),
                       (p2[0] + nh[0] * ep, p2[1] + nh[1] * ep, 6.70), (p1[0] + nh[0] * ep, p1[1] + nh[1] * ep, 6.70),
                       m['glass_blue'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=nh)
            if i in (1, 5, 9, 13):
                tx, ty = (p2[0] - p1[0]) / seg, (p2[1] - p1[1]) / seg
                b.add_oriented_box((p1[0] + nh[0] * 0.03, p1[1] + nh[1] * 0.03, 4.70), (tx, ty, 0), nh, (0, 0, 1),
                                   0.05, 0.04, 2.04, m['frame_alum'])
        s_g += seg
    b.add_strip_wall(b.arc_pts(R_L, R_L, R_L + 0.03, 188, 262, segs=12), 4.66, 4.74, 0.06, m['frame_alum'])
    b.add_strip_wall(b.arc_pts(R_L, R_L, R_L + 0.03, 188, 262, segs=12), 6.68, 6.76, 0.06, m['frame_alum'])
    b.build_carved_wall((R_L, 0, 0), (1, 0, 0), (0, -1, 0), W - R_L, 0.0, 7.25, 'plaster_beige', ops_gf, m, uv_scale=5.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D - R_L, 0.0, 7.25, 'plaster_beige', ops_gl, m, uv_scale=5.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 0.0, 7.25, 'plaster_beige', [], m, uv_scale=5.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, 7.25, 'plaster_beige', [], m, uv_scale=5.5)
    # Bold projecting CURVED mezzanine cornice band wrapping around rounded left corner!
    corn_mez = b.arc_pts(R_L, R_L - 0.22, R_L + 0.35, 180, 270, segs=16) + [(W + 0.25, -0.35), (W + 0.25, D + 0.20), (-0.35, D + 0.20)]
    b.add_prism(corn_mez, 7.05, 7.45, m_tr, mat_top=m_tr, uv_scale=4.5, cap_bottom=True)

    # Upper 7 residential floors (Z = 7.45 .. 28.55 m, 7 x 3.0 m)
    # Rounded left wing (arc_fl_up + 1.65..7.8) | Curved recessed balcony seam (7.8..10.8) | Main wide wing (10.8..W)
    ops_lw, ops_mw, ops_ls, ops_rs, ops_bk = [], [], [], [], []
    for fl in range(7):
        zf = 7.45 + fl * 3.00
        for lx in (0.4, 2.75, 4.4):
            ops_lw.append(dict(u0=lx, u1=lx + 1.55, za=zf + 0.90, zb=zf + 2.48, depth=0.30, kind='window', style='double',
                               glass_mat=m['glass_blue'], frame_mat=m['frame_white']))
        b.add_box(10.8, -0.20, zf, W + 0.08, 0.05, zf + 0.24, m_tr, uv_scale=4.5)
        for col, wx in enumerate((11.6, 16.0, 20.4, 24.8, 29.2)):
            sec = (fl in (4, 5))
            ops_mw.append(dict(u0=wx - 10.8, u1=wx - 10.8 + 3.65, za=zf + 0.94, zb=zf + 2.44, depth=0.32, kind='window',
                               style='ribbon', glass_mat=m['glass_blue'], frame_mat=m['frame_white'],
                               sec_bars=sec, shutter_frac=(0.45 if fl == 6 and col in (0, 2) else 0.0)))
        if fl == 0:
            for ax in (13.4, 21.8, 26.2): b.add_ac_unit((ax, 0.0, zf + 0.28), (0, -1, 0), m)
        elif fl == 1:
            for ax in (13.6, 17.5, 22.0, 26.4, 30.8): b.add_ac_unit((ax, 0.0, zf + 0.28), (0, -1, 0), m)
        elif fl in (3, 5):
            for ax in (15.5, 24.2): b.add_ac_unit((ax, 0.0, zf + 0.28), (0, -1, 0), m)

        # Curved corner balcony seam (X=7.8..10.8, smooth 12-seg curved cantilevered slabs + REAL 3D curved horizontal railings!)
        arc_s = [(7.8, 1.50)] + [(7.8 + 3.0 * (i / 12.0), 1.50 - 1.65 * math.sin((i / 12.0) * math.pi * 0.5) ** 0.75) for i in range(1, 12)] + [(10.8, 0.0)]
        b.add_prism(arc_s + [(10.8, 1.58), (7.8, 1.58)], zf - 0.10, zf + 0.14, m_tr, mat_top=m_tr, uv_scale=3.5, cap_bottom=True)
        b.add_railing(arc_s, zf + 0.14, 0.96, m['iron_black'], style='bars_h', n_bars=4, post_step=1.6)
        # Crisp white-framed double balcony door on recessed seam back wall (Y=1.52)
        b.add_oriented_box((8.30, 1.49, zf + 0.14), (1, 0, 0), (0, -1, 0), (0, 0, 1), 2.00, 0.06, 2.46, m['frame_white'])
        b.add_quad((8.38, 1.50, zf + 0.20), (10.22, 1.50, zf + 0.20), (10.22, 1.50, zf + 2.52), (8.38, 1.50, zf + 2.52),
                   m['glass_blue'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(0, -1, 0))
        b.add_oriented_box((9.28, 1.48, zf + 0.20), (1, 0, 0), (0, -1, 0), (0, 0, 1), 0.05, 0.04, 2.32, m['frame_white'])

        # Left side (X=0): 2 columns + AC units matching VUE LATERALE
        for wy in (3.5, 9.6):
            ops_ls.append(dict(u0=(D - R_L) - (wy - R_L + 2.2), u1=(D - R_L) - (wy - R_L), za=zf + 0.90, zb=zf + 2.45, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_blue'], frame_mat=m['frame_white']))
        if fl in (1, 3, 5):
            b.add_ac_unit((0.0, 2.8, zf + 0.80), (-1, 0, 0), m)
        for wy in (3.5, 9.6):
            ops_rs.append(dict(u0=wy, u1=wy + 2.1, za=zf + 0.90, zb=zf + 2.45, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        for col in range(5):
            rx = 5.2 + col * 5.8
            ops_bk.append(dict(u0=W - (rx + 2.0), u1=W - rx, za=zf + 0.90, zb=zf + 2.45, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.55 if (col + fl) % 4 == 0 else 0.0)))

    # Smooth curved far-left upper corner wall (arc_fl_up, 7.45..28.55 — ZERO sharp 90-deg box corner, ZERO seam!)
    s_u = 0.0
    for i in range(len(arc_fl_up) - 1):
        p1, p2 = arc_fl_up[i], arc_fl_up[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0.0)
        b.add_quad((p1[0], p1[1], 7.45), (p2[0], p2[1], 7.45), (p2[0], p2[1], 28.55), (p1[0], p1[1], 28.55), m_curve,
                   uvs=[(s_u / 5.0, 0), ((s_u + seg) / 5.0, 0), ((s_u + seg) / 5.0, 21.1 / 5.0), (s_u / 5.0, 21.1 / 5.0)], normal_hint=nh)
        s_u += seg
    b.build_carved_wall((R_L, -0.22, 0), (1, 0, 0), (0, -1, 0), 7.8 - R_L, 7.45, 28.55, 'plaster_beige', ops_lw, m, uv_scale=5.5)
    b.build_carved_wall((10.8, 0.0, 0), (1, 0, 0), (0, -1, 0), W - 10.8, 7.45, 28.55, 'plaster_beige', ops_mw, m, uv_scale=5.5)
    # Recessed shadowed seam walls (back + left/right cheeks — protected M_CornerSeamAO, ZERO spilled avant.jpg!)
    b.add_quad((7.8, 1.55, 7.45), (10.8, 1.55, 7.45), (10.8, 1.55, 28.55), (7.8, 1.55, 28.55), m_bg_ao, uv_scale=5.0, normal_hint=(0, -1, 0))
    b.add_quad((7.8, -0.22, 7.45), (7.8, 1.55, 7.45), (7.8, 1.55, 28.55), (7.8, -0.22, 28.55), m_bg_ao, uv_scale=5.0, normal_hint=(1, 0, 0))
    b.add_quad((10.8, 1.55, 7.45), (10.8, 0.0, 7.45), (10.8, 0.0, 28.55), (10.8, 1.55, 28.55), m_bg_ao, uv_scale=5.0, normal_hint=(-1, 0, 0))

    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D - (R_L - 0.22), 7.45, 28.55, 'plaster_beige', ops_ls, m, uv_scale=5.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 7.45, 28.55, 'plaster_beige', ops_rs, m, uv_scale=5.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 7.45, 28.55, 'plaster_beige', ops_bk, m, uv_scale=5.5)

    # Roof terrace + CURVED parapet + SIGNATURE CURVED CANTILEVERED PERGOLA ON ROUNDED LEFT CORNER!
    fp_r = arc_fl_up + [(7.8, -0.22), (7.8, 1.55), (10.8, 1.55), (10.8, 0), (W, 0), (W, D), (0, D)]
    b.add_poly([(p[0], p[1], 28.55) for p in fp_r], m['roof_conc'], uv_scale=5.5, normal_hint=(0, 0, 1))
    b.add_parapet(fp_r, 28.55, 1.15, m_curve, mat_cap=m_tr, thickness=0.32)
    perg_poly = b.arc_pts(R_L, R_L - 0.22, R_L + 0.45, 180, 270, segs=16) + [(8.0, -0.67), (8.0, 6.2), (-0.45, 6.2)]
    b.add_prism(perg_poly, 30.35, 30.78, m_tr, mat_top=m_tr, uv_scale=4.0, cap_bottom=True)
    for px in (1.6, 3.4, 5.2, 7.0):
        b.add_box(px, -0.45, 29.55, px + 0.25, 0.15, 30.40, m_tr)
        b.add_box(px, -0.45, 30.10, px + 0.25, 5.8, 30.38, m_tr)
    b.add_roof_bulkhead(17.0, 5.5, 28.55, 24.5, 11.2, 31.3, m_curve, m)
    return b.export_glb(OUT_DIR / 'beige_climatiseurs.glb')


if __name__ == '__main__':
    build_ocre_paraboles()
    build_oriels()
    build_beige_climatiseurs()
