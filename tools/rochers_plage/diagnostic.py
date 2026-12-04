"""Diagnostic d'un GLB avant allègement (2026-11-23) : ce que verront alleger.py et rendu.py, en une passe.

Affiche la taille du fichier décomposée (maillage vs images), les maillages avec leur nombre de triangles et leur
emprise locale, les nœuds et leurs transformations (l'échelle ×100 d'un scan change tout le cadrage), et pour chaque
image sa taille, son format, son poids réel et si son canal alpha sert vraiment.

    python tools/rochers_plage/diagnostic.py modele.glb [modele2.glb ...]
"""
import sys, os, struct, json, math
from PIL import Image
import io


def lire(p):
    b = open(p, 'rb').read()
    pos, js, binoff = 12, None, None
    while pos + 8 <= len(b):
        clen, ctype = struct.unpack('<I4s', b[pos:pos + 8])
        if ctype == b'JSON':
            js = json.loads(b[pos + 8:pos + 8 + clen])
        else:
            binoff = pos + 8
        pos += 8 + clen
        while pos % 4:
            pos += 1
    return b, js, binoff or 0


def decompose(m):
    """Du glTF (colonne, ligne majeure) : translation, échelle, et l'angle de rotation si la partie linéaire est un
    simple pivot."""
    t = [m[12], m[13], m[14]]
    col = [[m[0], m[1], m[2]], [m[4], m[5], m[6]], [m[8], m[9], m[10]]]
    e = [math.sqrt(sum(v * v for v in c)) for c in col]
    obliquite = abs(col[0][0] * col[1][0] + col[0][1] * col[1][1] + col[0][2] * col[1][2]) / max(e[0] * e[1], 1e-9)
    return t, e, obliquite


for p in sys.argv[1:]:
    b, js, binoff = lire(p)
    acc = js['accessors']
    vus = js.get('views', [])
    print('== %s   %.2f Mo' % (os.path.basename(p), len(b) / 1e6))
    # part respective du maillage et des images
    octets_images = 0
    for im in js.get('images', []):
        octets_images += js['bufferViews'][im['bufferView']]['byteLength']
    octets_geo = 0
    vus_geo = set()
    for me in js.get('meshes', []):
        for pr in me['primitives']:
            for ai in list(pr['attributes'].values()) + ([pr['indices']] if 'indices' in pr else []):
                vus_geo.add(acc[ai]['bufferView'])
    for i in vus_geo:
        if i is not None:
            octets_geo += js['bufferViews'][i]['byteLength']
    print('   maillage %.2f Mo (%.0f%%) ; images %.2f Mo (%.0f%%)' % (
        octets_geo / 1e6, 100 * octets_geo / len(b), octets_images / 1e6, 100 * octets_images / len(b)))
    tot = 0
    for mi, me in enumerate(js.get('meshes', [])):
        for pi, pr in enumerate(me['primitives']):
            a = acc[pr['attributes']['POSITION']]
            t = acc[pr['indices']]['count'] // 3 if 'indices' in pr else a['count'] // 3
            tot += t
            attrib = sorted(pr['attributes'])
            print('   mesh %d.%d %-30s %7d tri  X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f  %s' % (
                mi, pi, me.get('name', '?')[:30], t, a['min'][0], a['max'][0], a['min'][1], a['max'][1],
                a['min'][2], a['max'][2], ' '.join(attrib)))
    print('   TRIANGLES TOTAL %d' % tot)
    for i, n in enumerate(js.get('nodes', [])):
        if 'matrix' in n:
            t, e, ob = decompose(n['matrix'])
            det = 'matrix echelle %s transl %s' % ([round(v, 2) for v in e], [round(v, 1) for v in t])
            if ob > 0.02:
                det += ' (partie lineaire non orthogonale, oblicuite %.3f)' % ob
        else:
            det = ' '.join('%s %s' % (k, [round(v, 2) for v in n[k]]) for k in ('translation', 'rotation', 'scale') if k in n)
        print('   node %d %-30s mesh=%s  %s' % (i, n.get('name', '?')[:30], n.get('mesh'), det or 'identite'))
    for i, im in enumerate(js.get('images', [])):
        bv = js['bufferViews'][im['bufferView']]
        o, l = bv.get('byteOffset', 0), bv['byteLength']
        img = Image.open(io.BytesIO(b[binoff + o:binoff + o + l]))
        alpha = '—'
        if 'A' in img.getbands():
            mini, maxi = img.getchannel('A').getextrema()
            alpha = 'opaque' if mini == 255 else 'SERV (%d..%d)' % (mini, maxi)
        print('   image %d %-24s %dx%d %s %.2f Mo  alpha %s' % (i, (im.get('name') or '')[:24], img.width, img.height,
                                                                img.format, l / 1e6, alpha))
    for m in js.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        ch = [k.replace('Texture', '') for k in pbr if k.endswith('Texture')]
        autres = [k.replace('Texture', '') for k in m if k.endswith('Texture')]
        print('   materiau %-26s %s %s' % (m.get('name', '?')[:26], ' '.join(ch), ('| ' + ' '.join(autres)) if autres else ''))
