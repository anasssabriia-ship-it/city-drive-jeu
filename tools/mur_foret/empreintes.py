"""Empreintes des imports Unreal (2026-11-26) : sha1 du .glb + de ses positions dans le manifeste (repères) ou de l'origine
de la tuile. Même empreinte que le dernier import réussi => ni réimport ni repose. Partagé par import_unreal.py (dans
Unreal) et par les chaînes (hors Unreal) :
    python tools/mur_foret/empreintes.py url1,url2,...   -> n'affiche que les urls à importer (séparées par des virgules)"""
import os, sys, json, hashlib
JEU = r'C:\dev\game'; EXPORT = os.environ.get('CASA_EXPORT', r'C:\dev\game\export_unreal')
FICHIER = os.path.join(JEU, 'tools', 'mur_foret', 'import_empreintes.json')

def charger():
    try: return json.load(open(FICHIER, encoding='utf8'))
    except Exception: return {}

def calculer(url, man):
    chemin = os.path.join(EXPORT if url.startswith('tuiles/') else JEU, url)
    try: h = hashlib.sha1(open(chemin, 'rb').read())
    except Exception: return None
    if url.startswith('tuiles/'): pos = [t.get('origine') for t in man['tuiles'] if t['fichier'] == url]
    else: pos = [r['matrice'] for r in man['reperes'] if r['url'] == url]
    h.update(json.dumps(pos, sort_keys=True).encode()); return h.hexdigest()

def a_importer(urls, man=None, connues=None):
    man = man or json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))
    connues = charger() if connues is None else connues
    if os.environ.get('CASA_IMPORT_FORCER') == '1': return list(urls)
    return [u for u in urls if not calculer(u, man) or connues.get(u) != calculer(u, man)]

if __name__ == '__main__':
    urls = [u for u in sys.argv[1].split(',') if u]
    print(','.join(a_importer(urls)))
