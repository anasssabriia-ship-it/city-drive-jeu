# Importe assets/audio/<dossier>/boucles/*.wav dans /Game/Casa/Audio/Moteurs (boucles PCM, submix SM_Moteurs).
# UnrealEditor-Cmd C:/dev/Casa/Casa.uproject -run=pythonscript -script=C:/dev/game/tools/sons_moteur/importer_unreal.py
# Dossiers : variable d'environnement CASA_SONS (ex. "markeasting,engine_sim"), défaut markeasting.
import unreal, os
from pathlib import Path
DEST = '/Game/Casa/Audio/Moteurs'; tools = unreal.AssetToolsHelpers.get_asset_tools(); lib = unreal.EditorAssetLibrary
submix = unreal.load_asset(DEST + '/SM_Moteurs'); assert submix
tasks = []
for d in os.environ.get('CASA_SONS', 'markeasting').split(','):
    for f in sorted((Path(r'C:\dev\game\assets\audio') / d / 'boucles').glob('*.wav')):
        t = unreal.AssetImportTask(); t.filename = str(f); t.destination_path = DEST; t.destination_name = f.stem
        t.automated = True; t.replace_existing = True; t.save = False; tasks.append(t)
tools.import_asset_tasks(tasks); n = 0
for t in tasks:
    assert t.imported_object_paths, t.filename
    s = unreal.load_asset(t.imported_object_paths[0]); assert isinstance(s, unreal.SoundWave)
    s.set_editor_property('looping', True); s.set_editor_property('sound_submix_object', submix)
    s.set_editor_property('sound_asset_compression_type', unreal.SoundAssetCompressionType.PCM)
    s.set_editor_property('loading_behavior', unreal.SoundWaveLoadingBehavior.FORCE_INLINE)
    lib.save_loaded_asset(s); n += 1
unreal.log('SONS_IMPORTES ' + str(n))
