"""Wave 2 rebuilt buildings: B25 ocre_paraboles, B26 oriels, B08 beige_climatiseurs.
Run inside Blender:
    blender -b --python C:/dev/game/gemini_results/immeubles_refaits/build_wave2.py
"""
import sys, math
from pathlib import Path
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit import BuildingBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 5. B25 ocre_paraboles (25.4 x 15.8 x 26.0 m)
# ==============================================================================
def build_ocre_paraboles():
    b = BuildingBuilder('ocre_paraboles')
    m = b.preset_mats()
    m_ochre = b.mat_plaster('plaster_peeling_ochre')
    m_ochre_trim = b.mat_plaster('plaster_ochre')
    m_plinth = b.mat_plaster('plaster_party_weathered')

    W, D = 25.0, 15.2
    # Basement plinth (0..1.75 m) + 8 residential floors (1.75..24.55 m, 8 x 2.85 m) + parapet (24.55..25.35)
    b.add_box(0.0, 0.0, 0.0, W, D, 1.75, m_plinth, mat_top=m_ochre, uv_scale=3.5, skip_bottom=True)
    b.add_box(0.0, 0.0, 1.75, W, D, 24.55, m_ochre, mat_top=m['roof_conc'], uv_scale=5.0)
    b.add_parapet([(0, 0), (W, 0), (W, D), (0, D)], 24.55, 0.80, m_ochre, mat_cap=m_ochre_trim, thickness=0.30)

    # Basement barred vents along front & sides
    for x0 in (1.0, 4.4, 7.8, 11.2, 14.6, 18.0, 21.4):
        b.add_window((x0, 0, 0.35), (1, 0, 0), (0, -1, 0), 2.3, 0.95, m, style='triple',
                     wall_mat=m_plinth, glass_mat=m['glass_shop'], frame_mat=m['iron_black'], sill=False)

    # Front facade (Y=0): 4 PROTRUDING ORIEL / BAY-WINDOW STACKS + 3 flush ochre window columns
    # Exact bays from FRONTAL ELEVATION:
    #   Oriel stacks at X = (0.7..3.1), (4.6..7.0), (11.3..14.7), (21.9..24.3)
    #   Flush cols at X = (7.9..10.3), (15.7..17.9), (18.7..20.9)
    oriel_bays = [(0.8, 2.3), (4.6, 2.3), (11.4, 3.2), (22.0, 2.3)]
    flush_bays = [(7.9, 2.3), (15.6, 2.1), (18.6, 2.1)]

    # Continuous vertical projecting piers framing each oriel bay
    for ox, ow in oriel_bays:
        b.add_box(ox - 0.16, -0.62, 1.75, ox + 0.08, 0.05, 24.65, m_ochre_trim, uv_scale=3.5)
        b.add_box(ox + ow - 0.08, -0.62, 1.75, ox + ow + 0.16, 0.05, 24.65, m_ochre_trim, uv_scale=3.5)

    for fl in range(8):
        zf = 1.75 + fl * 2.85
        # Oriel bays: projecting floor slab + X-pattern wrought-iron guard + glazed bay window
        for idx, (ox, ow) in enumerate(oriel_bays):
            b.add_box(ox - 0.16, -0.66, zf - 0.06, ox + ow + 0.16, 0.05, zf + 0.14, m_ochre_trim, uv_scale=3.0)
            # Lower ornate wrought-iron X-balustrade (0.85 m high)
            b.add_railing([(ox, -0.58), (ox + ow, -0.58)], zf + 0.14, 0.84, m['iron_black'], style='ornate_x')
            # Recessed dark backing behind ironwork + bright glazed upper bay window
            b.add_quad((ox, -0.35, zf + 0.14), (ox + ow, -0.35, zf + 0.14),
                       (ox + ow, -0.35, zf + 0.98), (ox, -0.35, zf + 0.98), m['glass_shop'], normal_hint=(0, -1, 0))
            st = 'triple' if ow > 2.6 else 'double'
            gm = m['glass_blue'] if (fl + idx) % 2 == 0 else m['glass_dark']
            b.add_window((ox + 0.04, -0.55, zf + 0.98), (1, 0, 0), (0, -1, 0), ow - 0.08, 1.65, m, style=st,
                         wall_mat=m_ochre_trim, glass_mat=gm, frame_mat=m['frame_white'], sill=False, depth=0.10)

        # Flush ochre window bays
        for idx, (fx, fw) in enumerate(flush_bays):
            sh = 0.55 if (fl + idx) % 3 == 1 else 0.0
            gm = m['glass_blue'] if (fl + idx) % 2 == 0 else m['glass_dark']
            b.add_window((fx, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), fw, 1.45, m, style='double',
                         wall_mat=m_ochre_trim, glass_mat=gm, frame_mat=m['frame_brown'], shutter_frac=sh, shutter_mat=m['shutter_brown'])

        # Left side (X=0): 4 crisp columns of recessed windows matching FRONT 3/4 LEFT view
        for col in range(4):
            yc = 2.0 + col * 3.1
            b.add_window((0, yc + 1.85, zf + 0.85), (0, -1, 0), (-1, 0, 0), 1.85, 1.45, m, style='double',
                         wall_mat=m_ochre_trim, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                         shutter_frac=(0.45 if (col + fl) % 4 == 0 else 0.0), shutter_mat=m['shutter_brown'])

        # Right side (X=W): blank ochre front third (0..5m) + 3 columns of recessed windows (matching SIDE/REAR ANGLE)
        for col in range(3):
            yc = 5.6 + col * 3.1
            b.add_window((W, yc, zf + 0.85), (0, 1, 0), (1, 0, 0), 1.75, 1.45, m, style='double',
                         wall_mat=m_ochre_trim, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                         shutter_frac=(0.5 if (col + fl) % 3 == 0 else 0.0), shutter_mat=m['shutter_brown'])

        # Rear facade (Y=D): clean 5 columns of real recessed residential windows (matching KEY ELEVATION DIAGRAMS REAR)
        for col in range(5):
            xc = 2.4 + col * 4.6
            b.add_window((xc + 1.9, D, zf + 0.85), (-1, 0, 0), (0, 1, 0), 1.90, 1.45, m, style='double',
                         wall_mat=m_ochre_trim, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                         shutter_frac=(0.4 if (col + fl) % 4 == 1 else 0.0), shutter_mat=m['shutter_brown'])

    # Rooftop stairwell bulkhead + 8 TRUE 3D CONCAVE SATELLITE DISHES along front/side roof edge
    b.add_box(9.8, 5.5, 24.55, 15.2, 10.2, 26.0, m_ochre_trim, mat_top=m['roof_conc'], uv_scale=4.0)
    dish_coords = [(2.2, 1.2, -20), (5.5, 1.2, -15), (9.0, 1.4, -25), (12.8, 1.2, -18),
                   (16.5, 1.2, -22), (20.2, 1.4, -15), (23.2, 1.2, -20), (23.5, 6.2, -15)]
    for dx, dy, az in dish_coords:
        b.add_satellite_dish(dx, dy, 24.55, az, m, radius=0.46)
    return b.export_glb(OUT_DIR / 'ocre_paraboles.glb')


# ==============================================================================
# 6. B26 oriels (15.5 x 16.1 x 30.1 m)
# ==============================================================================
def build_oriels():
    b = BuildingBuilder('oriels')
    m = b.preset_mats()
    m_beige = b.mat_plaster('plaster_cream')
    m_trim = b.mat_plaster('plaster_beige')

    W, D = 14.4, 15.2
    # Ground floor (0..4.15 m): warm veined travertine/marble stone cladding + tall glazed shopfronts
    b.add_box(0.0, 0.0, 0.0, W, D, 4.15, m['travertine'], mat_top=m_beige, uv_scale=2.6, skip_bottom=True)
    # Front commercial bays
    b.add_shopfront((0.4, 0, 0.0), (1, 0, 0), (0, -1, 0), 2.5, 3.85, m, kind='glazed', pier_mat=m['travertine'])
    b.add_shopfront((3.2, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.6, 3.85, m, kind='glazed', pier_mat=m['travertine'])
    b.add_shopfront((7.1, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.6, 3.85, m, kind='glazed', pier_mat=m['travertine'])
    b.add_shopfront((11.0, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.0, 3.85, m, kind='glazed', pier_mat=m['travertine'])
    # Right side ground bays
    b.add_shopfront((W, 0.4, 0.0), (0, 1, 0), (1, 0, 0), 2.6, 3.85, m, kind='glazed', pier_mat=m['travertine'])
    b.add_shopfront((W, 3.4, 0.0), (0, 1, 0), (1, 0, 0), 2.6, 3.85, m, kind='glazed', pier_mat=m['travertine'])

    # Main upper tower (Z = 4.15 .. 27.35 m, 8 floors x 2.90 m) + top penthouse floor (27.35 .. 29.85 m)
    b.add_box(0.0, 0.0, 4.15, W, D, 29.55, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_parapet([(0, 0), (W, 0), (W, D), (0, D)], 29.55, 0.55, m_beige, mat_cap=m_trim, thickness=0.28)

    # SIGNATURE STEPPED VERTICAL FINS ON LEFT SIDE (cascading silhouette from ref hero!)
    for idx, (x_out, y0, y1, z_top) in enumerate([
        (-0.95, 1.2, 4.4, 28.4),
        (-0.65, 4.4, 8.2, 27.2),
        (-0.40, 8.2, 12.2, 26.0),
    ]):
        b.add_box(x_out, y0, 4.15, 0.05, y1, z_top, m_beige, mat_top=m_trim, uv_scale=4.0)

    # SIGNATURE CENTRAL PROJECTING ARCHITECTURAL FRAME (X = 2.0 .. 11.1, forward -0.58 m)
    b.add_box(2.0, -0.58, 4.15, 11.1, 0.05, 27.35, m_beige, mat_top=m_trim, uv_scale=4.0)
    # Vertical sculpted piers framing the 3 central columns
    for px in (2.0, 4.85, 7.95, 10.65):
        b.add_box(px, -0.78, 4.15, px + 0.45, -0.50, 27.55, m_trim, uv_scale=3.5)
    # Recessed top floor penthouse bay behind pergola (Z=27.35..29.6)
    b.add_box(2.0, -0.32, 27.35, 11.1, 0.05, 29.55, m_beige, uv_scale=4.0)

    # SIGNATURE CANTILEVERED ROOF PERGOLA / BRISE-SOLEIL CROWN (Z = 29.55..30.05, overhanging -1.15m!)
    b.add_box(1.8, -1.25, 29.65, 11.3, 0.15, 29.98, m_trim, uv_scale=3.5)
    for rx in (2.2, 4.1, 6.0, 7.9, 9.8, 10.9):
        b.add_box(rx, -1.10, 29.0, rx + 0.18, 0.05, 29.68, m_trim)

    # RIGHT CORNER STACKED BAY-WINDOW / BALCONY TOWER (X = 11.4 .. 14.4, Y = -0.55 .. 2.8)
    b.add_box(11.35, -0.55, 4.15, 11.75, 0.05, 29.85, m_trim, uv_scale=3.5)
    b.add_box(14.05, -0.55, 4.15, 14.45, 2.85, 29.85, m_trim, uv_scale=3.5)

    for fl in range(8):
        zf = 4.15 + fl * 2.90
        # 3 central front window columns (X=2.65..4.65, 5.50..7.75, 8.60..10.45)
        for col, (wx, ww) in enumerate([(2.65, 2.00), (5.50, 2.25), (8.60, 1.85)]):
            # Sculpted projecting box-hood accent on upper floors 4..7 (matches reference!)
            if fl >= 4 and (fl + col) % 2 == 0:
                b.add_box(wx - 0.12, -0.95, zf + 0.05, wx + ww + 0.12, -0.55, zf + 0.85, m_trim, uv_scale=3.0)
            sh = 0.65 if (fl in (2, 5) and col == 1) else (0.45 if fl == 5 and col == 2 else 0.0)
            gm = m['glass_blue'] if fl in (3, 4) else m['glass_dark']
            b.add_window((wx, -0.58, zf + 0.82), (1, 0, 0), (0, -1, 0), ww, 1.55, m, style='double',
                         wall_mat=m_beige, glass_mat=gm, frame_mat=m['frame_dark'], shutter_frac=sh)

        # Left inset narrow balcony stack (X=0.25..1.85) with black horizontal railings
        b.add_balcony([(0.25, 0.0), (1.85, 0.0)], zf + 0.08, 0.16, 0.55, m_beige, m['iron_black'], rail_h=0.92, rail_style='bars_h', n_bars=3)
        b.add_window((0.45, 0, zf + 0.15), (1, 0, 0), (0, -1, 0), 1.25, 2.25, m, style='double',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'], sill=False)

        # Right corner stacked balconies / glazed corner bay windows (X=11.75..14.05)
        b.add_box(11.75, -0.55, zf, 14.10, 0.05, zf + 0.24, m_trim, uv_scale=3.0)
        if fl in (2, 3, 4):
            # Enclosed glazed corner oriel windows (matches ref floors 3-5!)
            b.add_window((11.82, -0.52, zf + 0.24), (1, 0, 0), (0, -1, 0), 2.18, 2.45, m, style='triple',
                         wall_mat=m_trim, glass_mat=m['glass_blue'], frame_mat=m['frame_white'], sill=False)
        else:
            b.add_railing([(11.75, -0.50), (14.05, -0.50)], zf + 0.24, 0.92, m['iron_black'], style='bars_h', n_bars=4)
            b.add_window((11.95, 0.0, zf + 0.24), (1, 0, 0), (0, -1, 0), 1.95, 2.35, m, style='french',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'], sill=False)

        # Right side elevation (X=W): 3 neat columns of recessed windows
        for wy in (3.8, 7.6, 11.4):
            b.add_window((W, wy, zf + 0.85), (0, 1, 0), (1, 0, 0), 1.65, 1.50, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'])

        # Left side elevation (X=0): recessed windows in stepped bays
        for wy in (2.0, 5.6, 9.4):
            x_off = -0.95 if wy < 4 else (-0.65 if wy < 8 else -0.40)
            b.add_window((x_off, wy + 1.6, zf + 0.85), (0, -1, 0), (-1, 0, 0), 1.6, 1.50, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'])

        # CLEAN REAR ELEVATION (Y=D, matching reference bottom-right Rear view: 2 neat columns!)
        for rx, rw in ((6.8, 1.35), (9.8, 1.75)):
            sh_r = 0.55 if fl % 3 == 0 else 0.0
            b.add_window((rx, D, zf + 0.85), (-1, 0, 0), (0, 1, 0), rw, 1.50, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'], shutter_frac=sh_r)

    # Top penthouse level (fl 8, Z=27.35..29.55): 3 recessed roller-shutter bays behind pergola
    for wx, ww in [(2.65, 2.00), (5.50, 2.25), (8.60, 1.85)]:
        b.add_window((wx, -0.32, 27.65), (1, 0, 0), (0, -1, 0), ww, 1.55, m, style='double',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'], shutter_frac=0.80)
    # Rear ground service doors (clean, no prison bars!)
    b.add_shopfront((7.2, D, 0.0), (-1, 0, 0), (0, 1, 0), 1.6, 3.1, m, kind='shutter', pier_mat=m['travertine'], shutter_mat=m['shutter_grey'])
    b.add_shopfront((10.8, D, 0.0), (-1, 0, 0), (0, 1, 0), 1.8, 3.1, m, kind='shutter', pier_mat=m['travertine'], shutter_mat=m['shutter_grey'])
    return b.export_glb(OUT_DIR / 'oriels.glb')


# ==============================================================================
# 7. B08 beige_climatiseurs (34.6 x 16.1 x 31.3 m)
# ==============================================================================
def build_beige_climatiseurs():
    b = BuildingBuilder('beige_climatiseurs')
    m = b.preset_mats()
    m_beige = b.mat_plaster('plaster_beige')
    m_trim = b.mat_plaster('plaster_cream')

    W, D = 34.6, 15.8
    # Ground floor (0..4.35 m) + Mezzanine / Entresol (4.35..7.25 m)
    b.add_box(0.0, 0.0, 0.0, W, D, 7.25, m_beige, mat_top=m_beige, uv_scale=4.5, skip_bottom=True)
    # Projecting cornice separating mezzanine from residential floors
    b.add_box(-0.35, -0.35, 7.05, W + 0.25, D + 0.20, 7.45, m_trim, uv_scale=4.0)

    # Ground floor commercial roller shutters across front (X=0.6..33.8) + central arched entrance!
    shop_xs = [0.6, 4.1, 7.6, 11.4, 15.0, 18.5, 25.8, 29.6]
    for sx in shop_xs:
        b.add_shopfront((sx, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.1, 3.95, m, kind='shutter', pier_mat=m_beige, shutter_mat=m['shutter_grey'])
    # Central main building entrance portal (X=22.0..25.2)
    b.add_box(21.8, -0.18, 0.0, 25.4, 0.05, 4.30, m_trim, uv_scale=3.0)
    b.add_shopfront((22.1, -0.16, 0.0), (1, 0, 0), (0, -1, 0), 3.0, 3.85, m, kind='glazed', pier_mat=m_trim)
    # Left side ground shop shutters
    for sy in (1.5, 6.2, 10.8):
        b.add_shopfront((0, sy + 3.4, 0.0), (0, -1, 0), (-1, 0, 0), 3.4, 3.95, m, kind='shutter', pier_mat=m_beige, shutter_mat=m['shutter_grey'])

    # Mezzanine continuous blue-glass ribbon windows (Z=4.65..6.75 m)
    for mx in (0.6, 4.1, 7.6, 11.4, 15.2, 19.0, 22.8, 26.6, 30.4):
        b.add_window((mx, 0, 4.70), (1, 0, 0), (0, -1, 0), 3.1, 1.95, m, style='triple',
                     wall_mat=m_beige, glass_mat=m['glass_blue'], frame_mat=m['frame_alum'])
    for my in (1.5, 6.2, 10.8):
        b.add_window((0, my + 3.4, 4.70), (0, -1, 0), (-1, 0, 0), 3.4, 1.95, m, style='triple',
                     wall_mat=m_beige, glass_mat=m['glass_blue'], frame_mat=m['frame_alum'])

    # Upper 7 residential floors (Z = 7.45 .. 28.45 m, 7 x 3.0 m)
    # Distinct architectural massing:
    #   Left corner wing (X=0..7.8, proud by 0.25m, topped by cantilevered pergola at Z=28.5..30.8!)
    #   Recessed curved balcony loggia seam (X=7.8..10.8, recessed to Y=1.4 with smooth curved balconies!)
    #   Main wide residential wing (X=10.8..34.6, Y=0..15.8)
    b.add_box(0.0, -0.22, 7.45, 7.8, D, 28.55, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_box(7.8, 1.45, 7.45, 10.8, D, 28.55, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_box(10.8, 0.0, 7.45, W, D, 28.55, m_beige, mat_top=m['roof_conc'], uv_scale=4.5)

    # Rooftop parapets
    b.add_parapet([(0, -0.22), (7.8, -0.22), (7.8, 1.45), (10.8, 1.45), (10.8, 0), (W, 0), (W, D), (0, D)],
                  28.55, 1.15, m_beige, mat_cap=m_trim, thickness=0.32)

    # SIGNATURE CANTILEVERED PERGOLA ON LEFT CORNER WING (Z=29.6..30.9)
    b.add_box(-0.35, -0.65, 30.35, 8.0, 6.2, 30.75, m_trim, uv_scale=3.5)
    for px in (0.2, 2.0, 3.8, 5.6, 7.4):
        b.add_box(px, -0.45, 29.55, px + 0.25, 0.15, 30.40, m_trim)
        b.add_box(px, -0.45, 30.10, px + 0.25, 5.8, 30.38, m_trim)

    # Rooftop stairwell & tank room on main wing
    b.add_box(17.0, 5.5, 28.55, 24.5, 11.2, 31.3, m_beige, mat_top=m['roof_conc'], uv_scale=4.0)

    # 7 upper floors: windows, curved seam balconies, horizontal ribbon bands & signature AC units!
    for fl in range(7):
        zf = 7.45 + fl * 3.00
        # Left wing front (X=0..7.8): 3 crisp recessed blue-glass windows
        for lx in (0.7, 3.05, 5.4):
            b.add_window((lx, -0.22, zf + 0.90), (1, 0, 0), (0, -1, 0), 1.70, 1.55, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_blue'], frame_mat=m['frame_white'])

        # ICONIC CURVED CORNER LOGGIA BALCONY AT SEAM (X=7.8..10.8, curving smoothly out to Y=-0.15!)
        arc_seam = [(7.8, 1.40)] + [
            (7.8 + 3.0 * (i / 10.0), 1.40 - 1.55 * math.sin((i / 10.0) * math.pi * 0.5) ** 0.75)
            for i in range(1, 11)
        ] + [(10.8, 0.0)]
        poly_s = arc_seam + [(10.8, 1.48), (7.8, 1.48)]
        b.add_prism(poly_s, zf - 0.10, zf + 0.12, m_trim, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)
        b.add_railing(arc_seam, zf + 0.12, 0.96, m['iron_black'], style='bars_h', n_bars=4)
        b.add_window((8.4, 1.45, zf + 0.18), (1, 0, 0), (0, -1, 0), 1.9, 2.35, m, style='french',
                     wall_mat=m_beige, glass_mat=m['glass_blue'], frame_mat=m['frame_white'], sill=False)

        # Main front wing (X=10.8..34.6): crisp recessed horizontal ribbon window bands + projecting concrete spandrel ledges
        b.add_box(10.8, -0.18, zf + 0.0, W + 0.08, 0.05, zf + 0.24, m_trim, uv_scale=3.5)
        for col, wx in enumerate((11.6, 16.0, 20.4, 24.8, 29.2)):
            sh = 0.55 if (fl in (4, 5) and col in (0, 2)) else 0.0
            b.add_window((wx, 0, zf + 0.95), (1, 0, 0), (0, -1, 0), 3.65, 1.45, m, style='ribbon',
                         wall_mat=m_beige, glass_mat=m['glass_blue'], frame_mat=m['frame_white'], shutter_frac=sh)

        # Signature AC outdoor units mounted under windows (exact iconic feature of beige_climatiseurs!)
        if fl == 0:
            for ax in (13.4, 21.8, 26.2):
                b.add_ac_unit((ax, 0.0, zf + 0.30), (0, -1, 0), m)
        elif fl == 1:
            for ax in (13.6, 17.5, 22.0, 26.4, 30.8):
                b.add_ac_unit((ax, 0.0, zf + 0.30), (0, -1, 0), m)
        elif fl in (3, 5):
            for ax in (15.5, 24.2):
                b.add_ac_unit((ax, 0.0, zf + 0.30), (0, -1, 0), m)

        # Left side facade (X=0): 2 neat columns of recessed windows + occasional AC (matches VUE LATERALE)
        for wy in (3.5, 9.6):
            b.add_window((0, wy + 2.2, zf + 0.90), (0, -1, 0), (-1, 0, 0), 2.2, 1.50, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_blue'], frame_mat=m['frame_white'])
        if fl in (1, 3, 5):
            b.add_ac_unit((0.0, 2.8, zf + 0.80), (-1, 0, 0), m)

        # Right side facade (X=W): 2 neat columns of recessed windows
        for wy in (3.5, 9.6):
            b.add_window((W, wy, zf + 0.90), (0, 1, 0), (1, 0, 0), 2.1, 1.50, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Clean Rear facade (Y=D): 5 neat columns of recessed double windows (matches VUE ARRIERE)
        for col in range(5):
            rx = 5.2 + col * 5.8
            b.add_window((rx + 2.0, D, zf + 0.90), (-1, 0, 0), (0, 1, 0), 2.0, 1.50, m, style='double',
                         wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_white'],
                         shutter_frac=(0.5 if (col + fl) % 4 == 0 else 0.0))

    return b.export_glb(OUT_DIR / 'beige_climatiseurs.glb')


if __name__ == '__main__':
    build_ocre_paraboles()
    build_oriels()
    build_beige_climatiseurs()
