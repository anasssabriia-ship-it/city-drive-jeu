"""Cree instances_ab.bin : variante A/B ou les haies/buissons de villa passent en 200 m sans ombre.

Le fichier d'origine n'est PAS modifie. La variante se teste avec :
  -CasaInstances=C:\\dev\\Casa\\Donnees\\instances_ab.bin

Regles C++ (CasaInstances.cpp:18-35) :
  tree*            -> 600 m, ombre OUI
  median_agave*    -> 200 m, ombre NON
On ne change que les sorts tree_villa_buissons et tree_villa_haies (1,76 M instances, 27 % du
fichier). Les arbres de rue (tree_0/tree_1), palmiers et clotures restent intacts.
"""
import struct

SRC = r'C:\dev\Casa\Donnees\instances.bin'
DST = r'C:\dev\Casa\Donnees\instances_ab.bin'
REMPLACEMENTS = {
    'tree_villa_buissons': 'median_agave_villa_buissons',
    'tree_villa_haies': 'median_agave_villa_haies',
}

data = open(SRC, 'rb').read()
assert data[:4] == b'CASI'
version, nmodeles = struct.unpack_from('<II', data, 4)
pos = 12
out = bytearray(data[:12])
changes = {}
for _ in range(nmodeles):
    (ln,) = struct.unpack_from('<H', data, pos); pos += 2
    modele = data[pos:pos + ln]; pos += ln
    (ls,) = struct.unpack_from('<H', data, pos); pos += 2
    sorte = data[pos:pos + ls].decode('utf8'); pos += ls
    (n,) = struct.unpack_from('<I', data, pos); pos += 4
    matrices = data[pos:pos + n * 12 * 4]; pos += n * 12 * 4
    nouvelle = REMPLACEMENTS.get(sorte, sorte).encode('utf8')
    if nouvelle.decode('utf8') != sorte:
        changes[sorte] = changes.get(sorte, 0) + n
    out += struct.pack('<H', ln) + modele
    out += struct.pack('<H', len(nouvelle)) + nouvelle
    out += struct.pack('<I', n) + matrices

assert pos == len(data), (pos, len(data))
with open(DST, 'wb') as f:
    f.write(out)
print('instances_ab.bin : %d octets' % len(out))
for k, v in sorted(changes.items()):
    print('  %-24s -> %-32s %d instances' % (k, REMPLACEMENTS[k], v))
print('total concerne : %d' % sum(changes.values()))
