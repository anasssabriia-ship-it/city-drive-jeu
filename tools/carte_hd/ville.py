"""Carte interactive HD de TOUTE la ville (2026-11-26, l'utilisateur : « fais la même chose pour toute la ville »).
Même prise de vue que capture.py (600 m, téléobjectif, exposition fixe), grille alignée sur la carte générale
(x -9300, y -2900 ; tuiles 250 x 140,625 m ; 84 x 123). Seules les tuiles à moins de ~150 m d'une route du jeu sont prises
(occupation.npy : 7 695 tuiles ; la mer et le vide sont laissés à la carte générale).
Place disque : 9 Go libres seulement -> capture par lots de 300 tuiles (un lancement du jeu par lot), chaque PNG (6 Mo)
converti tout de suite en JPEG dans le dossier publié puis supprimé ; pas de copie .image.js (carte ouverte par le serveur).
Reprise possible : les tuiles déjà publiées sont sautées.
    python tools/carte_hd/ville.py            (puis : python tools/carte_hd/ville.py publier)"""
import sys, os, json, math, time, shutil
from pathlib import Path
import numpy as np
from PIL import Image
ICI = Path(__file__).resolve().parent; sys.path.insert(0, str(ICI))
os.environ.setdefault('CARTE_EXPO', '-1')
import capture as cp
C = Path('C:/dev/game/resultats_codex/carte_interactive_casa')
X0, Y0, W, H, NX, NY = -9300.0, -2900.0, 250.0, 140.625, 84, 123
D = C / 'v_hd_ville'                                         # dossier publié (nom accepté par le serveur : v_[0-9a-f]+ ? non -> voir publier)
OCC = np.load(ICI / 'occupation.npy')

def dossier():
    # le serveur n'accepte que v_[0-9a-f]+ : nom fixe hexadécimal
    d = C / 'v_0c17e0000000ad'; d.mkdir(exist_ok=True); (d / 'hd.txt').write_text('calque HD ville entière (tools/carte_hd/ville.py)'); return d

def capturer():
    d = dossier()
    a_faire = [(i, j) for j in range(NY) for i in range(NX) if OCC[j, i] and not (d / ('%d_%d.jpg' % (i, j))).exists()]
    print(len(a_faire), 'tuiles à capturer', flush=True)
    for k in range(0, len(a_faire), 300):
        lot = a_faire[k:k + 300]; s = ICI / 'lot_brut'
        if s.exists(): shutil.rmtree(s)
        L = [cp.ligne('%d_%d' % (i, j), X0 + W * (i + 0.5), Y0 + H * (j + 0.5)) for (i, j) in lot]
        t0 = time.time(); code = cp.lancer(L, s, attente=1.2)
        n = 0
        for p in s.glob('*.png'):
            nom = p.stem.split('_', 1)[1]
            cp.recadrer(p, d / (nom + '.jpg'))
            with Image.open(d / (nom + '.jpg')) as im: im.resize((480, 270), Image.LANCZOS).save(d / ('m_' + nom + '.jpg'), quality=88)
            p.unlink(); n += 1
        shutil.rmtree(s, ignore_errors=True)
        print('lot %d/%d : %d tuiles, code %s, %.0f s, %.1f Go libres' % (k // 300 + 1, math.ceil(len(a_faire) / 300), n, code, time.time() - t0,
              shutil.disk_usage(C).free / 2 ** 30), flush=True)
        if shutil.disk_usage(C).free < 1.5 * 2 ** 30: print('ARRÊT : disque presque plein', flush=True); return
    print('CAPTURE FINIE', flush=True)

def publier():
    import re
    d = dossier()
    for v in C.glob('v_*'):                                   # ancien calque HD des 3 quartiers
        if v != d and (v / 'hd.txt').exists(): shutil.rmtree(v)
    H_ = C / 'carte.html'; s = H_.read_text(encoding='utf-8')
    meta = dict(version=d.name, x=X0, y=Y0, w=W, h=H, nx=NX, ny=NY)
    bloc = '<script>/*HD-DEBUT*/window.carteHD=%s;/*HD-FIN*/</script>' % json.dumps(meta)
    s = re.sub(r'<script>/\*HD-DEBUT\*/.*?/\*HD-FIN\*/</script>', lambda _: bloc, s, flags=re.S)
    s = s.replace('loadTile(img,d.version+"/"+key.slice(3)+".jpg")', 'img.src=d.version+"/"+key.slice(3)+".jpg"')   # (http seulement)
    H_.write_text(s, encoding='utf-8'); print('PUBLIÉ', d.name, len(list(d.glob('m_*.jpg'))), 'tuiles')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'publier': publier()
    else: capturer(); publier()
