"""Check that the taxi refinement retained source atlases and wheel meshes."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from glb_edit import Glb,trs
from taxis import decoded,ROOT,BEFORE

report={}
for name in ['petit_taxi','grand_taxi']:
    path=Path('assets/traffic')/(name+'_lite.glb');before=Glb(BEFORE/path);after=Glb(ROOT/path)
    old={n.get('name'):n for n in before.json['nodes']};new={n.get('name'):n for n in after.json['nodes']}
    def source_hashes(g):return [hashlib.sha256(g.view_bytes(image['bufferView'])).hexdigest() for image in g.json.get('images',[])]
    assert source_hashes(before)==source_hashes(after),'Source texture atlas changed'
    for wheel in ['WheelFL','WheelFR','WheelRL','WheelRR']:
        a=before.json['meshes'][old[wheel]['mesh']]['primitives'];b=after.json['meshes'][new[wheel]['mesh']]['primitives']
        for p,q in zip(a,b):
            assert np.array_equal(before.indices(p),after.indices(q))
            for key in p['attributes']:assert np.array_equal(decoded(before,p['attributes'][key]),decoded(after,q['attributes'][key]))
        for key in ['translation','rotation','scale']:assert old[wheel].get(key)==new[wheel].get(key)
    max_displacement=0
    if name=='petit_taxi':
        n='1_Carrosserie_peinture';p=before.json['meshes'][old[n]['mesh']]['primitives'][0];q=after.json['meshes'][new[n]['mesh']]['primitives'][0]
        a=decoded(before,p['attributes']['POSITION']);b=decoded(after,q['attributes']['POSITION']);scale=np.array(old[n]['scale']);max_displacement=float(np.linalg.norm((a-b)*scale,axis=1).max())
        assert max_displacement<.0062
    else:
        assert 'Vitres_contours_nets' in new and 'Montants_contours_nets' in new
    size=(ROOT/path).stat().st_size;assert size<1_000_000
    report[name]={'bytes':size,'source_atlases_unchanged':True,'four_wheels_unchanged':True,'paint_max_displacement_m':max_displacement if name=='petit_taxi' else None}
active=['head','torso','hips','leg','arm','hand','neck','hair','shoe']
textures=ROOT/'assets/pedestrians/vice_city'
report['assets']={'audio_bytes':sum(p.stat().st_size for p in (ROOT/'assets/audio/engines').rglob('*') if p.is_file()),
 'pedestrian_bytes':sum(p.stat().st_size for p in textures.rglob('*') if p.is_file()),
 'active_atlas_bytes':sum((textures/(part+'_atlas.png')).stat().st_size for part in active),
 'active_atlas_gpu_bytes_with_mips':9*512*256*4*4//3}
(ROOT/'comparaisons/vehicle_refine_20261110/asset-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
