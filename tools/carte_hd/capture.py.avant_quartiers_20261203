"""Carte interactive HD (2026-11-26, l'utilisateur : « je veux de vraies captures pour la map interactive, une meilleure
qualité d'image parce que la plupart des endroits ne sont pas homogènes ; travaille seulement les zones Bourgogne,
Zerktouni et Médina »).
Les captures de la carte (resultats_codex/carte_interactive_casa/capturer.py) sont prises de 220 m de haut avec un
champ de 132° : les immeubles penchent vers l'extérieur de chaque tuile, différemment d'une tuile à l'autre (raccords
qui ne collent pas), bords plus sombres, 0,39 m/pixel.
Ici : caméra très haute avec un zoom serré (téléobjectif, quasi orthographique), tuiles de 250 x 140,6 m capturées en
2560 x 1440 puis recadrées au centre (1920 x 1080 = 0,13 m/pixel), mêmes réglages de lumière partout.
    python tools/carte_hd/capture.py essai x z [alt]        -> une tuile d'essai
    python tools/carte_hd/capture.py zone                    -> toutes les tuiles de la zone (ZONE)"""
import sys, os, math, subprocess, time, json
from pathlib import Path
from PIL import Image
ICI = Path(__file__).resolve().parent
EXE = Path('C:/dev/Casa-builds/Windows/Casa/Binaries/Win64/Casa.exe')
W, H = 250.0, 140.625                      # tuile (m), 16:9
X0, Y0, X1, Y1 = -1800.0, -250.0, 2350.0, 2750.0   # Bourgogne + Zerktouni + Médina (x est, y = z du jeu, sud)
ALT = float(os.environ.get('CARTE_ALT', 600))     # (au-delà de ~800 m le soleil ne projette plus d'ombres : relief illisible)
CVARS = os.environ.get('CARTE_CVARS', 'r.Shadow.Virtual.Enable=1,sg.ShadowQuality=3,sg.GlobalIlluminationQuality=2,sg.ReflectionQuality=2,sg.TextureQuality=3,sg.ViewDistanceQuality=3')

def lancer(lignes, sortie, attente=1.0, pendant=None):
    # pendant(p) : appelé toutes les 3 s pendant la capture (suivi de progression / arrêt), 2026-12-03 (maj_zones.py)
    sortie.mkdir(parents=True, exist_ok=True); tour = sortie / 'tour.csv'; tour.write_text('\n'.join(lignes))
    larg = W / 0.75                                                            # image entière (recadrage 75 %)
    fov = 2 * math.degrees(math.atan(larg / 2 / ALT))
    ex = ','.join(['wp.Runtime.OverrideRuntimeSpatialHashLoadingRange -grid=0 -range=400000',
                   'wp.Runtime.OverrideRuntimeLoadingRange -grid=MainGrid -range=400000', 'r.ViewDistanceScale 10',
                   'r.SetNearClipPlane 100', 'r.SetRes 2560x1440w', 'r.ScreenPercentage 100', 'DisableAllScreenMessages',
                   'r.Fog 0', 'r.VolumetricFog 0', 'r.DepthOfFieldQuality 0', 'r.MotionBlurQuality 0', 'r.SceneColorFringeQuality 0',
                   'ShowFlag.PostProcessMaterial 0', 'ShowFlag.Vignette 0', 'r.VolumetricCloud 0',
                   'r.StaticMeshLODDistanceScale 0.05', 'r.Shadow.DistanceScale 20', 'r.Shadow.RadiusThreshold 0.0005', 'r.Shadow.MaxCSMResolution 4096', 'r.Shadow.CSM.MaxCascades 6', 'foliage.LODDistanceScale 10', 'r.Streaming.PoolSize 3000',
                   'r.Streaming.FullyLoadUsedTextures 1', 'r.EyeAdaptationQuality 0', 'r.DefaultFeature.AutoExposure 0', 'r.EyeAdaptation.ExposureCompensation ' + os.environ.get('CARTE_EXPO', '0'), 'fov %.4f' % fov])
    args = [str(EXE), 'Casa', '-RenderOffscreen', '-unattended', '-NoSound', '-windowed', '-ResX=2560', '-ResY=1440',
            '-CasaSansVie', '-CasaAncienPerso', '-CasaTour=' + str(tour), '-CasaTourSortie=' + str(sortie),
            '-CasaTourAttente=%.2f' % attente, '-abslog=' + str(sortie / 'capture.log'), '-dpcvars=' + CVARS, '-ExecCmds=' + ex]
    p = subprocess.Popen(args, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    if pendant is None:
        p.wait(timeout=6 * 3600); return p.returncode
    while p.poll() is None:
        time.sleep(3); pendant(p)
    return p.returncode

def ligne(nom, x, y):
    return '%s;%d;%d;%d;%d;%d;0' % (nom, x * 100, y * 100, ALT * 100, x * 100, y * 100 - 1)

def recadrer(png, jpg):
    with Image.open(png) as im:
        w, h = im.size; cw, ch = int(w * 0.75), int(h * 0.75)
        im.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).convert('RGB').resize((1920, 1080), Image.LANCZOS).save(jpg, quality=92)

if __name__ == '__main__':
    if sys.argv[1] == 'essai':
        x, y = float(sys.argv[2]), float(sys.argv[3]); s = ICI / ('essai_' + sys.argv[4] if len(sys.argv) > 4 else 'essai')
        print('code', lancer([ligne('a', x, y)], s, attente=8))
        for p in s.glob('*.png'): recadrer(p, p.with_suffix('.jpg')); print(p, Image.open(p).size)
    else:
        nx, ny = math.ceil((X1 - X0) / W), math.ceil((Y1 - Y0) / H); s = ICI / 'tuiles_brutes'
        L = [ligne('%d_%d' % (i, j), X0 + W * (i + 0.5), Y0 + H * (j + 0.5)) for j in range(ny) for i in range(nx)]
        print(nx, ny, len(L), 'tuiles'); t0 = time.time(); print('code', lancer(L, s, attente=1.2), '%.0f s' % (time.time() - t0))
        out = ICI / 'tuiles'; out.mkdir(exist_ok=True)
        for j in range(ny):
            for i in range(nx):
                p = s / ('%03d_%d_%d.png' % (j * nx + i, i, j))
                if p.exists(): recadrer(p, out / ('%d_%d.jpg' % (i, j)))
        json.dump(dict(x=X0, y=Y0, w=W, h=H, nx=nx, ny=ny), open(out / 'grille.json', 'w'))
        print('FINI')
