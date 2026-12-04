"""Matériaux nommés dans les GLB des maisons (comme annoter_materiaux.py de Codex : l'export « PLACEHOLDER » ne les garde
pas ; le rôle vient du nom de nœud villa_<rôle>). ct_menuiserie = menuiserie sombre des fenêtres.
    python tools/villas_reference/annoter_maisons.py"""
from pathlib import Path
import sys, re, json
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
D = Path(r'C:\dev\game\tools\villas_reference\maisons')
canon = json.loads(Path(r'C:\dev\game\resultats_codex\catalogue_50_villas_cotieres\import_unreal.json').read_text())['shared_materials']
for i in range(1, 51):
    rec = json.loads((D / ('modele_%02d.json' % i)).read_text()); f = D / ('maison_%02d.glb' % i); g = GLB(f); mats = []
    for node in g.doc['nodes']:
        if 'mesh' not in node: continue
        role = re.sub(r'\.\d{3}$', '', node['name'].removeprefix('villa_'))
        key = role + ('|' + rec['palette'] if role in ('stuc_blanc', 'enduit_sable') else '')
        assert key in canon or role == 'ct_menuiserie', (f.name, role)
        k = len(mats); mats.append(dict(name=role))
        for p in g.doc['meshes'][node['mesh']]['primitives']: p['material'] = k
    g.doc['materials'] = mats; g.save(f)
print('maisons annotées')
