"""Minimal glTF binary (.glb) writer for generated geometry: triangles with
UVs, grouped by material (one mesh per material, flat normals), materials
with an optional embedded texture (PNG bytes), emission, transparency.
Coordinates are glTF ones (y up), which are the game's.

    g = GLB()
    g.material('wood', color=(0.5, 0.3, 0.1))
    g.triangles('wood', positions, uvs)     # (n*3, 3) and (n*3, 2)
    g.triangles('wood', positions, uvs, mesh='wood_2')   # in a mesh of its own (culled apart)
    g.write('out.glb')
"""
import json, struct
import numpy as np


class GLB:
    def __init__(self):
        self.materials = {}   # name -> dict
        self.geometry = {}    # mesh name -> [material, positions list, uvs list]

    def material(self, name, color=(1, 1, 1), texture=None, emissive=(0, 0, 0), emissive_texture=False,
                 alpha=1.0, double_sided=True, roughness=0.8, metallic=0.0, nearest=False):
        self.materials[name] = dict(color=color, texture=texture, emissive=emissive, emissive_texture=emissive_texture,
                                    alpha=alpha, double_sided=double_sided, roughness=roughness, metallic=metallic,
                                    nearest=nearest)

    def triangles(self, name, positions, uvs, mesh=None):
        g = self.geometry.setdefault(mesh or name, [name, [], []])
        g[1].append(np.asarray(positions, np.float32).reshape(-1, 3))
        g[2].append(np.asarray(uvs, np.float32).reshape(-1, 2))

    def write(self, path):
        blob = bytearray()
        views, accessors, meshes, nodes, materials, textures, images, samplers = [], [], [], [], [], [], [], []

        def view(data, target=None):
            blob.extend(b'\0' * ((4 - len(blob) % 4) % 4))
            v = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)}
            if target: v['target'] = target
            blob.extend(data)
            views.append(v)
            return len(views) - 1

        mat_index = {}
        for name, m in self.materials.items():
            pbr = {'baseColorFactor': [*m['color'], m['alpha']], 'roughnessFactor': m['roughness'], 'metallicFactor': m['metallic']}
            mat = {'name': name, 'pbrMetallicRoughness': pbr, 'doubleSided': m['double_sided']}
            if m['texture'] is not None:
                images.append({'bufferView': view(m['texture']), 'mimeType': 'image/png'})
                samplers.append({'magFilter': 9728, 'minFilter': 9728} if m['nearest'] else {'magFilter': 9729, 'minFilter': 9987})
                textures.append({'source': len(images) - 1, 'sampler': len(samplers) - 1})
                pbr['baseColorTexture'] = {'index': len(textures) - 1}
                if m['emissive_texture']: mat['emissiveTexture'] = {'index': len(textures) - 1}
            if any(m['emissive']): mat['emissiveFactor'] = list(m['emissive'])
            if m['alpha'] < 1: mat['alphaMode'] = 'BLEND'
            materials.append(mat)
            mat_index[name] = len(materials) - 1

        for name, (mat, plist, ulist) in self.geometry.items():
            if not plist: continue
            pos = np.concatenate(plist)
            uv = np.concatenate(ulist)
            tri = pos.reshape(-1, 3, 3)
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
            nrm = np.repeat(n, 3, axis=0).astype(np.float32)
            acc = []
            for data, kind in ((pos, 'VEC3'), (nrm, 'VEC3'), (uv, 'VEC2')):
                a = {'bufferView': view(data.tobytes(), 34962), 'componentType': 5126, 'count': len(data), 'type': kind}
                if data is pos: a['min'], a['max'] = pos.min(0).tolist(), pos.max(0).tolist()
                accessors.append(a)
                acc.append(len(accessors) - 1)
            meshes.append({'name': name, 'primitives': [{'attributes': {'POSITION': acc[0], 'NORMAL': acc[1], 'TEXCOORD_0': acc[2]},
                                                          'material': mat_index[mat]}]})
            nodes.append({'name': name, 'mesh': len(meshes) - 1})

        gltf = {'asset': {'version': '2.0', 'generator': 'City Drive glb_writer'}, 'scene': 0,
                'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes,
                'materials': materials, 'accessors': accessors, 'bufferViews': views,
                'buffers': [{'byteLength': len(blob)}]}
        if images: gltf.update(images=images, textures=textures, samplers=samplers)
        blob.extend(b'\0' * ((4 - len(blob) % 4) % 4))
        text = json.dumps(gltf, separators=(',', ':')).encode()
        text += b' ' * ((4 - len(text) % 4) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(blob)))
            f.write(struct.pack('<II', len(text), 0x4E4F534A) + text)
            f.write(struct.pack('<II', len(blob), 0x004E4942) + bytes(blob))
