# Recopie dans Casa les paquets City Sample listés par city_sample_extraire.py (export_unreal/city_sample_paquets.txt),
# aux mêmes chemins /Game/..., SANS écraser : un fichier déjà présent dans Casa est laissé et signalé (conflit).
import os, shutil
CS = r'D:\dev\CitySample\Content'
CASA = r'C:\dev\Casa\Content'
paquets = open(r'C:\dev\game\export_unreal\city_sample_paquets.txt', encoding='utf8').read().split()
copies, conflits, absents = 0, [], []
for p in paquets:
    base = p[len('/Game/'):].replace('/', os.sep)
    trouve = False
    for ext in ('.uasset', '.umap', '.uexp', '.ubulk', '.uptnl'):
        src = os.path.join(CS, base + ext)
        if not os.path.exists(src): continue
        trouve = True
        dst = os.path.join(CASA, base + ext)
        if os.path.exists(dst):
            if os.path.getsize(dst) != os.path.getsize(src): conflits.append(p)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst); copies += 1
    if not trouve: absents.append(p)
print('fichiers copiés', copies, '; conflits (différents, laissés)', len(set(conflits)), '; introuvables', len(absents))
for c in sorted(set(conflits))[:30]: print('  conflit', c)
for a in absents[:10]: print('  absent', a)

# plugins dont ces assets ont besoin (sans Traffic / CitySampleMassCrowd, propres au projet d'Epic)
import json
up = r'C:\dev\Casa\Casa.uproject'
j = json.load(open(up, encoding='utf-8-sig'))
noms = {p['Name'] for p in j['Plugins']}
ajout = [n for n in ('ContextualAnimation', 'Metasound', 'AudioModulation', 'Soundscape', 'MotoSynth', 'AnimToTexture', 'Niagara', 'ChaosVehiclesPlugin') if n not in noms]
j['Plugins'] += [{'Name': n, 'Enabled': True} for n in ajout]
json.dump(j, open(up, 'w', encoding='utf-8'), indent=4, ensure_ascii=False)
print('plugins ajoutés', ajout)
