"""Inspection rapide d'un glb : noeuds, maillages, matériaux, images (affinage du quartier populaire, 2026-12-02)."""
import json, struct, sys
def lire(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n])
for p in sys.argv[1:]:
    g = lire(p); print('==', p)
    print(' nodes', [(n.get('name'), n.get('mesh'), n.get('translation'), n.get('rotation'), n.get('scale'), n.get('children')) for n in g['nodes']])
    print(' meshes', [(m['name'], [p.get('material') for p in m['primitives']]) for m in g['meshes']])
    print(' mats', [(m['name'], m.get('pbrMetallicRoughness', {}).get('baseColorTexture', {}).get('index'), m.get('pbrMetallicRoughness', {}).get('baseColorFactor'), m.get('alphaMode')) for m in g['materials']])
    print(' tex', g.get('textures'), [(i.get('name'), i.get('mimeType'), g['bufferViews'][i['bufferView']]['byteLength'] if 'bufferView' in i else None) for i in g.get('images', [])])
