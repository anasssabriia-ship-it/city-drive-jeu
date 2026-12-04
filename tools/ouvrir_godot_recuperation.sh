#!/usr/bin/env bash
# À lancer après fermeture de l'éditeur bloqué. Aucun cache/scène supprimé.
set -euo pipefail
project_path="${1:-/home/videtics/mygame}"
if [[ ! -f "$project_path/project.godot" ]]; then
  printf 'Projet Godot introuvable : %s\n' "$project_path" >&2
  exit 1
fi
if command -v flatpak >/dev/null 2>&1; then
  exec flatpak run org.godotengine.Godot --editor --path "$project_path" --recovery-mode
fi
godot_binary='/home/videtics/Téléchargements/Godot_v4.7.2-stable_linux.x86_64'
exec "$godot_binary" --editor --path "$project_path" --recovery-mode
