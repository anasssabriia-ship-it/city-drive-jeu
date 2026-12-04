"""Écrivain GLB minimal (2026-11-23) : morceaux = [(nom_materiau, P (n,3) glTF y haut, I (m,3), UV0 (n,2) ou None, UV1 ou None)].
Normales calculées par sommet ; un seul maillage, une primitive par matériau."""
import json, struct
import numpy as np

def normales(P, I):
    N = np.zeros_like(P)
    f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    for k in range(3): np.add.at(N, I[:, k], f)
    l = np.linalg.norm(N, axis=1, keepdims=True); l[l == 0] = 1; return (N / l).astype(np.float32)

def ecrire(path, morceaux, nom='maillage'):
    blob = bytearray(); views = []; accs = []; prims = []; mats = []
    def ajoute(a, cible, comp=5126, typ='VEC3', mm=False):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4); off = len(blob); b = a.tobytes(); blob += b
        views.append(dict(buffer=0, byteOffset=off, byteLength=len(b), target=cible))
        acc = dict(bufferView=len(views) - 1, componentType=comp, count=int(a.shape[0] if a.ndim > 1 else a.size), type=typ)
        if mm: acc['min'] = a.min(0).tolist(); acc['max'] = a.max(0).tolist()
        accs.append(acc); return len(accs) - 1
    for mat, P, I, UV0, UV1 in morceaux:
        P = np.asarray(P, np.float32); I = np.asarray(I, np.uint32)
        at = dict(POSITION=ajoute(P, 34962, mm=True), NORMAL=ajoute(normales(P, I), 34962))
        if UV0 is not None: at['TEXCOORD_0'] = ajoute(np.asarray(UV0, np.float32), 34962, typ='VEC2')
        if UV1 is not None: at['TEXCOORD_1'] = ajoute(np.asarray(UV1, np.float32), 34962, typ='VEC2')
        ind = ajoute(I.ravel(), 34963, comp=5125, typ='SCALAR')
        if mat not in mats: mats.append(mat)
        prims.append(dict(attributes=at, indices=ind, material=mats.index(mat)))
    J = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=nom, mesh=0)],
             meshes=[dict(name=nom, primitives=prims)], materials=[dict(name=m, pbrMetallicRoughness=dict(baseColorFactor=[.8, .8, .8, 1], metallicFactor=0, roughnessFactor=.8)) for m in mats],
             buffers=[dict(byteLength=len(blob))], bufferViews=views, accessors=accs)
    js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4); blob += b'\0' * (-len(blob) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
    open(path, 'wb').write(out)

def ruban(L, larg_g, larg_d, h, u_par_m=1.0):
    """ruban le long d'une polyligne L (n,2) en (X, Y carte) : de -larg_g à +larg_d autour (normale à gauche), hauteur h.
    Renvoie P (glTF : x = X, y = h, z = Y), I, UV (u = abscisse * u_par_m, v = 0 à gauche, 1 à droite)."""
    L = np.asarray(L, float); T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    Ng = np.c_[-T[:, 1], T[:, 0]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    A = L + Ng * larg_g; B = L - Ng * larg_d
    P = np.zeros((2 * len(L), 3)); P[0::2, 0], P[0::2, 2] = A[:, 0], A[:, 1]; P[1::2, 0], P[1::2, 2] = B[:, 0], B[:, 1]; P[:, 1] = h
    UV = np.zeros((2 * len(L), 2)); UV[0::2, 0] = UV[1::2, 0] = s * u_par_m; UV[1::2, 1] = 1
    I = []
    for k in range(len(L) - 1):
        a, b, c, d = 2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 3
        I += [(a, b, d), (a, d, c)]
    return P, np.array(I), UV

def vers_le_haut(P, I):
    """retourne les triangles dont la normale glTF pointe vers le bas (y < 0)."""
    I = np.array(I); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
    bas = f[:, 1] < 0; I[bas] = I[bas][:, [0, 2, 1]]; return I
