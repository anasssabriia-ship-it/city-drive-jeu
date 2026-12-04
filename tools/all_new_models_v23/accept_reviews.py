"""Record a visual review after inspecting the actual exported GLB renders."""
from pathlib import Path
import argparse,json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];O=R/'assets/all_new_models_v23';ap=argparse.ArgumentParser();ap.add_argument('keys',nargs='+');ap.add_argument('--note',required=True);a=ap.parse_args()
for key in a.keys:
 d=O/key;v=json.load(open(d/'validation.json'));assert all(v['checks'].values());assert not (d/'_IN_PROGRESS').exists()
 (d/'visual_review.json').write_text(json.dumps(dict(sha256=v['sha256'],note=a.note,views=['facade','avant','hauteur','arriere','geometrie']),ensure_ascii=False,indent=2)+'\n')
 (d/'_REVIEW_PENDING').unlink(missing_ok=True)
subprocess.run(['python3',str(Path(__file__).parent/'update_progress.py')],check=True,cwd=R)
