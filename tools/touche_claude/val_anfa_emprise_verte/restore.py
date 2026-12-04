"""Restaure seulement cet hôtel. Refuse d'écraser une modification postérieure."""
from pathlib import Path
import json,hashlib,shutil,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/val_anfa_emprise_verte'
entries=json.load(open(OUT/'installation.json'))['files']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for item in entries:
 p=Path(item['destination']);assert digest(p) in [item['installed_sha256'],item['original_sha256']],f'Modification ultérieure détectée : {p}'
 assert digest(Path(item['backup']))==item['original_sha256']
for item in entries:
 p=Path(item['destination']);tmp=p.with_name(p.name+'.restore_tmp');shutil.copy2(item['backup'],tmp);os.replace(tmp,p)
print('Val d’Anfa original restauré.')
