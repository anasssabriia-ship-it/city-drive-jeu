"""Ajoute une personnalite physique realiste par modele dans C:\dev\Casa\Donnees\voitures\*.json
(grip_avant, grip_arriere, abs, tcs, barre_avant, barre_arriere, charge_frottement) sans toucher aux autres champs."""
import json
from pathlib import Path

DIR = Path(r'C:\dev\Casa\Donnees\voitures')

PROFILES = {
    # Berlines luxe / confort : souples, equilibrees, un peu de roulis
    's600': dict(grip_avant=2.35, grip_arriere=2.50, abs=True, tcs=True, barre_avant=0.22, barre_arriere=0.20, charge_frottement=0.58),
    'tesla_model_s': dict(grip_avant=2.65, grip_arriere=2.75, abs=True, tcs=True, barre_avant=0.30, barre_arriere=0.28, charge_frottement=0.62),
    # Berlines sport / muscle : plus vives, arriere joueur
    'bmw_m5_f90': dict(grip_avant=2.70, grip_arriere=2.68, abs=True, tcs=True, barre_avant=0.30, barre_arriere=0.26, charge_frottement=0.62),
    'mercedes_190e_evo2': dict(grip_avant=2.55, grip_arriere=2.38, abs=True, tcs=False, barre_avant=0.28, barre_arriere=0.24, charge_frottement=0.60),
    'camaro_1970': dict(grip_avant=2.25, grip_arriere=2.05, abs=False, tcs=False, barre_avant=0.18, barre_arriere=0.15, charge_frottement=0.55),
    # Supercars : incisives, haut grip, legere derive sous charge
    'ferrari_ff': dict(grip_avant=2.85, grip_arriere=2.90, abs=True, tcs=True, barre_avant=0.34, barre_arriere=0.32, charge_frottement=0.65),
    'lamborghini_gallardo': dict(grip_avant=2.90, grip_arriere=2.88, abs=True, tcs=True, barre_avant=0.36, barre_arriere=0.34, charge_frottement=0.65),
    'aventador': dict(grip_avant=2.95, grip_arriere=2.95, abs=True, tcs=True, barre_avant=0.38, barre_arriere=0.35, charge_frottement=0.66),
    # Taxis & Bus de Casablanca : suspensions souples, roulis marque
    'petit_taxi': dict(grip_avant=2.20, grip_arriere=2.30, abs=True, tcs=False, barre_avant=0.16, barre_arriere=0.15, charge_frottement=0.55),
    'grand_taxi': dict(grip_avant=2.15, grip_arriere=2.20, abs=False, tcs=False, barre_avant=0.14, barre_arriere=0.13, charge_frottement=0.55),
    'casabus': dict(grip_avant=2.10, grip_arriere=2.25, abs=True, tcs=True, barre_avant=0.24, barre_arriere=0.22, charge_frottement=0.55),
}

for p in sorted(DIR.glob('*.json')):
    data = json.loads(p.read_text(encoding='utf8'))
    prof = PROFILES.get(p.stem)
    if not prof:
        continue
    data.update(prof)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf8')
    print(f'TUNED {p.name:28s} -> grip=({prof["grip_avant"]},{prof["grip_arriere"]}) abs={prof["abs"]} tcs={prof["tcs"]}')
