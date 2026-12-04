# (2026-11-16, vidéo Gorka Games « GTA in UE5 », chapitre Motion Matching) : le joueur GASP n'avance plus de côté (strafe) :
# il se tourne vers sa direction comme dans GTA ; caméra « Close ». Modifie les valeurs par défaut de BP_Casa_JoueurGASP.
import unreal
bp = unreal.load_asset('/Game/Casa/Personnage/BP_Casa_JoueurGASP')
cdo = unreal.get_default_object(unreal.load_class(None, '/Game/Casa/Personnage/BP_Casa_JoueurGASP.BP_Casa_JoueurGASP_C'))
s = cdo.get_editor_property('CharacterInputState')
t = s.export_text().replace('WantsToStrafe_5_64E842184F7691CD179DFCBA7158A4D9=True', 'WantsToStrafe_5_64E842184F7691CD179DFCBA7158A4D9=False')
s.import_text(t); cdo.set_editor_property('CharacterInputState', s)
_e = type(cdo.get_editor_property('CameraStyle')); cdo.set_editor_property('CameraStyle', _e.CLOSE)
unreal.EditorAssetLibrary.save_loaded_asset(bp, False)
cdo2 = unreal.get_default_object(unreal.load_class(None, '/Game/Casa/Personnage/BP_Casa_JoueurGASP.BP_Casa_JoueurGASP_C'))
open(r'C:\dev\game\export_unreal\gasp_libre.txt', 'w').write('%s\n%s' % (cdo2.get_editor_property('CharacterInputState').export_text(), cdo2.get_editor_property('CameraStyle')))
