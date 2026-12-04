"""Importe les boucles moteur (essence, sport, diesel : 2 chacune), sans modifier la carte.
(2026-11-13 : sport et diesel ajoutés pour la base de voitures modulaire)"""
import unreal
from pathlib import Path

tasks = []
BANQUES = [(b, i) for b in ('essence', 'sport', 'diesel') for i in range(2)]
for banque, index in BANQUES:
    source = Path(r'C:\dev\game\assets\audio\engines') / f'{banque}_{index}.wav'
    task = unreal.AssetImportTask()
    task.filename = str(source)
    task.destination_path = '/Game/Casa/Audio'
    task.destination_name = f'S_{banque.capitalize()}_{index}'
    task.automated = True
    task.replace_existing = True
    task.save = True
    tasks.append(task)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for banque, index in BANQUES:
    sound = unreal.load_asset(f'/Game/Casa/Audio/S_{banque.capitalize()}_{index}')
    if sound is None:
        raise RuntimeError(f'Import audio {index} manquant')
    sound.set_editor_property('looping', True)
    unreal.EditorAssetLibrary.save_loaded_asset(sound)
unreal.log('[casa] boucles moteur importees (essence, sport, diesel) (sources CC0 du projet)')
