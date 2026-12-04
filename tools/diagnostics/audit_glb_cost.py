"""Read GLB headers only; estimate static asset cost without decoding textures."""
import json
import pathlib
import struct
import sys

report = json.loads(pathlib.Path(sys.argv[1]).read_text())
urls = sorted({entry[key] for entry in report['catalog'] for key in ['url', 'far'] if entry.get(key)})
results = []
for url in urls:
    path = pathlib.Path(url)
    try:
        with path.open('rb') as source:
            magic, version, length = struct.unpack('<III', source.read(12))
            size, kind = struct.unpack('<II', source.read(8))
            if magic != 0x46546c67 or version != 2 or kind != 0x4e4f534a:
                raise ValueError('not a GLB 2 JSON header')
            data = json.loads(source.read(size))
        accessors = data.get('accessors', [])
        meshes = data.get('meshes', [])
        def cost(index):
            triangles = 0
            primitives = meshes[index]['primitives']
            for primitive in primitives:
                if primitive.get('mode', 4) != 4:
                    continue
                count = accessors[primitive['indices']]['count'] if 'indices' in primitive else accessors[primitive['attributes']['POSITION']]['count']
                triangles += count // 3
            return triangles, len(primitives)
        totals = [0, 0, 0]
        def visit(index):
            node = data['nodes'][index]
            if 'mesh' in node:
                triangles, draws = cost(node['mesh'])
                attrs = node.get('extensions', {}).get('EXT_mesh_gpu_instancing', {}).get('attributes', {})
                instances = accessors[next(iter(attrs.values()))]['count'] if attrs else 1
                totals[0] += triangles*instances
                totals[1] += draws*instances
                totals[2] += instances
            for child in node.get('children', []):
                visit(child)
        for index in data['scenes'][data.get('scene', 0)].get('nodes', []):
            visit(index)
        image_bytes = sum(data['bufferViews'][img['bufferView']]['byteLength'] for img in data.get('images', []) if 'bufferView' in img)
        results.append(dict(url=url, fileBytes=path.stat().st_size, triangles=totals[0],
                            primitiveInstancesBeforeRuntimeMerge=totals[1], meshInstances=totals[2],
                            uniqueMeshes=len(meshes), materials=len(data.get('materials', [])),
                            images=len(data.get('images', [])), embeddedImageBytes=image_bytes))
    except (OSError, ValueError, KeyError, IndexError) as error:
        results.append(dict(url=url, error=str(error)))
pathlib.Path(sys.argv[2]).write_text(json.dumps(dict(definitions=len(report['catalog']), uniqueAssets=len(urls),
    note='File metadata, default glTF scene, instancing expanded. Primitive instances are not runtime draw calls; merge/LOD/frustum/shadow passes change actual cost. Image bytes are compressed disk bytes, not VRAM.',
    assets=sorted(results, key=lambda a:a.get('triangles', 0), reverse=True)), indent=2)+'\n')
