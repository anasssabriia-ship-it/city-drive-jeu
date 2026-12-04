# (2026-11-30) Casabus pour la circulation : assets/cars/casabus.glb a ses roues posées dans le repère du bus (nœuds sans
# translation). voitures_trafic.py lit le centre d'une roue dans la translation de son nœud : on recentre chaque roue
# (sommets - centre, translation = centre) -> assets/cars/casabus_trafic.glb. Le rayon est lu dans les bornes (voitures_trafic.py).
#   python tools/voitures_toutes/bus_trafic.py
import json, struct, os
import numpy as np
JEU = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
src = os.path.join(JEU, 'assets/cars/casabus.glb'); dst = os.path.join(JEU, 'assets/cars/casabus_trafic.glb')
d = open(src, 'rb').read()
n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n])
off = 20 + n; lb = struct.unpack('<I', d[off:off + 4])[0]
buf = bytearray(d[off + 8:off + 8 + lb])
fait = set()
for nd in j['nodes']:
    if not nd.get('name', '').startswith('Wheel'): continue
    assert 'translation' not in nd and 'matrix' not in nd
    m = j['meshes'][nd['mesh']]
    acc = {p['attributes']['POSITION'] for p in m['primitives']}
    mn = np.min([j['accessors'][a]['min'] for a in acc], axis=0); mx = np.max([j['accessors'][a]['max'] for a in acc], axis=0)
    c = (mn + mx) / 2
    for a in acc:
        assert a not in fait; fait.add(a)
        A = j['accessors'][a]; bv = j['bufferViews'][A['bufferView']]
        assert A['componentType'] == 5126 and bv.get('byteStride', 12) == 12
        o = bv.get('byteOffset', 0) + A.get('byteOffset', 0)
        v = np.frombuffer(bytes(buf[o:o + 12 * A['count']]), dtype='<f4').reshape(-1, 3) - c.astype('<f4')
        buf[o:o + 12 * A['count']] = v.astype('<f4').tobytes()
        A['min'] = [float(x) for x in v.min(0)]; A['max'] = [float(x) for x in v.max(0)]
    nd['translation'] = [float(x) for x in c]
    print(nd['name'], 'centre', [round(float(x), 3) for x in c], 'rayon', round(float((mx - mn)[1] / 2), 3))
js = json.dumps(j).encode('utf8'); js += b' ' * ((4 - len(js) % 4) % 4)
corps = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)
open(dst, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + len(corps)) + corps)
print('->', dst)
