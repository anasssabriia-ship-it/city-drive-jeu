"""Trace en vue de dessus (PNG) la geometrie exacte de chaque couche de marquage
sur 4 zones cles (depart_h2, bourgogne, zerktouni, el_hank) pour comparer lisses vs arrondis vs zones."""
import json, struct, glob, os
import numpy as np
from PIL import Image, ImageDraw

OUT = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\diag_couches.png'

def load_tris_in_box(paths, xmin, xmax, zmin, zmax):
    out = []
    for path in paths:
        d = open(path, 'rb').read()
        n = struct.unpack('<I', d[12:16])[0]
        J = json.loads(d[20:20+n]); B0 = 20+n+8
        def acc(i, dt, k):
            a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
            o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
            arr = np.frombuffer(d[o:o+a['count']*k*np.dtype(dt).itemsize], dt)
            return arr.reshape(-1, k) if k > 1 else arr
        for m in J.get('meshes', []):
            for p in m.get('primitives', []):
                pa = J['accessors'][p['attributes']['POSITION']]
                if 'min' in pa and 'max' in pa:
                    if pa['max'][0] < xmin or pa['min'][0] > xmax or pa['max'][2] < zmin or pa['min'][2] > zmax:
                        continue
                P = acc(p['attributes']['POSITION'], '<f4', 3)
                ia = J['accessors'][p['indices']]
                dt = '<u2' if ia['componentType'] == 5123 else '<u4'
                I = acc(p['indices'], dt, 1).reshape(-1, 3)
                T = P[I]
                cx = T[:, :, 0].mean(1); cz = T[:, :, 2].mean(1)
                mask = (cx >= xmin) & (cx <= xmax) & (cz >= zmin) & (cz <= zmax)
                if mask.any():
                    out.append(T[mask][:, :, [0, 2]])
    return np.concatenate(out) if out else np.zeros((0, 3, 2))

def load_road_tris_in_box(xmin, xmax, zmin, zmax):
    out = []
    man = json.load(open(r'C:\dev\game\export_unreal\manifeste.json', encoding='utf8'))
    for t in man['tuiles']:
        b = t['bornes']
        bx0, bx1, bz0, bz1 = (b[0][0], b[1][0], b[0][2], b[1][2]) if isinstance(b[0], list) else (b[0], b[1], b[2], b[3])
        if bx1 < xmin or bx0 > xmax or bz1 < zmin or bz0 > zmax:
            continue
        path = os.path.join(r'C:\dev\game\export_unreal', t['fichier'])
        if not os.path.exists(path): continue
        ox, oy, oz = t['origine']
        d = open(path, 'rb').read()
        n = struct.unpack('<I', d[12:16])[0]
        J = json.loads(d[20:20+n]); B0 = 20+n+8
        def acc(i, dt, k):
            a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
            o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
            arr = np.frombuffer(d[o:o+a['count']*k*np.dtype(dt).itemsize], dt)
            return arr.reshape(-1, k) if k > 1 else arr
        for nd in J.get('nodes', []):
            if 'mesh' not in nd: continue
            nm = nd.get('name', '')
            if 'roads_' not in nm or any(k in nm for k in ('footway', 'pedestrian', 'path', 'steps', 'track')):
                continue
            for p in J['meshes'][nd['mesh']]['primitives']:
                P = acc(p['attributes']['POSITION'], '<f4', 3)
                ia = J['accessors'][p['indices']]
                dt = '<u2' if ia['componentType'] == 5123 else '<u4'
                I = acc(p['indices'], dt, 1).reshape(-1, 3)
                T = P[I]
                T[:, :, 0] += ox; T[:, :, 2] += oz
                cx = T[:, :, 0].mean(1); cz = T[:, :, 2].mean(1)
                mask = (cx >= xmin) & (cx <= xmax) & (cz >= zmin) & (cz <= zmax)
                if mask.any():
                    out.append(T[mask][:, :, [0, 2]])
    return np.concatenate(out) if out else np.zeros((0, 3, 2))

lisses_files = glob.glob(r'C:\dev\game\assets\marquages_lisses\m_*.glb')
arr_files = glob.glob(r'C:\dev\game\assets\marquages_arrondis\m_*.glb')
gem_files = glob.glob(r'C:\dev\game\assets\marquages_gemini\*.glb')
zone_files = [
    r'C:\dev\game\assets\promenade_hassan2\marquages.glb',
    r'C:\dev\game\assets\el_hank\marquages.glb',
    r'C:\dev\game\assets\ain_diab_lignes\marquages.glb',
    r'C:\dev\game\assets\anfa_routes\A\marquages.glb',
    r'C:\dev\game\assets\anfa_routes\B\marquages.glb',
    r'C:\dev\game\assets\anfa_routes\C\marquages.glb',
    r'C:\dev\game\assets\anfa_cote\marquages.glb',
    r'C:\dev\game\assets\corniche_ouest\marquages.glb',
]

spots = [
    ('depart_h2', -34.5, -172.5, 45),
    ('bourgogne', -495.5, 682.5, 55),
    ('zerktouni', -30.5, 1354.5, 55),
    ('el_hank', -2028.5, -436.5, 55),
]

S = 440
# 4 rows (spots) x 3 cols: (1) lisses ONLY, (2) arrondis ONLY, (3) overlay ALL (red=lisses, green=arrondis, blue=zones, yellow=gemini)
canvas = Image.new('RGB', (S * 3, S * 4), (25, 25, 28))
dr_all = ImageDraw.Draw(canvas)

for ri, (name, cx, cz, R) in enumerate(spots):
    xmin, xmax, zmin, zmax = cx - R, cx + R, cz - R, cz + R
    roads = load_road_tris_in_box(xmin, xmax, zmin, zmax)
    tl = load_tris_in_box(lisses_files, xmin, xmax, zmin, zmax)
    ta = load_tris_in_box(arr_files, xmin, xmax, zmin, zmax)
    tg = load_tris_in_box(gem_files, xmin, xmax, zmin, zmax)
    tz = load_tris_in_box(zone_files, xmin, xmax, zmin, zmax)
    print(f'{name:12s}: roads={len(roads):5d} lisses={len(tl):4d} arrondis={len(ta):5d} gemini={len(tg):4d} zones={len(tz):4d}')

    def draw_panel(col, layers, title):
        ox, oy = col * S, ri * S
        dr_all.rectangle([ox, oy, ox + S - 1, oy + S - 1], fill=(175, 165, 150), outline=(90, 90, 90))
        def to_px(p):
            return (ox + (p[0] - xmin) / (xmax - xmin) * S, oy + (p[1] - zmin) / (zmax - zmin) * S)
        for t in roads:
            dr_all.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=(48, 50, 54))
        for tris, color in layers:
            for t in tris:
                dr_all.polygon([to_px(t[0]), to_px(t[1]), to_px(t[2])], fill=color)
        dr_all.rectangle([ox, oy, ox + S, oy + 20], fill=(15, 15, 18))
        dr_all.text((ox + 6, oy + 4), title, fill=(255, 230, 130))

    draw_panel(0, [(tl, (255, 255, 255))], f'{name} | LISSES ({len(tl)})')
    draw_panel(1, [(ta, (255, 255, 255))], f'{name} | ARRONDIS ({len(ta)})')
    draw_panel(2, [(ta, (70, 235, 90)), (tl, (255, 70, 70)), (tg, (255, 220, 40)), (tz, (60, 170, 255))],
               f'{name} | R=lisses G=arr Y=gem B=zone')

canvas.save(OUT)
print('Saved', OUT)
