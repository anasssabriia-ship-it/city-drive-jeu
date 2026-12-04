"""Défloutage d'un atlas : réduit de moitié, Real-ESRGAN x4 (tools/upscale_x4.py), ramené à la taille voulue.
Les bords des fenêtres et des menuiseries deviennent francs ; pas de détail inventé à grande échelle.
    python3 tools/affiner_flous/defloute.py <in.png> <out.png> [px]"""
import sys, subprocess, os
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1:3]; im = Image.open(src).convert('RGB'); px = int(sys.argv[3]) if len(sys.argv) > 3 else im.size[0]
tmp = out + '.demi.png'; im.resize((im.size[0] // 2, im.size[1] // 2), Image.LANCZOS).save(tmp)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'upscale_x4.py'), tmp, out + '.x4.png'], check=True)
Image.open(out + '.x4.png').resize((px, px), Image.LANCZOS).save(out)
os.remove(tmp); os.remove(out + '.x4.png'); print('défloutée', out, px)
