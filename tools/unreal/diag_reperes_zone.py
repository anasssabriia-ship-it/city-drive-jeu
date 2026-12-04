import json, unreal
L=[]
for chemin, t in json.load(open(r'C:\dev\game\export_unreal\reperes_zone.json')):
    sm=unreal.load_asset(chemin); n=sm.get_num_triangles(0) if sm else -1
    L.append('%.2f %s %d/%d' % (n/max(t,1), chemin.split('/')[-1], n, t))
open(r'C:\dev\game\export_unreal\diag_reperes_zone.txt','w').write('\n'.join(sorted(L)))
