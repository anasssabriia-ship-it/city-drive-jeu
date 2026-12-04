import unreal
L=[]
for n in ('SM_tile__1_0','SM_tile_0_0','SM_tile__1__1','SM_tile_0__1','SM_tile__2_0','SM_tile_1_0','SM_tile__4__1'):
    sm=unreal.load_asset('/Game/Casa/Tuiles/'+n)
    L.append('%s %s' % (n, sm.get_num_triangles(0) if sm else None))
open(r'C:\dev\game\export_unreal\diag_tuile.txt','w').write('\n'.join(L))
