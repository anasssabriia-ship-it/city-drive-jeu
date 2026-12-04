"""Maisons du catalogue plus proches de la villa côtière de référence (2026-11-21) : fenêtres étroites (0,42 m) -> ~1,05 m,
menuiserie bois sombre dans chaque baie (cadre, montant central, traverse haute) comme sur la planche.
Reprend tel quel le script d'extraction des maisons de Codex (remplacement_villas_cotieres/scripts/preparer_maisons.py, qui
exécute catalogue_50_villas_cotieres/scripts/generer.py jusqu'à la maison) en ne modifiant que ces deux points ;
sorties dans tools/villas_reference/maisons/ (les fichiers de Codex ne sont pas touchés).
    blender -b --python tools/villas_reference/maisons_fenetres.py [-- debut nombre]"""
import sys
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\villas_reference'); OUT = ICI / 'maisons'; OUT.mkdir(exist_ok=True)
P = Path(r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts\preparer_maisons.py').read_text(encoding='utf-8')
G = Path(r'C:\dev\game\resultats_codex\catalogue_50_villas_cotieres\scripts\generer.py').read_text(encoding='utf-8')
# 1) largeurs : les baies étroites (< 1 m) deviennent des fenêtres de ~1,05 m
ancien = [l for l in G.splitlines() if l.startswith(' inject=f"')][0]
nouveau = (' inject=f"\\nOPEN = {{edge:[(s,(w*{wide!r} if w>1 else {(1.0+.05*(index%3))!r}),1+(z0-1)*{ratio!r},1+(z1-1)*{ratio!r},kind) '
           'for s,w,z0,z1,kind in values] for edge,values in OPEN.items()}}\\n"')
assert ancien in G; G = G.replace(ancien, nouveau)
# 2) menuiserie bois sombre dans chaque baie
cle = "  def rect(mat,s0,s1,t0,t1,zz0,zz1):kit.obox(M,mat,a,d,n,s0,s1,t0,t1,zz0,zz1,scale=.7)\n"
assert cle in G
G = G.replace(cle, cle + "  fb=.065;dd=-depth+.004;dk=kit.mat('ct_menuiserie',color=(.13,.08,.05),rough=.6)\n"
              "  for q in [(s-w/2,s-w/2+fb,z0,z1),(s+w/2-fb,s+w/2,z0,z1),(s-w/2,s+w/2,z1-fb,z1),(s-w/2,s+w/2,z0,z0+fb),(s-.03,s+.03,z0,z1),(s-w/2,s+w/2,z0+(z1-z0)*.72-.03,z0+(z1-z0)*.72+.03)]:rect(dk,q[0],q[1],dd,dd+.06,q[2],q[3])\n")
P = P.replace("R=Path(r'C:\\dev\\game\\resultats_codex\\remplacement_villas_cotieres');OUT=R/'modeles'", "R=Path(r'C:\\dev\\game\\tools\\villas_reference');OUT=R/'maisons'")
P = P.replace("text=original.read_text(encoding='utf-8').rsplit('for i in range(START',1)[0]", "text=GTEXT.rsplit('for i in range(START',1)[0]")
assert 'GTEXT' in P and "villas_reference');OUT=R/'maisons'" in P
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
debut, nombre = (int(a[0]), int(a[1])) if len(a) == 2 else (0, 50)
P = P.replace("for i in range(50):env['build'](i)", f"for i in range({debut},{debut + nombre}):env['build'](i)")
P = P.replace("(R/'modeles_prets.json').write_text", "if False:(R/'modeles_prets.json').write_text")
exec(compile(P, 'preparer_maisons_fenetres', 'exec'), {'GTEXT': G, '__name__': '__main__'})
