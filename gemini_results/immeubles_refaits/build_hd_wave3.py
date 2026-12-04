"""High-Precision Wave 3 (Maximum Architectural Fidelity):
  B28 quatre_couleurs, B29 rangee_pastel, B07 barre_blanche, B12 blanc_palmiers.
Uses true carved windows, deep shadowed recessed loggias, perforated privacy screens,
wooden persiennes with center split, emerald veranda, and Art Deco moldings."""
import sys, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit_hd import HDBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 8. B28 quatre_couleurs (27.7 x 15.1 x 21.0 m)
# ==============================================================================
def build_quatre_couleurs():
    b = HDBuilder('quatre_couleurs')
    m = b.preset_mats()
    m_w = b.mat_plaster('plaster_white')
    m_yel = b.mat_plaster('plaster_yellow')
    m_ter = b.mat_plaster('plaster_terracotta')
    m_party = b.mat_plaster('plaster_party_weathered')

    W, D = 27.6, 14.8
    # Bay 1 White (0..5.2, H=17.4) | Bay 2 Yellow (5.2..14.4, H=17.0)
    # Bay 3 Tall White Stair Tower (14.4..19.0, proud -0.24m, H=20.9) | Bay 4 Terracotta Corner (19.0..27.6, H=17.4)
    # Roofs & parapets
    b.add_poly([(0, 0, 17.4), (5.2, 0, 17.4), (5.2, D, 17.4), (0, D, 17.4)], m['roof_conc'], uv_scale=4.5, normal_hint=(0, 0, 1))
    b.add_poly([(5.2, 0, 17.0), (14.4, 0, 17.0), (14.4, D, 17.0), (5.2, D, 17.0)], m['roof_conc'], uv_scale=4.5, normal_hint=(0, 0, 1))
    b.add_poly([(14.4, -0.24, 20.9), (19.0, -0.24, 20.9), (19.0, D + 0.16, 20.9), (14.4, D + 0.16, 20.9)], m['roof_conc'], uv_scale=4.5, normal_hint=(0, 0, 1))
    b.add_poly([(19.0, 0, 17.4), (W, 0, 17.4), (W, D, 17.4), (19.0, D, 17.4)], m['roof_conc'], uv_scale=4.5, normal_hint=(0, 0, 1))

    # Side cheek transitions for proud tall Bay 3 tower (protected trim — ZERO smeared side photos!)
    m_cheek = b.mat_arch_trim('M_ArchCheek') if hasattr(b, 'mat_arch_trim') else m_w
    b.add_quad((14.4, 0, 0), (14.4, -0.24, 0), (14.4, -0.24, 20.9), (14.4, 0, 20.9), m_cheek, uv_scale=5.0, normal_hint=(-1, 0, 0))
    b.add_quad((14.4, D, 17.0), (14.4, 0, 17.0), (14.4, 0, 20.9), (14.4, D, 20.9), m_cheek, uv_scale=5.0, normal_hint=(-1, 0, 0))
    b.add_quad((19.0, -0.24, 0), (19.0, 0, 0), (19.0, 0, 20.9), (19.0, -0.24, 20.9), m_cheek, uv_scale=5.0, normal_hint=(1, 0, 0))
    b.add_quad((19.0, 0, 17.4), (19.0, D, 17.4), (19.0, D, 20.9), (19.0, 0, 20.9), m_cheek, uv_scale=5.0, normal_hint=(1, 0, 0))

    # Bay 1 White carved front
    ops1 = [dict(u0=0.5, u1=4.7, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'], awning_mat=m['awning_red'])]
    for fl in range(4):
        zf = 4.1 + fl * 3.2
        ops1.append(dict(u0=1.0, u1=4.2, za=zf + 0.80, zb=zf + 2.48, depth=0.28, kind='window', style='wood_louver', frame_mat=m['frame_brown']))
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), 5.2, 0.0, 17.4, 'plaster_white', ops1, m, uv_scale=5.5)

    # Bay 2 Yellow carved front
    ops2 = [
        dict(u0=0.4, u1=4.3, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='glazed', frame_mat=m['frame_dark'], awning_mat=m['awning_blue']),
        dict(u0=4.8, u1=8.7, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='glazed', frame_mat=m['frame_dark'], awning_mat=m['concrete_trim']),
    ]
    for fl in range(4):
        zf = 4.1 + fl * 3.2
        ops2.append(dict(u0=0.5, u1=2.8, za=zf + 0.80, zb=zf + 2.48, depth=0.28, kind='window', style='wood_louver', frame_mat=m['frame_brown']))
        ops2.append(dict(u0=3.2, u1=5.5, za=zf + 0.80, zb=zf + 2.48, depth=0.28, kind='window', style='wood_louver', frame_mat=m['frame_brown']))
        ops2.append(dict(u0=6.1, u1=7.15, za=zf + 0.80, zb=zf + 2.55, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']))
        ops2.append(dict(u0=7.65, u1=8.70, za=zf + 0.80, zb=zf + 2.55, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']))
    b.build_carved_wall((5.2, 0, 0), (1, 0, 0), (0, -1, 0), 9.2, 0.0, 17.0, 'plaster_yellow', ops2, m, uv_scale=5.5)

    # Bay 3 Tall White Tower carved front
    ops3 = [dict(u0=0.4, u1=4.2, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'], awning_mat=m['awning_yellow'])]
    for fl in range(4):
        zf = 4.1 + fl * 3.2
        ops3.append(dict(u0=0.7, u1=1.95, za=zf + 0.75, zb=zf + 2.60, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']))
        ops3.append(dict(u0=2.6, u1=3.85, za=zf + 0.75, zb=zf + 2.60, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']))
        if fl in (1, 2):
            b.add_ac_unit((15.4, -0.24, zf + 0.25), (0, -1, 0), m)
    ops3.append(dict(u0=0.8, u1=3.9, za=18.3, zb=19.6, depth=0.26, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']))
    b.build_carved_wall((14.4, -0.24, 0), (1, 0, 0), (0, -1, 0), 4.6, 0.0, 20.9, 'plaster_white', ops3, m, uv_scale=5.5)

    # Bay 4 Terracotta Corner carved front + carved right side wrapping corner!
    ops4 = [
        dict(u0=0.5, u1=4.7, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'], awning_mat=m['awning_red']),
        dict(u0=5.2, u1=8.2, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'], awning_mat=m['awning_blue']),
    ]
    ops_r = [
        dict(u0=1.5, u1=6.3, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'], awning_mat=m['awning_red']),
        dict(u0=7.6, u1=12.8, za=0.0, zb=3.8, depth=0.32, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'], awning_mat=m['awning_blue']),
    ]
    for fl in range(4):
        zf = 4.1 + fl * 3.2
        b.add_box(19.0, -0.14, zf + 0.05, W + 0.14, D + 0.05, zf + 0.24, m_ter, uv_scale=4.5)
        ops4.append(dict(u0=0.5, u1=5.4, za=zf + 0.80, zb=zf + 2.48, depth=0.30, kind='window',
                         style='wood_louver' if fl in (1, 2) else 'triple', glass_mat=m['glass_dark'],
                         frame_mat=m['frame_brown'], shutter_frac=(0.55 if fl == 3 else 0.0), shutter_mat=m['shutter_brown']))
        ops4.append(dict(u0=6.2, u1=8.05, za=zf + 0.80, zb=zf + 2.48, depth=0.28, kind='window', style='wood_louver', frame_mat=m['frame_brown']))
        for wy in (2.2, 6.2, 10.4):
            ops_r.append(dict(u0=wy, u1=wy + 2.5, za=zf + 0.80, zb=zf + 2.48, depth=0.28, kind='window',
                              style='wood_louver' if wy > 5 else 'double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']))
    b.build_carved_wall((19.0, 0, 0), (1, 0, 0), (0, -1, 0), W - 19.0, 0.0, 17.4, 'plaster_terracotta', ops4, m, uv_scale=5.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 0.0, 17.4, 'plaster_terracotta', ops_r, m, uv_scale=5.5)

    # Clean Left party wall & Carved Rear (matching Arrière reference!)
    b.add_quad((0, D, 0), (0, 0, 0), (0, 0, 17.4), (0, D, 17.4), m_party, uv_scale=6.5, normal_hint=(-1, 0, 0))
    ops_bk_t = [dict(u0=0.8 + c * 2.0, u1=2.0 + c * 2.0, za=4.9 + fl * 3.2, zb=6.4 + fl * 3.2, depth=0.26, kind='window',
                     style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']) for fl in range(4) for c in range(2)]
    b.build_carved_wall((19.0, D + 0.16, 0), (-1, 0, 0), (0, 1, 0), 4.6, 0.0, 20.9, 'plaster_party_weathered', ops_bk_t, m, uv_scale=6.5)
    ops_bk_r = [dict(u0=1.8 + c * 3.4, u1=3.1 + c * 3.4, za=4.9 + fl * 3.2, zb=6.4 + fl * 3.2, depth=0.26, kind='window',
                     style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_brown']) for fl in range(4) for c in range(2)]
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W - 19.0, 0.0, 17.4, 'plaster_party_weathered', ops_bk_r, m, uv_scale=6.5)
    b.build_carved_wall((14.4, D, 0), (-1, 0, 0), (0, 1, 0), 14.4, 0.0, 17.0, 'plaster_party_weathered', [], m, uv_scale=6.5)

    # Parapets + Moroccan terracotta pitched perimeter roof + 3 crisp 3D rooftop dishes!
    b.add_parapet([(0, 0), (5.2, 0), (5.2, D), (0, D)], 17.4, 0.65, m_w, thickness=0.26)
    b.add_parapet([(5.2, 0), (14.4, 0), (14.4, D), (5.2, D)], 17.0, 0.65, m_yel, thickness=0.26)
    b.add_parapet([(14.4, -0.24), (19.0, -0.24), (19.0, D + 0.16), (14.4, D + 0.16)], 20.9, 0.55, m_w, thickness=0.26)
    b.add_parapet([(19.0, 0), (W, 0), (W, D), (19.0, D)], 17.4, 0.65, m_ter, thickness=0.26)
    b.add_pitched_perimeter_roof(0.25, 0.25, 14.15, D - 0.25, 17.45, 0.95, m['roof_terra'], inset=2.2)
    b.add_pitched_perimeter_roof(19.25, 0.25, W - 0.25, D - 0.25, 17.45, 0.95, m['roof_terra'], inset=2.1)
    for dx, dy in ((8.5, 2.0), (11.5, 2.0), (22.5, 2.0), (25.2, 5.8)):
        b.add_satellite_dish(dx, dy, 17.45, -20, m, radius=0.42, dish_mat=m['dish_white'])
    return b.export_glb(OUT_DIR / 'quatre_couleurs.glb')


# ==============================================================================
# 9. B29 rangee_pastel (35.0 x 13.0 x 20.0 m)
# ==============================================================================
def build_rangee_pastel():
    b = HDBuilder('rangee_pastel')
    m = b.preset_mats()
    m_char = b.mat_plaster('plaster_charcoal')
    m_yel = b.mat_plaster('plaster_yellow')
    m_grey = b.mat_plaster('plaster_grey_pale')
    m_salm = b.mat_plaster('plaster_salmon')
    m_offw = b.mat_plaster('plaster_offwhite')
    m_crm = b.mat_plaster('plaster_cream')

    W, D = 35.0, 12.8
    # Ground floor dark commercial plinth (0..3.85 m) with TRUE CARVED shopfronts — ZERO painted trees!
    ops_gf = [dict(u0=0.6 + i * 3.78, u1=3.95 + i * 3.78, za=0.0, zb=3.55, depth=0.34, kind='shop',
                   shop_kind='shutter' if i in (2, 6, 8) else 'glazed',
                   shutter_mat=m['shutter_light'] if i == 6 else m['shutter_grey']) for i in range(9)]
    ops_gr = [dict(u0=sy, u1=sy + 3.2, za=0.0, zb=3.55, depth=0.34, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'])
              for sy in (1.2, 5.2, 9.0)]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W, 0.0, 3.85, 'plaster_charcoal', ops_gf, m, uv_scale=4.5)
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 0.0, 3.85, 'plaster_charcoal', ops_gr, m, uv_scale=4.5)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 0.0, 3.85, 'plaster_charcoal', [], m, uv_scale=4.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 0.0, 3.85, 'plaster_charcoal', [], m, uv_scale=4.5)

    # 5 pastel vertical modules with DEEPLY CARVED SHADOWED LOGGIAS (1.25 m deep!) + crisp parapets!
    mods = [
        (0.0, 4.6, 17.6, 'plaster_yellow', m_yel),
        (4.6, 11.4, 18.0, 'plaster_grey_pale', m_grey),
        (11.4, 19.2, 18.4, 'plaster_salmon', m_salm),
        (19.2, 26.8, 18.6, 'plaster_offwhite', m_offw),
        (26.8, W, 19.1, 'plaster_cream', m_crm),
    ]
    for x0, x1, ht, preset, mat_b in mods:
        bw = x1 - x0
        ops = []
        for fl in range(4):
            zf = 3.85 + fl * 3.45
            if x0 == 0.0:
                ops.append(dict(u0=0.45, u1=bw - 0.45, za=zf + 0.12, zb=zf + 2.95, depth=1.20, kind='loggia', proj=0.35,
                                parapet_mat=mat_b, solid_h=0.82, rail_h=1.02, rail_style='bars_h', n_bars=2))
            elif x0 == 4.6:
                ops.append(dict(u0=0.65, u1=2.50, za=zf + 0.90, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
                ops.append(dict(u0=3.10, u1=bw - 0.40, za=zf + 0.12, zb=zf + 2.95, depth=1.25, kind='loggia', proj=0.35,
                                parapet_mat=mat_b, solid_h=0.82, rail_h=1.02, rail_style='bars_h', n_bars=2))
            elif x0 == 11.4:
                ops.append(dict(u0=0.40, u1=4.05, za=zf + 0.12, zb=zf + 2.95, depth=1.25, kind='loggia', proj=0.40,
                                parapet_mat=mat_b, solid_h=0.85, rail_h=1.04, rail_style='bars_h', n_bars=2))
                ops.append(dict(u0=4.95, u1=6.95, za=zf + 0.90, zb=zf + 2.65, depth=0.28, kind='window', style='double',
                                glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.55 if fl == 2 else 0.0)))
            elif x0 == 19.2:
                ops.append(dict(u0=0.45, u1=4.40, za=zf + 0.12, zb=zf + 2.95, depth=1.30, kind='loggia', proj=0.40,
                                parapet_mat=mat_b, solid_h=0.80, rail_h=1.02, rail_style='bars_h', n_bars=2))
                ops.append(dict(u0=5.05, u1=7.05, za=zf + 0.90, zb=zf + 2.65, depth=0.28, kind='window', style='double',
                                glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.75 if fl == 3 else 0.0)))
            else:
                ops.append(dict(u0=1.25, u1=4.65, za=zf + 0.90, zb=zf + 2.65, depth=0.30, kind='window', style='triple',
                                glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.75 if fl == 3 else 0.0)))
        b.build_carved_wall((x0, 0, 0), (1, 0, 0), (0, -1, 0), bw, 3.85, ht, preset, ops, m, uv_scale=5.5)
        b.add_poly([(x0, 0, ht), (x1, 0, ht), (x1, D, ht), (x0, D, ht)], m['roof_conc'], uv_scale=5.0, normal_hint=(0, 0, 1))
        b.add_parapet([(x0, 0), (x1, 0), (x1, D), (x0, D)], ht, 0.75, mat_b, thickness=0.28)
    # Framing pilasters & corner cornice molding
    for px in (4.5, 11.3, 15.6, 19.1, 26.7):
        b.add_box(px - 0.16, -0.18, 3.85, px + 0.16, 0.04, 18.6, m_offw, uv_scale=4.0)
    b.add_box(26.7, -0.28, 18.95, W + 0.22, 0.25, 19.38, m_crm, uv_scale=4.0)

    # Right corner return facade (X=W): DEEPLY CARVED CORNER LOGGIAS with dark perforated privacy screens (matches Bâtiment 11!)
    ops_r = []
    for fl in range(4):
        zf = 3.85 + fl * 3.45
        ops_r.append(dict(u0=1.0, u1=5.4, za=zf + 0.12, zb=zf + 2.95, depth=1.35, kind='loggia', proj=0.30,
                          parapet_mat=m_crm, solid_h=0.68, rail_h=1.02, rail_style='bars_v',
                          screen_mat=m['perf_screen'] if fl in (0, 1, 2) else None))
        ops_r.append(dict(u0=7.0, u1=9.6, za=zf + 0.90, zb=zf + 2.65, depth=0.28, kind='window', style='double',
                          glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
    b.build_carved_wall((W, 0, 0), (0, 1, 0), (1, 0, 0), D, 3.85, 19.1, 'plaster_cream', ops_r, m, uv_scale=5.5)
    b.add_quad((0, D, 3.85), (0, 0, 3.85), (0, 0, 17.6), (0, D, 17.6), m_yel, uv_scale=5.5, normal_hint=(-1, 0, 0))

    # Clean Carved Rear facade (Y=D) matching Façade arrière!
    ops_bk = []
    for fl in range(4):
        zf = 3.85 + fl * 3.45
        for rx in (3.0, 9.5, 24.5, 30.0):
            ops_bk.append(dict(u0=rx, u1=rx + 2.2, za=zf + 0.90, zb=zf + 2.60, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))
        for bx in (14.2, 19.2):
            ops_bk.append(dict(u0=bx, u1=bx + 3.4, za=zf + 0.12, zb=zf + 2.85, depth=1.10, kind='loggia',
                               parapet_mat=m_crm, solid_h=0.72, rail_h=1.0))
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 3.85, 18.0, 'plaster_cream', ops_bk, m, uv_scale=5.5)

    # 3 detailed rooftop stair bulkheads with roof overhang, steel door & AC unit
    for bx, z0 in ((6.0, 18.0), (18.0, 18.4), (28.0, 19.1)):
        b.add_roof_bulkhead(bx, 4.5, z0, bx + 4.5, 9.2, 20.0, m_offw, m)
    return b.export_glb(OUT_DIR / 'rangee_pastel.glb')


# ==============================================================================
# 10. B07 barre_blanche (59.6 x 16.2 x 20.9 m)
# ==============================================================================
def build_barre_blanche():
    b = HDBuilder('barre_blanche')
    m = b.preset_mats()
    m_w = b.mat_plaster('plaster_white')
    m_w_trim = b.mat_arch_trim('M_ArchWhite') if hasattr(b, 'mat_arch_trim') else m_w
    m_char = b.mat_plaster('plaster_charcoal')

    W, D = 58.6, 14.8
    CH = 2.8
    fp = [(0, 0), (W - CH, 0), (W, CH), (W, D), (0, D)]

    # Ground floor dark charcoal commercial plinth (0..3.8 m) with TRUE CARVED shopfronts + 45-deg glazed corner entrance!
    m_char_prot = b.mat_solid('M_CornerCharcoal', (0.19, 0.21, 0.23), rough=0.82)
    b.add_prism(fp, 0.0, 3.8, m_char_prot, mat_top=m_w_trim, uv_scale=4.5, cap_bottom=True, skip_edges=(0, 1, 2, 3, 4))
    cham_len_g = math.hypot(CH, CH)
    ops_ch_g = [dict(u0=0.45, u1=cham_len_g - 0.45, za=0.0, zb=3.45, depth=0.38, kind='shop', shop_kind='glazed', frame_mat=m['frame_alum'])]
    b.build_carved_wall((W - CH, 0, 0), (CH / cham_len_g, CH / cham_len_g, 0), (1 / math.sqrt(2), -1 / math.sqrt(2), 0),
                        cham_len_g, 0.0, 3.8, m_char_prot, ops_ch_g, m, uv_scale=4.5)
    b.add_quad((W, D, 0), (0, D, 0), (0, D, 3.8), (W, D, 3.8), m_char, uv_scale=5.0, normal_hint=(0, 1, 0))
    b.add_quad((0, D, 0), (0, 0, 0), (0, 0, 3.8), (0, D, 3.8), m_char, uv_scale=5.0, normal_hint=(-1, 0, 0))
    ops_gf = [dict(u0=1.0 + i * 4.55, u1=4.8 + i * 4.55, za=0.0, zb=3.45, depth=0.34, kind='shop',
                   shop_kind='glazed' if i in (1, 4, 7, 10) else 'shutter', shutter_mat=m['shutter_grey']) for i in range(11)]
    ops_gr = [dict(u0=sy, u1=sy + 3.8, za=0.0, zb=3.45, depth=0.34, kind='shop', shop_kind='glazed') for sy in (0.6, 5.6)]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W - CH, 0.0, 3.8, 'plaster_charcoal', ops_gf, m, uv_scale=4.5)
    b.build_carved_wall((W, CH, 0), (0, 1, 0), (1, 0, 0), D - CH, 0.0, 3.8, 'plaster_charcoal', ops_gr, m, uv_scale=4.5)

    # Crisp BRIGHT WHITE upper 5 residential floors (3.8..19.3 m, 5 x 3.1 m) with DEEP CARVED LOGGIAS & WINDOWS!
    ops_fr, ops_rs, ops_ls, ops_bk = [], [], [], []
    for mod in range(4):
        mx = 1.4 + mod * 12.1
        # Crisp projecting white frame walls framing each sculpted balcony module (protected pure white!)
        b.add_box(mx, -0.82, 3.8, mx + 0.34, 0.04, 20.1, m_w_trim, uv_scale=4.5)
        b.add_box(mx + 4.8, -0.82, 3.8, mx + 5.14, 0.04, 20.1, m_w_trim, uv_scale=4.5)
        for fl in range(5):
            zf = 3.8 + fl * 3.1
            ops_fr.append(dict(u0=mx + 0.36, u1=mx + 4.78, za=zf + 0.08, zb=zf + 2.82, depth=1.15, kind='loggia', proj=0.80,
                               parapet_mat=m_w_trim, rail_mat=m['iron_white'], rail_h=1.0, rail_style='bars_h', n_bars=4))
            ops_fr.append(dict(u0=mx + 6.0, u1=mx + 8.05, za=zf + 0.85, zb=zf + 2.50, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.65 if fl % 2 == 0 else 0.0)))
            ops_fr.append(dict(u0=mx + 8.8, u1=mx + 10.85, za=zf + 0.85, zb=zf + 2.50, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))

    # Chamfered right corner: deep recessed corner openings + wide cantilevered white balconies + EMERALD GREEN VERANDA!
    corner_path = [(50.2, 0.0), (W - CH, 0.0), (W, CH), (W, 13.4)]
    for fl in range(5):
        zf = 3.8 + fl * 3.1
        ops_fr.append(dict(u0=51.0, u1=55.0, za=zf + 0.12, zb=zf + 2.75, depth=0.90, kind='loggia', rail_h=0.0))
        ops_rs.append(dict(u0=1.2, u1=9.2, za=zf + 0.12, zb=zf + 2.75, depth=0.90, kind='loggia', rail_h=0.0))
        b.add_balcony(corner_path, zf + 0.08, 0.22, 1.35, m_w_trim, m['iron_white'], rail_h=1.0, rail_style='bars_h', n_bars=4)
        if fl == 2:
            # ICONIC EMERALD-GREEN GLASS VERANDA seated 100% SOLIDLY between floor-2 and floor-3 balcony slabs!
            outer_v = [(50.2, -1.30), (W - CH + 0.55, -1.30), (W + 1.30, CH - 0.55), (W + 1.30, 13.4)]
            z0, z1 = zf + 1.08, zf + 2.98
            for i in range(len(outer_v) - 1):
                p1, p2 = outer_v[i], outer_v[i + 1]
                dx, dy = p2[0] - p1[0], p2[1] - p1[1]
                seg = math.hypot(dx, dy); nh = (dy / seg, -dx / seg, 0)
                b.add_quad((p1[0], p1[1], z0), (p2[0], p2[1], z0), (p2[0], p2[1], z1), (p1[0], p1[1], z1),
                           m['glass_green'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=nh)
                nm_ = max(2, int(round(seg / 1.5)))
                for k in range(nm_ + 1):
                    t = k / nm_
                    b.add_oriented_box((p1[0] + dx * t, p1[1] + dy * t, z0), (dx, dy, 0), nh, (0, 0, 1), 0.055, 0.06, z1 - z0, m['frame_white'])
            b.add_strip_wall(outer_v, z0, z0 + 0.06, 0.08, m['frame_white'])
            b.add_strip_wall(outer_v, z1 - 0.06, z1, 0.08, m['frame_white'])

        # Clean Left gable single column + Rear 8 columns
        ops_ls.append(dict(u0=6.4, u1=8.6, za=zf + 0.85, zb=zf + 2.50, depth=0.28, kind='window', style='double',
                           glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=(0.55 if fl % 2 == 1 else 0.0)))
        for col in range(8):
            rx = 4.2 + col * 6.8
            ops_bk.append(dict(u0=rx, u1=rx + 2.1, za=zf + 0.85, zb=zf + 2.48, depth=0.28, kind='window', style='double',
                               glass_mat=m['glass_dark'], frame_mat=m['frame_white']))

    # Chamfer diagonal wall face (clean carved corner balcony doors behind the cantilevered slabs!)
    cham_len = math.hypot(CH, CH)
    ops_ch = [dict(u0=0.85, u1=cham_len - 0.85, za=3.8 + fl * 3.1 + 0.14, zb=3.8 + fl * 3.1 + 2.60, depth=0.35, kind='window',
                   style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False) for fl in range(5)]
    b.build_carved_wall((W - CH, 0, 0), (CH / cham_len, CH / cham_len, 0), (1 / math.sqrt(2), -1 / math.sqrt(2), 0),
                        cham_len, 3.8, 19.3, m_w_trim, ops_ch, m, uv_scale=5.0)
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W - CH, 3.8, 19.3, 'plaster_white', ops_fr, m, uv_scale=6.0)
    b.build_carved_wall((W, CH, 0), (0, 1, 0), (1, 0, 0), D - CH, 3.8, 19.3, 'plaster_white', ops_rs, m, uv_scale=6.0)
    b.build_carved_wall((0, D, 0), (0, -1, 0), (-1, 0, 0), D, 3.8, 19.3, 'plaster_white', ops_ls, m, uv_scale=6.0)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 3.8, 19.3, 'plaster_white', ops_bk, m, uv_scale=6.0)

    # Top cantilevered roof canopy over chamfered corner + roof terrace + parapets + detailed stair bulkheads
    b.add_balcony(corner_path, 19.38, 0.28, 1.35, m_w_trim, m['iron_white'], rail_h=0.0)
    b.add_poly([(p[0], p[1], 19.3) for p in fp], m['roof_conc'], uv_scale=5.5, normal_hint=(0, 0, 1))
    b.add_parapet(fp, 19.3, 0.95, m_w_trim, thickness=0.30)
    for bx in (14.0, 38.0, 50.0):
        b.add_roof_bulkhead(bx, 5.2, 19.3, bx + 5.2, 10.2, 20.9, m_w_trim, m)
    return b.export_glb(OUT_DIR / 'barre_blanche.glb')


# ==============================================================================
# 11. B12 blanc_palmiers (46.5 x 15.6 x 23.4 m)
# ==============================================================================
def build_blanc_palmiers():
    b = HDBuilder('blanc_palmiers')
    m = b.preset_mats()
    m_char = b.mat_plaster('plaster_charcoal')
    m_w = b.mat_plaster('plaster_white')
    m_w_ao = b.mat_arch_trim('M_CornerCurveAO', ao=0.88) if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_white', ao=0.65)
    m_crm = b.mat_arch_trim('M_ArchCream') if hasattr(b, 'mat_arch_trim') else b.mat_plaster('plaster_cream')
    m_bg = b.mat_plaster('plaster_beige')

    W, D = 45.6, 14.8
    R_C = 3.5
    arc_c = b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=18)
    fp = [(0, 0)] + arc_c + [(W, D), (0, D)]

    # Ground floor sleek dark charcoal commercial gallery (0..4.0 m) — with 3D recessed curved corner shutters!
    m_char_c = b.mat_solid('M_CornerCharcoal', (0.16, 0.17, 0.19), rough=0.78)
    b.add_prism(fp, 0.0, 4.0, m_char_c, mat_top=m_crm, uv_scale=4.5, cap_bottom=True, skip_edges=(0, 19, 20, 21))
    b.add_quad((W, D, 0), (0, D, 0), (0, D, 4.0), (W, D, 4.0), m_char, uv_scale=5.0, normal_hint=(0, 1, 0))
    b.add_quad((0, D, 0), (0, 0, 0), (0, 0, 4.0), (0, D, 4.0), m_char, uv_scale=5.0, normal_hint=(-1, 0, 0))
    for ang_d in (-64, -26):
        rad = math.radians(ang_d)
        nx, ny = math.cos(rad), math.sin(rad)
        tx, ty = -ny, nx
        cx_d = (W - R_C) + (R_C + 0.03) * nx
        cy_d = R_C + (R_C + 0.03) * ny
        # 3D frame, upper steel caisson, guide rails, shutter curtain & bottom T-bar
        b.add_oriented_box((cx_d - tx * 0.90 - nx * 0.06, cy_d - ty * 0.90 - ny * 0.06, 3.22), (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 1.80, 0.12, 0.34, m['frame_dark'])
        b.add_oriented_box((cx_d - tx * 0.90 - nx * 0.04, cy_d - ty * 0.90 - ny * 0.04, 0.0), (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 0.08, 0.10, 3.24, m['frame_dark'])
        b.add_oriented_box((cx_d + tx * 0.82 - nx * 0.04, cy_d + ty * 0.82 - ny * 0.04, 0.0), (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 0.08, 0.10, 3.24, m['frame_dark'])
        b.add_quad((cx_d - tx * 0.82, cy_d - ty * 0.82, 0.06), (cx_d + tx * 0.82, cy_d + ty * 0.82, 0.06),
                   (cx_d + tx * 0.82, cy_d + ty * 0.82, 3.22), (cx_d - tx * 0.82, cy_d - ty * 0.82, 3.22),
                   m['shutter_brown'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(nx, ny, 0))
        b.add_oriented_box((cx_d - tx * 0.82 + nx * 0.01, cy_d - ty * 0.82 + ny * 0.01, 0.06), (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 1.64, 0.06, 0.10, m['frame_dark'])
    ops_gf = [dict(u0=0.8 + i * 4.05, u1=4.25 + i * 4.05, za=0.0, zb=3.60, depth=0.35, kind='shop',
                   shop_kind='shutter' if i in (2, 5, 8) else 'glazed',
                   shutter_mat=m['shutter_brown'] if i == 8 else m['shutter_grey']) for i in range(10)]
    ops_gr = [dict(u0=sy, u1=sy + 3.8, za=0.0, zb=3.60, depth=0.35, kind='shop', shop_kind='shutter', shutter_mat=m['shutter_grey'])
              for sy in (0.7, 5.7)]
    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), W - R_C, 0.0, 4.0, 'plaster_charcoal', ops_gf, m, uv_scale=4.5)
    b.build_carved_wall((W, R_C, 0), (0, 1, 0), (1, 0, 0), D - R_C, 0.0, 4.0, 'plaster_charcoal', ops_gr, m, uv_scale=4.5)

    # 3 sculpted tone sections along main boulevard + grand Art Deco rounded corner tower!
    ops_s1, ops_s2, ops_s3, ops_rs, ops_bk = [], [], [], [], []
    for fl in range(5):
        zf = 4.0 + fl * 3.30
        # Section 1 (0..14.2 cream): deep carved balcony + tall dark-framed French casements
        ops_s1.append(dict(u0=1.4, u1=3.5, za=zf + 0.80, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        ops_s1.append(dict(u0=4.4, u1=8.5, za=zf + 0.10, zb=zf + 2.95, depth=1.25, kind='loggia', proj=0.35,
                           parapet_mat=m_crm, solid_h=0.72, rail_h=1.02, rail_style='bars_v'))
        ops_s1.append(dict(u0=9.6, u1=11.8, za=zf + 0.80, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        # Section 2 (14.2..26.8 beige): deep carved balcony + paired tall windows
        ops_s2.append(dict(u0=0.8, u1=5.4, za=zf + 0.10, zb=zf + 2.95, depth=1.25, kind='loggia', proj=0.38,
                           parapet_mat=m_bg, solid_h=0.72, rail_h=1.02, rail_style='bars_v'))
        ops_s2.append(dict(u0=6.6, u1=8.5, za=zf + 0.80, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        ops_s2.append(dict(u0=9.4, u1=11.3, za=zf + 0.80, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        # Section 3 (26.8..W-R_C white): paired tall windows + deep balcony flanking the monumental corner pilaster!
        ops_s3.append(dict(u0=1.0, u1=2.9, za=zf + 0.80, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        ops_s3.append(dict(u0=3.8, u1=5.7, za=zf + 0.80, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        ops_s3.append(dict(u0=6.6, u1=11.1, za=zf + 0.10, zb=zf + 2.95, depth=1.30, kind='loggia', proj=0.40,
                           parapet_mat=m_w, solid_h=0.70, rail_h=1.02, rail_style='bars_v'))

        # ICONIC CURVED CORNER BALCONIES (smooth 16-seg arc + ornate black vertical railings + FLUSH curved French doors!)
        b.add_balcony(arc_c, zf + 0.12, 0.22, 1.15, m_crm, m['iron_black'], rail_h=1.02, rail_style='bars_v')
        for ang_d in (-64, -26):
            rad = math.radians(ang_d)
            nx, ny = math.cos(rad), math.sin(rad)
            tx, ty = -ny, nx
            cx_d = (W - R_C) + (R_C + 0.04) * nx
            cy_d = R_C + (R_C + 0.04) * ny
            b.add_oriented_box((cx_d - tx * 0.65 - nx * 0.08, cy_d - ty * 0.65 - ny * 0.08, zf + 0.14),
                               (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 1.30, 0.10, 2.52, m['frame_dark'])
            b.add_quad((cx_d - tx * 0.56, cy_d - ty * 0.56, zf + 0.20), (cx_d + tx * 0.56, cy_d + ty * 0.56, zf + 0.20),
                       (cx_d + tx * 0.56, cy_d + ty * 0.56, zf + 2.58), (cx_d - tx * 0.56, cy_d - ty * 0.56, zf + 2.58),
                       m['glass_dark'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=(nx, ny, 0))
            b.add_oriented_box((cx_d - tx * 0.025, cy_d - ty * 0.025, zf + 0.20), (tx, ty, 0), (nx, ny, 0), (0, 0, 1), 0.05, 0.03, 2.38, m['frame_dark'])

        # Right return wing (X=W, Y=R_C..D): deep carved balcony + window matching Vue d'angle arrière
        ops_rs.append(dict(u0=1.6, u1=6.1, za=zf + 0.10, zb=zf + 2.95, depth=1.25, kind='loggia', proj=0.35,
                           parapet_mat=m_w, solid_h=0.70, rail_h=1.02, rail_style='bars_v'))
        ops_rs.append(dict(u0=7.3, u1=9.6, za=zf + 0.80, zb=zf + 2.65, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_dark']))
        # Clean Rear (Y=D): 6 carved columns
        for col in range(6):
            rx = 4.2 + col * 7.2
            ops_bk.append(dict(u0=rx, u1=rx + 2.1, za=zf + 0.85, zb=zf + 2.60, depth=0.28, kind='window', style='double', glass_mat=m['glass_dark'], frame_mat=m['frame_white']))

    b.build_carved_wall((0, 0, 0), (1, 0, 0), (0, -1, 0), 14.2, 4.0, 20.0, 'plaster_cream', ops_s1, m, uv_scale=5.5)
    b.build_carved_wall((14.2, 0, 0), (1, 0, 0), (0, -1, 0), 12.6, 4.0, 20.5, 'plaster_beige', ops_s2, m, uv_scale=5.5)
    b.build_carved_wall((26.8, 0, 0), (1, 0, 0), (0, -1, 0), (W - R_C) - 26.8, 4.0, 21.0, 'plaster_white', ops_s3, m, uv_scale=5.5)
    b.build_carved_wall((W, R_C, 0), (0, 1, 0), (1, 0, 0), D - R_C, 4.0, 21.0, 'plaster_white', ops_rs, m, uv_scale=5.5)
    b.build_carved_wall((W, D, 0), (-1, 0, 0), (0, 1, 0), W, 4.0, 20.5, 'plaster_cream', ops_bk, m, uv_scale=5.5)
    b.add_quad((0, D, 4.0), (0, 0, 4.0), (0, 0, 20.0), (0, D, 20.0), m_crm, uv_scale=5.5, normal_hint=(-1, 0, 0))
    # Shadowed curved corner backdrop behind balconies (arc-length UVs -> ZERO 45-deg seam!)
    s_ac = 0.0
    for i in range(len(arc_c) - 1):
        p1, p2 = arc_c[i], arc_c[i + 1]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1]); nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0)
        b.add_quad((p1[0], p1[1], 4.0), (p2[0], p2[1], 4.0), (p2[0], p2[1], 21.0), (p1[0], p1[1], 21.0), m_w_ao,
                   uvs=[(s_ac / 4.5, 0), ((s_ac + seg) / 4.5, 0), ((s_ac + seg) / 4.5, 17.0 / 4.5), (s_ac / 4.5, 17.0 / 4.5)], normal_hint=nh)
        s_ac += seg

    # Monumental fluted Art Deco corner pilasters & sculpted stepped Neo-Moorish parapet crown!
    b.add_box(W - R_C - 0.9, -0.35, 4.0, W - R_C + 0.15, 0.15, 22.9, m_crm, uv_scale=4.0)
    b.add_box(W - 0.15, R_C - 0.15, 4.0, W + 0.35, R_C + 0.9, 22.9, m_crm, uv_scale=4.0)
    crown_arc = b.arc_pts(W - R_C, R_C, R_C + 0.38, -90, 0, segs=18)
    crown_lip = b.arc_pts(W - R_C, R_C, R_C + 0.50, -90, 0, segs=18)
    b.add_strip_wall(crown_arc, 21.4, 22.85, 0.48, m_crm, uv_scale=3.5)
    b.add_strip_wall(crown_lip, 21.35, 21.55, 0.22, m_crm, uv_scale=3.5)
    b.add_strip_wall(crown_lip, 22.70, 22.94, 0.24, m_crm, uv_scale=3.5)
    b.add_poly([(p[0], p[1], 20.5) for p in fp], m['roof_conc'], uv_scale=5.5, normal_hint=(0, 0, 1))
    b.add_parapet(fp, 20.5, 1.35, m_w, mat_cap=m_crm, thickness=0.34)
    for bx in (8.0, 21.5, 34.5):
        b.add_roof_bulkhead(bx, 4.8, 20.5, bx + 5.6, 10.4, 23.4, m_crm, m)
    return b.export_glb(OUT_DIR / 'blanc_palmiers.glb')


if __name__ == '__main__':
    build_quatre_couleurs()
    build_rangee_pastel()
    build_barre_blanche()
    build_blanc_palmiers()
