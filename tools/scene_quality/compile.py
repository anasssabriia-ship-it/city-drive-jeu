from pathlib import Path
import json,ctypes as C
R=Path(__file__).resolve().parents[2];O=R/'render-backups/scene_quality_20261109';support=R/'render-backups/asphalt_20261029/verify_gles.py';ns={'__file__':str(support)}
exec(compile(support.read_text().split('results = {}')[0],str(support),'exec'),ns)
programs=[]
for name,shader in json.loads((O/'shader-check.json').read_text()).items():
 p=ns['program_new']()
 for stage in ('vertex','fragment'):ns['attach'](p,ns['compile_one'](shader[stage],stage=='vertex',name+'/'+stage))
 ns['link'](p);ok=ns['integer']();ns['program_iv'](p,0x8B82,C.byref(ok));assert ok.value,name;programs.append(name)
(O/'shader-validation.json').write_text(json.dumps({'programs_compiled_and_linked':programs,'renderer':ns['get_string'](0x1F01).decode(),'scope':'New foliage direct physical lighting hook, simplified wrapper in surfaceless GLES, not full Three.js renderer.'},indent=2))
print('GLES linked',programs)
