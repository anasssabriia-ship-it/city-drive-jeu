"""High-Precision Wave 4 (Maximum Architectural Fidelity):
  B27 pluriel, B30 residence_beige_angle, B31 saham.
Uses true carved windows, deep shadowed loggias, crisp signage, stepped SAHAM corner
penthouse terrace, terracotta hipped perimeter roof, and photorealistic glass PBR."""
import sys, math
from pathlib import Path
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit_hd import HDBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 12. B27 pluriel (42.0 x 13.8 x 23.5 m — CLEAN ARCHITECTURAL REBUILD + ROUNDED
#     FRONT-LEFT CORNER + CRISP CENTRAL PLURIEL TOWER + REAL GLASS & GARAGES!)
# ==============================================================================
def build_pluriel():
    b = HDBuilder('pluriel')
    m = b.preset_mats()
    m_char = b.mat_solid('M_CornerCharcoal', (0.16, 0.17, 0.19), rough=0.80)
    m_crm = b.mat_arch_trim('M_ArchCream') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_cream')
    m_bg = b.mat_arch_trim('M_CornerBeige', ao=0.95) if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_beige')

    W, D = 42.0, 13.8
    RA = 3.0  # Smooth rounded front-left corner matching Vue aérienne & fiches/pluriel.py!
    XC0, XC1, AV = 18.8, 25.6, 0.90  # Rectangular projecting central Pluriel tower!
    H_W, H_C = 21.0, 22.3

    arc_fl = b.arc_pts(RA, RA, RA, 180, 270, segs=18)  # (0, RA) -> (RA, 0)
    fp = arc_fl + [(XC0, 0.0), (XC0, -AV), (XC1, -AV), (XC1, 0.0), (W, 0.0), (W, D), (0.0, D)]

    # Ground floor (0..4.0 m): dark charcoal commercial gallery + 12 REAL 3D EMPIRE-HOTEL GARAGES & VITRINES!
    # Smooth rounded front-left ground corner + curved glazed corner shopfront!
    s_g = 0.0
    for i in range(len(arc_fl) - 1):
        p1, p2 = arc_fl[i], arc_fl[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0.0)
        b.add_quad((p1[0], p1[1], 0.0), (p2[0], p2[1], 0.0), (p2[0], p2[1], 4.0), (p1[0], p1[1], 4.0), m_char, uv_scale=4.0, normal_hint=nh)
        s_g += seg
    # Curved glazed corner entrance vitrine at 225°
    rad_g = math.radians(225)
    nxg, nyg = math.cos(rad_g), math.sin(rad_g)
    txg, tyg = -nyg, nxg
    cxg, cyg = RA + (RA + 0.03) * nxg, RA + (RA + 0.03) * nyg
    b.add_oriented_box((cxg - txg * 1.15 - nxg * 0.08, cyg - tyg * 1.15 - nyg * 0.08, 0.0), (txg, tyg, 0), (nxg, nyg, 0), (0, 0, 1), 2.30, 0.12, 3.45, m['frame_dark'])
    b.add_quad((cxg - txg * 1.05, cyg - tyg * 1.05, 0.08), (cxg + txg * 1.05, cyg + tyg * 1.05, 0.08),
               (cxg + txg * 1.05, cyg + tyg * 1.05, 3.35), (cxg - txg * 1.05, cyg - tyg * 1.05, 3.35),
               m['glass_shop'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(nxg, nyg, 0))
    b.add_oriented_box((cxg - txg * 0.025 + nxg * 0.02, cyg - tyg * 0.025 + nyg * 0.02, 0.08), (txg, tyg, 0), (nxg, nyg, 0), (0, 0, 1), 0.05, 0.04, 3.27, m['frame_alum'])
    # Horizontal ground-floor cornice molding wrapping front wings & rounded corner
    b.add_strip_wall(b.arc_pts(RA, RA, RA + 0.16, 180, 270, segs=18) + [(XC0, -0.16)], 3.92, 4.16, 0.22, m_crm, uv_scale=4.0)
    b.add_box(XC1, -0.16, 3.92, W + 0.16, 0.05, 4.16, m_crm, uv_scale=4.0)
    # Left wing ground shops/garages (X=RA..XC0, width 15.8 m)
    ops_gl = [
        dict(u0=0.4 + k * 3.85, u1=3.55 + k * 3.85, za=0.0, zb=3.45, depth=0.38, kind='shop',
             shop_kind='glazed' if k in (1, 3) else 'shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_dark'])
        for k in range(4)
    ]
    # Central Pluriel ground garages (2 real metallic rolling garages under the Pluriel sign!)
    ops_gc = [
        dict(u0=0.45, u1=3.15, za=0.0, zb=2.70, depth=0.38, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
        dict(u0=3.65, u1=6.35, za=0.0, zb=2.70, depth=0.38, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
    ]
    # Right wing ground shops/garages (X=XC1..W, width 16.4 m)
    ops_gr = [
        dict(u0=0.6 + k * 3.90, u1=3.75 + k * 3.90, za=0.0, zb=3.45, depth=0.38, kind='shop',
             shop_kind='glazed' if k in (0, 2) else 'shutter', shutter_mat=m['shutter_grey'], frame_mat=m['frame_dark'])
        for k in range(4)
    ]
    # Right side ground garages (X=W, Y=0..D)
    ops_gs = [dict(u0=sy, u1=sy + 3.4, za=0.0, zb=3.45, depth=0.38, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'])
              for sy in (1.2, 5.6, 9.8)]

    b.build_carved_wall((RA, 0, 0), (1, 0, 0), (0, -1, 0), XC0 - RA, 0.0, 4.0, m_char, ops_gl, m, uv_scale=4.5)
    b.build_carved_wall((XC1, 0, 0), (1, 0, 0), (0, -1, 0), W - XC1, 0.0, 4.0, m_char, ops_gr, m, uv_scale=4.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 0.0, 4.0, m_char, ops_gs, m, uv_scale=4.5)
    # Clean rectangular return cheeks of central projecting tower (0..H_C, ZERO oblique smearing!)
    b.add_quad((XC0, 0, 0), (XC0, -AV, 0), (XC0, -AV, H_C), (XC0, 0, H_C), m_crm, uv_scale=5.0, normal_hint=(-1, 0, 0))
    b.add_quad((XC1, -AV, 0), (XC1, 0, 0), (XC1, 0, H_C), (XC1, -AV, H_C), m_crm, uv_scale=5.0, normal_hint=(1, 0, 0))
    # Central Pluriel front wall (0..H_C): crisp centre.jpg (Pluriel blue & black signs!) + carved real glass windows + 2 real garages!
    b.build_carved_wall((XC0, -AV, 0), (1, 0, 0), (0, -1, 0), XC1 - XC0, 0.0, H_C, 'plaster_offwhite', ops_gc, m, uv_scale=5.5)

    # Upper 5 floors (4.0..20.5 m, 5 x 3.30 m): CRISP CLEAN ARCHITECTURAL WINGS matching Bâtiment 14!
    ops_lw, ops_rw, ops_rs = [], [], []
    for fl in range(5):
        zf = 4.0 + fl * 3.30
        # Left wing (u = 0..15.8, X = 3.0..18.8): window pair + protruding balcony + window pair + corner balcony flanking Pluriel!
        ops_lw.append(dict(u0=0.8, u1=2.7, za=zf + 0.85, zb=zf + 2.55, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.45 if fl % 2 == 0 else 0.0), shutter_mat=m['shutter_light']))
        ops_lw.append(dict(u0=3.5, u1=7.2, za=zf + 0.12, zb=zf + 2.88, depth=1.15, kind='loggia', proj=0.45,
                           parapet_mat=m_crm, solid_h=0.52, rail_h=1.02, rail_style='bars_h', n_bars=2))
        ops_lw.append(dict(u0=8.1, u1=9.9, za=zf + 0.85, zb=zf + 2.55, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.65 if fl == 2 else 0.0), shutter_mat=m['shutter_light']))
        ops_lw.append(dict(u0=10.4, u1=12.1, za=zf + 0.85, zb=zf + 2.55, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        ops_lw.append(dict(u0=12.7, u1=15.5, za=zf + 0.12, zb=zf + 2.88, depth=1.15, kind='loggia', proj=0.55,
                           parapet_mat=m_crm, solid_h=0.48, rail_h=1.02, rail_style='bars_h', n_bars=2))

        # Right wing (u = 0..16.4, X = 25.6..42.0): corner balcony flanking Pluriel + tall window + deep carved loggia + window pair + end balcony!
        ops_rw.append(dict(u0=0.3, u1=3.2, za=zf + 0.12, zb=zf + 2.88, depth=1.15, kind='loggia', proj=0.55,
                           parapet_mat=m_crm, solid_h=0.48, rail_h=1.02, rail_style='bars_h', n_bars=2))
        ops_rw.append(dict(u0=4.0, u1=6.1, za=zf + 0.85, zb=zf + 2.55, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.75 if fl in (1, 2, 3) else 0.25), shutter_mat=m['shutter_light']))
        ops_rw.append(dict(u0=6.8, u1=10.6, za=zf + 0.12, zb=zf + 2.88, depth=1.25, kind='loggia', proj=0.35,
                           parapet_mat=m_crm, solid_h=0.68, rail_h=1.02, rail_style='bars_h', n_bars=2))
        ops_rw.append(dict(u0=11.4, u1=13.2, za=zf + 0.85, zb=zf + 2.55, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        ops_rw.append(dict(u0=13.8, u1=15.8, za=zf + 0.12, zb=zf + 2.88, depth=1.15, kind='loggia', proj=0.42,
                           parapet_mat=m_crm, solid_h=0.55, rail_h=1.02, rail_style='bars_h', n_bars=2))

        # Right return wing (X=W, Y=0..D): deep carved loggia + window matching Vue d'angle arrière!
        ops_rs.append(dict(u0=1.6, u1=6.2, za=zf + 0.12, zb=zf + 2.88, depth=1.25, kind='loggia', proj=0.35,
                           parapet_mat=m_crm, solid_h=0.65, rail_h=1.02, rail_style='bars_h', n_bars=2))
        ops_rs.append(dict(u0=8.2, u1=10.5, za=zf + 0.85, zb=zf + 2.55, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white']))

    # Smooth rounded front-left upper corner wall (arc_fl, 4.0..H_W) + flush curved corner windows!
    s_u = 0.0
    for i in range(len(arc_fl) - 1):
        p1, p2 = arc_fl[i], arc_fl[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0.0)
        b.add_quad((p1[0], p1[1], 4.0), (p2[0], p2[1], 4.0), (p2[0], p2[1], H_W), (p1[0], p1[1], H_W), m_bg,
                   uvs=[(s_u / 5.0, 0), ((s_u + seg) / 5.0, 0), ((s_u + seg) / 5.0, 17.0 / 5.0), (s_u / 5.0, 17.0 / 5.0)], normal_hint=nh)
        s_u += seg
    for fl in range(5):
        zf = 4.0 + fl * 3.30
        for ang_c in (208, 242):
            rad = math.radians(ang_c)
            nx, ny = math.cos(rad), math.sin(rad)
            tx, ty = -ny, nx
            cx_w = RA + (RA + 0.04) * nx
            cy_w = RA + (RA + 0.04) * ny
            b.add_oriented_box((cx_w - tx * 0.56 - nx * 0.08, cy_w - ty * 0.56 - ny * 0.08, zf + 0.85),
                               (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 1.12, 0.10, 1.72, m['frame_white'])
            b.add_oriented_box((cx_w - tx * 0.62 - nx * 0.02, cy_w - ty * 0.62 - ny * 0.02, zf + 0.77),
                               (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 1.24, 0.12, 0.08, m_crm)
            b.add_quad((cx_w - tx * 0.49, cy_w - ty * 0.49, zf + 0.91), (cx_w + tx * 0.49, cy_w + ty * 0.49, zf + 0.91),
                       (cx_w + tx * 0.49, cy_w + ty * 0.49, zf + 2.51), (cx_w - tx * 0.49, cy_w - ty * 0.49, zf + 2.51),
                       m['glass_dark'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(nx, ny, 0))
            b.add_oriented_box((cx_w - tx * 0.02 + nx * 0.01, cy_w - ty * 0.02 + ny * 0.01, zf + 0.91),
                               (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 0.04, 0.04, 1.60, m['frame_white'])

    b.build_carved_wall((RA, 0, 0), (1, 0, 0), (0, -1, 0), XC0 - RA, 4.0, H_W, m_bg, ops_lw, m, uv_scale=5.5)
    b.build_carved_wall((XC1, 0, 0), (1, 0, 0), (0, -1, 0), W - XC1, 4.0, H_W, m_crm, ops_rw, m, uv_scale=5.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 4.0, H_W, m_crm, ops_rs, m, uv_scale=5.5)
    # Left blank gable (X=0, Y=RA..D) -> cote_g.jpg
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D - RA, 0.0, H_W, 'plaster_cream', [], m, uv_scale=5.5)
    # Rear wall (Y=D) -> arriere.jpg + real carved Empire-Hotel glass windows + rear balconies!
    ops_bk_g = [dict(u0=1.2 + k * 7.8, u1=4.8 + k * 7.8, za=0.0, zb=3.45, depth=0.36, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']) for k in range(5)]
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, H_W, 'plaster_cream', ops_bk_g, m, uv_scale=5.5)
    # Rear protruding balcony column (matches Vue arrière & fiches/pluriel.py!)
    for fl in range(4):
        b.add_balcony([(W - 6.0, D), (W - 2.8, D)], 4.0 + fl * 3.45, 0.18, 0.90, m_crm, m['iron_black'], rail_h=0.95, rail_style='bars_h', n_bars=2)

    # Framing vertical pilasters flanking central Pluriel tower + stepped roofs, parapets & penthouses!
    for px in (XC0 - 0.15, XC1 - 0.35):
        b.add_box(px, -AV - 0.18, 4.0, px + 0.50, -AV + 0.06, H_C + 0.15, m_crm, uv_scale=4.0)
    b.add_poly([(p[0], p[1], H_W) for p in fp], m['roof_conc'], uv_scale=5.5, normal_hint=(0, 0, 1))
    b.add_parapet(fp, H_W, 0.95, m_crm, mat_cap=m_crm, thickness=0.32)
    b.add_box(XC0, -AV, H_W, XC1, 3.2, H_C, m_crm, mat_top=m['roof_conc'], uv_scale=4.5)
    for bx in (7.0, 19.5, 32.0):
        b.add_roof_bulkhead(bx, 4.8, H_W, bx + 5.2, 9.8, 23.4, m_crm, m)
    return b.export_glb(OUT_DIR / 'pluriel.glb')


# ==============================================================================
# 13. B30 residence_beige_angle (59.5 x 19.0 x 28.0 m)
# ==============================================================================
def build_residence_beige_angle():
    b = HDBuilder('residence_beige_angle')
    m = b.preset_mats()
    m_bg = b.mat_plaster('plaster_beige')
    m_crm = b.mat_plaster('plaster_cream')
    m_salm = b.mat_plaster('plaster_salmon')
    m_char = b.mat_plaster('plaster_charcoal')
    m_ch_b = b.mat_arch_trim('M_CornerChamfer') if hasattr(b, 'mat_arch_trim') else m_bg

    W, D = 57.4, 17.8
    CH = 3.2
    fp = [(CH, 0.0), (W, 0.0), (W, D), (0.0, D), (0.0, CH)]
    ch_len = math.hypot(CH, CH)

    # Ground floor (0..4.2 m): tall beige piers framing deeply recessed dark commercial shutters & glazed 45-deg corner entrance!
    b.add_prism(fp, 0.0, 4.2, m_bg, mat_top=m_bg, uv_scale=4.5, cap_bottom=True, skip_edges=(0, 3, 4))
    ops_ch_g = [dict(u0=0.55, u1=ch_len - 0.55, za=0.0, zb=3.75, depth=0.40, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum'])]
    b.build_carved_wall((0, CH, 0), (CH / ch_len, -CH / ch_len, 0), (-1 / math.sqrt(2), -1 / math.sqrt(2), 0),
                        ch_len, 0.0, 4.2, m_ch_b, ops_ch_g, m, uv_scale=5.0)
    ops_gf = [dict(u0=1.2 + i * 4.75, u1=5.2 + i * 4.75, za=0.0, zb=3.75, depth=0.40, kind='shop',
                   shop_kind='glazed' if i in (0, 4, 5, 8) else 'shutter', shutter_mat=m['shutter_grey']) for i in range(11)]
    ops_gl = [dict(u0=D - (sy + 3.6), u1=D - sy, za=0.0, zb=3.75, depth=0.40, kind='shop',
                   shop_kind='glazed' if sy < 10 else 'shutter', shutter_mat=m['shutter_grey']) for sy in (4.2, 8.8, 13.2)]
    b.build_carved_wall((CH, 0, 0), (1, 0, 0), (0, -1, 0), W - CH, 0.0, 4.2, 'plaster_beige', ops_gf, m, uv_scale=5.0)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D - CH, 0.0, 4.2, 'plaster_beige', ops_gl, m, uv_scale=5.0)
    # Wrapping gallery cornice beam above ground shops
    b.add_strip_wall([(0.0, D), (0.0, CH), (CH, 0.0), (W, 0.0)], 3.92, 4.26, 0.22, m_ch_b, uv_scale=4.5)

    # Upper 7 floors (4.2..25.9 m, 7 x 3.1 m): TRUE CARVED DEEP SHADOWED LOGGIAS (NO floating tabs!)
    ops_fr, ops_ls, ops_rs, ops_bk = [], [], [], []
    for fl in range(7):
        zf = 4.2 + fl * 3.10
        # Front-left chamfered tower window column
        ops_fr.append(dict(u0=1.2, u1=3.5, za=zf + 0.85, zb=zf + 2.52, depth=0.30, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        # Main front carved bays (relative to u=0 at X=CH=3.2):
        # Including SIGNATURE CENTRAL TERRACOTTA-SALMON BALCONY ACCENT BAND!
        bays = [
            (5.2, 13.2, m_bg, 'loggia'),
            (14.0, 17.4, m_bg, 'win'),
            (18.2, 25.2, m_bg, 'loggia'),
            (26.0, 35.4, m_salm, 'accent'),
            (36.2, 39.6, m_bg, 'win'),
            (40.4, 48.4, m_bg, 'loggia'),
            (49.2, 53.6, m_bg, 'loggia_end'),
        ]
        for u0, u1, bm, kind in bays:
            if kind == 'win':
                ops_fr.append(dict(u0=u0 + 0.4, u1=u1 - 0.4, za=zf + 0.85, zb=zf + 2.52, depth=0.30, kind='window',
                                   style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
            elif kind == 'accent':
                ops_fr.append(dict(u0=u0, u1=u1, za=zf + 0.08, zb=zf + 2.82, depth=1.25, kind='loggia', proj=0.45,
                                   parapet_mat=m_salm, solid_h=0.92, rail_h=1.02, rail_style='bars_h', n_bars=1))
            else:
                # Realistic glazed veranda on 1 apartment (fl==4 left bay, matches ref photo!)
                enc = m['glass_blue'] if (fl == 4 and u0 < 10) else None
                ops_fr.append(dict(u0=u0, u1=u1, za=zf + 0.08, zb=zf + 2.82, depth=1.25, kind='loggia', proj=0.45,
                                   parapet_mat=m_bg, solid_h=0.68, rail_h=1.02, rail_style='bars_h', n_bars=2, screen_mat=enc))
                if fl in (1, 3, 5) and u0 in (18.2, 40.4):
                    b.add_ac_unit((CH + u0 - 0.35, 0.0, zf + 0.40), (0, -1, 0), m)

        # Left side (X=0): TRUE CARVED DEEP SIDE LOGGIAS (NO floating tabs!) + recessed window col
        ops_ls.append(dict(u0=D - 11.2, u1=D - 5.2, za=zf + 0.08, zb=zf + 2.82, depth=1.25, kind='loggia', proj=0.35,
                           parapet_mat=m_bg, solid_h=0.70, rail_h=1.02, rail_style='bars_h', n_bars=2))
        ops_ls.append(dict(u0=1.6, u1=4.0, za=zf + 0.85, zb=zf + 2.52, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        # Right side (X=W): clean carved balcony + 2 window cols
        ops_rs.append(dict(u0=1.2, u1=5.4, za=zf + 0.08, zb=zf + 2.82, depth=1.20, kind='loggia', proj=0.30,
                           parapet_mat=m_bg, solid_h=0.70, rail_h=1.02, rail_style='bars_h', n_bars=2))
        for wy in (7.8, 12.6):
            ops_rs.append(dict(u0=wy, u1=wy + 2.4, za=zf + 0.85, zb=zf + 2.52, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        # Clean Rear (Y=D): 5 carved windows + 2 deep carved loggias (matches VUE ARRIERE)
        for rx in (4.5, 11.5, 25.5, 32.5, 48.0):
            ops_bk.append(dict(u0=rx, u1=rx + 2.4, za=zf + 0.85, zb=zf + 2.52, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        for bx in (17.5, 38.5):
            ops_bk.append(dict(u0=bx, u1=bx + 5.2, za=zf + 0.08, zb=zf + 2.82, depth=1.15, kind='loggia',
                               parapet_mat=m_bg, solid_h=0.72, rail_h=1.02, rail_style='bars_h', n_bars=2))

    # Chamfered corner diagonal wall (carved corner windows on all 7 floors, ZERO oblique photo smearing!) + carved 4 sides
    ops_ch = [dict(u0=0.95, u1=ch_len - 0.95, za=4.2 + fl * 3.10 + 0.85, zb=4.2 + fl * 3.10 + 2.52, depth=0.28,
                   kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_white']) for fl in range(7)]
    b.build_carved_wall((0, CH, 0), (CH / ch_len, -CH / ch_len, 0), (-1 / math.sqrt(2), -1 / math.sqrt(2), 0),
                        ch_len, 4.2, 25.9, m_ch_b, ops_ch, m, uv_scale=5.5)
    b.build_carved_wall((CH, 0, 0), (1, 0, 0), (0, -1, 0), W - CH, 4.2, 25.9, 'plaster_beige', ops_fr, m, uv_scale=6.0)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D - CH, 4.2, 25.9, 'plaster_beige', ops_ls, m, uv_scale=6.0)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 4.2, 25.9, 'plaster_beige', ops_rs, m, uv_scale=6.0)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 4.2, 25.9, 'plaster_beige', ops_bk, m, uv_scale=6.0)

    # Roof terrace + parapet + CHAMFERED corner penthouse (follows exact 45-deg chamfer — ZERO overhanging box!) + 3 detailed stair bulkheads
    b.add_poly([(p[0], p[1], 25.9) for p in fp], m['roof_conc'], uv_scale=6.0, normal_hint=(0, 0, 1))
    b.add_parapet(fp, 25.9, 1.10, m_ch_b, mat_cap=m_ch_b, thickness=0.34)
    fp_corner_top = [(CH, 0.0), (8.2, 0.0), (8.2, 7.5), (0.0, 7.5), (0.0, CH)]
    b.add_prism(fp_corner_top, 25.9, 27.6, m_ch_b, mat_top=m['roof_conc'], uv_scale=5.0)
    for bx in (14.0, 29.0, 44.0):
        b.add_roof_bulkhead(bx, 6.2, 25.9, bx + 5.8, 12.0, 28.0, m_ch_b, m)
    return b.export_glb(OUT_DIR / 'residence_beige_angle.glb')


# ==============================================================================
# 14. B31 saham (41.7 x 21.5 x 35.0 m)
# ==============================================================================
def build_saham():
    b = HDBuilder('saham')
    m = b.preset_mats()
    m_crm = b.mat_plaster('plaster_cream')
    m_bg = b.mat_arch_trim('M_ArchCream') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_beige')
    m_curve = b.mat_arch_trim('M_CornerCurve') if hasattr(b, 'mat_arch_trim') else m_crm
    m_party = b.mat_plaster('plaster_party_weathered')
    m_char = b.mat_plaster('plaster_charcoal')
    m_yel = b.mat_plaster('plaster_yellow')

    W, D = 40.4, 20.2
    R_C = 2.65
    arc_c = b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=18)
    fp_main = [(9.2, 0.0)] + arc_c + [(W, D), (9.2, D)]

    # Left slightly lower stepped wing (X=0..9.2, Y=0.4..D, H=30.2 m)
    ops_lw = [
        dict(u0=0.8, u1=4.4, za=0.0, zb=3.85, depth=0.34, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
        dict(u0=4.8, u1=8.6, za=0.0, zb=3.85, depth=0.34, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
    ]
    for fl in range(7):
        zf = 4.4 + fl * 3.40
        for lx in (1.0, 3.6, 6.2):
            ops_lw.append(dict(u0=lx, u1=lx + 1.85, za=zf + 0.90, zb=zf + 2.55, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        b.add_balcony([(7.7, 0.4), (9.2, 0.4)], zf + 0.10, 0.16, 0.78, m_crm, m['iron_black'], rail_h=0.95, rail_style='bars_h', n_bars=2)
    b.build_carved_wall((0, 0.4, 0), (1, 0, 0), (0, -1, 0), 9.2, 0.0, 30.2, 'plaster_cream', ops_lw, m, uv_scale=6.0)
    b.add_railing([(0.4, 0.45), (8.8, 0.45)], 28.3, 1.0, m['iron_black'], style='bars_h', n_bars=2)
    b.add_quad((0, D, 0), (0, 0.4, 0), (0, 0.4, 30.2), (0, D, 30.2), m_party, uv_scale=6.5, normal_hint=(-1, 0, 0))
    b.add_poly([(0, 0.4, 30.2), (9.2, 0.4, 30.2), (9.2, D, 30.2), (0, D, 30.2)], m['roof_conc'], uv_scale=5.5, normal_hint=(0, 0, 1))
    b.add_parapet([(0, 0.4), (9.2, 0.4), (9.2, D), (0, D)], 30.2, 1.0, m_crm, thickness=0.32)

    # Main grand SAHAM corner block (X=9.2..W, Y=0..D, H=32.4 m — with STEPPED TOP-FLOOR CORNER TERRACE at Z=28.2..32.4!)
    ops_mf = [
        dict(u0=0.4, u1=4.0, za=0.0, zb=3.25, depth=0.34, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
        dict(u0=4.8, u1=11.6, za=0.0, zb=4.15, depth=0.38, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_light']),
        dict(u0=12.2, u1=19.0, za=0.0, zb=4.15, depth=0.38, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_light']),
        dict(u0=19.8, u1=23.8, za=0.0, zb=2.95, depth=0.35, kind='shop', shop_kind='glazed', frame_mat=m['frame_dark']),
        dict(u0=24.2, u1=28.0, za=0.0, zb=2.95, depth=0.35, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey']),
    ]
    ops_mr = [dict(u0=sy, u1=sy + 4.2, za=0.0, zb=3.85, depth=0.35, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'])
              for sy in (1.0, 6.0, 11.2)]
    ops_bk = []

    # Ground shopfront colored fascia accents (red left + yellow right — exact match to reference!)
    b.add_box(9.5, -0.06, 3.25, 13.4, 0.05, 4.25, m['awning_red'])
    b.add_box(28.8, -0.06, 2.95, 37.8, 0.05, 4.30, m_yel)
    # CRISP SAHAM & BLUE OFFICE SIGNAGE (front + right side matching Perspective d'angle!)
    b.add_sign_panel((15.0, 0.0, 4.55), (1, 0, 0), (0, -1, 0), 12.6, 1.55, 'sign_saham.jpg', 'M_SignSaham')
    b.add_sign_panel((15.0, 0.0, 9.60), (1, 0, 0), (0, -1, 0), 10.8, 1.45, 'sign_saham_blue.jpg', 'M_SignSahamBlue')
    b.add_sign_panel((W, 5.2, 4.55), (0, 1, 0), (1, 0, 0), 8.2, 1.45, 'sign_saham.jpg', 'M_SignSaham')
    b.add_sign_panel((W, 5.6, 9.60), (0, 1, 0), (1, 0, 0), 7.2, 1.35, 'sign_saham_blue.jpg', 'M_SignSahamBlue')

    # Upper 8 floors (4.4..31.6 m, 8 x 3.40 m)
    for fl in range(8):
        zf = 4.4 + fl * 3.40
        # Crisp projecting horizontal spandrel cornice ledges across main wing & curved corner!
        b.add_box(9.2, -0.24, zf, W - R_C, 0.05, zf + 0.25, m_bg, uv_scale=4.5)
        wrap_out = b.arc_pts(W - R_C, R_C, R_C + 0.24, -90, 0, segs=18)
        b.add_strip_wall(wrap_out, zf, zf + 0.25, 0.30, m_bg, uv_scale=4.0)
        b.add_box(W - 0.05, R_C, zf, W + 0.24, D, zf + 0.25, m_bg, uv_scale=4.5)

        if fl == 0:
            ops_mf.append(dict(u0=1.2, u1=18.2, za=zf + 1.85, zb=zf + 3.12, depth=0.30, kind='window', style='ribbon', glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        elif fl == 1:
            ops_mf.append(dict(u0=17.0, u1=20.4, za=zf + 0.95, zb=zf + 2.48, depth=0.30, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        else:
            ops_mf.append(dict(u0=3.2, u1=19.0, za=zf + 1.02, zb=zf + 2.52, depth=0.32, kind='window', style='ribbon',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.48 if fl == 5 else 0.0)))
        # Right front columns before rounded corner (u=21.0..28.0 relative to X=9.2)
        for ux in (21.0, 24.6):
            ops_mf.append(dict(u0=ux, u1=ux + 2.4, za=zf + 1.02, zb=zf + 2.52, depth=0.30, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.55 if (fl + int(ux)) % 4 == 0 else 0.0)))
        if fl in (2, 4, 6):
            b.add_ac_unit((31.2, 0.0, zf + 0.35), (0, -1, 0), m)
            b.add_ac_unit((W, 4.4, zf + 0.35), (1, 0, 0), m)

        # Right side facade (X=W, Y=R_C..D): 4 deeply carved window columns
        for wy in (1.2, 5.0, 8.8, 12.6):
            if fl == 1 and 2.5 < wy < 10.0:
                continue
            ops_mr.append(dict(u0=wy, u1=wy + 2.5, za=zf + 1.02, zb=zf + 2.52, depth=0.30, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        # Clean Rear (Y=D, matching Arrière): 4 neat carved columns
        for col in range(4):
            rx = 3.2 + col * 7.2
            ops_bk.append(dict(u0=rx, u1=rx + 2.2, za=zf + 1.02, zb=zf + 2.58, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_brown']))

    b.build_carved_wall((9.2, 0, 0), (1, 0, 0), (0, -1, 0), (W - R_C) - 9.2, 0.0, 32.4, 'plaster_cream', ops_mf, m, uv_scale=6.0)
    b.build_carved_wall((W, R_C, 0), (0, 1, 0), (1, 0, 0), D - R_C, 0.0, 32.4, 'plaster_cream', ops_mr, m, uv_scale=6.0)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, 32.4, 'plaster_party_weathered', ops_bk, m, uv_scale=6.5)

    # Smooth rounded corner column (18-seg arc, 0..28.2 m) + curved glazed ground corner entrance + STEPPED RECESSED TOP-FLOOR CORNER TERRACE!
    s_sc = 0.0
    for i in range(len(arc_c) - 1):
        p1, p2 = arc_c[i], arc_c[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1]); nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0)
        b.add_quad((p1[0], p1[1], 0.0), (p2[0], p2[1], 0.0), (p2[0], p2[1], 28.2), (p1[0], p1[1], 28.2), m_curve,
                   uvs=[(s_sc / 4.5, 0), ((s_sc + seg) / 4.5, 0), ((s_sc + seg) / 4.5, 28.2 / 4.5), (s_sc / 4.5, 28.2 / 4.5)], normal_hint=nh)
        s_sc += seg
    # Curved glazed ground corner shop entrance at -45°
    rad_sc = math.radians(-45)
    nx_sc, ny_sc = math.cos(rad_sc), math.sin(rad_sc)
    tx_sc, ty_sc = -ny_sc, nx_sc
    cx_sc, cy_sc = (W - R_C) + (R_C + 0.03) * nx_sc, R_C + (R_C + 0.03) * ny_sc
    b.add_oriented_box((cx_sc - tx_sc * 1.15 - nx_sc * 0.08, cy_sc - ty_sc * 1.15 - ny_sc * 0.08, 0.0),
                       (tx_sc, ty_sc, 0), (nx_sc, ny_sc, 0), (0, 0, 1), 2.30, 0.12, 3.60, m['frame_dark'])
    b.add_quad((cx_sc - tx_sc * 1.05, cy_sc - ty_sc * 1.05, 0.08), (cx_sc + tx_sc * 1.05, cy_sc + ty_sc * 1.05, 0.08),
               (cx_sc + tx_sc * 1.05, cy_sc + ty_sc * 1.05, 3.50), (cx_sc - tx_sc * 1.05, cy_sc - ty_sc * 1.05, 3.50),
               m['glass_shop'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(nx_sc, ny_sc, 0))
    b.add_oriented_box((cx_sc - tx_sc * 0.025 + nx_sc * 0.02, cy_sc - ty_sc * 0.025 + ny_sc * 0.02, 0.08),
                       (tx_sc, ty_sc, 0), (nx_sc, ny_sc, 0), (0, 0, 1), 0.05, 0.04, 3.42, m['frame_alum'])
    # Stepped recessed top-floor curved corner terrace (inset 0.72 m under overhanging roof canopy -> matches Perspective d'angle!)
    arc_top_in = b.arc_pts(W - R_C, R_C, R_C - 0.72, -90, 0, segs=16)
    b.add_prism(arc_c + list(reversed(arc_top_in)), 28.05, 28.30, m_bg, mat_top=m_bg, uv_scale=4.0, cap_bottom=True)
    b.add_railing(arc_c, 28.30, 0.98, m['iron_black'], style='bars_h', n_bars=3)
    s_ti = 0.0
    for i in range(len(arc_top_in) - 1):
        p1, p2 = arc_top_in[i], arc_top_in[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1]); nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0)
        b.add_quad((p1[0], p1[1], 28.30), (p2[0], p2[1], 28.30), (p2[0], p2[1], 31.65), (p1[0], p1[1], 31.65), m_curve,
                   uvs=[(s_ti / 4.5, 0), ((s_ti + seg) / 4.5, 0), ((s_ti + seg) / 4.5, 3.35 / 4.5), (s_ti / 4.5, 3.35 / 4.5)], normal_hint=nh)
        s_ti += seg
    # Close side cheeks of stepped top terrace
    b.add_quad((W - R_C, 0.0, 28.30), (W - R_C, 0.72, 28.30), (W - R_C, 0.72, 31.65), (W - R_C, 0.0, 31.65), m_bg, uv_scale=4.0, normal_hint=(1, 0, 0))
    b.add_quad((W - 0.72, R_C, 28.30), (W, R_C, 28.30), (W, R_C, 31.65), (W - 0.72, R_C, 31.65), m_bg, uv_scale=4.0, normal_hint=(0, -1, 0))
    # Bold projecting rooftop corner cornice band at Z=31.6..32.45 (exact silhouette of Perspective d'angle!)
    corn_arc = b.arc_pts(W - R_C, R_C, R_C + 0.55, -90, 0, segs=18)
    b.add_strip_wall([(28.5, -0.50)] + corn_arc + [(W + 0.55, 11.0)], 31.6, 32.45, 1.38, m_bg, uv_scale=4.0)

    # UNIFIED MOROCCAN TERRACOTTA HIPPED PERIMETER ROOF (ZERO tripled slits — exact match to Vue aérienne!)
    b.add_poly([(p[0], p[1], 32.4) for p in fp_main], m['roof_conc'], uv_scale=6.0, normal_hint=(0, 0, 1))
    b.add_parapet(fp_main, 32.4, 1.15, m_curve, mat_cap=m_bg, thickness=0.35)
    b.add_pitched_perimeter_roof(9.6, 0.4, W - 0.6, D - 0.4, 32.45, 1.65, m['roof_terra'], inset=3.5)
    b.add_roof_bulkhead(19.5, 6.5, 32.4, 29.5, 13.5, 35.0, m_crm, m)
    return b.export_glb(OUT_DIR / 'saham.glb')


if __name__ == '__main__':
    build_pluriel()
    build_residence_beige_angle()
    build_saham()
