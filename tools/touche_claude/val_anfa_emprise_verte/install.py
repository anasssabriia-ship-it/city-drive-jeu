"""Installe les seuls GLB de l'hôtel et sa collision, avec sauvegarde et empreintes."""
from pathlib import Path
import json,hashlib,shutil,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/val_anfa_emprise_verte';BACKUP=OUT/'sauvegarde_avant';BACKUP.mkdir(exist_ok=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy(src,dst):
 tmp=dst.with_name(dst.name+'.val_anfa_tmp');shutil.copy2(src,tmp);os.replace(tmp,dst)
manifest=OUT/'installation.json'
if manifest.exists():
 for item in json.load(open(manifest))['files']:
  current=Path(item['destination'])
  if current.exists():assert digest(current) in (item['installed_sha256'],item['original_sha256']),f'Modification externe à examiner avant installation: {current}'
entries=[]
for src,dst,backup in [
 (OUT/'hotel_val_anfa_emprise_verte.glb',ROOT/'assets/godot/hotel_val_anfa_3d_v2.glb',BACKUP/'hotel_val_anfa_3d_v2.glb'),
 (OUT/'hotel_val_anfa_emprise_verte.glb',Path('/home/videtics/mygame/props/plants/hotel_val_anfa_3d_v2.glb'),BACKUP/'godot_editor_hotel_val_anfa_3d_v2.glb'),
 (OUT/'hotel_val_anfa_emprise_verte.collision.glb',ROOT/'assets/godot/hotel_val_anfa_3d_v2.collision.glb',BACKUP/'hotel_val_anfa_3d_v2.collision.glb')]:
 if not backup.exists():shutil.copy2(dst,backup)
 original=digest(backup);copy(src,dst);assert digest(src)==digest(dst)
 entries.append({'destination':str(dst),'backup':str(backup),'original_sha256':original,'installed_sha256':digest(dst)})
p=ROOT/'assets/godot/hotel_val_anfa_3d_v2.collision.md5';backup=BACKUP/p.name
if p.exists() and not backup.exists():shutil.copy2(p,backup)
p.write_text(hashlib.md5((ROOT/'assets/godot/hotel_val_anfa_3d_v2.glb').read_bytes()).hexdigest())
entries.append({'destination':str(p),'backup':str(backup),'original_sha256':digest(backup),'installed_sha256':digest(p)})
json.dump({'files':entries},open(OUT/'installation.json','w'),indent=2)
print('Installed:',*[str(x['destination']) for x in entries],sep='\n')
