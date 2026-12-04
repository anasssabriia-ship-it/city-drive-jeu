"""Extracts all images of a .glb into a folder and makes a labeled contact sheet.
Usage: python3 tools/extract_textures.py <model.glb> <out_dir> <sheet.png>
"""
import json,struct,sys,os
from PIL import Image, ImageDraw
src,outdir,sheet=sys.argv[1],sys.argv[2],sys.argv[3]; os.makedirs(outdir,exist_ok=True)
d=open(src,'rb').read(); n,=struct.unpack('<I',d[12:16]); j=json.loads(d[20:20+n]); off=20+n+8
users={}
for m in j['materials']:
    for k,v in [('base',m.get('pbrMetallicRoughness',{}).get('baseColorTexture')),('normal',m.get('normalTexture'))]:
        if v: users.setdefault(j['textures'][v['index']]['source'],[]).append(f"{m['name']}:{k}")
files=[]
for i,im in enumerate(j['images']):
    bv=j['bufferViews'][im['bufferView']]; b=d[off+bv.get('byteOffset',0):off+bv.get('byteOffset',0)+bv['byteLength']]
    ext='png' if 'png' in im.get('mimeType','') else 'jpg'; p=os.path.join(outdir,f'{i:02d}.{ext}'); open(p,'wb').write(b); files.append((i,p))
T=160; cols=8; rows=(len(files)+cols-1)//cols
sh=Image.new('RGB',(cols*T,rows*(T+24)),'white'); dr=ImageDraw.Draw(sh)
for k,(i,p) in enumerate(files):
    im=Image.open(p); w,h=im.size; th=im.convert('RGB').resize((T,T)); x=(k%cols)*T; y=(k//cols)*(T+24); sh.paste(th,(x,y))
    lab=','.join(users.get(i,['?']))[:30]; dr.text((x+2,y+T),f"{i} {w}x{h}",fill='black'); dr.text((x+2,y+T+11),lab,fill='blue')
sh.save(sheet); print(sheet, sh.size)
