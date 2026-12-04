"""Wave 1 rebuilt buildings: B24 moderniste_bas, B23 mixte_bleu, B11 blanc_courbe, B14 boulevard_jaune.
Run inside Blender:
    blender -b --python C:/dev/game/gemini_results/immeubles_refaits/build_wave1.py
"""
import sys, math
from pathlib import Path
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
from arch_kit import BuildingBuilder

OUT_DIR = Path(r'C:\dev\game\gemini_results\immeubles_refaits\glbs')


# ==============================================================================
# 1. B24 moderniste_bas (20.6 x 9.3 x 11.1 m)
# ==============================================================================
def build_moderniste_bas():
    b = BuildingBuilder('moderniste_bas')
    m = b.preset_mats()
    m_wall = b.mat_plaster('plaster_peeling_cream')
    m_band = b.mat_plaster('plaster_cream')
    m_plinth = b.mat_plaster('plaster_grey_pale')

    W, D = 20.2, 8.9
    R = 2.1  # smooth curved SE corner radius

    # Footprint with smooth curved SE corner at (W-R, R)
    arc_se = b.arc_pts(W - R, R, R, -90, 0, segs=16)
    fp = [(0, 0)] + arc_se + [(W, D), (0, D)]

    # Ground plinth (0..0.35) + Ground floor (0.35..4.25) + Upper floor (4.25..8.45) + Attic parapet (8.45..10.5)
    b.add_prism(fp, 0.0, 0.35, m_plinth, mat_top=m_plinth, uv_scale=3.0, cap_bottom=True)
    b.add_prism(fp, 0.35, 8.45, m_wall, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_parapet(fp, 8.45, 2.05, m_wall, mat_cap=m_band, thickness=0.35)

    # Smooth wrap-around projecting modernist horizontal concrete bands
    band_path = [(0, 0)] + b.arc_pts(W - R, R, R + 0.38, -90, 0, segs=16) + [(W + 0.38, D)]
    # Projecting floor slab band (Z=4.20..4.88) and upper cornice band (Z=7.85..8.42)
    b.add_strip_wall([(p[0], p[1] - 0.38 if i == 0 else p[1]) for i, p in enumerate(band_path)],
                     4.20, 4.88, 0.45, m_band, uv_scale=4.0)
    # Better clean extruded band following offset outer contour on front + curve + east side
    outer_b = [(0, -0.38)] + b.arc_pts(W - R, R, R + 0.38, -90, 0, segs=16) + [(W + 0.38, D)]
    inner_b = [(0, 0.05)] + b.arc_pts(W - R, R, R - 0.05, -90, 0, segs=16) + [(W - 0.05, D)]
    poly_band = outer_b + list(reversed(inner_b))
    b.add_prism(poly_band, 4.22, 4.86, m_band, mat_top=m_band, uv_scale=4.0, cap_bottom=True)
    b.add_prism(poly_band, 7.82, 8.38, m_band, mat_top=m_band, uv_scale=4.0, cap_bottom=True)
    # Thin subtle intermediate sill line
    outer_s = [(0, -0.14)] + b.arc_pts(W - R, R, R + 0.14, -90, 0, segs=16) + [(W + 0.14, D)]
    poly_sill = outer_s + list(reversed(inner_b))
    b.add_prism(poly_sill, 5.15, 5.30, m_band, mat_top=m_band, uv_scale=4.0, cap_bottom=True)

    # Ground floor front commercial bays (Y=0, facing -Y)
    b.add_shopfront((1.9, 0, 0.35), (1, 0, 0), (0, -1, 0), 3.1, 3.65, m, kind='shutter', pier_mat=m_wall, shutter_mat=m['shutter_brown'])
    b.add_shopfront((6.0, 0, 0.35), (1, 0, 0), (0, -1, 0), 5.0, 3.65, m, kind='glazed', pier_mat=m_wall)
    b.add_shopfront((11.1, 0, 0.35), (1, 0, 0), (0, -1, 0), 3.1, 3.65, m, kind='shutter', pier_mat=m_wall, shutter_mat=m['shutter_brown'])
    # Corner glazed entry on front-right near curve + East side shop bays
    b.add_shopfront((16.2, 0, 0.35), (1, 0, 0), (0, -1, 0), 1.85, 3.65, m, kind='glazed', pier_mat=m_wall)
    for y0 in (2.3, 4.5, 6.6):
        b.add_shopfront((W, y0, 0.35), (0, 1, 0), (1, 0, 0), 1.9, 3.65, m, kind='glazed', pier_mat=m_wall)

    # Upper floor front: 3 ribbon windows with tilted wooden louvered awnings
    for x0 in (1.7, 6.2, 10.6):
        b.add_window((x0, 0, 5.32), (1, 0, 0), (0, -1, 0), 2.75, 2.25, m, style='triple',
                     wall_mat=m_band, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                     sill=False, awning_tilt=True)

    # ICONIC CURVED GLASS-BLOCK CORNER (X=15.0..W-R -> curved SE corner -> Y=R..3.6)
    gb_path = [(15.0, -0.04)] + b.arc_pts(W - R, R, R + 0.04, -90, 0, segs=16) + [(W + 0.04, 3.7)]
    z_gb0, z_gb1 = 5.26, 7.68
    s_acc = 0.0
    for i in range(len(gb_path) - 1):
        a, p2 = gb_path[i], gb_path[i + 1]
        seg = math.hypot(p2[0] - a[0], p2[1] - a[1])
        nh = ((p2[1] - a[1]) / seg, -(p2[0] - a[0]) / seg, 0.0)
        uvs = [(s_acc / 1.6, 0), ((s_acc + seg) / 1.6, 0),
               ((s_acc + seg) / 1.6, (z_gb1 - z_gb0) / 1.6), (s_acc / 1.6, (z_gb1 - z_gb0) / 1.6)]
        b.add_quad((a[0], a[1], z_gb0), (p2[0], p2[1], z_gb0), (p2[0], p2[1], z_gb1), (a[0], a[1], z_gb1),
                   m['glass_block'], uvs=uvs, normal_hint=nh)
        s_acc += seg
    # Steel frame bars bordering the glass block corner
    b.add_strip_wall(gb_path, z_gb0 - 0.06, z_gb0 + 0.04, 0.08, m['frame_dark'])
    b.add_strip_wall(gb_path, z_gb1 - 0.04, z_gb1 + 0.06, 0.08, m['frame_dark'])

    # East side upper floor windows (Y=4.2..8.3)
    for y0 in (4.3, 6.4):
        b.add_window((W, y0, 5.35), (0, 1, 0), (1, 0, 0), 1.8, 2.2, m, style='double',
                     wall_mat=m_band, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                     sill=False, awning_tilt=True)

    # Rear facade (Y=D, facing +Y): 3 high horizontal strip windows + left service door
    for x0 in (6.1, 9.6, 13.1):
        b.add_window((x0 + 2.4, D, 6.05), (-1, 0, 0), (0, 1, 0), 2.4, 0.95, m, style='double',
                     wall_mat=m_wall, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=True)
    b.add_shopfront((19.5, D, 0.35), (-1, 0, 0), (0, 1, 0), 1.35, 2.8, m, kind='glazed', pier_mat=m_wall)

    # Rooftop small stairwell bulkhead on rear-right (matches ref elevation)
    b.add_box(14.5, 5.5, 8.45, 17.8, 8.6, 11.1, m_wall, mat_top=m['roof_conc'], uv_scale=4.0)
    return b.export_glb(OUT_DIR / 'moderniste_bas.glb')


# ==============================================================================
# 2. B23 mixte_bleu (12.9 x 14.5 x 17.4 m)
# ==============================================================================
def build_mixte_bleu():
    b = BuildingBuilder('mixte_bleu')
    m = b.preset_mats()
    m_beige = b.mat_plaster('plaster_peeling_cream')
    m_blue = b.mat_plaster('plaster_blue')
    m_offw = b.mat_plaster('plaster_offwhite')
    m_party = b.mat_plaster('plaster_party_weathered')

    W, D = 12.9, 14.5
    X_SPLIT = 4.85
    R_C = 1.55  # rounded front-right corner

    # Ground floor (0..3.75m): travertine base across full width
    arc_gr = b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=12)
    fp_full = [(0, 0)] + arc_gr + [(W, D), (0, D)]
    b.add_prism(fp_full, 0.0, 3.75, m['travertine'], mat_top=m['roof_conc'], uv_scale=2.6, cap_bottom=True)

    # Ground floor commercial bays on front (Y=0)
    b.add_shopfront((0.65, 0, 0.0), (1, 0, 0), (0, -1, 0), 2.85, 3.35, m, kind='shutter', pier_mat=m['travertine'], shutter_mat=m['shutter_grey'])
    b.add_shopfront((3.95, 0, 0.0), (1, 0, 0), (0, -1, 0), 1.45, 3.50, m, kind='glazed', pier_mat=m['travertine'])
    b.add_shopfront((5.85, 0, 0.0), (1, 0, 0), (0, -1, 0), 2.95, 3.35, m, kind='shutter', pier_mat=m['travertine'], shutter_mat=m['shutter_grey'])
    b.add_shopfront((9.20, 0, 0.0), (1, 0, 0), (0, -1, 0), 2.40, 3.35, m, kind='shutter', pier_mat=m['travertine'], shutter_mat=m['shutter_grey'])

    # Upper left weathered beige mass (X=0..X_SPLIT, Z=3.75..15.2)
    b.add_box(0.0, 0.0, 3.75, X_SPLIT, D, 14.6, m_beige, mat_top=m['roof_conc'], uv_scale=4.0)
    b.add_parapet([(0, 0), (X_SPLIT, 0), (X_SPLIT, D), (0, D)], 14.6, 0.85, m_beige, mat_cap=m_offw, thickness=0.28)
    # Left party wall weathering overlay
    b.add_quad((-0.02, D, 3.75), (-0.02, 0, 3.75), (-0.02, 0, 15.45), (-0.02, D, 15.45), m_party, uv_scale=5.0, normal_hint=(-1, 0, 0))

    # Upper right powder-blue corner mass (X=X_SPLIT..W, curved corner at front-right, Z=3.75..14.45)
    fp_blue = [(X_SPLIT, 0)] + b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=14) + [(W, D), (X_SPLIT, D)]
    b.add_prism(fp_blue, 3.75, 14.45, m_blue, mat_top=m['roof_conc'], uv_scale=4.0)
    b.add_parapet(fp_blue, 14.45, 0.55, m_blue, mat_cap=m_offw, thickness=0.25)

    # 3 upper residential floors (Z_base = 3.75, 7.15, 10.55; floor h = 3.40)
    for fl in range(3):
        zf = 3.75 + fl * 3.40
        # Left beige wing: wide window with curved wrought-iron security grille + narrow balcony door
        b.add_window((1.25, 0, zf + 0.85), (1, 0, 0), (0, -1, 0), 1.90, 1.95, m, style='double',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'],
                     curved_grille=True)
        b.add_window((3.70, 0, zf + 0.20), (1, 0, 0), (0, -1, 0), 0.90, 2.55, m, style='french',
                     wall_mat=m_beige, glass_mat=m['glass_dark'], frame_mat=m['frame_brown'], sill=False)
        # Small metal balcony on left doorway
        b.add_balcony([(3.55, 0), (4.75, 0)], zf + 0.15, 0.16, 0.72, m_offw, m['iron_black'], rail_h=0.95, rail_style='bars_h', n_bars=3)
        # Beige horizontal stringcourse
        b.add_box(-0.08, -0.10, zf - 0.10, X_SPLIT, 0.05, zf + 0.12, m_beige, uv_scale=3.0)

        # ICONIC CURVED BLUE BALCONY WITH ORNATE FILIGREE SCREEN (X=4.9..8.45)
        r_bal = 0.88
        arc_bal = b.arc_pts(4.9 + r_bal, -r_bal, r_bal, 180, 270, segs=10)
        # Wait: curved left return curving from (4.9, 0) smoothly forward to (4.9+r_bal, -r_bal) then straight to (8.45, -r_bal)
        bal_outer = [(4.90, 0.0)] + [
            (4.90 + r_bal * (1 - math.cos(math.radians(a))), -r_bal * math.sin(math.radians(a)))
            for a in range(10, 91, 10)
        ] + [(8.45, -r_bal), (8.45, 0.0)]
        # Floor slab + curved solid blue parapet band (h = 1.02 m)
        b.add_prism(bal_outer, zf - 0.12, zf + 1.02, m_blue, mat_top=m_offw, uv_scale=3.0, cap_bottom=True)
        # Crisp white horizontal coping band running from curved balcony across right side!
        wrap_out = bal_outer[:-1] + [(W - R_C, -0.14)] + b.arc_pts(W - R_C, R_C, R_C + 0.14, -90, 0, segs=14) + [(W + 0.14, D)]
        wrap_in = [(4.90, 0.06), (8.45, 0.06), (W - R_C, 0.06)] + b.arc_pts(W - R_C, R_C, R_C - 0.06, -90, 0, segs=14) + [(W - 0.06, D)]
        b.add_prism(wrap_out + list(reversed(wrap_in)), zf + 0.96, zf + 1.14, m_offw, mat_top=m_offw, uv_scale=3.0, cap_bottom=True)

        # Recessed ornate dark filigree/moucharabieh screen filling curved bay above parapet
        fil_path = bal_outer[1:-1]
        z_f0, z_f1 = zf + 1.06, zf + 3.05
        s_acc = 0.0
        for i in range(len(fil_path) - 1):
            p1, p2 = fil_path[i], fil_path[i + 1]
            # Slightly inset 6 cm inside curved rim
            seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            if seg < 1e-4: continue
            nh = ((p2[1] - p1[1]) / seg, -(p2[0] - p1[0]) / seg, 0.0)
            uvs = [(s_acc / 1.2, 0), ((s_acc + seg) / 1.2, 0),
                   ((s_acc + seg) / 1.2, (z_f1 - z_f0) / 1.2), (s_acc / 1.2, (z_f1 - z_f0) / 1.2)]
            b.add_quad((p1[0], p1[1] + 0.05, z_f0), (p2[0], p2[1] + 0.05, z_f0),
                       (p2[0], p2[1] + 0.05, z_f1), (p1[0], p1[1] + 0.05, z_f1),
                       m['filigree'], uvs=uvs, normal_hint=nh)
            s_acc += seg
        # Curved lintel beam capping the filigree bay
        b.add_prism(bal_outer, zf + 3.05, zf + 3.40, m_blue, mat_top=m_blue, uv_scale=3.0, cap_bottom=True)

        # 2 crisp tall windows to the right of the curved filigree bay
        for wx in (9.25, 10.95):
            b.add_window((wx, 0, zf + 1.12), (1, 0, 0), (0, -1, 0), 0.92, 1.88, m, style='double',
                         wall_mat=m_offw, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=True, lintel=True)

        # Right side facade (X=W, facing +X): 3 crisp windows per floor
        for wy in (3.2, 6.8, 10.6):
            b.add_window((W, wy, zf + 1.12), (0, 1, 0), (1, 0, 0), 1.05, 1.85, m, style='double',
                         wall_mat=m_offw, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=True)

    # Top curved cornice + black tubular roof railing along blue wing front & right
    rail_top = [(4.90, -0.75), (8.45, -0.75), (W - R_C, -0.05)] + b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=12) + [(W, 7.5)]
    b.add_railing(rail_top, 14.98, 0.95, m['iron_black'], style='bars_h', n_bars=2)

    # Properly textured rooftop stairwell penthouse (back-right, matching Opposite 3/4 view)
    b.add_box(6.4, 7.8, 14.45, 12.6, 14.2, 17.4, m_offw, mat_top=m['roof_conc'], uv_scale=3.5)
    b.add_window((7.2, 7.8, 15.2), (1, 0, 0), (0, -1, 0), 1.6, 1.1, m, style='double',
                 wall_mat=m_offw, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'])
    b.add_ac_unit((10.6, 7.8, 15.6), (0, -1, 0), m)

    # Clean rear facade (Y=D, facing +Y): weathered plaster + vertical stack of 4 stairwell windows
    b.add_quad((W, D + 0.02, 3.75), (0, D + 0.02, 3.75), (0, D + 0.02, 14.9), (W, D + 0.02, 14.9),
               m_party, uv_scale=5.0, normal_hint=(0, 1, 0))
    for fl in range(4):
        b.add_window((9.1, D + 0.02, 2.2 + fl * 3.15), (-1, 0, 0), (0, 1, 0), 1.45, 1.55, m, style='double',
                     wall_mat=m_offw, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'])
    return b.export_glb(OUT_DIR / 'mixte_bleu.glb')


# ==============================================================================
# 3. B11 blanc_courbe (20.1 x 19.4 x 22.2 m)
# ==============================================================================
def build_blanc_courbe():
    b = BuildingBuilder('blanc_courbe')
    m = b.preset_mats()
    m_w = b.mat_plaster('plaster_offwhite')
    m_trim = b.mat_plaster('plaster_white')

    W, D = 19.6, 17.8
    R_C = 2.4  # quarter-round corner balconies at front-right (W, 0)

    # Stepped rear footprint matching reference Rear Elevation (right back corner stepped inward by 2.2m)
    fp_main = [(0, 0), (W - R_C, 0)] + b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=14) + [
        (W, 11.8), (W - 2.2, 11.8), (W - 2.2, D), (0, D)
    ]
    # Ground floor (0..4.2 m): travertine stone piers + 6 shop bays (center 2 bays = iconic plum/magenta!)
    b.add_prism(fp_main, 0.0, 4.2, m['travertine'], mat_top=m['roof_conc'], uv_scale=2.8, cap_bottom=True)
    bay_xs = [(0.55, 2.85, 'half_shutter'), (3.75, 2.85, 'half_shutter'),
              (6.95, 2.85, 'magenta'), (10.05, 2.85, 'magenta'),
              (13.25, 2.55, 'half_shutter'), (16.10, 2.15, 'half_shutter')]
    for x0, bw, kind in bay_xs:
        if kind == 'magenta':
            b.add_box(x0 - 0.12, -0.08, 0.0, x0 + bw + 0.12, 0.06, 4.15, m['magenta'])
            b.add_shopfront((x0 + 0.1, -0.08, 0.0), (1, 0, 0), (0, -1, 0), bw - 0.2, 3.65, m, kind='glazed', pier_mat=m['magenta'])
        else:
            b.add_shopfront((x0, 0, 0.0), (1, 0, 0), (0, -1, 0), bw, 3.85, m, kind='half_shutter', pier_mat=m['travertine'], shutter_mat=m['shutter_grey'])

    # Upper 5 floors (Z = 4.2 .. 20.2 m, 5 x 3.2m) + crisp parapet (20.2 .. 21.3m)
    b.add_prism(fp_main, 4.2, 20.2, m_w, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_parapet(fp_main, 20.2, 1.1, m_w, mat_cap=m_trim, thickness=0.30)

    # Left 2 vertical framed pilasters (X=0.45..3.45 and X=3.95..6.85)
    for px0, px1 in ((0.45, 3.45), (3.95, 6.75)):
        # Protruding vertical surround strips
        b.add_box(px0, -0.22, 4.2, px0 + 0.34, 0.05, 21.1, m_trim, uv_scale=3.0)
        b.add_box(px1 - 0.34, -0.22, 4.2, px1, 0.05, 21.1, m_trim, uv_scale=3.0)
        b.add_box(px0, -0.22, 20.75, px1, 0.05, 21.15, m_trim, uv_scale=3.0)

    # ICONIC CENTRAL BOWED / CURVED BAY WINDOW (X = 7.25 .. 13.85, gently curved outward by 0.95m!)
    bow_n = 10
    bow_x0, bow_x1 = 7.25, 13.85
    def bow_curve(out_scale=0.95):
        pts = []
        for i in range(bow_n + 1):
            t = i / bow_n
            x = bow_x0 + (bow_x1 - bow_x0) * t
            y = -out_scale * math.sin(t * math.pi) ** 0.75
            pts.append((x, y))
        return pts

    bow_out = bow_curve(0.95)
    bow_poly = bow_out + [(bow_x1, 0.05), (bow_x0, 0.05)]

    for fl in range(5):
        zf = 4.2 + fl * 3.2
        # Left 2 columns windows (floor 1 = shutters closed, others crisp blue glass)
        sh = 0.85 if fl == 1 else 0.12
        b.add_window((1.05, -0.05, zf + 0.85), (1, 0, 0), (0, -1, 0), 1.80, 1.75, m, style='double',
                     wall_mat=m_trim, glass_mat=m['glass_blue'], frame_mat=m['frame_white'], shutter_frac=sh, shutter_mat=m['shutter_grey'])
        b.add_window((4.48, -0.05, zf + 0.85), (1, 0, 0), (0, -1, 0), 1.72, 1.75, m, style='double',
                     wall_mat=m_trim, glass_mat=m['glass_blue'], frame_mat=m['frame_white'], shutter_frac=sh, shutter_mat=m['shutter_grey'])

        # Central bowed bay: floor slab + spandrel + curved blue ribbon glazing (except fl==1 open balcony!)
        b.add_prism(bow_poly, zf, zf + 1.05, m_trim, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)
        b.add_prism(bow_poly, zf + 2.85, zf + 3.20, m_trim, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)
        if fl == 1:
            # Open recessed balcony on 2nd floor with dark metal railings (matches reference!)
            b.add_railing(bow_out, zf + 1.05, 0.95, m['iron_black'], style='bars_v')
            b.add_window((8.1, 0.0, zf + 0.35), (1, 0, 0), (0, -1, 0), 4.8, 2.4, m, style='ribbon',
                         wall_mat=m_w, glass_mat=m['glass_blue'], frame_mat=m['frame_white'], sill=False)
        else:
            # Continuous curved blue reflective ribbon glass along bow curve
            z_g0, z_g1 = zf + 1.05, zf + 2.85
            gm = m['glass_blue'] if fl in (2, 3) else m['glass_dark']
            for i in range(bow_n):
                p1, p2 = bow_out[i], bow_out[i + 1]
                dx, dy = p2[0] - p1[0], p2[1] - p1[1]
                seg = math.hypot(dx, dy)
                nh = (dy / seg, -dx / seg, 0.0)
                b.add_quad((p1[0], p1[1] + 0.04, z_g0), (p2[0], p2[1] + 0.04, z_g0),
                           (p2[0], p2[1] + 0.04, z_g1), (p1[0], p1[1] + 0.04, z_g1),
                           gm, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], normal_hint=nh)
                # Vertical aluminum mullion every 2 segments
                if i % 2 == 0:
                    b.add_oriented_box((p1[0], p1[1] + 0.02, z_g0), (dx, dy, 0), nh, (0, 0, 1), 0.06, 0.06, z_g1 - z_g0, m['frame_white'])
            b.add_strip_wall(bow_out, z_g0, z_g0 + 0.06, 0.08, m['frame_white'])
            b.add_strip_wall(bow_out, z_g1 - 0.06, z_g1, 0.08, m['frame_white'])

        # Narrow right-of-bow paired windows (X=14.3..17.0)
        for wx in (14.45, 15.85):
            b.add_window((wx, 0, zf + 0.70), (1, 0, 0), (0, -1, 0), 0.95, 1.95, m, style='double',
                         wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # ICONIC QUARTER-ROUND CURVED CORNER BALCONIES at front-right (smooth 14-seg arc!)
        arc_bal = b.arc_pts(W - R_C, R_C, R_C, -90, 0, segs=14)
        b.add_balcony(arc_bal, zf + 0.12, 0.20, 1.05, m_trim, m['iron_black'], rail_h=1.0, rail_style='bars_v')
        # Balcony French door set on the curved corner
        b.add_window((W - R_C + 0.3, 0.12, zf + 0.20), (0.7, 0.7, 0), (0.7, -0.7, 0), 1.65, 2.35, m, style='french',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        if fl in (1, 3):
            b.add_ac_unit((W + 0.02, 2.5, zf + 2.1), (1, 0, 0), m)

    # Top curved bow parapet + rooftop tubular guardrail
    b.add_prism(bow_poly, 20.2, 21.05, m_trim, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)
    b.add_railing(bow_out, 21.05, 0.75, m['iron_black'], style='bars_h', n_bars=2)
    b.add_railing([(0.2, 0.1), (7.1, 0.1)], 21.3, 0.65, m['iron_black'], style='bars_h', n_bars=1)

    # Clean stepped rear facade (matching reference bottom-right Rear view: 1 vertical stair window stack on right wing!)
    for fl in range(5):
        zf = 4.2 + fl * 3.2
        b.add_window((W - 3.6, D, zf + 1.0), (-1, 0, 0), (0, 1, 0), 1.15, 1.35, m, style='double',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_dark'])
        b.add_window((W, 6.2, zf + 0.85), (0, 1, 0), (1, 0, 0), 1.35, 1.75, m, style='double',
                     wall_mat=m_w, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

    # Clean rooftop stairwell penthouse
    b.add_box(11.0, 9.5, 20.2, 16.5, 15.5, 22.2, m_w, mat_top=m['roof_conc'], uv_scale=4.0)
    return b.export_glb(OUT_DIR / 'blanc_courbe.glb')


# ==============================================================================
# 4. B14 boulevard_jaune (10.6 x 41.7 x 25.3 m)
# ==============================================================================
def build_boulevard_jaune():
    b = BuildingBuilder('boulevard_jaune')
    m = b.preset_mats()
    m_yel = b.mat_plaster('plaster_yellow')
    m_trim = b.mat_plaster('plaster_cream')

    W, D = 9.4, 40.2
    # Ground floor (0..4.35 m): rusticated warm travertine stone base with projecting cornice
    b.add_box(0.0, 0.0, 0.0, W, D, 4.35, m['travertine'], mat_top=m['travertine'], uv_scale=2.6, skip_bottom=True)
    b.add_box(-0.22, -0.22, 4.18, W + 0.22, D + 0.22, 4.45, m['travertine'], uv_scale=2.6)

    # Front ground shopfronts (2 tall dark-framed glazed entrances)
    b.add_shopfront((0.8, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.6, 3.85, m, kind='glazed', pier_mat=m['travertine'])
    b.add_shopfront((5.0, 0, 0.0), (1, 0, 0), (0, -1, 0), 3.6, 3.85, m, kind='glazed', pier_mat=m['travertine'])
    # Side ground shopfronts along front half of BOTH long sides
    for side_x, n_out, u_dir in ((0.0, (-1, 0, 0), (0, -1, 0)), (W, (1, 0, 0), (0, 1, 0))):
        for k in range(7):
            y0 = 2.0 + k * 4.6
            if side_x == 0.0:
                b.add_shopfront((side_x, y0 + 3.4, 0.0), u_dir, n_out, 3.4, 3.75, m, kind='glazed' if k < 4 else 'shutter', pier_mat=m['travertine'])
            else:
                b.add_shopfront((side_x, y0, 0.0), u_dir, n_out, 3.4, 3.75, m, kind='glazed' if k < 4 else 'shutter', pier_mat=m['travertine'])

    # Upper 7 residential floors (Z = 4.45 .. 24.05 m, 7 x 2.8m) + parapet (24.05..24.85)
    b.add_box(0.0, 0.0, 4.45, W, D, 24.05, m_yel, mat_top=m['roof_conc'], uv_scale=4.5)
    b.add_parapet([(0, 0), (W, 0), (W, D), (0, D)], 24.05, 0.80, m_yel, mat_cap=m_trim, thickness=0.30)

    # 7 upper floors: iconic front projecting chamfered balconies with ornate black wrought-iron railings!
    for fl in range(7):
        zf = 4.45 + fl * 2.80
        # Front left bay (X=0.35..5.65): chamfered projecting balcony on floors 1..6 (and recessed window on fl 0)
        if fl >= 1:
            bal_path = [(-0.15, 0.0), (0.55, -1.15), (4.95, -1.15), (5.65, 0.0)]
            # Slab extending from wall (0..5.65, y=0) out to bal_path
            poly_sl = bal_path + [(5.65, 0.05), (-0.15, 0.05)]
            b.add_prism(poly_sl, zf - 0.16, zf + 0.08, m_yel, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)
            b.add_railing(bal_path, zf + 0.08, 0.96, m['iron_black'], style='ornate_x')
            # Projecting overhead chamfered bay canopy/soffit
            b.add_window((0.75, 0, zf + 0.12), (1, 0, 0), (0, -1, 0), 4.15, 2.30, m, style='triple',
                         wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        else:
            b.add_window((0.85, 0, zf + 0.75), (1, 0, 0), (0, -1, 0), 3.85, 1.65, m, style='triple',
                         wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

        # Front right single column window (X=6.7..8.6)
        sh_f = 0.65 if fl == 4 else 0.0
        b.add_window((6.75, 0, zf + 0.72), (1, 0, 0), (0, -1, 0), 1.85, 1.70, m, style='double',
                     wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=sh_f)

        # BOTH LONG SIDES: signature turquoise-green balconies near front (Y=4.4..8.6) + 6 rhythmic window columns!
        # Right side (X=W)
        b.add_balcony([(W, 4.4), (W, 8.6)], zf + 0.08, 0.18, 0.85, m_yel, m['iron_turq'], rail_h=0.95, rail_style='bars_h', n_bars=4)
        b.add_window((W, 5.1, zf + 0.15), (0, 1, 0), (1, 0, 0), 2.8, 2.25, m, style='french',
                     wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)
        # Left side (X=0)
        b.add_balcony([(0, 8.6), (0, 4.4)], zf + 0.08, 0.18, 0.85, m_yel, m['iron_turq'], rail_h=0.95, rail_style='bars_h', n_bars=4)
        b.add_window((0, 7.9, zf + 0.15), (0, -1, 0), (-1, 0, 0), 2.8, 2.25, m, style='french',
                     wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], sill=False)

        # 6 rhythmic window columns along BOTH long sides (Y = 12.2 .. 36.2)
        for col in range(6):
            yc = 12.2 + col * 4.5
            sh = 0.55 if (col + fl) % 5 == 0 else 0.0
            b.add_window((W, yc, zf + 0.72), (0, 1, 0), (1, 0, 0), 1.75, 1.65, m, style='double',
                         wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=sh)
            b.add_window((0, yc + 1.75, zf + 0.72), (0, -1, 0), (-1, 0, 0), 1.75, 1.65, m, style='double',
                         wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'], shutter_frac=sh)

        # Rear facade (Y=D): 2 neat columns of recessed stair windows
        for rx in (3.2, 7.2):
            b.add_window((rx, D, zf + 0.75), (-1, 0, 0), (0, 1, 0), 1.55, 1.55, m, style='double',
                         wall_mat=m_yel, glass_mat=m['glass_dark'], frame_mat=m['frame_white'])

    # Top chamfered crown over front balcony stack
    crown = [(-0.15, 0.0), (0.55, -1.15), (4.95, -1.15), (5.65, 0.0), (5.65, 0.05), (-0.15, 0.05)]
    b.add_prism(crown, 23.95, 24.75, m_yel, mat_top=m_trim, uv_scale=3.0, cap_bottom=True)

    # Rooftop stair bulkheads (2 clean yellow boxes)
    b.add_box(1.8, 10.0, 24.05, 7.6, 16.5, 25.3, m_yel, mat_top=m['roof_conc'], uv_scale=4.0)
    b.add_box(2.0, 27.0, 24.05, 7.4, 33.5, 25.3, m_yel, mat_top=m['roof_conc'], uv_scale=4.0)
    return b.export_glb(OUT_DIR / 'boulevard_jaune.glb')


if __name__ == '__main__':
    build_moderniste_bas()
    build_mixte_bleu()
    build_blanc_courbe()
    build_boulevard_jaune()
