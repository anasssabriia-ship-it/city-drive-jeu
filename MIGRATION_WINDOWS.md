# Passage sur le nouvel ordinateur Windows (préparé le 12 novembre 2026)

Note pour Claude Code sur le nouvel ordi : l'utilisateur va te demander de « tout faire ». Lis d'abord ce fichier, puis
`docs/memoire_claude/MEMORY.md` (copie de ta mémoire du projet sur l'ancien PC Linux) et `HISTORIQUE.md`.
Recopie `docs/memoire_claude/*.md` dans ton dossier de mémoire sur la nouvelle machine.

## Dépôts (GitHub privés, LFS)
- le jeu : `git@github-perso:anasssabriia-ship-it/city-drive.git` → cloner dans `C:\dev\game`
- Godot : `git@github-perso:anasssabriia-ship-it/city-drive-godot.git` → cloner dans `C:\dev\mygame`
- Clé SSH : en créer une nouvelle (`ssh-keygen -t ed25519 -f %USERPROFILE%\.ssh\id_ed25519_github`), l'utilisateur
  l'ajoute dans GitHub ; `%USERPROFILE%\.ssh\config` : `Host github-perso / HostName github.com / User git /
  IdentityFile ~/.ssh/id_ed25519_github`. Avant le clone : `git lfs install`, `git config --global core.longpaths true`.
  Pushs longs : `GIT_SSH_COMMAND="ssh -o ServerAliveInterval=30"`.

## Logiciels à installer
Git pour Windows (LFS inclus), Node.js LTS, Python 3.11 (+ numpy pillow opencv-python scipy scikit-image shapely, torch
CUDA), Blender 5.0, Godot **4.7.2** (même version que sur Linux), KTX-Software 4.3.2 (toktx), pilotes NVIDIA.
Ancien PC : RTX 3060 portable 6 Go, 14 Go de RAM — refaire le point sur le nouveau matériel (réglages de mémoire,
plafond 2048 des textures dans `sync.sh`, futur passage sous Unreal).

## Après le clone
1. `C:\dev\game` : `npm install`, `python tools/ktx2_build.py --jobs 3` (les *.k.glb ne sont pas dans git), `npm start`.
2. Ouvrir `C:\dev\mygame` dans Godot (premier import long).
3. Adapter les outils : ~96 scripts de `tools/` contiennent des chemins Linux (`~/mygame`, `~/Documents/videtics/gitlab/game`,
   `blender-5.0.0-linux-x64/blender`, `~/anaconda3/bin/python3`, Godot en flatpak dans `~/mygame/tools/sync.sh`,
   scripts `.sh`). Plan : un seul fichier de chemins (ex. `tools/chemins.py` + variables d'environnement), `sync.sh` et
   `play.sh` en PowerShell (ou Git Bash), Blender et Godot trouvés par leur chemin Windows.
4. Real-ESRGAN : les poids sont dans `tools/poids/RealESRGAN_x4plus.pth` (LFS) ; `tools/upscale_x4.py` les y cherche.

## Pas dans git (copiés à la main par l'utilisateur, sur disque externe)
- ses images sources : `~/Images/Captures d'écran/` (captures annotées que relisent les scripts `traits.py`),
  `~/Images/3d_chatgpt_à_faire_game/`, planches de `~/Téléchargements/` ;
- en option `~/tools/Hunyuan3D-2` (génération 3D locale, 6,7 Go).

## En cours au moment du départ
- Passage prévu sous Unreal Engine : `comparaisons/etude_videos_ia_gta_20261111/ETUDE.md` (plan en 8 étapes).
- Bâtiments flous : fait le 11/11 (`tools/affiner_flous`). Étape suivante possible : reconstruire les pires scans
  à partir de photos, ou passer les modèles recuits en 4096.
- Hôtel / clôture / mur méditerranéen / immeuble courbe et GO SLOW posés le 11/11 : l'utilisateur doit encore les regarder.
