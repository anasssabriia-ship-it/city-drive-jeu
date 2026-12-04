"""Règles partagées des modifications faites à la main dans l'éditeur Unreal (2026-11-30, tools/independants).

  - un acteur GÉRÉ par nos scripts porte l'étiquette (tag) « casa » ; nos imports ne suppriment JAMAIS un acteur sans
    elle (tout ce que l'utilisateur pose lui-même, ex. un immeuble glissé depuis /Game/Casa/Catalogue, n'en a pas) ;
  - chaque objet posé porte aussi « casa_id:<id> » : BAT_<tuile>_<n> (bâtiments indépendants) ou <url>@x,y,z (repères :
    url du glb + position prévue au manifeste, arrondie à 10 cm) ;
  - assets/independants/editions.json (écrit par relire_editeur.py) : ids supprimés à la main (jamais reposés), ids
    déplacés / tournés / mis à l'échelle (reposés à leur nouvelle place), acteurs ajoutés à la main (jamais touchés).
Ce module ne dépend pas d'unreal (lu aussi hors éditeur) ; transform_ue() sert seulement dans l'éditeur."""
import json, os
from pathlib import Path
DOSSIER = Path('C:/dev/game/assets/independants')
EDITIONS = DOSSIER / 'editions.json'
POSES = DOSSIER / 'poses.json'            # ids posés avec leur casa_id (pour reconnaître une suppression)
TAG = 'casa'; TAG_ID = 'casa_id:'

def id_repere(url, m16):
    return '%s@%.1f,%.1f,%.1f' % (url, round(m16[12], 1) + 0.0, round(m16[13], 1) + 0.0, round(m16[14], 1) + 0.0)

def tags(a): return [str(t) for t in a.tags]
def gere(a): return TAG in tags(a)                    # acteur de nos scripts (le seul qu'un import peut supprimer)
def id_de(a): return next((t[len(TAG_ID):] for t in tags(a) if t.startswith(TAG_ID)), None)

def charger():
    try: e = json.loads(EDITIONS.read_text(encoding='utf8'))
    except Exception: e = {}
    e.setdefault('supprimes', []); e.setdefault('deplaces', {}); e.setdefault('ajoutes', []); return e

def decision(e, ident):
    """None : ne pas poser (supprimé à la main) ; dict {'loc','rot','ech'} : poser à cette place ; True : place prévue."""
    if ident in set(e['supprimes']): return None
    return e['deplaces'].get(ident, True)

def transform_ue(d):
    import unreal
    r = d['rot']                                      # [roll, pitch, yaw] en degrés (Unreal), loc en cm
    return unreal.Transform(unreal.Vector(*d['loc']), unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]), unreal.Vector(*d['ech']))

def decrire_ue(a):
    """Transform d'un acteur -> dict JSON (inverse de transform_ue)."""
    l = a.get_actor_location(); r = a.get_actor_rotation(); s = a.get_actor_scale3d()
    return dict(loc=[l.x, l.y, l.z], rot=[r.roll, r.pitch, r.yaw], ech=[s.x, s.y, s.z])

def meme_place(d1, d2, tol_cm=1.0, tol_deg=0.1, tol_ech=1e-3):
    def ang(a, b): x = (a - b) % 360.0; return min(x, 360.0 - x)
    return (max(abs(a - b) for a, b in zip(d1['loc'], d2['loc'])) <= tol_cm and max(ang(a, b) for a, b in zip(d1['rot'], d2['rot'])) <= tol_deg
            and max(abs(a - b) for a, b in zip(d1['ech'], d2['ech'])) <= tol_ech)

def matrice_jeu(a, iv):
    """Matrice 4x4 du jeu (colonne par colonne) d'un acteur : inverse exact de import_ville.transform_unreal."""
    M = a.get_actor_transform().to_matrix(); L = [M.x_plane, M.y_plane, M.z_plane, M.w_plane]
    B = [[L[j].x, L[j].y, L[j].z][i] for i in range(3) for j in range(3)]; B = [B[0:3], B[3:6], B[6:9]]
    Pm = iv.charger_P(); A = iv.mul(iv.mul(iv.inv(Pm), B), Pm); t = iv.vec(iv.inv(Pm), [L[3].x, L[3].y, L[3].z])
    return [round(v, 5) for v in (A[0][0], A[1][0], A[2][0], 0, A[0][1], A[1][1], A[2][1], 0, A[0][2], A[1][2], A[2][2], 0, t[0], t[1], t[2], 1)]

def noter_poses(ids):
    try: p = set(json.loads(POSES.read_text(encoding='utf8')))
    except Exception: p = set()
    p |= set(ids); POSES.write_text(json.dumps(sorted(p), indent=0), encoding='utf8')

def poser_avec_editions(poser, sm, liste, dossier, etiquette, e=None, noter=True):
    """liste [(id, transform prévu)] -> acteurs posés en respectant editions.json ; rend (posés, sautés)."""
    e = e or charger(); n = s = 0; ids = []
    for ident, t in liste:
        d = decision(e, ident)
        if d is None: s += 1; continue
        a = poser(sm, t if d is True else transform_ue(d), dossier, etiquette)
        a.modify(); a.tags = [TAG, TAG_ID + ident]; ids.append(ident); n += 1
    if noter: noter_poses(ids)
    return n, s
