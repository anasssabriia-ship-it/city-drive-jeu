#!/usr/bin/env python3
"""Pipeline de génération d'images inspiré des 4 vues LE PERSHING.

Ce script REPRODUIT LA METHODE, pas les pixels originaux.
Les 4 images historiques ont été réalisées par un outil de génération d'images
à partir de la référence visuelle; elles n'ont pas été calculées depuis un GLB.

Installation : pip install --upgrade openai
Authentification : export OPENAI_API_KEY=...   (PowerShell : $env:OPENAI_API_KEY='...')
Mode sans facturation : python generer_4_vues.py --dry-run
Générer : python generer_4_vues.py --out nouvelles_vues
"""
from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="4 rendus architecturaux IA d'un bâtiment de référence")
    parser.add_argument("--reference", type=Path, default=ROOT / "reference_pershing.png")
    parser.add_argument("--out", type=Path, default=ROOT / "nouvelles_vues")
    parser.add_argument("--model", default=None, help="Par défaut, modèle dans prompts.json")
    parser.add_argument("--dry-run", action="store_true", help="Affiche les prompts sans appeler l'API")
    parser.add_argument("--view", choices=["all", "01_vue_face", "02_vue_3_4_gauche", "03_vue_3_4_droite", "04_vue_aerienne"], default="all")
    parser.add_argument("--no-master", action="store_true", help="N'utilise pas la première image comme deuxième référence des vues suivantes")
    args = parser.parse_args()

    config = json.loads((ROOT / "prompts.json").read_text(encoding="utf-8"))
    model = args.model or config["model"]
    views = config["views"]
    keys = list(views) if args.view == "all" else [args.view]
    if not args.reference.is_file():
        parser.error(f"Image de référence introuvable : {args.reference}")
    args.out.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print("Mode simulation : aucun appel ni coût API.\n")
        for key in keys:
            print(f"\n=== {key} ===\n{config['common']}\n{views[key]}\n")
        return

    if not os.getenv("OPENAI_API_KEY"):
        parser.error("Variable OPENAI_API_KEY absente. Lance --dry-run pour vérifier gratuitement.")
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise SystemExit("Installe le SDK : pip install --upgrade openai") from exc

    client = OpenAI()
    master = args.out / "01_vue_face.png"
    # Vue 1 d'abord lorsqu'on génère la série, puis les vues dérivées avec deux références.
    if args.view == "all":
        keys = ["01_vue_face", "02_vue_3_4_gauche", "03_vue_3_4_droite", "04_vue_aerienne"]

    for key in keys:
        prompt = config["common"] + "\n\nCAMERA / VIEW: " + views[key]
        files = [args.reference.open("rb")]
        try:
            if key != "01_vue_face" and master.is_file() and not args.no_master:
                files.append(master.open("rb"))
                prompt += ("\n\nINPUT GUIDANCE: First image = reference architecture; second image = "
                           "approved front design to preserve across the views. Use both for design consistency. "
                           "Change camera angle only; never paste or rotate the flat image as a billboard.")
            print(f"Génération de {key}…")
            response = client.images.edit(
                model=model,
                image=files,
                prompt=prompt,
                size=config["size"],
                quality=config["quality"],
                output_format="png",
                background="opaque",
            )
            if not response.data or not response.data[0].b64_json:
                raise RuntimeError(f"Aucun contenu image reçu pour {key}")
            dst = args.out / (key + ".png")
            dst.write_bytes(base64.b64decode(response.data[0].b64_json))
            (args.out / (key + ".prompt.txt")).write_text(prompt, encoding="utf-8")
            print(f"  -> {dst}")
        finally:
            for f in files:
                f.close()

    print("Terminé. Chaque image est une estimation par IA, pas une vue géométriquement exacte du GLB.")


if __name__ == "__main__":
    main()
