"""Runs the validated HD volumes through the photo layer -> glbs_photo/<cle>.glb
    blender -b --python build_photo.py -- [cle ...]"""
import sys, importlib
sys.path.insert(0, r'C:\dev\game\gemini_results\immeubles_refaits')
import photo_layer
photo_layer.install()

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
WAVES = {
    'build_hd_wave1': ['moderniste_bas', 'mixte_bleu', 'blanc_courbe', 'boulevard_jaune'],
    'build_hd_wave2': ['ocre_paraboles', 'oriels', 'beige_climatiseurs'],
    'build_hd_wave3': ['quatre_couleurs', 'rangee_pastel', 'barre_blanche', 'blanc_palmiers'],
    'build_hd_wave4': ['pluriel', 'residence_beige_angle', 'saham'],
}
for mod, keys in WAVES.items():
    M = importlib.import_module(mod)
    for k in keys:
        if ARGS and k not in ARGS:
            continue
        try:
            getattr(M, 'build_' + k)()
        except Exception as e:
            import traceback; traceback.print_exc()
            print('ECHEC', k, e)
