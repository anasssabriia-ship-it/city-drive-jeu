"""Wave 3 rebuilt buildings: B28 quatre_couleurs, B29 rangee_pastel, B07 barre_blanche, B12 blanc_palmiers.
Run inside Blender:
    blender -b --python C:/dev/game/gemini_results/immeubles_refaits/build_wave3.py
"""
import sys, math
from pathlib import Path
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit import BuildingBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 8. B28 quatre_couleurs (27.7 x 15.1 x 21.0 m)
# ==============================================================================
def build_quatre_couleurs():
    b = BuildingBuilder('quatre_couleurs')
    m = b.preset_mats()
    m_w = b.mat_plaster('plaster_white')
    m_yel = b.mat_plaster('plaster_yellow')
    m_ter = b.mat_plaster('plaster_terracotta')
    m_party = b.mat_plaster('plaster_party_weathered')

    W, D = 27.6, 14.8
    # 4 distinct stepped masses matching Bâtiment 14:
    #   Bay 1 White (0..5.2, H=17.4), Bay 2 Yellow (5.2..14.4, H=17.0),
    #   Bay 3 Tall White Tower (14.4..19.0, H=21.0, proud -0.22m),
    #   Bay 4 Terracotta Corner (19.0..27.6, H=17.4)
    b.add_box(0.0, 0.0, 0.0, 5.2, D, 17.4, m_w, mat_top=m['roof_conc'], uv_scale=4.5, skip_bottom=True)
    b.add_box(5.2, 0.0, 0.0, 14.4, D, 17.0, m_yel, mat_top=m['roof_conc'], uv_scale=4.5, skip_bottom=True)
    b.add_box(14.4, -0.22, 0.0, 19.0, D + 0.15, 20.9, m_w, mat_top=m['roof_conc'], uv_scale=4.5, skip_bottom=True)
    b.add_box(19.0, 0.0, 0.0, W, D, 17.4, m_ter, mat_top=m['roof_conc'], uv_scale=4.5, skip_bottom=True)

    # Rooftop parapets + Moroccan terracotta pitched perimeter roofs on bays 1, 2 & 4 (matches Vue aérienne!)
    b.add_parapet([(0, 0), (5.2, 0), (5.2, D), (0, D)], 17.4, 0.65, m_w, thickness=0.26)
    b.add_parapet([(5.2, 0), (14.4, 0), (14.4, D), (5.2, D)], 17.0, 0.65, m_yel, thickness=0.26)
    b.add_parapet([(14.4, -0.22), (19.0, -0.22), (19.0, D + 0.15), (14.4, D + 0.15)], 20.9, 0.55, m_w, thickness=0.26)
    b.add_parapet([(19.0, 0), (W, 0), (W, D), (19.0, D)], 17.4, 0.65, m_ter, thickness=0.26)

    b.add_pitched_perimeter_roof(0.25, 0.25, 14.15, D - 0.25, 17.45, 0.95, m['roof_terra'], inset=2.2)
    b.add_pitched_perimeter_roof(19.25, 0.25, W - 0.25, D - 0.25, 17.45, 0.95, m['roof_terra'], inset=2.1)

    # Ground floor commercial shopfronts + colorful fabric awnings (red / cream / yellow / blue!)
    b.add_shopfront((0.5, 0, 0.0), (1, 0, 0), (0, -1, 0), 4.2, 3.8, m, kind='shutter', pier_mat=m_w, shutter_mat=m['shutter_grey'], awning_mat=m['awning_red'])
    b.add_shopfront((5.6, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.9, 3.8, m, kind='glazed', pier_mat=m_yel, awning_mat=m['awning_blue'])
    b.add_shopfront((10.0, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.9, 3.8, m, kind='glazed', pier_mat=m_yel, awning_mat=m['concrete_trim'])
    b.add_shopfront((14.8, -0.22, 0.0), (1, 0, 0), (0, -1, 0), 3.8, 3.8, m, kind='shutter', pier_mat=m_w, shutter_mat=m['shutter_grey'], awning_mat=m['awning_yellow'])
    b.add_shopfront((19.5, 0, 0.0), (1, 0, 0), (0, -1, 0), 4.2, 3.8, m, kind='shutter', pier_mat=m_ter, shutter_mat=m['shutter_grey'], awning_mat=m['awning_red'])
    b.add_shopfront((24.2, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.0, 3.8, m, kind='shutter', pier_mat=m_ter, shutter_mat=m['shutter_grey'], awning_mat=m['awning_blue'])
    # Right side ground shopfronts
    b.add_shopfront((W, 1.5, 0.0), (0, 1, 0), (1, 0, 0), 4.8, 3.8, m, kind='shutter', pier_mat=m_ter, shutter_mat=m['shutter_grey'], awning_mat=m['awning_red'])
    b.add_shopfront((W, 7.6, 0.0), (0, 1, 0), (1, 0, 0), 5.2, 3.8, m, kind='shutter', pier_mat=m_ter, shutter_mat=m['shutter_grey'], awning_mat=m['awning_blue'])

    # 4 residential upper floors (Z = 4.1, 7.3, 10.5, 13.7; floor h = 3.2m)
    for fl in range(4):
        zf = 4.1 + fl * 3.2
        # Bay 1 White: wide dark-brown louvered wooden shutter window
        b.add_window((1.0, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 3.2, 1.65, m, style='wood_louver',
                     wall_mat=m_w, frame_mat=m['frame_brown'])
        # Bay 2 Yellow: left wide brown-louvered double bay + right tall paired casements
        b.add_window((5.7, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 2.3, 1.65, m, style='wood_louver',
                     wall_mat=m_yel, frame_mat=m['frame_brown'])
        b.add_window((8.4, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 2.3, 1.65, m, style='wood_louver',
                     wall_mat=m_yel, frame_mat=m['frame_brown'])
        for wx in (11.3, 12.85):
            b.add_window((wx, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 1.05, 1.75, m, style='double',
                         wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'])
        # Bay 3 Tall White Tower: paired vertical windows
        for wx in (15.1, 17.0):
            b.add_window((wx, -0.22, zf + 0.75), (1, 0, 0), (0, -1, 0), 1.25, 1.85, m, style='double',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'])
        # Bay 4 Terracotta: wide brown-louvered recessed ribbon bay + right single brown-shuttered window
        b.add_box(19.2, -0.16, zf + 0.05, 24.8, 0.05, zf + 0.25, m_ter, uv_scale=3.0)
        b.add_window((19.5, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 4.9, 1.65, m, style='wood_louver' if fl in (1, 2) else 'triple',
                     wall_mat=m_ter, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                     shutter_frac=(0.45 if fl == 3 else 0.0), shutter_mat=m['shutter_brown'])
        b.add_window((25.2, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 1.85, 1.65, m, style='wood_louver',
                     wall_mat=m_ter, frame_mat=m['frame_brown'])

        # Right side facade (X=W, Terracotta wrap matching Perspective d'angle!): 3 neat columns
        for wy in (2.2, 6.2, 10.4):
            b.add_window((W, wy, zf + 0.80), (0, 1, 0), (1, 0, 0), 2.5, 1.65, m, style='wood_louver' if wy > 5 else 'double',
                         wall_mat=m_ter, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'])

        # Clean Rear facade (Y=D, weathered plaster + crisp windows on central tower & flanking bays)
        for rx in (16.4, 18.2, 22.0, 25.0):
            y_r = D + 0.15 if rx < 19.0 else D
            b.add_window((rx, y_r, zf + 0.85), (-1, 0, 0), (0, 1, 0), 1.25, 1.50, m, style='double',
                         wall_mat=m_party, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'])

    # Tall white tower top penthouse windows (Z=17.4..20.5)
    b.add_window((15.2, -0.22, 18.4), (1, 0, 0), (0, -1, 0), 3.1, 1.25, m, style='double',
                 wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'])
    # Clean weathered plaster overlays on rear & left blank party walls
    b.add_quad((-0.02, D, 0), (-0.02, 0, 0), (-0.02, 0, 17.4), (-0.02, D, 17.4), m_party, uv_scale=5.0, normal_hint=(-1, 0, 0))
    b.add_quad((14.4, D + 0.02, 0), (0, D + 0.02, 0), (0, D + 0.02, 17.0), (14.4, D + 0.02, 17.0), m_party, uv_scale=5.0, normal_hint=(0, 1, 0))

    # 3 crisp 3D rooftop satellite dishes (matches ref skyline!)
    for dx, dy in ((8.5, 2.0), (11.5, 2.0), (22.5, 2.0)):
        b.add_satellite_dish(dx, dy, 17.45, -20, m, radius=0.42)
    return b.export_glb(OUT_DIR / 'quatre_couleurs.glb')


# ==============================================================================
# 9. B29 rangee_pastel (35.0 x 13.0 x 20.0 m)
# ==============================================================================
def build_rangee_pastel():
    b = BuildingBuilder('rangee_pastel')
    m = b.preset_mats()
    m_char = b.mat_plaster('plaster_charcoal')
    m_yel = b.mat_plaster('plaster_yellow')
    m_grey = b.mat_plaster('plaster_grey_pale')
    m_salm = b.mat_plaster('plaster_salmon')
    m_offw = b.mat_plaster('plaster_offwhite')
    m_crm = b.mat_plaster('plaster_cream')

    W, D = 35.0, 12.8
    # Ground floor dark commercial plinth (0..3.85 m)
    b.add_box(0.0, 0.0, 0.0, W, D, 3.85, m_char, mat_top=m_offw, uv_scale=4.0, skip_bottom=True)
    # 9 shopfront bays along front + 3 along right side (ZERO painted trees!)
    for i in range(9):
        sx = 0.6 + i * 3.78
        kind = 'shutter' if i in (2, 6, 8) else 'glazed'
        sm = m['shutter_light'] if i == 6 else m['shutter_grey']
        b.add_shopfront((sx, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.35, 3.55, m, kind=kind, pier_mat=m_char, shutter_mat=sm)
    for sy in (1.2, 5.2, 9.0):
        b.add_shopfront((W, sy, 0.0), (0, 1, 0), (1, 0, 0), 3.2, 3.55, m, kind='shutter', pier_mat=m_char, shutter_mat=m['shutter_grey'])

    # 5 pastel vertical building modules (R+4 upper floors: Z = 3.85..17.65, 4 x 3.45m, clean stepped parapets!)
    bays = [
        (0.0, 4.6, 17.6, m_yel, 'loggia'),
        (4.6, 11.4, 18.0, m_grey, 'mix'),
        (11.4, 19.2, 18.4, m_salm, 'mix'),
        (19.2, 26.8, 18.6, m_offw, 'mix'),
        (26.8, W, 19.1, m_crm, 'corner'),
    ]
    for x0, x1, h_top, mat_b, kind in bays:
        b.add_box(x0, 0.0, 3.85, x1, D, h_top, mat_b, mat_top=m['roof_conc'], uv_scale=4.5)
        b.add_parapet([(x0, 0), (x1, 0), (x1, D), (x0, D)], h_top, 0.75, mat_b, thickness=0.28)

    # Subtle vertical framing pilasters between modules + decorative cornice molding on corner module
    for px in (4.5, 11.3, 15.6, 19.1, 26.7):
        b.add_box(px - 0.18, -0.18, 3.85, px + 0.18, 0.05, 18.6, m_offw, uv_scale=3.0)
    b.add_box(26.7, -0.25, 18.95, W + 0.20, 0.25, 19.35, m_crm, uv_scale=3.0)

    for fl in range(4):
        zf = 3.85 + fl * 3.45
        # Bay 1 Yellow: cantilevered balcony with solid yellow parapet + iron top rail
        b.add_balcony([(0.4, 0), (4.2, 0)], zf + 0.10, 0.18, 0.85, m_yel, m['iron_black'], rail_h=1.02, solid_h=0.80, rail_style='bars_h')
        b.add_window((0.9, 0, zf + 0.20), (1, 0, 0), (0, -1, 0), 2.8, 2.50, m, style='french',
                     wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)

        # Bay 2 Pale Grey: window col + deep balcony stack
        b.add_window((5.3, 0, zf + 0.90), (1, 0, 0), (0, -1, 0), 1.85, 1.75, m, style='double',
                     wall_mat=m_grey, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        b.add_balcony([(7.7, 0), (11.1, 0)], zf + 0.10, 0.18, 0.90, m_grey, m['iron_black'], rail_h=1.02, solid_h=0.78, rail_style='bars_h')
        b.add_window((8.1, 0, zf + 0.20), (1, 0, 0), (0, -1, 0), 2.6, 2.50, m, style='french',
                     wall_mat=m_grey, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)

        # Bay 3 Salmon-Pink: deep balcony stack + proud salmon window column
        b.add_balcony([(11.7, 0), (15.4, 0)], zf + 0.10, 0.18, 0.95, m_salm, m['iron_black'], rail_h=1.02, solid_h=0.82, rail_style='bars_h')
        b.add_window((12.2, 0, zf + 0.20), (1, 0, 0), (0, -1, 0), 2.7, 2.50, m, style='french',
                     wall_mat=m_salm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((16.4, 0, zf + 0.90), (1, 0, 0), (0, -1, 0), 1.95, 1.75, m, style='double',
                     wall_mat=m_salm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                     shutter_frac=(0.45 if fl == 2 else 0.0))

        # Bay 4 Off-white: deep balcony stack + wide casement column
        b.add_balcony([(19.6, 0), (23.6, 0)], zf + 0.10, 0.18, 0.95, m_offw, m['iron_black'], rail_h=1.02, solid_h=0.78, rail_style='bars_h')
        b.add_window((20.1, 0, zf + 0.20), (1, 0, 0), (0, -1, 0), 2.9, 2.50, m, style='french',
                     wall_mat=m_offw, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((24.2, 0, zf + 0.90), (1, 0, 0), (0, -1, 0), 2.0, 1.75, m, style='double',
                     wall_mat=m_offw, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                     shutter_frac=(0.75 if fl == 3 else 0.0))

        # Bay 5 Cream Corner: wide horizontal window + right-side wrapped balconies!
        b.add_window((28.0, 0, zf + 0.90), (1, 0, 0), (0, -1, 0), 3.2, 1.75, m, style='triple',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                     shutter_frac=(0.70 if fl == 3 else 0.0))
        # Right return facade (X=W): balconies + crisp casement windows matching Vue principale & Vue d'angle arrière!
        b.add_balcony([(W, 1.2), (W, 5.4)], zf + 0.10, 0.18, 0.85, m_crm, m['iron_black'], rail_h=1.02, solid_h=0.65, rail_style='bars_v')
        b.add_window((W, 1.8, zf + 0.20), (0, 1, 0), (1, 0, 0), 3.0, 2.50, m, style='french',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((W, 7.2, zf + 0.90), (0, 1, 0), (1, 0, 0), 2.4, 1.75, m, style='double',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Clean Rear facade (Y=D, matching Façade arrière: balconies + crisp windows!)
        for rx in (4.5, 10.5, 17.5, 24.5, 31.0):
            b.add_window((rx, D, zf + 0.90), (-1, 0, 0), (0, 1, 0), 2.2, 1.70, m, style='double',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        for bx in (13.0, 21.0):
            b.add_balcony([(bx + 2.8, D), (bx, D)], zf + 0.10, 0.16, 0.70, m_crm, m['iron_black'], rail_h=0.95, solid_h=0.65)

    # Clean rooftop stair penthouses (3 neat volumes, NO radiator fins!)
    b.add_box(6.0, 4.5, 18.0, 10.5, 9.2, 20.0, m_offw, mat_top=m['roof_conc'], uv_scale=4.0)
    b.add_box(18.0, 4.5, 18.4, 22.8, 9.2, 20.0, m_offw, mat_top=m['roof_conc'], uv_scale=4.0)
    b.add_box(28.0, 4.5, 19.1, 32.5, 9.2, 20.0, m_crm, mat_top=m['roof_conc'], uv_scale=4.0)
    return b.export_glb(OUT_DIR / 'rangee_pastel.glb')


# ==============================================================================
# 10. B07 barre_blanche (59.6 x 16.2 x 20.9 m)
# ==============================================================================
def build_barre_blanche():
    b = BuildingBuilder('barre_blanche')
    m = b.preset_mats()
    m_w = b.mat_plaster('plaster_white')
    m_char = b.mat_plaster('plaster_charcoal')

    W, D = 58.6, 14.8
    CH = 2.8  # Chamfered right corner (iconic end of barre_blanche!)
    fp = [(0, 0), (W - CH, 0), (W, CH), (W, D), (0, D)]

    # Ground floor dark charcoal commercial plinth (0..3.8 m)
    b.add_prism(fp, 0.0, 3.8, m_char, mat_top=m_w, uv_scale=4.0, cap_bottom=True)
    # Rhythmic ground commercial shopfronts along entire 55m front + corner glazing
    for i in range(11):
        sx = 1.0 + i * 4.55
        kind = 'glazed' if i in (1, 4, 7, 10) else 'shutter'
        b.add_shopfront((sx, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.8, 3.45, m, kind=kind, pier_mat=m_char, shutter_mat=m['shutter_grey'])
    # Right side ground shop glazing
    b.add_shopfront((W, 3.4, 0.0), (0, 1, 0), (1, 0, 0), 3.8, 3.45, m, kind='glazed', pier_mat=m_char)
    b.add_shopfront((W, 8.4, 0.0), (0, 1, 0), (1, 0, 0), 3.8, 3.45, m, kind='glazed', pier_mat=m_char)

    # Crisp BRIGHT WHITE upper 5 residential floors (Z = 3.8..19.3 m, 5 x 3.1m) + parapet (19.3..20.3)
    b.add_prism(fp, 3.8, 19.3, m_w, mat_top=m['roof_conc'], uv_scale=5.0)
    b.add_parapet(fp, 19.3, 0.95, m_w, thickness=0.30)

    # 4 repeating rhythmic projecting white balcony/loggia bays along long front (X = 0..48.8)
    for mod in range(4):
        mx = 1.4 + mod * 12.1
        # Vertical projecting white frame walls creating the crisp sculpted rhythm of barre_blanche!
        b.add_box(mx, -0.75, 3.8, mx + 0.35, 0.05, 20.1, m_w, uv_scale=4.0)
        b.add_box(mx + 4.8, -0.75, 3.8, mx + 5.15, 0.05, 20.1, m_w, uv_scale=4.0)
        for fl in range(5):
            zf = 3.8 + fl * 3.1
            # Projecting balcony inside module (mx..mx+5.15)
            b.add_balcony([(mx + 0.35, 0), (mx + 4.80, 0)], zf + 0.08, 0.18, 0.95, m_w, m['iron_white'], rail_h=1.0, rail_style='bars_h', n_bars=4)
            b.add_window((mx + 0.85, 0, zf + 0.15), (1, 0, 0), (0, -1, 0), 3.45, 2.40, m, style='triple',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
            # Paired recessed crisp windows in the flat white section beside each balcony bay
            b.add_window((mx + 6.0, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), 2.05, 1.65, m, style='double',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                         shutter_frac=(0.55 if fl % 2 == 0 else 0.0))
            b.add_window((mx + 8.8, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), 2.05, 1.65, m, style='double',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

    # ICONIC CHAMFERED RIGHT CORNER WRAP-AROUND WHITE BALCONIES + EMERALD-GREEN VERANDA ON FLOOR 3!
    corner_path = [(50.2, 0.0), (W - CH, 0.0), (W, CH), (W, 13.4)]
    for fl in range(5):
        zf = 3.8 + fl * 3.1
        b.add_balcony(corner_path, zf + 0.08, 0.22, 1.25, m_w, m['iron_white'], rail_h=1.0, rail_style='bars_h', n_bars=4)
        if fl == 2:
            # SIGNATURE EMERALD-GREEN ENCLOSED GLASS VERANDA wrapping the entire corner!
            outer_v = [(50.2, -1.20), (W - CH + 0.50, -1.20), (W + 1.20, CH - 0.50), (W + 1.20, 13.4)]
            z0, z1 = zf + 1.08, zf + 2.95
            for i in range(len(outer_v) - 1):
                p1, p2 = outer_v[i], outer_v[i + 1]
                dx, dy = p2[0] - p1[0], p2[1] - p1[1]
                seg = math.hypot(dx, dy)
                nh = (dy / seg, -dx / seg, 0)
                b.add_quad((p1[0], p1[1], z0), (p2[0], p2[1], z0), (p2[0], p2[1], z1), (p1[0], p1[1], z1),
                           m['glass_green'], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=nh)
                # Crisp white mullions every 1.6 m
                n_m = max(2, int(round(seg / 1.6)))
                for k in range(n_m + 1):
                    t = k / n_m
                    qx = p1[0] + dx * t; qy = p1[1] + dy * t
                    b.add_oriented_box((qx, qy, z0), (dx, dy, 0), nh, (0, 0, 1), 0.06, 0.06, z1 - z0, m['frame_white'])
            b.add_strip_wall(outer_v, z0, z0 + 0.06, 0.08, m['frame_white'])
            b.add_strip_wall(outer_v, z1 - 0.06, z1, 0.08, m['frame_white'])
        else:
            b.add_window((51.4, 0, zf + 0.15), (1, 0, 0), (0, -1, 0), 3.6, 2.40, m, style='triple',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
            b.add_window((W, 4.6, zf + 0.15), (0, 1, 0), (1, 0, 0), 6.2, 2.40, m, style='ribbon',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)

    # Top cantilevered roof canopy over chamfered corner
    b.add_balcony(corner_path, 19.35, 0.28, 1.25, m_w, m['iron_white'], rail_h=0.0)

    # Clean Left gable end (X=0): single neat vertical column of recessed windows (matches bottom-right ref!)
    for fl in range(5):
        zf = 3.8 + fl * 3.1
        b.add_window((0, 8.2, zf + 0.85), (0, -1, 0), (-1, 0, 0), 2.1, 1.65, m, style='double',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                     shutter_frac=(0.5 if fl % 2 == 1 else 0.0))
        # Clean Rear facade (Y=D): rhythmic recessed white windows (NOT duplicated front balconies!)
        for col in range(8):
            rx = 5.5 + col * 6.8
            b.add_window((rx, D, zf + 0.85), (-1, 0, 0), (0, 1, 0), 2.1, 1.60, m, style='double',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

    # Clean rooftop stair bulkheads
    for bx in (14.0, 38.0, 50.0):
        b.add_box(bx, 5.2, 19.3, bx + 5.2, 10.2, 20.9, m_w, mat_top=m['roof_conc'], uv_scale=4.0)
    return b.export_glb(OUT_DIR / 'barre_blanche.glb')


# ==============================================================================
# 11. B12 blanc_palmiers (46.5 x 15.6 x 23.4 m)
# ==============================================================================
def build_blanc_palmiers():
    b = BuildingBuilder('blanc_palmiers')
    m = b.preset_mats()
    m_char = b.mat_plaster('plaster_charcoal')
    m_w = b.mat_plaster('plaster_white')
    m_crm = b.mat_plaster('plaster_cream')
    m_beige = b.mat_plaster('plaster_beige')

    W, D = 45.6, 14.8
    R_C = 3.4  # Prominent curved Art Deco corner at front-right (W, 0)!
    arc_c = b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=14)
    fp = [(0, 0)] + arc_c + [(W, D), (0, D)]

    # Ground floor sleek dark charcoal commercial base (0..4.0 m) — ZERO smeared palm trees!
    b.add_prism(fp, 0.0, 4.0, m_char, mat_top=m_crm, uv_scale=4.0, cap_bottom=True)
    for i in range(10):
        sx = 0.8 + i * 4.05
        kind = 'shutter' if i in (2, 5, 8) else 'glazed'
        sm = m['shutter_brown'] if i == 8 else m['shutter_grey']
        b.add_shopfront((sx, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.45, 3.60, m, kind=kind, pier_mat=m_char, shutter_mat=sm)
    for sy in (4.2, 9.2):
        b.add_shopfront((W, sy, 0.0), (0, 1, 0), (1, 0, 0), 3.8, 3.60, m, kind='shutter', pier_mat=m_char, shutter_mat=m['shutter_grey'])

    # Upper 5 floors (Z = 4.0..20.5 m, 5 x 3.3m): 3 distinct facade tone bands + grand curved corner tower!
    b.add_box(0.0, 0.0, 4.0, 14.2, D, 20.0, m_crm, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_box(14.2, 0.0, 4.0, 26.8, D, 20.5, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)
    fp_right = [(26.8, 0)] + arc_c + [(W, D), (26.8, D)]
    b.add_prism(fp_right, 4.0, 21.0, m_w, mat_top=m['roof_conc'], uv_scale=4.5)

    # Ornate stepped Art Deco parapets & monumental corner pilasters framing the curved corner!
    b.add_parapet([(0, 0), (14.2, 0), (14.2, D), (0, D)], 20.0, 1.0, m_crm, thickness=0.30)
    b.add_parapet([(14.2, 0), (26.8, 0), (26.8, D), (14.2, D)], 20.5, 1.1, m_beige, thickness=0.30)
    b.add_parapet(fp_right, 21.0, 1.5, m_w, mat_cap=m_crm, thickness=0.34)
    # Raised Art Deco crest molding above curved corner + vertical corner pilasters
    b.add_box(38.0, -0.35, 4.0, 39.1, 0.15, 22.8, m_crm, uv_scale=3.5)
    b.add_box(W - 0.15, 3.4, 4.0, W + 0.35, 4.5, 22.8, m_crm, uv_scale=3.5)
    crown_arc = b.arc_pts(W - R_C, R_C, R_C + 0.35, -90, 0, segs=14)
    b.add_strip_wall(crown_arc, 21.6, 22.85, 0.45, m_crm, uv_scale=3.0)

    for fl in range(5):
        zf = 4.0 + fl * 3.30
        # Section 1 (0..14.2 cream): 2 balconies + 2 window bays
        b.add_window((1.4, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 2.1, 1.85, m, style='double',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        b.add_balcony([(4.4, 0), (8.4, 0)], zf + 0.08, 0.18, 0.85, m_crm, m['iron_black'], rail_h=1.0, solid_h=0.72, rail_style='bars_v')
        b.add_window((4.9, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), 3.0, 2.45, m, style='french',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((9.6, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 2.2, 1.85, m, style='double',
                     wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Section 2 (14.2..26.8 beige): recessed balcony stack + paired tall French windows
        b.add_balcony([(15.0, 0), (19.6, 0)], zf + 0.08, 0.18, 0.90, m_beige, m['iron_black'], rail_h=1.0, solid_h=0.72, rail_style='bars_v')
        b.add_window((15.6, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), 3.4, 2.45, m, style='french',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        for wx in (20.8, 23.6):
            b.add_window((wx, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 1.9, 1.85, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Section 3 (26.8..38.0 crisp white): 2 tall windows + deep balcony flanking the corner pilaster
        for wx in (27.8, 30.6):
            b.add_window((wx, 0, zf + 0.80), (1, 0, 0), (0, -1, 0), 1.9, 1.85, m, style='double',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])
        b.add_balcony([(33.4, 0), (37.8, 0)], zf + 0.08, 0.18, 0.95, m_w, m['iron_black'], rail_h=1.0, solid_h=0.70, rail_style='bars_v')
        b.add_window((34.0, 0, zf + 0.18), (1, 0, 0), (0, -1, 0), 3.2, 2.45, m, style='french',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)

        # ICONIC CURVED CORNER BALCONIES (smooth 14-seg arc + ornate black vertical railings!)
        b.add_balcony(arc_c, zf + 0.10, 0.22, 1.05, m_w, m['iron_black'], rail_h=1.02, rail_style='bars_v')
        b.add_window((W - R_C + 0.7, 0.35, zf + 0.20), (0.7, 0.7, 0), (0.7, -0.7, 0), 2.2, 2.45, m, style='french',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'], sill=False)

        # Right return wing (X=W, Y=4.8..14.4): balconies + windows matching Vue d'angle arrière
        b.add_balcony([(W, 5.2), (W, 9.6)], zf + 0.08, 0.18, 0.90, m_w, m['iron_black'], rail_h=1.0, solid_h=0.70, rail_style='bars_v')
        b.add_window((W, 5.8, zf + 0.18), (0, 1, 0), (1, 0, 0), 3.2, 2.45, m, style='french',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        b.add_window((W, 10.8, zf + 0.80), (0, 1, 0), (1, 0, 0), 2.2, 1.85, m, style='double',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Clean Rear facade (Y=D): rhythmic recessed windows + central loggias matching Façade arrière
        for col in range(6):
            rx = 5.0 + col * 7.2
            b.add_window((rx, D, zf + 0.85), (-1, 0, 0), (0, 1, 0), 2.1, 1.75, m, style='double',
                         wall_mat=m_crm, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

    # Clean rooftop stair penthouses (matches Vue aérienne)
    for bx in (8.0, 21.5, 34.5):
        b.add_box(bx, 4.8, 20.5, bx + 5.6, 10.4, 23.4, m_crm, mat_top=m['roof_conc'], uv_scale=4.0)
    return b.export_glb(OUT_DIR / 'blanc_palmiers.glb')


if __name__ == '__main__':
    build_quatre_couleurs()
    build_rangee_pastel()
    build_barre_blanche()
    build_blanc_palmiers()
