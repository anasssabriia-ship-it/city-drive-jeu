import unreal
for p in ('/Game/Casa/Modeles/SM_I_19bz6yn',
          '/Game/Casa/Modeles/SM_I_11krfh7',
          '/Game/Casa/Modeles/SM_ClotureJardin_HaieTaillee'):
    sm = unreal.load_asset(p)
    if not sm:
        unreal.log('[src] %s INTROUVABLE' % p)
        continue
    try:
        smod = sm.get_editor_property('source_models')
        n = len(smod) if smod else 0
    except Exception as e:
        n = 'erreur %s' % e
    try:
        lodg = sm.get_editor_property('lod_group')
    except Exception as e:
        lodg = 'erreur %s' % e
    unreal.log('[src] %s source_models=%s lod_group=%s lods=%d' % (p.split('/')[-1], n, lodg, sm.get_num_lods()))
