"""Run all explicitly measured remaining revisions and record each failure."""
from pathlib import Path
import argparse,json,subprocess,sys
from remaining_specs import SPECS
R=Path(__file__).resolve().parents[2];D=R/'assets/all_new_models_v23';T=Path(__file__).parent;ap=argparse.ArgumentParser();ap.add_argument('--key');ap.add_argument('--force',action='store_true');a=ap.parse_args();failed=[]
for key in SPECS:
 if a.key and key!=a.key:continue
 m=json.load(open(D/'inventaire.json'));it=next(i for i in m['items'] if i['key']==key)
 if it['status'] in ('v23_reconstruit_valide','v23_revise_valide') and not a.force:continue
 folder=D/key;folder.mkdir(exist_ok=True);(folder/'_IN_PROGRESS').touch();it['status']='revision_en_cours';(D/'inventaire.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
 stages=[('prepare',['python3',str(T/'revise_prepare.py'),'--key',key])]
 if key=='commercial_orange':stages.append(('base',['blender','-b','-t','4','--python-exit-code','1','--python',str(T/'orange_base.py')]))
 stages += [(x,['blender','-b','-t','6','--python-exit-code','1','--python',str(T/('revise_'+x+'.py')),'--','--key',key]) for x in ('build','render')]
 try:
  for stage,cmd in stages:
   print(key,stage,flush=True)
   with (folder/(stage+'.log')).open('w') as log:subprocess.run(cmd,cwd=R,stdout=log,stderr=subprocess.STDOUT,check=True)
  (folder/'_IN_PROGRESS').unlink()
  with (folder/'local_geometry_checks.log').open('w') as log:subprocess.run(['blender','-b','-t','3','--python-exit-code','1','--python',str(T/'check_local_geometry.py'),'--','--key',key],cwd=R,stdout=log,stderr=subprocess.STDOUT,check=True)
  assert all(json.load(open(folder/'validation.json'))['checks'].values()),'Geometry check failed'
  (folder/'_REVIEW_PENDING').touch()
 except (subprocess.CalledProcessError,AssertionError) as ex:failed.append((key,stage,str(ex)));print('FAILED',key,stage,flush=True)
(D/'remaining_failures.json').write_text(json.dumps(failed,indent=2));print('ALL_JOBS_FINISHED',failed,flush=True)

if failed:raise SystemExit(1)
