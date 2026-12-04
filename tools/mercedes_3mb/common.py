from pathlib import Path
import json,struct
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'render-backups/mercedes_3mb_20261109'
DOWNLOADS=Path('/home/videtics/Téléchargements')
NAMES=['2023_mercedes-benz_a45_s_amg_4matic','mercedes_s-class']

def texture_info(value,key=''):
    if isinstance(value,dict):
        if key.endswith('Texture')and'index'in value:yield key,value
        for k,v in value.items():yield from texture_info(v,k)

def read(path):
    raw=Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+n]),raw[28+n:]

def write(path,j,b):
    b+=b'\0'*(-len(b)%4);j['buffers']=[{'byteLength':len(b)}]
    s=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();s+=b' '*(-len(s)%4)
    Path(path).write_bytes(struct.pack('<III',0x46546c67,2,28+len(s)+len(b))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x004e4942)+b)

def ratio(name,mesh,material,scale):
    if name==NAMES[1]:
        return .07 if material in ['Interiors','Badges_Interior']else 1.
    if 'Cabin'in material or 'Dashboard'in material:return .005
    if 'Tinfoil'in material:return 1.  # thin hood lining must stay below the bonnet
    if 'Engine'in material or 'SM_Engine_'in mesh:return .005
    if '1236020001'in material and ('SK_Hood_'in mesh or 'SM_SideSkirts_'in mesh):return 1.
    if 'Glass'in material or 'Mirror'in material or 'Logo'in material:return 1.
    if 'Grid'in material:return 1.
    if '1236020001'in material:return min(1.,.70*scale)
    if 'Rim'in material:return min(1.,.65*scale)
    if 'Tyre'in material:return min(1.,.95*scale)
    if 'Light'in material:return min(1.,.8*scale)
    return min(1.,.6*scale)
