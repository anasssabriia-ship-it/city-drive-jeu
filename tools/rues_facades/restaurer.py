# Remet les .uasset d'avant l'étape « rues et façades » (copies .avant_rue) : python tools/rues_facades/restaurer.py [vitrines|tout]
#   vitrines : M_Casa_Maitre, ses instances de boutiques, matériaux zb_* (pour refaire l'étape vitrines)
#   tout     : aussi le C++ et la config (Source/Casa/*.avant_rue, Config/DefaultGame.ini.avant_rue). Éditeur fermé !
import glob, os, shutil, sys
quoi = sys.argv[1] if len(sys.argv) > 1 else 'vitrines'
motifs = [r'C:\dev\Casa\Content\Casa\Materiaux\*.avant_rue', r'C:\dev\Casa\Content\Casa\Batiments\_Materiaux\*.avant_rue']
if quoi == 'tout': motifs += [r'C:\dev\Casa\Source\Casa\*.avant_rue', r'C:\dev\Casa\Config\*.avant_rue']
for m in motifs:
    for f in glob.glob(m):
        shutil.copy2(f, f[:-len('.avant_rue')]); print('restauré', f[:-len('.avant_rue')])
if quoi == 'tout': print("(Casa\Rue, ACasaRue : retirer aussi CasaRue.* et la ligne SpawnActor<ACasaRue> si besoin ; -CasaSansRue suffit pour comparer)")
