import struct
p = r'C:\dev\Casa\Donnees\instances_ab.bin'
d = open(p, 'rb').read()
v, n = struct.unpack_from('<II', d, 4)
pos = 12
tot = 0
sorts = {}
for _ in range(n):
    ln = struct.unpack_from('<H', d, pos)[0]; pos += 2
    pos += ln
    ls = struct.unpack_from('<H', d, pos)[0]; pos += 2
    s = d[pos:pos + ls].decode('utf8'); pos += ls
    cnt = struct.unpack_from('<I', d, pos)[0]; pos += 4
    pos += cnt * 48
    tot += cnt
    sorts[s] = sorts.get(s, 0) + cnt
print('version', v, 'modeles', n, 'total', tot, 'fin', pos, 'taille', len(d))
for k in sorted(sorts):
    if 'villa' in k:
        print('  %-34s %d' % (k, sorts[k]))
