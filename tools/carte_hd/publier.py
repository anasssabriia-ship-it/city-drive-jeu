"""Carte interactive HD (2026-11-26) : publie les tuiles HD (tools/carte_hd/tuiles, capture.py zone) dans la carte de Codex
(resultats_codex/carte_interactive_casa) comme CALQUE HD posé par-dessus la carte générale, sans toucher à ses tuiles :
  - dossier v_<empreinte> (nom accepté par le serveur déjà lancé, qu'on ne redémarre pas) : <i>_<j>.jpg (1920 x 1080,
    0,13 m/pixel), m_<i>_<j>.jpg (480 x 270, zoom moyen) et leurs .image.js (ouverture en file://) ;
  - carte.html (sauvegarde carte.html.avant_hd_20261126) : grille HD écrite dans la page (window.carteHD), tuiles HD
    dessinées après la carte générale dès qu'elles font plus de 150 pixels à l'écran, zoom maximal porté à 8 pixels / m
    au-dessus des zones HD, raccourcis « Bourgogne / Zerktouni / Médina » dans « Aller à un lieu ».
    python tools/carte_hd/publier.py"""
import json, hashlib, shutil, re, sys
from pathlib import Path
from PIL import Image
ICI = Path(__file__).resolve().parent; T = ICI / 'tuiles'
C = Path('C:/dev/game/resultats_codex/carte_interactive_casa'); sys.path.insert(0, str(C)); from export_local import prepare
g = json.load(open(T / 'grille.json'))
h = hashlib.sha256(b''.join(p.read_bytes()[:4096] for p in sorted(T.glob('*.jpg')))).hexdigest()[:14]
D = C / ('v_' + h); D.mkdir(exist_ok=True)
for p in T.glob('*_*.jpg'):
    shutil.copy2(p, D / p.name)
    with Image.open(p) as im: im.resize((480, 270), Image.LANCZOS).save(D / ('m_' + p.name), quality=88)
prepare(D)
for v in C.glob('v_*'):                                                   # anciennes publications HD
    if v != D and (v / 'hd.txt').exists(): shutil.rmtree(v)
(D / 'hd.txt').write_text('calque HD tools/carte_hd')
H = C / 'carte.html'; sv = C / 'carte.html.avant_hd_20261126'
if not sv.exists(): shutil.copy2(H, sv)
s = H.read_text(encoding='utf-8')
meta = dict(version='v_' + h, x=g['x'], y=g['y'], w=g['w'], h=g['h'], nx=g['nx'], ny=g['ny'])
bloc = '<script>/*HD-DEBUT*/window.carteHD=%s;/*HD-FIN*/</script>' % json.dumps(meta)
if '/*HD-DEBUT*/' in s: s = re.sub(r'<script>/\*HD-DEBUT\*/.*?/\*HD-FIN\*/</script>', lambda _: bloc, s, flags=re.S)
else: s = s.replace('<script>/*CALQUES-DEBUT*/', bloc + '\n<script>/*CALQUES-DEBUT*/', 1)
# dessin des tuiles HD juste après la carte générale (avant les vues « lieu »)
dessin = ('/*HD-DESSIN*/{const d=window.carteHD;if(d){const tw2=d.w*z,th2=d.h*z,l2=left+(d.x-m.x)*z,t2=top+(d.y-m.y)*z,px=tw2*Math.min(devicePixelRatio,2);'
          'if(px>150)for(let j=Math.max(0,Math.floor(-t2/th2));j<Math.min(d.ny,Math.ceil((H-t2)/th2));j++)for(let i=Math.max(0,Math.floor(-l2/tw2));i<Math.min(d.nx,Math.ceil((W-l2)/tw2));i++)'
          '{let key="hd:"+(px<=480?"m_":"")+i+"_"+j,img=cache.get(key);if(!img){if(cache.size>260)cache.delete(cache.keys().next().value);img=new Image();img.onload=draw;'
          'loadTile(img,d.version+"/"+key.slice(3)+".jpg");cache.set(key,img)}if(img.naturalWidth)ctx.drawImage(img,l2+i*tw2,t2+j*th2,tw2+.4,th2+.4)}}}')
if '/*HD-DESSIN*/' not in s:
    a = '\nif(z>=1){[[-800,30],'
    assert s.count(a) == 1; s = s.replace(a, '\n' + dessin + a, 1)
z0 = '(m.resMax||2.56)'
if z0 in s and 'carteHD?8' not in s: s = s.replace(z0, '(m.resMax||(window.carteHD?8:2.56))', 1)
o = '<option value="-800,30">Promenade Hassan II'
if 'Médina (HD)' not in s:
    s = s.replace(o, '<option value="-600,800">Bourgogne (HD)<option value="150,1700">Zerktouni (HD)<option value="1450,450">Médina (HD)' + o, 1)
H.write_text(s, encoding='utf-8')
print('PUBLIÉ', D.name, g['nx'] * g['ny'], 'tuiles')
