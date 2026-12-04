"""Header-based current landmark residency/cost estimates, never VRAM readings."""
from pathlib import Path
import sys,json,struct,io,itertools,math
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/freeze_study_20261109'
sys.path.insert(0,str(ROOT/'tools'));from glb_reader import _matrix
catalog=json.loads((OUT/'catalog.json').read_text());converted=set(json.loads((ROOT/'assets/ktx2_index.json').read_text()))

def loose(name):return ''.join(c for c in name if c not in '_. \t\n')
def inspect(url,hidden=()):
    path=ROOT/url
    with path.open('rb')as f:
        header=f.read(20);length=struct.unpack_from('<I',header,12)[0];j=json.loads(f.read(length));bin_start=28+length
        images=[]
        for im in j.get('images',[]):
            if'bufferView'not in im:continue
            v=j['bufferViews'][im['bufferView']];f.seek(bin_start+v.get('byteOffset',0))
            if im.get('mimeType')=='image/ktx2':
                h=f.read(80);w,height=struct.unpack_from('<II',h,20);levels=struct.unpack_from('<I',h,40)[0]
                # BC7 reference footprint. Device compression format not measured.
                gpu=sum(max(1,math.ceil((w>>i)/4))*max(1,math.ceil((height>>i)/4))*16 for i in range(levels))
                decoded=0
            else:
                raw=f.read(v['byteLength']);image=Image.open(io.BytesIO(raw));w,height=image.size
                gpu=math.ceil(w*height*4*4/3);decoded=w*height*4
            images.append({'width':w,'height':height,'diskBytes':v['byteLength'],'referenceGpuBytes':gpu,'decodedImageBytes':decoded})
    bounds=[];used_materials=set();totals={'triangles':0,'primitiveInstances':0,'meshNodes':0};hidden=set(map(loose,hidden))
    def visit(ni,parent):
        node=j['nodes'][ni]
        if loose(node.get('name',''))in hidden:return
        m=parent@_matrix(node)
        if'mesh'in node:
            totals['meshNodes']+=1
            for p in j['meshes'][node['mesh']]['primitives']:
                if'material'in p:used_materials.add(p['material'])
                a=j['accessors'][p['attributes']['POSITION']]
                totals['triangles']+=(j['accessors'][p['indices']]['count']if'indices'in p else a['count'])//3
                totals['primitiveInstances']+=1
                if'min'not in a or'max'not in a:continue
                lo=np.array(a['min'],float);hi=np.array(a['max'],float)
                if a.get('normalized'):
                    d={5120:127,5121:255,5122:32767,5123:65535}[a['componentType']];lo=np.maximum(lo/d,-1);hi=np.maximum(hi/d,-1)
                corners=np.array(list(itertools.product(*zip(lo,hi))));bounds.extend(corners@m[:3,:3].T+m[:3,3])
        for child in node.get('children',[]):visit(child,m)
    for ni in j['scenes'][j.get('scene',0)]['nodes']:visit(ni,np.eye(4))
    if not bounds:raise ValueError('No accessor bounds')
    transmission=[{'name':j['materials'][i].get('name'),'factor':j['materials'][i].get('extensions',{}).get('KHR_materials_transmission',{}).get('transmissionFactor',0)}for i in used_materials if j['materials'][i].get('extensions',{}).get('KHR_materials_transmission',{}).get('transmissionFactor',0)>0]
    q=np.array(bounds);return {'url':url,'bytes':path.stat().st_size,**totals,'materials':len(j.get('materials',[])),'transmissiveMaterials':transmission,'images':images,'referenceGpuImageBytes':sum(im['referenceGpuBytes']for im in images),'decodedImageBytes':sum(im['decodedImageBytes']for im in images),'bounds':[q.min(0).tolist(),q.max(0).tolist()]}

cache={};placements=[];errors=[]
def asset(url,hidden=()):
    actual=url[:-4]+'.k.glb'if url in converted else url;key=(actual,tuple(hidden))
    if key not in cache:cache[key]=inspect(actual,hidden)
    return cache[key]
for di,d in enumerate(catalog['catalog']):
    try:
        if d.get('matrix')is not None:m=np.array(d['matrix']).reshape(4,4).T
        elif'matrix'in d:m=np.eye(4)
        else:
            angle=d.get('rotationY',0);s=d.get('scale',1);m=np.eye(4);m[:3,:3]=s*np.array([[math.cos(angle),0,math.sin(angle)],[0,1,0],[-math.sin(angle),0,math.cos(angle)]])
            m[:3,3]=np.array(d['anchor']['world'])-m[:3,:3]@np.array(d['anchor']['model'])
        source=asset(d['url'],d.get('hideNodes',[]));bounds=[];urls=[]
        for url in [d['url'],d.get('far')]:
            if not url:continue
            a=asset(url,d.get('hideNodes',[]));urls.append(a['url']);q=np.array(list(itertools.product(*zip(*a['bounds']))));bounds.extend(q@m[:3,:3].T+m[:3,3])
        q=np.array(bounds);lo=q.min(0);hi=q.max(0);spawn=catalog['playerSpawn'];point=np.array([spawn['x'],spawn['z']]);dist=np.linalg.norm(np.maximum(np.maximum(lo[[0,2]]-point,point-hi[[0,2]]),0))
        placements.append({'index':di,'url':d['url'],'far':d.get('far'),'loadedUrls':urls,'nearTriangles':source['triangles'],'bounds':[lo.tolist(),hi.tolist()],'height':hi[1]-lo[1],'spanXZ':max(hi[0]-lo[0],hi[2]-lo[2]),'alwaysByHeight':hi[1]-lo[1]>60,'alwaysBySpawn':dist<100})
    except Exception as e:errors.append({'index':di,'url':d.get('url'),'error':str(e)})
poses=[(-37.5,-88),(-3330,930),(-4055,929),(-4235,1180),(-4128,1429)]
resident=[];by_url={a['url']:a for a in cache.values()}
for x,z in poses:
    active=[];direct=[]
    for p in placements:
        lo,hi=np.array(p['bounds']);point=np.array([x,z]);dist=np.linalg.norm(np.maximum(np.maximum(lo[[0,2]]-point,point-hi[[0,2]]),0))
        if dist<catalog['loadRadius']or p['alwaysByHeight']or p['alwaysBySpawn']:active.append(p)
        if dist<catalog['loadRadius']or p['alwaysByHeight']:direct.append(p)
    urls=set(url for p in active for url in p['loadedUrls'])
    resident.append({'x':x,'z':z,'residentByInitialDistanceOrAlways':len(active),'residentIfSpawnDirectlyHere':len(direct),'uniqueFiles':len(urls),'sourceNearTrianglesSum':sum(p['nearTriangles']for p in active),'referenceUniqueImageGpuBytes':sum(by_url[u]['referenceGpuImageBytes']for u in urls),'assets':sorted(urls)})
report={'scope':'Current static catalog, default scene accessor bounds transformed with actual placement matrices. No terrain warp, cut triangles, procedural instances, GPU measurements or current visibility. Residency is a lower-envelope approximation for a fresh direct arrival (900 m); actual hysteresis keeps prior assets until 1400 m. Source near triangles are residency inventory, NEVER rendered triangle counts. GPU image estimates are RGBA8+mips or BC7 reference, unique per file images but not deduplicated across files/texture views. Shared materials/far textures may alter totals.',
    'definitions':len(catalog['catalog']),'audited':len(placements),'errors':errors,'alwaysHeight':sum(p['alwaysByHeight']for p in placements),'alwaysSpawn':sum(p['alwaysBySpawn']for p in placements),'alwaysUnion':sum(p['alwaysByHeight']or p['alwaysBySpawn']for p in placements),
    'assets':sorted(cache.values(),key=lambda a:-a['referenceGpuImageBytes']),'placements':placements,'positions':resident}
(OUT/'asset-analysis.json').write_text(json.dumps(report,indent=2,default=lambda v:v.item()if isinstance(v,np.generic)else str(v))+'\n')
print({k:report[k]for k in ['definitions','audited','errors','alwaysHeight','alwaysSpawn','alwaysUnion']})
for r in resident:print({k:v for k,v in r.items()if k!='assets'})
for a in report['assets'][:8]:print(a['url'],'GPU reference MiB',round(a['referenceGpuImageBytes']/1048576,1),'tris',a['triangles'])
