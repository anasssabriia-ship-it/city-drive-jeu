#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère 4 images architecturales IA depuis UNE image de référence.

Recrée la MÉTHODE des rendus LE PERSHING : image + prompts d'angles.
IMPORTANT : ce ne sont PAS des rendus 3D du GLB ni des caméras Blender.
L'IA peut inventer la profondeur et modifier la géométrie entre les vues.

Installation : python -m pip install --upgrade openai
Définir OPENAI_API_KEY dans l'environnement (clé API facturée séparément).

Exemples :
  python pipeline_4_vues_architecture.py --reference reference_pershing.png --dry-run
  python pipeline_4_vues_architecture.py --reference reference_pershing.png --out sorties
  python pipeline_4_vues_architecture.py --reference batiment.jpg --vue droite
  python pipeline_4_vues_architecture.py --reference batiment.jpg --model gpt-image-2.5-flare
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
from contextlib import ExitStack
from pathlib import Path

BASE_PROMPT = """Use the uploaded image as the MAIN VISUAL REFERENCE. Create a highly detailed,
photorealistic architectural visualization of the SAME commercial building,
keeping the original massing, silhouette, arrangement of volumes, windows,
storefronts, facade materials, balconies, rooftop structures, signs and colors
as close as possible. This is ONE consistent building shown from another camera
angle, not a redesign. Keep names and business signs recognizable when visible.

For the LE PERSHING reference specifically: retain the tall left tower, the
large TOYOTA C-HR rooftop billboard on its steel truss, the Toyota side mural,
the central black LE PERSHING CARVALLARO sign and recessed glazed balcony,
the ornamental M medallion, the Bureau de Change, Elly's blue awning, the
OLIVER storefront, red cafe umbrellas, steps, and the lower LA CROISETTE wing
with roof railing and exterior staircase. Do not add the freestanding 5G
advertising screen that was removed from the street.

Render as a clean premium architectural studio photograph, realistic
painted stone, glass reflections, metal structure, fine shadows, straight
building lines, coherent architecture, seamless pure white background.
No road, cars, pedestrians, palm trees, street lamps, surrounding city,
ground clutter or added structures. Show the full building without cropping.
Do NOT flatten the image on a billboard or simply skew the original picture.
The hidden elevations must be plausible estimates, never claimed accurate."""

CAMERAS: dict[str, str] = {
    "face": "Camera almost directly in front, slightly elevated. Wide elevation-style hero shot. Show full front from Toyota left tower through LA CROISETTE on the right. Straight verticals, minimal perspective distortion.",
    "gauche": "Camera front-left at three-quarter angle. Reveal the Toyota side mural and the depth of its billboard trusses, rounded glass corner, shop windows and the central facade. Entire LA CROISETTE wing stays visible at right.",
    "droite": "Camera front-right at three-quarter angle. LA CROISETTE prominent foreground on the right, its side windows and stair in view. Main LE PERSHING and Toyota tower still visible left. Do not mirror signs or swap wings.",
    "aerienne": "Camera above roof level, front-left aerial/isometric view, looking downward about 30 degrees. Show rooftop surfaces, billboard steel bracing, terraces, railings, exterior stairs and the connected footprint of all wings.",
}

ORDER = ["face", "gauche", "droite", "aerienne"]


def main() -> int:
    p = argparse.ArgumentParser(description="4 vues architecturales IA à partir d'une photo")
    p.add_argument("--reference", type=Path, required=True, help="Image PNG/JPG/WebP de référence")
    p.add_argument("--out", type=Path, default=Path("rendus_4_vues"), help="Dossier de destination")
    p.add_argument("--vue", choices=["toutes", *ORDER], default="toutes", help="Vue à créer")
    p.add_argument("--model", default="gpt-image-2.5-sunburst", help="Modèle images.edit")
    p.add_argument("--size", default="1536x1024", help="Résolution ex. 1536x1024")
    p.add_argument("--quality", choices=["low", "medium", "high", "auto"], default="high")
    p.add_argument("--no-master", action="store_true", help="Ne pas envoyer la vue de face comme 2e référence")
    p.add_argument("--dry-run", action="store_true", help="Prévisualiser les prompts sans appel API")
    args = p.parse_args()

    ref = args.reference.expanduser().resolve()
    if not ref.is_file() or ref.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        p.error("Indique une image existante au format PNG, JPG ou WebP avec --reference")
    if ref.stat().st_size >= 50 * 1024 * 1024:
        p.error("L'image doit peser moins de 50 Mo")

    todo = ORDER if args.vue == "toutes" else [args.vue]
    out_dir = args.out.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    metadata = {"reference": str(ref), "model": args.model, "size": args.size, "quality": args.quality, "views": {}}

    for vue in todo:
        prompt = BASE_PROMPT + "\n\nCAMERA / VIEW:\n" + CAMERAS[vue]
        # Le master est utile pour préserver l'apparence, pas une garantie de cohérence 3D.
        face_image = out_dir / "01_face.png"
        use_master = vue != "face" and face_image.is_file() and not args.no_master
        if use_master:
            prompt += ("\n\nTwo references: the first is the original building, the second is the "
                       "previously approved front view. Preserve design and signs across angles; "
                       "only change the camera, never paste a flat texture as a building.")

        idx = ORDER.index(vue) + 1
        target = out_dir / f"{idx:02d}_{vue}.png"
        (out_dir / f"{idx:02d}_{vue}.prompt.txt").write_text(prompt, encoding="utf-8")
        metadata["views"][vue] = {"output": str(target), "uses_front_master": use_master}
        if args.dry_run:
            print(f"\n=== {vue.upper()} ({target.name}) ===\n{prompt}\n")
            continue

        if not os.environ.get("OPENAI_API_KEY"):
            p.error("Définis OPENAI_API_KEY ou teste d'abord avec --dry-run")
        try:
            from openai import OpenAI
        except ImportError:
            p.error("Le module openai manque : python -m pip install --upgrade openai")

        print(f"Génération : {vue} -> {target}", flush=True)
        try:
            with ExitStack() as stack:
                images = [stack.enter_context(open(ref, "rb"))]
                if use_master:
                    images.append(stack.enter_context(open(face_image, "rb")))
                result = OpenAI().images.edit(
                    model=args.model,
                    image=images,
                    prompt=prompt,
                    size=args.size,
                    quality=args.quality,
                    output_format="png",
                    background="opaque",
                )
            if not result.data or not result.data[0].b64_json:
                raise RuntimeError("Aucune image n'a été renvoyée")
            target.write_bytes(base64.b64decode(result.data[0].b64_json))
            print(f"Image enregistrée : {target}")
        except Exception as exc:
            print(f"Échec pour {vue} : {exc}", file=sys.stderr)
            return 1

    (out_dir / "generation.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.dry_run:
        print("Mode test terminé : aucun appel API et aucune image générée.")
    else:
        print("Terminé. Vérifie les images : la cohérence géométrique entre vues n'est pas garantie.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
