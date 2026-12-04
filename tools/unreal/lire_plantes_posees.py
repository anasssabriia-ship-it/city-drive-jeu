# Liste les plantes posées à la main (Blueprints /Game/Casa/Plantes/BP_*) : étiquette, Blueprint, position (m du jeu)
# -> tools/unreal/plantes_posees.json   (éditeur : -ExecCmds="py C:/dev/game/tools/unreal/lire_plantes_posees.py")
import os, sys, json
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
out = []
try:
    import import_ville as iv
    iv.faire_niveau(); iv.tout_charger()
    for a in iv.acteurs.get_all_level_actors():
        cl = a.get_class().get_path_name()
        if '/Game/Casa/Plantes/' not in cl: continue
        t = a.get_actor_location()
        out.append({'etiquette': a.get_actor_label(), 'bp': cl.split('/')[-1].split('.')[0], 'x': round(t.x / 100, 2), 'z': round(t.y / 100, 2), 'h': round(t.z / 100, 2), 'chemin': a.get_path_name()})
except Exception:
    import traceback; out.append({'erreur': traceback.format_exc()})
json.dump(out, open(r'C:\dev\game\tools\unreal\plantes_posees.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
unreal.SystemLibrary.quit_editor()
