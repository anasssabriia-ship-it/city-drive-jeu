"""Lit Donnees/instances.bin et classe les modeles par nombre d'instances.

Format (voir instances_bin.py) :
  'CASI' u32 version u32 nModeles
  par modele : u16 len + nom utf8, u16 len + sorte utf8, u32 n, puis n x 12 float32.

Ecrit export_unreal/instances_top.json : [{'modele':..., 'sorte':..., 'n':...}, ...]
tri du plus grand au plus petit. Sert a cibler les LODs et les A/B sur les sortes.
"""
import json
import struct

SRC = r'C:\dev\Casa\Donnees\instances.bin'
DST = r'C:\dev\game\export_unreal\instances_top.json'

with open(SRC, 'rb') as f:
    data = f.read()
assert data[:4] == b'CASI', data[:4]
version, nmodeles = struct.unpack_from('<II', data, 4)
pos = 12
lignes = []
for _ in range(nmodeles):
    (ln,) = struct.unpack_from('<H', data, pos); pos += 2
    modele = data[pos:pos + ln].decode('utf8'); pos += ln
    (ls,) = struct.unpack_from('<H', data, pos); pos += 2
    sorte = data[pos:pos + ls].decode('utf8'); pos += ls
    (n,) = struct.unpack_from('<I', data, pos); pos += 4
    lignes.append({'modele': modele, 'sorte': sorte, 'n': n})
    pos += n * 12 * 4

lignes.sort(key=lambda x: -x['n'])
with open(DST, 'w', encoding='utf8') as f:
    json.dump({'version': version, 'modeles': nmodeles, 'total': sum(x['n'] for x in lignes), 'lignes': lignes}, f, ensure_ascii=False, indent=1)

print('version', version, 'modeles', nmodeles, 'total', sum(x['n'] for x in lignes), 'octets', len(data))
for x in lignes[:30]:
    print('%10d  %-20s %s' % (x['n'], x['modele'], x['sorte']))
