"""Les deux Mercedes allégées par Codex (tools/mercedes_3mb, < 3 Mo) mises dans le jeu sans les marques (règle du
projet : pas de vraies marques ni logos) : les primitives des matériaux de badges, plaque de nom et logo retirées
directement dans le JSON du GLB (le reste, images et attributs quantifiés, inchangé octet pour octet).
  - Classe S (W140, « S600 ») : dmas, Sketchfab, CC BY 4.0 -> assets/cars/mercedes_s600.glb
  - A45 S AMG : Ddiaz Design, Sketchfab, CC BY-NC-SA 4.0 (pas d'usage commercial) -> assets/cars/mercedes_a45.glb
    python3 tools/mercedes_jeu/sans_logos.py"""
import json, struct, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SRC = Path('/home/videtics/Téléchargements')
LOGO = re.compile(r'badge|nameplate|logo', re.I)
for src, dst in (('mercedes_s-class_3mo.glb', 'mercedes_s600.glb'), ('2023_mercedes-benz_a45_s_amg_4matic_3mo.glb', 'mercedes_a45.glb')):
    b = (SRC / src).read_bytes(); n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n]); rest = b[20 + n:]
    out_mats = {i for i, m in enumerate(j['materials']) if LOGO.search(m.get('name', ''))}
    removed = 0
    for me in j['meshes']:
        keep = [p for p in me['primitives'] if p.get('material') not in out_mats]
        removed += len(me['primitives']) - len(keep); me['primitives'] = keep
    empty = {i for i, me in enumerate(j['meshes']) if not me['primitives']}
    for nd in j['nodes']:
        if nd.get('mesh') in empty: del nd['mesh']
    # (les maillages vides restent dans la liste, sans primitive : on leur en laisse une invalide ? non -> on les retire)
    if empty:
        remap = {}; meshes = []
        for i, me in enumerate(j['meshes']):
            if i in empty: continue
            remap[i] = len(meshes); meshes.append(me)
        j['meshes'] = meshes
        for nd in j['nodes']:
            if 'mesh' in nd: nd['mesh'] = remap[nd['mesh']]
    doc = json.dumps(j, separators=(',', ':')).encode(); doc += b' ' * (-len(doc) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(doc) + len(rest)) + struct.pack('<II', len(doc), 0x4E4F534A) + doc + rest
    (ROOT / 'assets/cars' / dst).write_bytes(out)
    print(dst, 'primitives de logos retirées :', removed, [j['materials'][i]['name'] for i in out_mats] if False else '', len(out) // 1024, 'ko')
