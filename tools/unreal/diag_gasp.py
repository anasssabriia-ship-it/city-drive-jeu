import unreal
cls=unreal.load_class(None, '/Game/Casa/Personnage/BP_Casa_JoueurGASP.BP_Casa_JoueurGASP_C'); cdo=unreal.get_default_object(cls)
s=cdo.get_editor_property('CharacterInputState'); L=[]
for m in ('export_text','to_tuple'):
    try: L.append('%s: %s' % (m, getattr(s,m)()))
    except Exception as e: L.append('%s ? %s' % (m,e))
L.append(str(dir(s))[:1500])
open(r'C:\dev\game\export_unreal\diag_gasp.txt','w').write('\n'.join(L))
