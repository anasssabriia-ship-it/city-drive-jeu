"""Copies KTX2 des modèles du jeu : pour chaque modèle de tools/ktx2_list.json (fait par
tools/diagnostics/list_glbs.mjs), écrit <nom>.k.glb à côté (textures KTX2, tools/glb_to_ktx2.py) si
absent ou si le contenu de l'original a changé (empreinte SHA-1 notée dans assets/ktx2_sources.json : une
simple recopie par sync.sh, même contenu et date récente, ne refait rien), puis assets/ktx2_index.json (les modèles convertis) : le jeu charge la
copie .k.glb quand le modèle y figure (main.js). Les originaux (JPEG / PNG) restent la source pour Blender,
Godot et sync.sh : refaire ce script après les avoir changés.
    python3 tools/ktx2_build.py [--jobs 2]"""
import sys, os, json, struct, subprocess, hashlib, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 2
models = json.loads(Path('tools/ktx2_list.json').read_text())

def images(path):
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]
    return [i for i in json.loads(d[20:20 + n]).get('images', []) if i.get('mimeType') != 'image/ktx2']

SOURCES = Path('assets/ktx2_sources.json')
sources = json.loads(SOURCES.read_text()) if SOURCES.exists() else {}
lock = threading.Lock()
def sha(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()

def build(src):
    if not os.path.exists(src) or not images(src): return None
    dst = src[:-4] + '.k.glb'
    digest = sha(src)
    if os.path.exists(dst) and sources.get(src) == digest: return src
    if os.path.exists(dst) and src not in sources and os.path.getmtime(dst) >= os.path.getmtime(src):
        with lock: sources[src] = digest     # (copie faite avant les empreintes, à jour)
        return src
    r = subprocess.run([sys.executable, 'tools/glb_to_ktx2.py', src, dst], capture_output=True, text=True)
    if r.returncode:
        print('ÉCHEC', src, r.stdout[-300:], r.stderr[-300:], flush=True)
        if os.path.exists(dst): os.remove(dst)
        with lock: sources.pop(src, None)
        return None
    with lock: sources[src] = digest
    print(r.stdout.strip(), flush=True)
    return src

with ThreadPoolExecutor(jobs) as ex:
    done = [m for m in ex.map(build, models) if m]
# index : les modèles convertis (y compris ceux faits avant et toujours à jour)
SOURCES.write_text(json.dumps(sources, indent=0, sort_keys=True))
index = sorted(m for m in models if os.path.exists(m[:-4] + '.k.glb') and m in sources and os.path.exists(m) and sources[m] == sha(m))
Path('assets/ktx2_index.json').write_text(json.dumps(index))
print('index :', len(index), 'modèles en KTX2')
