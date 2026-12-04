# --- v7 : pièces de baie texturées par la photo (2026-11-25) ---
M_SOMBRE = mat('fond_sombre', (6, 5, 5), rough=0.95)
M_VITRE = M_FAC.copy(); M_VITRE.name = 'facades_photo_vitre'; M_VITRE.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.06
_im = [n for n in M_FAC.node_tree.nodes if n.type == 'TEX_IMAGE'][0].image; _W, _H = _im.size
_PX = np.empty(_W * _H * 4, np.float32); _im.pixels.foreach_get(_PX); _PX = _PX.reshape(_H, _W, 4)

def couleur_baie(x0, x1, z0, z1):
    u0, v0 = uv_facade(x0, z0); u1, v1 = uv_facade(x1, z1)
    a = _PX[int(min(v0, v1) * _H):int(max(v0, v1) * _H) + 1, int(u0 * _W):int(u1 * _W) + 1, :3]
    return a.reshape(-1, 3).mean(0)

def volet(x0, x1, z0, z1):
    r, g, b = couleur_baie(x0, x1, z0, z1); return r > g * 1.12 and r > b * 1.25 and (r + g + b) / 3 < 0.5

def pieces(nom, lots):
    """lots = [(liste de boîtes (x0,x1,y0,y1,z0,z1,rot_x), matériau)] -> un objet ; photo projetée sur M_FAC / M_VITRE."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); mats = []
    for bx, m in lots:
        if m not in mats: mats.append(m)
        for (a0, a1, b0, b1, c0, c1, rx) in bx:
            r = bmesh.ops.create_cube(bm, size=1.0); c = Vector(((a0 + a1) / 2, (b0 + b1) / 2, (c0 + c1) / 2)); M = Matrix.Rotation(rx, 3, 'X')
            for v in r['verts']: v.co = c + M @ Vector((v.co.x * abs(a1 - a0), v.co.y * abs(b1 - b0), v.co.z * abs(c1 - c0)))
            for f in {f for v in r['verts'] for f in v.link_faces}:
                f.material_index = mats.index(m)
                for l in f.loops:
                    l[uvl].uv = uv_facade(l.vert.co.x, l.vert.co.z) if m in (M_FAC, M_VITRE) else (l.vert.co.x / 2 + l.vert.co.y / 2, l.vert.co.z / 2)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); return o

def details_fenetre(x0, x1, z0, z1, ya):
    e = lambda d: ya - d                                                   # d > 0 : devant la façade (vers -Y)
    L = [([(x0 - 0.01, x1 + 0.01, e(-0.29), e(-0.30), z0, z1, 0)], M_SOMBRE)]
    L.append(([(x0, x0 + 0.06, e(-0.04), e(-0.12), z0, z1, 0), (x1 - 0.06, x1, e(-0.04), e(-0.12), z0, z1, 0), (x0, x1, e(-0.04), e(-0.12), z1 - 0.06, z1, 0),
               (x0 - 0.12, x1 + 0.12, e(0.22), e(-0.02), z0 - 0.09, z0, 0), (x0 - 0.12, x1 + 0.12, e(0.22), e(-0.02), z1, z1 + 0.09, 0)], M_FAC))
    if volet(x0, x1, z0, z1):
        for (a, b) in ((x0 + 0.06, (x0 + x1) / 2), ((x0 + x1) / 2, x1 - 0.06)):
            if b - a < 0.08: continue
            bx = [(a, a + 0.045, e(-0.08), e(-0.12), z0 + 0.02, z1 - 0.06, 0), (b - 0.045, b, e(-0.08), e(-0.12), z0 + 0.02, z1 - 0.06, 0),
                  (a, b, e(-0.08), e(-0.12), z1 - 0.11, z1 - 0.06, 0), (a, b, e(-0.08), e(-0.12), z0 + 0.02, z0 + 0.07, 0)]
            n = max(3, int((z1 - z0 - 0.2) / 0.065))
            for j in range(n):
                zc = z0 + 0.09 + j * (z1 - z0 - 0.22) / max(1, n - 1)
                bx.append((a + 0.04, b - 0.04, e(-0.085), e(-0.115), zc - 0.022, zc + 0.022, math.radians(35)))
            L.append((bx, M_FAC))
    else:
        L.append(([(x0 + 0.06, x1 - 0.06, e(-0.16), e(-0.17), z0 + 0.04, z1 - 0.06, 0)], M_VITRE))
        zz = z0 + (z1 - z0) * 0.62; xm = (x0 + x1) / 2
        L.append(([(xm - 0.025, xm + 0.025, e(-0.13), e(-0.16), z0 + 0.04, z1 - 0.06, 0), (x0 + 0.06, x1 - 0.06, e(-0.13), e(-0.16), zz - 0.02, zz + 0.02, 0)], M_FAC))
    return L

def details_rdc(k, x0, x1, z0, z1):
    e = lambda d: -d; L = []
    if k in ('door', 'garage'):
        bx = [(x0, x1, e(-0.14), e(-0.15), z0, z1, 0), (x0, x0 + 0.09, e(-0.11), e(-0.14), z0, z1, 0), (x1 - 0.09, x1, e(-0.11), e(-0.14), z0, z1, 0),
              (x0, x1, e(-0.11), e(-0.14), z1 - 0.12, z1, 0), (x0, x1, e(-0.11), e(-0.14), z0, z0 + 0.16, 0),
              (x0, x1, e(-0.11), e(-0.14), (z0 + z1) / 2 - 0.05, (z0 + z1) / 2 + 0.05, 0),
              (x0 - 0.10, x1 + 0.10, e(0.18), e(-0.15), z0 - 0.02, z0 + 0.10, 0), (x0 - 0.10, x1 + 0.10, e(0.12), e(-0.02), z1, z1 + 0.10, 0)]
        if k == 'garage': bx.append(((x0 + x1) / 2 - 0.05, (x0 + x1) / 2 + 0.05, e(-0.10), e(-0.14), z0, z1, 0))
        L.append((bx, M_FAC))
    elif k == 'rolling':
        n = max(6, int((z1 - z0) / 0.09)); bx = []
        for j in range(n):
            zc = z0 + 0.05 + j * (z1 - z0 - 0.1) / (n - 1); bx.append((x0 + 0.06, x1 - 0.06, e(-0.03), e(-0.05), zc - 0.015, zc + 0.015, 0))
        bx += [(x0, x0 + 0.07, e(0.05), e(-0.05), z0, z1, 0), (x1 - 0.07, x1, e(0.05), e(-0.05), z0, z1, 0), (x0 - 0.05, x1 + 0.05, e(0.22), e(-0.02), z1, z1 + 0.34, 0)]
        L.append((bx, M_FAC))
    elif k == 'vitrine':
        L.append(([(x0 + 0.06, x1 - 0.06, e(-0.20), e(-0.21), z0 + 0.12, z1 - 0.06, 0)], M_VITRE))
        L.append(([(x0, x0 + 0.07, e(-0.12), e(-0.20), z0, z1, 0), (x1 - 0.07, x1, e(-0.12), e(-0.20), z0, z1, 0),
                   ((x0 + x1) / 2 - 0.03, (x0 + x1) / 2 + 0.03, e(-0.14), e(-0.20), z0, z1, 0), (x0, x1, e(-0.12), e(-0.20), z0, z0 + 0.12, 0),
                   (x0 - 0.10, x1 + 0.10, e(0.18), e(-0.20), z0 - 0.02, z0 + 0.10, 0)], M_FAC))
    return L

PRDC = {'door': 0.15, 'garage': 0.15, 'rolling': 0.05, 'vitrine': 0.21}
