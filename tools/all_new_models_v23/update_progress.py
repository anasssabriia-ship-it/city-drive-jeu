from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23';path=OUT/'inventaire.json';m=json.loads(path.read_text())
for f in m['excluded']:
 assert hashlib.sha256((ROOT/f['path']).read_bytes()).hexdigest()==f['sha256'],'Excluded file changed: '+f['path']
for item in m['items']:
 assert hashlib.sha256((ROOT/item['primary']).read_bytes()).hexdigest()==item['sha256'],'Source changed: '+item['primary']
 job=next((j for j in json.loads((ROOT/'tools/all_new_models_v23/jobs.json').read_text()) if j['key']==item['key']),None)
 if job:
  folder=OUT/item['key'];vp=folder/'validation.json'
  if (folder/'_IN_PROGRESS').exists() or (folder/'_REVIEW_PENDING').exists():continue
  if not vp.exists():continue
  v=json.loads(vp.read_text());assert all(v['checks'].values());
  if job.get('mode')=='local_revision':
   if not (v['checks'].get('ouvertures_natives_conservees') or v['checks'].get('surfaces_hi3d_controlees')):continue
   review=folder/'visual_review.json'
   if not review.exists() or json.loads(review.read_text()).get('sha256')!=v['sha256']:continue
  elif not v['checks'].get('toutes_baies_mesurees_percees'):continue
  glb=folder/job['glb'];assert hashlib.sha256(glb.read_bytes()).hexdigest()==v['sha256']
  for view in job.get('views',('facade','avant','hauteur','arriere','geometrie')):
   image=folder/(view+'.png')
   if not image.exists() or image.stat().st_mtime<glb.stat().st_mtime:break
  else:item.update(status='v23_revise_valide' if job.get('mode')=='local_revision' else 'v23_reconstruit_valide',output=str(glb.relative_to(ROOT)),note=job['note'])

path.write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
completed=sum(x['status'] in ('v23_reconstruit_valide','v23_revise_valide') for x in m['items'])
groups={}
for x in m['items']:groups.setdefault(x['key'].split('/')[0],[]).append(x)
group_done=sum(all(x['status'] in ('v23_reconstruit_valide','v23_revise_valide') for x in entries) for entries in groups.values())
m['progress']=dict(total_input_folders=26,excluded_folders=2,target_groups=len(groups),completed_groups=group_done,individual_models=len(m['items']),completed_individual_models=completed)
vp=OUT/'variants_validation.json';variants=json.loads(vp.read_text()) if vp.exists() else [];m['progress']['validated_variants']=len(variants)
path.write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
lines=['# Suivi du lot V2.3','',f'**{group_done} / {len(groups)} ensembles révisés et validés**, sur les 26 dossiers fournis (îlot résidentiel et catalogue des villas exclus).','',f'{completed} / {len(m["items"])} GLB principaux. Les variantes associées ne sont pas comptées comme des bâtiments supplémentaires.','',"Îlot résidentiel et catalogue des villas exclus : empreintes vérifiées, fichiers inchangés. Sources principales inchangées. Variantes associées suivies séparément.",'','| Ensemble | État |','|---|---|']
lines.insert(6,f'{len(variants)} variantes associées réexportées depuis les principaux révisés et réimportées ; elles ne sont pas comptées parmi les 24 bâtiments.')
for key,entries in groups.items():
 n=sum(x['status'] in ('v23_reconstruit_valide','v23_revise_valide') for x in entries)
 state='Révisé et validé' if n==len(entries) else ('À traiter' if len(entries)==1 else f'{n}/{len(entries)} villas validées')
 lines.append('| '+key+' | '+state+' |')
(OUT/'SUIVI.md').write_text('\n'.join(lines)+'\n');print(group_done,'/',len(groups),'ensembles validés ;',completed,'/',len(m['items']),'GLB individuels.')
