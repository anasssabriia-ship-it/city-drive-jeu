"""Real tile geometry/UV and diffuse/weather hooks, simplified lighting.

Not a screenshot of the full game: no buildings, props, normal/ORM maps,
shadows, postprocessing or simulated curb decals. No network/browser needed.
"""
from pathlib import Path
import ctypes as C
import json, math
from types import SimpleNamespace
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R=Path(__file__).resolve().parents[1]
O=R/'render-backups/urban_surfaces_20261029'
# Reuse only the context/compiler functions of the earlier GLES diagnostic.
# Its report/rendering code is deliberately not executed or modified.
support=R/'render-backups/asphalt_20261029/verify_gles.py'
ns={'__file__':str(support)}
exec(compile(support.read_text().split('results = {}')[0],str(support),'exec'),ns)
e=SimpleNamespace(**ns);gl=e.gl;I=e.integer;U=e.uint;P=e.ptr;F=C.c_float
def api(name,result,*args):return e.bind(gl,name,result,list(args))
genfb=api('glGenFramebuffers',None,I,C.POINTER(U));bindfb=api('glBindFramebuffer',None,U,U)
attachtex=api('glFramebufferTexture2D',None,U,U,U,U,I);status=api('glCheckFramebufferStatus',U,U)
genrb=api('glGenRenderbuffers',None,I,C.POINTER(U));bindrb=api('glBindRenderbuffer',None,U,U)
rbstorage=api('glRenderbufferStorage',None,U,U,I,I);attachrb=api('glFramebufferRenderbuffer',None,U,U,U,U)
gentex=api('glGenTextures',None,I,C.POINTER(U));bindtex=api('glBindTexture',None,U,U)
texparam=api('glTexParameteri',None,U,U,I);texparamf=api('glTexParameterf',None,U,U,F)
teximage=api('glTexImage2D',None,U,I,I,I,I,I,U,U,P);mipmap=api('glGenerateMipmap',None,U)
genbuf=api('glGenBuffers',None,I,C.POINTER(U));bindbuf=api('glBindBuffer',None,U,U)
bufdata=api('glBufferData',None,U,C.c_ssize_t,P,U);attrib=api('glGetAttribLocation',I,U,C.c_char_p)
enableattr=api('glEnableVertexAttribArray',None,U);disableattr=api('glDisableVertexAttribArray',None,U)
pointer=api('glVertexAttribPointer',None,U,I,U,C.c_ubyte,I,P);draw=api('glDrawArrays',None,U,I,I)
use=api('glUseProgram',None,U);uniform=api('glGetUniformLocation',I,U,C.c_char_p)
uni1=api('glUniform1f',None,I,F);uni1i=api('glUniform1i',None,I,I);uni3=api('glUniform3f',None,I,F,F,F)
unimat=api('glUniformMatrix4fv',None,I,I,C.c_ubyte,P);viewport=api('glViewport',None,I,I,I,I)
clearcolor=api('glClearColor',None,F,F,F,F);clear=api('glClear',None,U);enable=api('glEnable',None,U)
dep=api('glDepthFunc',None,U);read=api('glReadPixels',None,I,I,I,I,U,U,P);finish=api('glFinish',None)
W,H=1280,900
fb=U();genfb(1,C.byref(fb));bindfb(0x8D40,fb)
color=U();gentex(1,C.byref(color));bindtex(0x0DE1,color)
teximage(0x0DE1,0,0x8058,W,H,0,0x1908,0x1401,None);attachtex(0x8D40,0x8CE0,0x0DE1,color,0)
depth=U();genrb(1,C.byref(depth));bindrb(0x8D41,depth);rbstorage(0x8D41,0x81A6,W,H)
attachrb(0x8D40,0x8D00,0x8D41,depth);assert status(0x8D40)==0x8CD5
programs={}
for name,shader in json.loads((O/'surface-shaders.json').read_text()).items():
    p=e.program_new()
    e.attach(p,e.compile_one(shader['vertex'],True,name+'/v'))
    e.attach(p,e.compile_one(shader['fragment'],False,name+'/f'))
    e.link(p);ok=I();e.program_iv(p,0x8B82,C.byref(ok));assert ok.value,name
    programs[name]=p
textures={}
def texture(name):
    if name not in textures:
        img=Image.new('RGBA',(1,1),'white') if name=='solid' else Image.open(R/name).convert('RGBA')
        pixels=np.ascontiguousarray(np.asarray(img,dtype=np.uint8)[::-1])
        t=U();gentex(1,C.byref(t));bindtex(0x0DE1,t)
        teximage(0x0DE1,0,0x8C43,img.width,img.height,0,0x1908,0x1401,pixels.ctypes.data)
        for option,value in [(0x2802,0x2901),(0x2803,0x2901),(0x2801,0x2703),(0x2800,0x2601)]:texparam(0x0DE1,option,value)
        if b'GL_EXT_texture_filter_anisotropic' in e.get_string(0x1F03):texparamf(0x0DE1,0x84FE,8)
        mipmap(0x0DE1);textures[name]=t
    bindtex(0x0DE1,textures[name])
def matrix(program,name,value):
    a=np.ascontiguousarray(value.T,dtype=np.float32);unimat(uniform(program,name.encode()),1,0,a.ctypes.data)
def view(eye,target):
    eye=np.array(eye,float);f=eye-np.array(target,float);f/=np.linalg.norm(f)
    right=np.cross([0,1,0],f);right/=np.linalg.norm(right);up=np.cross(f,right)
    m=np.eye(4);m[:3,:3]=[right,up,f];m[:3,3]=-m[:3,:3]@eye;return m
near,far=.05,1700;f=1/math.tan(math.radians(55)/2)
proj=np.array([[f/(W/H),0,0,0],[0,f,0,0],[0,0,(far+near)/(near-far),2*far*near/(near-far)],[0,0,-1,0]])
geometry=json.loads((O/'surface-geometry.json').read_text())
views={'depart':([-42,6,-87],[-51,.2,-125]),'carrefour':([-27,4.5,-102],[-27,.2,-111]),'dessus':([-20,90,-65],[-20,0,-115])}
captures=[]
for mode,meshes in geometry.items():
    # Buffers are uploaded once per diagnostic, not a game performance test.
    buffers=[]
    for mesh in meshes:
        mesh['buffers']={}
        for name,values in mesh['attributes'].items():
            a=np.ascontiguousarray(values,dtype=np.float32);buf=U();genbuf(1,C.byref(buf));bindbuf(0x8892,buf)
            bufdata(0x8892,a.nbytes,a.ctypes.data,0x88E4);mesh['buffers'][name]=buf;buffers.append(buf)
    for name,(eye,target) in views.items():
        for wet in (0,1):
            viewport(0,0,W,H);clearcolor(.8,.83,.85,1);clear(0x4000|0x100);enable(0x0B71);enable(0x0B44);dep(0x0203)
            for mesh in meshes:
                p=programs[mesh['shader']];use(p);texture(mesh['texture'])
                matrix(p,'modelMatrix',np.eye(4));matrix(p,'modelViewMatrix',view(eye,target));matrix(p,'projectionMatrix',proj)
                uni3(uniform(p,b'diffuse'),*mesh['color']);uni1i(uniform(p,b'map'),0)
                for key,value in [('uWet',wet),('uPuddles',.55),('uGrime',.4),('uDesat',.15)]:uni1(uniform(p,key.encode()),value)
                enabled=[]
                for key,size in [('position',3),('normal',3),('uv',2)]:
                    loc=attrib(p,key.encode())
                    if loc<0:continue
                    bindbuf(0x8892,mesh['buffers'][key]);enableattr(loc);pointer(loc,size,0x1406,0,0,None);enabled.append(loc)
                draw(0x0004,0,len(mesh['attributes']['position'])//3)
                for loc in enabled:disableattr(loc)
            finish();pixels=np.empty((H,W,4),np.uint8);read(0,0,W,H,0x1908,0x1401,pixels.ctypes.data)
            filename=f'{mode}_{name}_{"wet" if wet else "dry"}.png';Image.fromarray(pixels[::-1,:,:3]).save(O/filename)
            captures.append(filename);print(filename,flush=True)
    delete=api('glDeleteBuffers',None,I,C.POINTER(U))
    for buf in buffers:delete(1,C.byref(buf))
sheet=Image.new('RGB',(W*2,H*2+115),'white');d=ImageDraw.Draw(sheet)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
d.text((20,8),'AVANT — faces inversées et joints interrompus',fill='black',font=font)
d.text((W+20,8),'APRÈS — faces réparées et placage continu',fill='black',font=font)
for row,name in enumerate(('carrefour','dessus')):
    for col,mode in enumerate(('before','after')):sheet.paste(Image.open(O/f'{mode}_{name}_dry.png'),(col*W,45+row*(H+10)))
d.text((20,H*2+65),'Diagnostic des vrais trottoirs et routes : éclairage simplifié, bâtiments et accessoires non affichés.',fill='black',font=font)
sheet.save(O/'comparaison_trottoirs.jpg',quality=93)
(O/'render-validation.json').write_text(json.dumps({'renderer':e.get_string(0x1F01).decode(),'scope':__doc__,'programs':list(programs),'captures':captures},indent=2)+'\n')
