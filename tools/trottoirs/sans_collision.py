# (2026-11-23) AUCUNE collision sur : dessus de bordure (SM_bordures_larges_*), bandes de gazon de Moulay Youssef, marquages
# posés en repères (sauf plateaux). L'import leur avait fait des formes simples (une boîte englobant tout le maillage) :
# la voiture de départ reposait à 0,246 m sur la boîte des bandes de gazon. On vide la géométrie simple (agg_geom) et on
# règle CTF_USE_SIMPLE_AS_COMPLEX (-> pas de collision du tout).
import unreal
from pathlib import Path
lib = unreal.EditorAssetLibrary; out = []
def compte(bs):
    g = bs.get_editor_property('agg_geom')
    return sum(len(g.get_editor_property(k)) for k in ('box_elems', 'sphere_elems', 'sphyl_elems', 'convex_elems'))
for p in lib.list_assets('/Game/Casa/Reperes', recursive=False):
    nom = p.split('/')[-1].split('.')[0]
    if not (nom.startswith('SM_bordures_larges_') or nom in ('SM_moulay_youssef_gazon_bandes', 'SM_presque_gratuit_gerbes', 'SM_presque_gratuit_ecume') or ('marquages' in nom and 'plateaux' not in nom)): continue
    sm = unreal.load_asset(p); bs = sm.get_editor_property('body_setup')
    if not bs: out.append(nom + ' : pas de body_setup'); continue
    avant = compte(bs)
    bs.set_editor_property('agg_geom', unreal.KAggregateGeom())
    bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    sm.set_editor_property('body_setup', bs); lib.save_loaded_asset(sm, False)
    out.append('%s : %d formes avant, %d après' % (nom, avant, compte(sm.get_editor_property('body_setup'))))
Path(r'C:\dev\game\tools\trottoirs\sans_collision.txt').write_text('\n'.join(out), encoding='utf8')
