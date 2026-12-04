"""Lit les annotations de la carte interactive (localStorage de Brave, clé casa.annotations.monde.v2) sans passer par le
bouton « Copier pour Claude » : copie des tables LevelDB, lecture des blocs (snappy décompressé à la main), dernière valeur.
Lecture seule. -> comparaisons/annotations_carte_<date>.json
    python tools/carte/lire_annotations_brave.py"""
import glob, json, os, shutil, struct, sys, tempfile, datetime
D = os.path.expandvars(r'%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\Default\Local Storage\leveldb')
CLE = b'casa.annotations.monde.v2'

def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7f) << s; s += 7
        if c < 0x80: return r, i

def snappy(b):
    n, i = varint(b, 0); out = bytearray()
    while i < len(b):
        t = b[i]; k = t & 3
        if k == 0:
            l = t >> 2
            if l >= 60: nb = l - 59; l = int.from_bytes(b[i + 1:i + 1 + nb], 'little'); i += nb
            l += 1; out += b[i + 1:i + 1 + l]; i += 1 + l; continue
        if k == 1: l = ((t >> 2) & 7) + 4; off = ((t >> 5) << 8) | b[i + 1]; i += 2
        elif k == 2: l = (t >> 2) + 1; off = int.from_bytes(b[i + 1:i + 3], 'little'); i += 3
        else: l = (t >> 2) + 1; off = int.from_bytes(b[i + 1:i + 5], 'little'); i += 5
        for _ in range(l): out.append(out[-off])
    return bytes(out)

def bloc(f, off, size):
    raw = f[off:off + size]; typ = f[off + size]
    return snappy(raw) if typ == 1 else raw

def entrees(blk):
    nr = struct.unpack('<I', blk[-4:])[0]; fin = len(blk) - 4 - 4 * nr; i = 0; cle = b''
    while i < fin:
        sh, i = varint(blk, i); ns, i = varint(blk, i); vl, i = varint(blk, i)
        cle = cle[:sh] + blk[i:i + ns]; i += ns; v = blk[i:i + vl]; i += vl; yield cle, v

trouves = []
tmp = tempfile.mkdtemp()
for src in sorted(glob.glob(D + '/*.ldb'), key=os.path.getmtime):
    f = open(shutil.copy(src, tmp), 'rb').read()
    if len(f) < 48: continue
    ft = f[-48:]; _, i = varint(ft, 0); _, i = varint(ft, i); io, i = varint(ft, i); isz, i = varint(ft, i)
    for _, h in entrees(bloc(f, io, isz)):
        o, j = varint(h, 0); s, j = varint(h, j)
        try:
            for k, v in entrees(bloc(f, o, s)):
                if CLE in k: trouves.append((os.path.getmtime(src), int.from_bytes(k[-8:], 'little') >> 8, v))
        except Exception: pass
for src in glob.glob(D + '/*.log'):                                          # journal récent (non compressé)
    b = open(shutil.copy(src, tmp), 'rb').read(); p = b.find(CLE)
    while p >= 0:
        trouves.append((os.path.getmtime(src) + 1, 1 << 60, b[p + len(CLE):p + len(CLE) + 2000000])); p = b.find(CLE, p + 1)
best = None
for t, seq, v in sorted(trouves, key=lambda x: (x[1], x[0])):
    for dec in ((lambda x: x[1:].decode('utf-16-le')), (lambda x: x[1:].decode('latin-1')), (lambda x: x[x.find(b'['):].decode('latin-1'))):
        try:
            txt = dec(v); txt = txt[txt.find('['):]; obj, _ = json.JSONDecoder().raw_decode(txt); best = obj; break
        except Exception: continue
if best is None: sys.exit('annotations introuvables')
out = 'C:/dev/game/comparaisons/annotations_carte_%s.json' % datetime.date.today().strftime('%Y%m%d')
json.dump(best, open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print('ANNOTATIONS', len(best), '->', out)
for a in best: print(a.get('num', a.get('n', a.get('id'))), a.get('type'), a.get('categorie'), (a.get('texte') or a.get('titre') or a.get('note') or '')[:50])
