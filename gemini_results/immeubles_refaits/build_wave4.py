"""Wave 4 rebuilt buildings: B27 pluriel, B30 residence_beige_angle, B31 saham.
Run inside Blender:
    blender -b --python C:/dev/game/gemini_results/immeubles_refaits/build_wave4.py
"""
import sys, math
from pathlib import Path
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit import BuildingBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 12. B27 pluriel (42.2 x 15.1 x 23.5 m)
# ==============================================================================
def build_pluriel():
    b = BuildingBuilder('pluriel')
    m = b.preset_mats()
    m_char = b.mat_plaster('plaster_charcoal')
    m_crm = b.mat_plaster('plaster_cream')
    m_beige = b.mat_plaster('plaster_beige')
    m_offw = b.mat_plaster('plaster_offwhite')

    W, D = 41.8, 14.2
    # Iconic grand chamfered central corner bay (X=18.2..25.6, projecting forward to Y=-1.1m with 45-deg chamfers!)
    fp = [
        (0.0, 0.0), (16.8, 0.0), (18.4, -1.05), (25.4, -1.05), (27.0, 0.0),
        (W, 0.0), (W, D), (0.0, D)
    ]

    # Ground floor dark commercial plinth (0..4.1 m) — ZERO smeared palm trees!
    b.add_prism(fp, 0.0, 4.1, m_char, mat_top=m_crm, uv_scale=4.0, cap_bottom=True)
    # Left & right wing shopfronts
    for sx in (0.8, 4.6, 8.4, 12.4, 28.0, 32.0, 36.2):
        kind = 'glazed' if sx in (4.6, 12.4, 32.0) else 'shutter'
        b.add_shopfront((sx, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.3, 3.65, m, kind=kind, pier_mat=m_char, shutter_mat=m['shutter_grey'])
    # Center Pluriel corner entrance (X=18.9..24.9, Y=-1.05) + BOTH crisp Pluriel signs!
    b.add_shopfront((19.0, -1.05, 0.0), (1, 0, 0), (0, -1, 0), 5.8, 2.75, m, kind='shutter', pier_mat=m_char, shutter_mat=m['shutter_grey'])
    b.add_sign_panel((18.9, -1.05, 2.75), (1, 0, 0), (0, -1, 0), 6.0, 1.35, 'sign_pluriel_dark.jpg', 'M_SignPlurielDark')
    b.add_sign_panel((19.4, -1.05, 4.25), (1, 0, 0), (0, -1, 0), 5.0, 1.05, 'sign_pluriel_white.jpg', 'M_SignPlurielWhite')
    # Right side ground bays
    for sy in (1.5, 6.2, 10.2):
        b.add_shopfront((W, sy, 0.0), (0, 1, 0), (1, 0, 0), 3.3, 3.65, m, kind='shutter', pier_mat=m_char, shutter_mat=m['shutter_grey'])

    # Upper 5 floors (Z = 4.1..20.6 m, 5 x 3.3 m): slightly contrasting warm cream/offwhite wings + sculpted central corner tower
    b.add_box(0.0, 0.0, 4.1, 16.8, D, 20.1, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_prism([(16.8, 0.0), (18.4, -1.05), (25.4, -1.05), (27.0, 0.0), (27.0, D), (16.8, D)],
                4.1, 21.2, m_offw, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_box(27.0, 0.0, 4.1, W, D, 20.6, m_crm, mat_top=m['roof_conc'], uv_scale=4.5)

    # Stepped parapets + sculpted Art Deco cornice crown on central tower
    b.add_parapet([(0, 0), (16.8, 0), (16.8, D), (0, D)], 20.1, 1.0, m_beige, thickness=0.30)
    b.add_parapet([(16.8, 0.0), (18.4, -1.05), (25.4, -1.05), (27.0, 0.0), (27.0, D), (16.8, D)],
                  21.2, 1.25, m_offw, mat_cap=m_crm, thickness=0.34)
    b.add_parapet([(27.0, 0), (W, 0), (W, D), (27.0, D)], 20.6, 1.05, m_crm, thickness=0.30)

    # Vertical framing pilasters on central Pluriel corner tower
    for px in (18.3, 25.0):
        b.add_box(px, -1.25, 4.1, px + 0.55, -0.95, 22.45, m_crm, uv_scale=3.5)

    for fl in range(5):
        zf = 4.1 + fl * 3.30
        # Central Pluriel tower: 2 crisp paired tall casement windows (skip lowest Z overlap with white sign)
        z_win = zf + 1.35 if fl == 0 else zf + 0.85
        h_win = 1.45 if fl == 0 else 1.80
        for wx in (19.4, 22.4):
            sh = 0.55 if (fl in (1, 3) and wx > 21) else 0.0
            b.add_window((wx, -1.05, z_win), (1, 0, 0), (0, -1, 0), 2.0, h_win, m, style='double',
                         wall_mat=m_offw, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=sh)

        # Flanking recessed/projecting balconies on BOTH sides of central tower!
        for bx0, bx1, mw in ((13.0, 16.8, m_beige), (27.0, 31.2, m_crm)):
            b.add_balcony([(bx0, 0), (bx1, 0)], zf + 0.08, 0.18, 0.95, mw, m['iron_black'], rail_h=1.0, solid_h=0.58, rail_style='bars_h', n_bars=2)
            b.add_window((bx0 + 0.45, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), bx1 - bx0 - 0.9, 2.40, m, style='french',
                         wall_mat=mw, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)

        # Left wing (0..12.8): alternating balconies & recessed window bays
        b.add_window((1.4, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), 2.1, 1.75, m, style='double',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        b.add_balcony([(4.4, 0), (8.4, 0)], zf + 0.08, 0.18, 0.85, m_beige, m['iron_black'], rail_h=1.0, solid_h=0.65, rail_style='bars_h', n_bars=2)
        b.add_window((4.9, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), 3.0, 2.40, m, style='french',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((9.4, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), 2.2, 1.75, m, style='double',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Right wing (31.6..W): window bay + end balcony
        b.add_window((32.4, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), 2.2, 1.75, m, style='double',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        b.add_balcony([(35.6, 0), (40.8, 0)], zf + 0.08, 0.18, 0.90, m_crm, m['iron_black'], rail_h=1.0, solid_h=0.65, rail_style='bars_h', n_bars=2)
        b.add_window((36.2, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), 3.8, 2.40, m, style='triple',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)

        # Right side return (X=W): balconies + crisp windows matching Vue d'angle arrière
        b.add_balcony([(W, 2.0), (W, 6.4)], zf + 0.08, 0.18, 0.85, m_crm, m['iron_black'], rail_h=1.0, solid_h=0.65)
        b.add_window((W, 2.6, zf + 0.18), (0, 1, 0), (1, 0, 0), 3.2, 2.40, m, style='french',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((W, 8.6, zf + 0.85), (0, 1, 0), (1, 0, 0), 2.2, 1.75, m, style='double',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Clean Rear facade (Y=D): 6 rhythmic recessed window columns matching Façade arrière
        for col in range(6):
            rx = 5.2 + col * 6.5
            b.add_window((rx, D, zf + 0.85), (-1, 0, 0), (0, 1, 0), 2.1, 1.70, m, style='double',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

    # Clean rooftop stair bulkheads (matches Vue aérienne)
    for bx in (7.0, 19.5, 32.0):
        b.add_box(bx, 4.8, 20.6, bx + 5.2, 10.0, 23.5, m_crm, mat_top=m['roof_conc'], uv_scale=4.0)
    return b.export_glb(OUT_DIR / 'pluriel.glb')


# ==============================================================================
# 13. B30 residence_beige_angle (59.5 x 19.0 x 28.0 m)
# ==============================================================================
def build_residence_beige_angle():
    b = BuildingBuilder('residence_beige_angle')
    m = b.preset_mats()
    m_beige = b.mat_plaster('plaster_beige')
    m_crm = b.mat_plaster('plaster_cream')
    m_salm = b.mat_plaster('plaster_salmon')  # signature central peach/terracotta balcony band!
    m_char = b.mat_plaster('plaster_charcoal')

    W, D = 57.4, 17.8
    CH = 3.2  # Prominent chamfered front-left corner tower!
    fp = [(CH, 0.0), (W, 0.0), (W, D), (0.0, D), (0.0, CH)]

    # Ground floor dark commercial gallery (0..4.2 m) wrapping front + chamfered corner + left side!
    b.add_prism(fp, 0.0, 4.2, m_char, mat_top=m_beige, uv_scale=4.0, cap_bottom=True)
    # Front commercial shop bays
    for i in range(11):
        sx = 4.4 + i * 4.75
        kind = 'glazed' if i in (0, 4, 5, 8) else 'shutter'
        b.add_shopfront((sx, 0, 0.0), (1, 0, 0), (0, -1, 0), 4.1, 3.75, m, kind=kind, pier_mat=m_beige, shutter_mat=m['shutter_grey'])
    # Left side ground shop bays
    for sy in (4.2, 8.8, 13.2):
        b.add_shopfront((0, sy + 3.6, 0.0), (0, -1, 0), (-1, 0, 0), 3.6, 3.75, m, kind='glazed' if sy < 10 else 'shutter', pier_mat=m_beige, shutter_mat=m['shutter_grey'])

    # Upper 7 residential floors (Z = 4.2..25.9 m, 7 x 3.1 m) + stepped parapet (25.9..27.0)
    b.add_prism(fp, 4.2, 25.9, m_beige, mat_top=m['roof_conc'], uv_scale=5.0)
    b.add_parapet(fp, 25.9, 1.1, m_beige, mat_cap=m_crm, thickness=0.34)
    # Slightly raised corner tower parapet at front-left (matches ref hero!)
    b.add_box(0.0, 0.0, 25.9, 8.2, 7.5, 27.6, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)

    for fl in range(7):
        zf = 4.2 + fl * 3.10
        # Front-left chamfered corner tower window column
        b.add_window((4.4, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), 2.3, 1.65, m, style='double',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Left side facade (X=0): PROPER wrap-around balconies (NO floating tabs!) + recessed windows
        b.add_balcony([(0, 10.6), (0, 5.2)], zf + 0.08, 0.18, 1.05, m_beige, m['iron_black'], rail_h=1.0, solid_h=0.68, rail_style='bars_h', n_bars=2)
        b.add_window((0, 9.8, zf + 0.18), (0, -1, 0), (-1, 0, 0), 3.8, 2.35, m, style='triple',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((0, 15.6, zf + 0.85), (0, -1, 0), (-1, 0, 0), 2.4, 1.65, m, style='double',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Main front facade (X=8.2..55.6): rhythmic alternating wide balconies & window bays
        # Including SIGNATURE TERRACOTTA-PEACH BALCONY BAND at X=29.2..38.8!
        front_bays = [
            (8.4, 16.4, m_beige, 'balcony'),
            (17.2, 20.6, m_beige, 'win'),
            (21.4, 28.4, m_beige, 'balcony'),
            (29.2, 38.6, m_salm, 'balcony_accent'),
            (39.4, 42.8, m_beige, 'win'),
            (43.6, 51.6, m_beige, 'balcony'),
            (52.4, 56.6, m_beige, 'corner_r'),
        ]
        for bx0, bx1, bm, kind in front_bays:
            if kind == 'win':
                b.add_window((bx0 + 0.4, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), bx1 - bx0 - 0.8, 1.65, m, style='double',
                             wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
            elif kind == 'corner_r':
                # Cleanly wrapped front-right corner balcony (properly anchored to both front & right wall!)
                b.add_balcony([(bx0, 0), (W, 0), (W, 5.4)], zf + 0.08, 0.20, 0.95, m_beige, m['iron_black'], rail_h=1.0, solid_h=0.68, rail_style='bars_h', n_bars=2)
                b.add_window((bx0 + 0.5, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), 3.0, 2.35, m, style='double',
                             wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
            else:
                sh = 0.85 if kind == 'balcony_accent' else 0.65
                b.add_balcony([(bx0, 0), (bx1, 0)], zf + 0.08, 0.20, 1.05, bm, m['iron_black'], rail_h=1.02, solid_h=sh, rail_style='bars_h', n_bars=2)
                b.add_window((bx0 + 0.6, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), bx1 - bx0 - 1.2, 2.35, m, style='ribbon',
                             wall_mat=m_beige, glass_mat=m['glass_blue'] if (fl == 4 and bx0 < 20) else m['glass_dark'],
                             frame_mat=m['frame_white'], sill=False)

        # Right side facade (X=W, Y=6.8..16.5): 2 clean window columns (ZERO floating tabs!)
        for wy in (7.8, 12.6):
            b.add_window((W, wy, zf + 0.85), (0, 1, 0), (1, 0, 0), 2.4, 1.65, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Clean Rear facade (Y=D, matching VUE ARRIERE): 7 neat columns of recessed windows + 2 central recessed balconies!
        for col in range(7):
            rx = 6.4 + col * 7.6
            b.add_window((rx, D, zf + 0.85), (-1, 0, 0), (0, 1, 0), 2.4, 1.65, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        for bx in (17.5, 36.5):
            b.add_balcony([(bx + 4.4, D), (bx, D)], zf + 0.08, 0.18, 0.85, m_beige, m['iron_black'], rail_h=0.98, solid_h=0.68)

    # Rooftop stair bulkheads (3 neat volumes)
    for bx in (14.0, 29.0, 44.0):
        b.add_box(bx, 6.2, 25.9, bx + 5.8, 12.0, 28.0, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)
    return b.export_glb(OUT_DIR / 'residence_beige_angle.glb')


# ==============================================================================
# 14. B31 saham (41.7 x 21.5 x 35.0 m)
# ==============================================================================
def build_saham():
    b = BuildingBuilder('saham')
    m = b.preset_mats()
    m_crm = b.mat_plaster('plaster_cream')
    m_beige = b.mat_plaster('plaster_beige')
    m_party = b.mat_plaster('plaster_party_weathered')
    m_char = b.mat_plaster('plaster_charcoal')
    m_yel = b.mat_plaster('plaster_yellow')
    m_sign_red = m['awning_red']

    W, D = 40.4, 20.2
    R_C = 2.6  # Iconic rounded front-right corner (Perspective d'angle!)
    arc_c = b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=14)

    # Left slightly lower stepped wing (X=0..9.2, H=30.2m) + Main grand SAHAM corner block (X=9.2..W, H=32.4m)!
    b.add_box(0.0, 0.4, 0.0, 9.2, D, 30.2, m_crm, mat_top=m['roof_conc'], uv_scale=5.0, skip_bottom=True)
    fp_main = [(9.2, 0.0)] + arc_c + [(W, D), (9.2, D)]
    b.add_prism(fp_main, 0.0, 32.4, m_crm, mat_top=m['roof_conc'], uv_scale=5.0, cap_bottom=True)

    # UNIFIED PROPER MOROCCAN TERRACOTTA PERIMETER ROOF (matches Vue aérienne — ZERO tripled slits!!)
    b.add_parapet([(0, 0.4), (9.2, 0.4), (9.2, D), (0, D)], 30.2, 1.0, m_crm, thickness=0.32)
    b.add_parapet(fp_main, 32.4, 1.1, m_crm, mat_cap=m_beige, thickness=0.35)
    b.add_pitched_perimeter_roof(9.6, 0.4, W - 0.6, D - 0.4, 32.45, 1.45, m['roof_terra'], inset=3.2)
    # Clean central rooftop stair & machinery penthouse
    b.add_box(19.5, 6.5, 32.4, 29.5, 13.5, 35.0, m_crm, mat_top=m['roof_conc'], uv_scale=4.5)

    # Ground floor commercial bays (Z = 0..4.3 m)
    # Left dark shopfronts
    b.add_shopfront((0.8, 0.4, 0.0), (1, 0, 0), (0, -1, 0), 3.6, 3.85, m, kind='shutter', pier_mat=m_char, shutter_mat=m['shutter_grey'])
    b.add_shopfront((4.8, 0.4, 0.0), (1, 0, 0), (0, -1, 0), 3.8, 3.85, m, kind='shutter', pier_mat=m_char, shutter_mat=m['shutter_grey'])
    # Orange/red small shop accent (X=9.6..13.2)
    b.add_box(9.5, -0.06, 3.2, 13.4, 0.05, 4.2, m_sign_red)
    b.add_shopfront((9.6, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 3.6, 3.25, m, kind='shutter', pier_mat=m_crm, shutter_mat=m['shutter_grey'])
    # Main SAHAM double wide white-framed shop shutters (X=14.0..28.4)
    b.add_shopfront((14.0, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 6.8, 4.15, m, kind='shutter', pier_mat=m_crm, shutter_mat=m['shutter_light'])
    b.add_shopfront((21.4, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 6.8, 4.15, m, kind='shutter', pier_mat=m_crm, shutter_mat=m['shutter_light'])
    # Yellow right-corner shop fascia (matches ref Façade principale & Perspective d'angle!)
    b.add_box(28.8, -0.06, 2.8, 37.8, 0.05, 4.25, m_yel)
    b.add_shopfront((29.0, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 4.0, 2.95, m, kind='glazed', pier_mat=m_yel)
    b.add_shopfront((33.4, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 4.0, 2.95, m, kind='shutter', pier_mat=m_yel, shutter_mat=m['shutter_grey'])
    # Right side ground bays (X=W)
    for sy in (3.6, 8.6, 13.8):
        b.add_shopfront((W, sy, 0.0), (0, 1, 0), (1, 0, 0), 4.2, 3.85, m, kind='shutter', pier_mat=m_crm, shutter_mat=m['shutter_grey'])

    # CRISP SAHAM & BLUE OFFICE SIGNAGE (front + right side matching Perspective d'angle!)
    b.add_sign_panel((15.2, 0.0, 4.55), (1, 0, 0), (0, -1, 0), 12.2, 1.55, 'sign_saham.jpg', 'M_SignSaham')
    b.add_sign_panel((15.2, 0.0, 9.65), (1, 0, 0), (0, -1, 0), 10.6, 1.45, 'sign_saham_blue.jpg', 'M_SignSahamBlue')
    b.add_sign_panel((W, 5.2, 4.55), (0, 1, 0), (1, 0, 0), 8.2, 1.45, 'sign_saham.jpg', 'M_SignSaham')
    b.add_sign_panel((W, 5.6, 9.65), (0, 1, 0), (1, 0, 0), 7.2, 1.35, 'sign_saham_blue.jpg', 'M_SignSahamBlue')

    # Upper 8 floors (Z = 4.4..31.6 m, 8 x 3.4 m)
    for fl in range(8):
        zf = 4.4 + fl * 3.40
        # Left stepped wing (0..9.2, 7 floors + top terrace loggia)
        if fl < 7:
            for lx in (1.0, 3.6, 6.2):
                b.add_window((lx, 0.4, zf + 0.90), (1, 0, 0), (0, -1, 0), 1.85, 1.65, m, style='double',
                             wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
            # Small corner side balcony seam between left wing & main block (X=8.2..9.6)
            b.add_balcony([(7.8, 0.4), (9.2, 0.4)], zf + 0.10, 0.16, 0.75, m_crm, m['iron_black'], rail_h=0.95, rail_style='bars_h', n_bars=3)
        else:
            b.add_railing([(0.4, 0.45), (8.8, 0.45)], zf + 0.10, 1.0, m['iron_black'], style='bars_v')

        # Main central SAHAM wing (X=9.6..29.6): sleek projecting horizontal cornice bands + wide ribbon glazing!
        b.add_box(9.4, -0.22, zf + 0.0, 37.6, 0.05, zf + 0.24, m_beige, uv_scale=4.0)
        # Skip window behind signs on fl==0 (white SAHAM) and fl==1 (blue sign), place wide ribbon glazing on all others!
        if fl == 0:
            b.add_window((10.4, 0, zf + 1.85), (1, 0, 0), (0, -1, 0), 16.5, 1.25, m, style='ribbon',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        elif fl == 1:
            b.add_window((26.2, 0, zf + 0.95), (1, 0, 0), (0, -1, 0), 3.4, 1.50, m, style='double',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        else:
            b.add_window((12.4, 0, zf + 1.05), (1, 0, 0), (0, -1, 0), 15.8, 1.45, m, style='ribbon',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                         shutter_frac=(0.45 if fl == 5 else 0.0))

        # Right wing before rounded corner (X=29.8..37.2): 2 clean window columns + occasional AC
        for wx in (30.2, 33.8):
            b.add_window((wx, 0, zf + 1.05), (1, 0, 0), (0, -1, 0), 2.4, 1.50, m, style='double',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                         shutter_frac=(0.5 if (fl + int(wx)) % 4 == 0 else 0.0))
        if fl in (2, 4, 6):
            b.add_ac_unit((31.2, 0.0, zf + 0.35), (0, -1, 0), m)

        # Rounded front-right corner continuous subtle horizontal band (smooth 14-seg arc!)
        wrap_out = b.arc_pts(W - R_C, R_C, R_C + 0.22, -90, 0, segs=14)
        b.add_strip_wall(wrap_out, zf, zf + 0.24, 0.28, m_beige, uv_scale=3.5)

        # Right side facade (X=W, Y=3.6..19.2, matching Côté droit & Perspective d'angle!): 4 crisp window columns
        for wy in (3.8, 7.6, 11.4, 15.2):
            if fl == 1 and 5.0 < wy < 12.5:
                continue  # behind blue right-side sign
            b.add_window((W, wy, zf + 1.05), (0, 1, 0), (1, 0, 0), 2.5, 1.50, m, style='double',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Clean Rear facade (Y=D, matching Arrière): weathered plaster + 4 neat columns of recessed windows
        for col in range(4):
            rx = 13.5 + col * 7.2
            b.add_window((rx, D, zf + 1.05), (-1, 0, 0), (0, 1, 0), 2.2, 1.55, m, style='double',
                         wall_mat=m_party, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'])

    # Clean weathered plaster party wall on left gable (Côté gauche)
    b.add_quad((-0.02, D, 0), (-0.02, 0.4, 0), (-0.02, 0.4, 30.2), (-0.02, D, 30.2), m_party, uv_scale=5.5, normal_hint=(-1, 0, 0))
    return b.export_glb(OUT_DIR / 'saham.glb')


if __name__ == '__main__':
    build_pluriel()
    build_residence_beige_angle()
    build_saham()
