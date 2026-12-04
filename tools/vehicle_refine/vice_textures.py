"""Decode the user's local Vice City D3D8/DXT1 pedestrian dictionaries.
Never unpack the whole game. Reproject the original painted regions to the
existing instanced body parts; no new characters, animation rigs or draw calls.
"""
from pathlib import Path
import tarfile, struct, json, hashlib
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/pedestrians/vice_city'
SOURCE=ROOT/'render-backups/vehicle_refine_20261110/vice_source'
PEOPLE=['wmyst','bmybu','bmybb','hmybe','wmobe','bmybe','wfybe','hfobe']

def chunks(data):
    offset=0
    while offset+12<=len(data):
        kind,size,_=struct.unpack_from('<III',data,offset)
        if size>len(data)-offset-12: raise ValueError('Invalid RenderWare chunk')
        yield kind,data[offset+12:offset+12+size]
        offset+=12+size

def decode(data):
    dictionary=next(payload for kind,payload in chunks(data) if kind==0x16)
    native=next(payload for kind,payload in chunks(dictionary) if kind==0x15)
    texture=next(payload for kind,payload in chunks(native) if kind==1)
    platform=struct.unpack_from('<I',texture)[0]
    width,height,depth,levels,kind,compression=struct.unpack_from('<HHBBBB',texture,80)
    assert platform==8 and compression==1, 'Only the supplied D3D8/DXT1 textures are supported'
    size=struct.unpack_from('<I',texture,88)[0]
    return Image.frombytes('RGBA',(width,height),texture[92:92+size],'bcn',1)

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    SOURCE.mkdir(parents=True,exist_ok=True)
    images={}; provenance={}
    archive=Path('/home/videtics/Téléchargements/game.tar.gz')
    with tarfile.open(archive) as source:
        for member in source:
            name=Path(member.name).stem
            path=Path(member.name)
            if name in PEOPLE and path.suffix in ('.txd','.dff') and member.isfile():
                data=source.extractfile(member).read();(SOURCE/path.name).write_bytes(data)
                meta=provenance.setdefault(name,{})
                meta[path.suffix[1:]+'_sha256']=hashlib.sha256(data).hexdigest()
                if path.suffix=='.txd':
                    images[name]=decode(data);meta['archive_member']=member.name
    assert len(images)==len(PEOPLE)
    for name,image in images.items():image.save(SOURCE/(name+'.png'))
    (OUT/'sources.json').write_text(json.dumps({'source_archive':str(archive),'order':PEOPLE,
        'adaptation':'Original TXD pixels, DXT1 decoded; per-person DFF reprojection by bake_vice.py',
        'owner':'Rockstar Games / Take-Two; user-supplied local game data; no licence granted by the reVC source code',
        'textures':provenance},indent=2))
    print('8 original pedestrian dictionaries decoded; source files kept outside runtime assets')
