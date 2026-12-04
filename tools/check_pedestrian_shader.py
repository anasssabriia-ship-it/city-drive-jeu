from pathlib import Path
from types import SimpleNamespace
import ctypes as C,json
R=Path(__file__).resolve().parents[1];O=R/'render-backups/gameplay_20261029'
p=R/'render-backups/asphalt_20261029/verify_gles.py';ns={'__file__':str(p)}
exec(compile(p.read_text().split('results = {}')[0],str(p),'exec'),ns);e=SimpleNamespace(**ns)
shader=json.loads((O/'pedestrian-shader.json').read_text());program=e.program_new()
e.attach(program,e.compile_one(shader['vertexShader'],True,'pedestrian/vertex'))
e.attach(program,e.compile_one(shader['fragmentShader'],False,'pedestrian/fragment'))
e.link(program);status=e.integer();e.program_iv(program,0x8B82,C.byref(status));assert status.value
report={'renderer':e.get_string(0x1F01).decode(),'result':'Face pigment map hook compiled and linked',
 'scope':'Minimal GLSL fixture with the actual Three map_fragment and face material hook; not the whole PBR renderer.'}
(O/'pedestrian-shader-validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
