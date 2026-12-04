# GASP dans Casa (2026-11-13, « mêmes mouvements que la vidéo ALS vs GASP ») : le projet Game Animation Sample
# d'Epic (créé par le lanceur dans C:\dev\GameAnimationSample) fournit le personnage à motion matching (~500 animations,
# enjambement / escalade). Ce script :
#  1. copie son contenu dans Casa (dossiers /Game/Blueprints, /Game/Characters/UE5_Mannequins|UEFN_Mannequin|..., /Game/Input...,
#     sans écraser : aucun fichier commun avec Casa) ;
#  2. ajoute ses plugins à Casa.uproject ;
#  3. ajoute ses canaux / profils de collision (Traversable, Mouse, Obstacle...) à Config/DefaultEngine.ini — avec
#     Traversable bloquant par défaut pour que toute la ville soit franchissable (dans GASP seuls les blocs de démo le sont) ;
#  4. copie ses tags (DefaultGameplayTags.ini) et ses variables DDCvar.
# Sans risque de le relancer.
import json, os, re, shutil, subprocess
GASP = r'C:\dev\GameAnimationSample'
CASA = r'C:\dev\Casa'
DOSSIERS = ['Audio', 'Blueprints', 'Characters', 'Input', 'Levels', 'MetaHumans', 'Misc', 'Widgets']

# 1. contenu
for d in DOSSIERS:
    subprocess.run(['robocopy', os.path.join(GASP, 'Content', d), os.path.join(CASA, 'Content', d), '/E', '/XC', '/XN', '/XO',
                    '/NFL', '/NDL', '/NJH', '/NJS', '/NP', '/MT:16'])

# 2. plugins
up = os.path.join(CASA, 'Casa.uproject')
casa = json.load(open(up, encoding='utf-8-sig'))
gasp = json.load(open(os.path.join(GASP, 'GameAnimationSample.uproject'), encoding='utf-8-sig'))
noms = {p['Name'] for p in casa['Plugins']}
ajout = [p for p in gasp['Plugins'] + [{'Name': 'IKRig', 'Enabled': True}] if p['Name'] not in noms]   # IKRig : retargeter dans le C++
casa['Plugins'] += ajout
# MovieSceneAnimMixer (cinématiques de GASP) : fait planter le jeu à l'apparition des piétons (ABP_Unarmed, assertion
# « Subsystem » d'AnimInstance.h) ; désactivé, l'AnimBP de GASP marche toujours (2026-11-13).
for p in casa['Plugins']:
    if p['Name'] == 'MovieSceneAnimMixer': p['Enabled'] = False
json.dump(casa, open(up, 'w', encoding='utf-8'), indent=4, ensure_ascii=False)
print('plugins ajoutés :', [p['Name'] for p in ajout])

# 3. collision + variables DDCvar
ini = os.path.join(CASA, 'Config', 'DefaultEngine.ini')
texte = open(ini, encoding='utf-8-sig').read()
src = open(os.path.join(GASP, 'Config', 'DefaultEngine.ini'), encoding='utf-8-sig').read()
def section(t, nom):
    m = re.search(r'^\[' + re.escape(nom) + r'\]\s*\n(.*?)(?=^\[|\Z)', t, re.S | re.M)
    return m.group(1) if m else None
for nom in ('/Script/Engine.CollisionProfile', '/Script/Engine.DataDrivenConsoleVariableSettings'):
    if section(texte, nom) is not None:
        print('déjà présent :', nom); continue
    corps = section(src, nom)
    if nom.endswith('CollisionProfile'):
        corps = corps.replace('Channel=ECC_GameTraceChannel1,DefaultResponse=ECR_Ignore', 'Channel=ECC_GameTraceChannel1,DefaultResponse=ECR_Block')
    texte = texte.rstrip('\n') + '\n\n[' + nom + ']\n' + corps.strip('\n') + '\n'
    print('ajouté :', nom)
open(ini, 'w', encoding='utf-8').write(texte)

# 4. tags
tags = os.path.join(CASA, 'Config', 'DefaultGameplayTags.ini')
if not os.path.exists(tags): shutil.copy(os.path.join(GASP, 'Config', 'DefaultGameplayTags.ini'), tags); print('tags copiés')
