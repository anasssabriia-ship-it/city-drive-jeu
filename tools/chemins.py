"""Chemins communs des outils (jeu, projet Godot, Blender, Godot, toktx), Windows ou Linux. (2026-11-12, passage sur Windows)
Chaque chemin peut être forcé par une variable d'environnement :
    CITY_GAME     dossier du jeu            (Windows : C:\\dev\\game,   Linux : ~/Documents/videtics/gitlab/game)
    CITY_MYGAME   projet Godot              (Windows : C:\\dev\\mygame, Linux : ~/mygame)
    BLENDER       blender(.exe)             (sinon : Blender 5.0 installé, puis blender dans le PATH)
    GODOT         godot(.exe), 4.7.2        (sinon : installation winget, puis godot dans le PATH)
    TOKTX         toktx(.exe), KTX 4.3.2    (sinon : C:\\Program Files\\KTX-Software, ~/tools/ktx, puis le PATH)
Utilisation dans un script (même lancé avec python -I) :
    import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # (adapter si le script est dans un sous-dossier)
    from chemins import GAME, MYGAME, BLENDER
Vérification : python tools/chemins.py"""
import os, sys, glob, shutil
from pathlib import Path

WIN = os.name == 'nt'
HOME = Path.home()


def _env_path(name, default):
    v = os.environ.get(name)
    return Path(v) if v else Path(default)


GAME = _env_path('CITY_GAME', r'C:\dev\game' if WIN else HOME / 'Documents/videtics/gitlab/game')
MYGAME = _env_path('CITY_MYGAME', r'C:\dev\mygame' if WIN else HOME / 'mygame')


def _find(env, patterns, names):
    """Variable d'environnement, puis motifs glob (le plus récent d'abord), puis le PATH. None si introuvable."""
    v = os.environ.get(env)
    if v: return v
    for pat in patterns:
        hits = sorted(glob.glob(os.path.expandvars(os.path.expanduser(pat))), reverse=True)
        if hits: return hits[0]
    for n in names:
        p = shutil.which(n)
        if p: return p
    return None


if WIN:
    _PF = os.environ.get('ProgramFiles', r'C:\Program Files')
    _LOCAL = os.environ.get('LOCALAPPDATA', str(HOME / 'AppData/Local'))
    BLENDER = _find('BLENDER', [_PF + r'\Blender Foundation\Blender 5.0\blender.exe',
                                _PF + r'\Blender Foundation\Blender *\blender.exe'], ['blender'])
    GODOT = _find('GODOT', [_LOCAL + r'\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_*\Godot_v4.7.2-stable_win64_console.exe',
                            _LOCAL + r'\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_*\Godot_v4.7.2-stable_win64.exe',
                            _LOCAL + r'\Microsoft\WinGet\Links\godot.exe'], ['godot'])
    TOKTX = _find('TOKTX', [_PF + r'\KTX-Software\bin\toktx.exe'], ['toktx'])
    FONT = r'C:\Windows\Fonts\arial.ttf'            # (remplace DejaVuSans.ttf de Linux)
    FONT_BOLD = r'C:\Windows\Fonts\arialbd.ttf'     # (remplace DejaVuSans-Bold.ttf)
else:
    BLENDER = _find('BLENDER', [str(GAME / 'blender-5.0.0-linux-x64/blender')], ['blender'])
    GODOT = _find('GODOT', [], ['godot', 'godot4'])   # (sur l'ancien PC : flatpak org.godotengine.Godot)
    TOKTX = _find('TOKTX', ['~/tools/ktx/KTX-Software-4.3.2-Linux-x86_64/bin/toktx'], ['toktx'])
    FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

if __name__ == '__main__':
    for k in ('GAME', 'MYGAME', 'BLENDER', 'GODOT', 'TOKTX', 'FONT', 'FONT_BOLD'):
        v = globals()[k]
        print(f'{k:10} {v}  {"OK" if v and os.path.exists(v) else "INTROUVABLE"}')
    print(f'{"PYTHON":10} {sys.executable}')
