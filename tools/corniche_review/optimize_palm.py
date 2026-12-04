from pathlib import Path
import json,struct,io
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_review_20261109';DEST=ROOT/'assets/plants/corniche_pack_tall.glb'
# Store RGB maps as compact JPEGs; leaf transparency stays PNG. This changes
# encoding/resolution only, not the supplied palette or the authored UV fields.
raw=DEST.read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);blob=raw[28+n:28+n+struct.unpack_from('<I',raw,20+n)[0]];replaced={};image_report=[]
for image in j.get('images',[]):
 vi=image['bufferView'];view=j['bufferViews'][vi];src=blob[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']];im=Image.open(io.BytesIO(src));alpha='A'in im.getbands();stream=io.BytesIO();im.save(stream,format='PNG'if alpha else 'JPEG',**({'optimize':True}if alpha else {'quality':88,'optimize':True}));replaced[vi]=stream.getvalue();image['mimeType']='image/png'if alpha else 'image/jpeg';image_report.append({'size':im.size,'alpha':alpha,'bytes':len(replaced[vi])})
parts_bytes=[];offset=0
for i,view in enumerate(j['bufferViews']):
 chunk=replaced.get(i,blob[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]);pad=(-offset)%4;parts_bytes.append(b'\0'*pad);offset+=pad;view['byteOffset']=offset;view['byteLength']=len(chunk);parts_bytes.append(chunk);offset+=len(chunk)
blob=b''.join(parts_bytes);j['buffers'][0]['byteLength']=len(blob)
for material in j['materials']:
 if 'leaves'in material.get('name',''):material['alphaMode']='MASK';material['alphaCutoff']=.4
encoded=json.dumps(j,separators=(',',':')).encode();encoded+=b' '*(-len(encoded)%4);blob+=b'\0'*(-len(blob)%4);DEST.write_bytes(struct.pack('<III',0x46546c67,2,28+len(encoded)+len(blob))+struct.pack('<II',len(encoded),0x4e4f534a)+encoded+struct.pack('<II',len(blob),0x004e4942)+blob)
report=json.loads((OUT/'palm-report.json').read_text());report.update(output_bytes=DEST.stat().st_size,images=image_report);(OUT/'palm-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
