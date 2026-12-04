# City Sample -> Casa (2026-11-13, points 1 à 6 de A_FAIRE « ce qu'on reprend de City Sample ») : liste des assets utiles
# AVEC leurs dépendances dures (export_unreal/city_sample_paquets.txt) ; city_sample_copier.py recopie ensuite leurs
# fichiers dans Casa aux mêmes chemins, sans rien écraser.
# À lancer DANS le projet City Sample :
#   UnrealEditor-Cmd D:\dev\CitySample\CitySample.uproject -run=pythonscript -script=city_sample_extraire.py
import os
import unreal
reg = unreal.AssetRegistryHelpers.get_asset_registry()
out = []
def L(*a): out.append(' '.join(str(x) for x in a))

DOSSIERS = [
    '/Game/Crowd/Character/Anims/Interacts',   # 1, 2, 4 : voiture (conducteur, passager, camionnette), bancs
    '/Game/Gameplay/Driving',                  # 1 : interactions d'entrée / sortie d'Epic (référence)
    '/Game/Building/Material/Window',          # 3 : fenêtres avec intérieurs
    '/Game/Audio/Vehicles',                    # 5 : sons de voiture
    '/Game/Audio/Soundscape',                  # 5 : ambiance de ville
    '/Game/Effect/Vehicle',                    # 6 : feux, effets
]
# CASA_CS_DOSSIERS=d1;d2 : ne prendre que ces dossiers (ex. le kit Art déco /Game/Building/CH/A pour le générateur)
if os.environ.get('CASA_CS_DOSSIERS'): DOSSIERS = ['/Game/' + d.split('/Game/')[-1].strip('/') for d in os.environ['CASA_CS_DOSSIERS'].split(';')]   # (Git Bash réécrit /Game/... en chemin Windows)
# voitures : dossier selon la version du projet
if not os.environ.get('CASA_CS_DOSSIERS'):
    for d in ('/Game/Vehicle', '/Game/Vehicles', '/Game/Vehicle/Vehicle_Hero'):
        if unreal.EditorAssetLibrary.does_directory_exist(d): DOSSIERS.append(d); break
paquets = []
# CASA_CS_PAQUETS=fichier : liste de paquets (un par ligne) au lieu des dossiers (ex. piétons cuits : pietons_paquets.txt)
if os.environ.get('CASA_CS_PAQUETS'):
    paquets = [l.strip() for l in open(os.environ['CASA_CS_PAQUETS'], encoding='utf8') if l.strip().startswith('/Game/')]
    DOSSIERS = []
for d in DOSSIERS:
    a = reg.get_assets_by_path(d, recursive=True)
    L(d, len(a), 'assets')
    paquets += sorted({str(x.package_name) for x in a})
L('total', len(paquets))
# inventaire (pour choisir ensuite)
for p in paquets: L('  ', p)
# dépendances (comme l'outil de migration, qui ne fait rien en commandlet) : paquets /Game/ liés en dur, récursivement
opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=False, include_hard_package_references=True,
                                            include_searchable_names=False, include_soft_management_references=False,
                                            include_hard_management_references=False)
vus, pile = set(), list(paquets)
while pile:
    p = pile.pop()
    if p in vus: continue
    vus.add(p)
    for d in reg.get_dependencies(p, opt) or []:
        d = str(d)
        if d.startswith('/Game/') and d not in vus: pile.append(d)
L('avec dépendances', len(vus))
open(r'C:\dev\game\export_unreal\city_sample_paquets.txt', 'w', encoding='utf8').write(chr(10).join(sorted(vus)))
open(r'C:\dev\game\export_unreal\city_sample_extraire.txt', 'w', encoding='utf8').write(chr(10).join(out))
