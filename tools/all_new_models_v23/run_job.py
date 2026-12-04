"""Reproducible, resumable execution of explicitly prepared V2.3 jobs only."""
from pathlib import Path
import json,argparse,subprocess,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23';jobs=json.loads((Path(__file__).parent/'jobs.json').read_text());ap=argparse.ArgumentParser();ap.add_argument('--key');ap.add_argument('--force',action='store_true');args=ap.parse_args();manifest=json.loads((OUT/'inventaire.json').read_text())
if args.key and not any(j['key']==args.key for j in jobs):raise SystemExit('Relevé spécifique non préparé : aucun traitement générique appliqué.')
for j in jobs:
 if args.key and j['key']!=args.key:continue
 if j.get('mode')=='local_revision':
  cmd=['python3',str(Path(__file__).parent/'run_remaining.py'),'--key',j['key']]
  if args.force:cmd.append('--force')
  subprocess.run(cmd,cwd=ROOT,check=True)
  continue
 item=next(i for i in manifest['items'] if i['key']==j['key'])
 if item['status']=='v23_reconstruit_valide' and not args.force:continue
 folder=OUT/j['key'];folder.mkdir(parents=True,exist_ok=True);(folder/'_IN_PROGRESS').touch();item['status']='reconstruction_en_cours';(OUT/'inventaire.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n');tool=ROOT/'tools'/j['tool'];shutil.copy2(tool/'annotations.json',folder/'facade_annotations.json')
 for stage in ('prepare','build','render'):
  cmd=['python3',str(tool/(stage+'.py'))] if stage=='prepare' else ['blender','-b','-t','6','--python-exit-code','1','--python',str(tool/(stage+'.py'))]
  with (folder/(stage+'.log')).open('w') as log:subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 with (folder/'measured_checks.log').open('w') as log:subprocess.run(['blender','-b','-t','3','--python-exit-code','1','--python',str(Path(__file__).parent/'check_measured_openings.py'),'--','--key',j['key']],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
 (folder/'_IN_PROGRESS').unlink()
 subprocess.run(['python3',str(Path(__file__).parent/'update_progress.py')],cwd=ROOT,check=True)
