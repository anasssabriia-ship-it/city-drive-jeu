import unreal
L=[]
for n in ('/Game/Casa/Reperes/SM_mur_vegetalise_mur_go_slow','/Game/Casa/Reperes/SM_mur_vegetalise_mur','/Game/Casa/Reperes/SM_hotel_cloture_mur'):
    sm=unreal.load_asset(n); ns=sm.get_editor_property('nanite_settings')
    L.append('%s enabled %s err %s pct %s keep %s' % (n.split('/')[-1], ns.enabled, ns.fallback_relative_error, ns.fallback_percent_triangles, getattr(ns,'keep_percent_triangles','?')))
open(r'C:\dev\game\export_unreal\diag_nanite.txt','w').write('\n'.join(L))
