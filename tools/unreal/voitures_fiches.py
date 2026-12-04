# Fiches des voitures (2026-11-13, base modulaire) : voitures_fiches.json (réglages) + export_unreal/voitures/<nom>.json
# (portière, roues, dimensions mesurées par voiture_squelette.py --porte) -> C:/dev/Casa/Donnees/voitures/<nom>.json,
# lu par ACasaVoiture (C++). Repère d'Unreal : cm, x avant, y = -y de Blender (conducteur à gauche = -Y), z haut.
#   python tools/unreal/voitures_fiches.py
import json, os
ICI = os.path.dirname(os.path.abspath(__file__))
EXPORT = os.path.join(ICI, '..', '..', 'export_unreal', 'voitures')
SORTIE = os.environ.get('CASA_FICHES_SORTIE', r'C:\dev\Casa\Donnees\voitures')   # (2026-11-30) essai à blanc possible
NOMS = os.environ['CASA_FICHES_NOMS'].split(',') if os.environ.get('CASA_FICHES_NOMS') else None   # seulement ces voitures
os.makedirs(SORTIE, exist_ok=True)
fiches = json.load(open(os.path.join(ICI, 'voitures_fiches.json'), encoding='utf8'))

def ue(p): return [round(p[0] * 100, 2), round(-p[1] * 100, 2), round(p[2] * 100, 2)]

for nom, f in fiches.items():
    if nom.startswith('_') or (NOMS and nom not in NOMS): continue
    m = json.load(open(os.path.join(EXPORT, nom + '.json'), encoding='utf8'))
    p = m['porte']; NOM = 'S600' if nom == 's600' else nom
    W, L, toit, sol, cx = p['largeur'], p['longueur'], p['toit'], p['sol'], p['centre_x']
    toit = f.get('toit', toit)   # (taxis : l'enseigne et l'antenne ne comptent pas)
    s = p['cote']
    if 'siege' in f: siege = f['siege']
    else:   # hanches juste derrière le bord arrière de la portière, à 43 % de la demi-largeur (S600 : -0,37 / 0,45 / 0,29)
        # (2026-11-30) coupe générique : hanches à une fraction de l'empattement derrière l'essieu avant (S600 0,61,
        # petit taxi 0,58, BMW M5 mesurée 0,53 ; coupés 0,63) au lieu de « bord arrière de la portière + 10 cm », qui
        # asseyait le conducteur derrière le montant central sur la coupe générique
        if 'siege_empattement' in f and 'siege_x' not in f:
            av = (m['roues']['wheel_fl'][0] + m['roues']['wheel_fr'][0]) / 2; ar = (m['roues']['wheel_rl'][0] + m['roues']['wheel_rr'][0]) / 2
            sx = av - f['siege_empattement'] * (av - ar)
        else: sx = f.get('siege_x', p['arriere'] + 0.10)
        siege = [sx, s * 0.43 * W, sol + f.get('hanches', 0.45)]
    d = {
        'nom': nom, 'titre': f['titre'],
        'caisse': '/Game/Casa/Voitures/%s/SK_%s.SK_%s' % (NOM, NOM, NOM),
        'physique': '/Game/Casa/Voitures/%s/PA_%s.PA_%s' % (NOM, NOM, NOM),
        'roue': '/Game/Casa/Voitures/%s/SM_%s_wheel_fl.SM_%s_wheel_fl' % (NOM, NOM, NOM),
        'maillages_roues': ['/Game/Casa/Voitures/%s/SM_%s_%s.SM_%s_%s' % (NOM, NOM, r, NOM, r) for r in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr')],
        'porte': '/Game/Casa/Voitures/%s/SM_%s_porte.SM_%s_porte' % (NOM, NOM, NOM),
        'charniere': ue(p['charniere']),
        'rayon_roue': round(m.get('rayon', 0.34) * 100, 1),
        'rayons_roues': [round(m.get('rayons', {}).get(k, m.get('rayon', 0.34)) * 100, 2) for k in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr')],
        'roues': [ue(m['roues'][k]) for k in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr')],
        # repère du jeu (FCasaRepereVoiture, m) : demi-largeur, demi-longueur, toit, centre x, sol
        'W': W, 'L': L, 'toit': toit, 'cx': cx, 'sol': sol,
        'siege': ue(siege),
        'feux_arriere': [ue([cx - L + 0.02, s * 0.67 * W, sol + 0.67 * toit]), ue([cx - L + 0.02, -s * 0.67 * W, sol + 0.67 * toit])],
        'bras_camera': round(650 * L / 2.525),
    }
    for k in ('masse', 'couple', 'regime_max', 'ralenti', 'montee', 'descente', 'rapports', 'pont', 'traction', 'vmax', 'son', 'contact', 'volume_moteur'):
        d[k] = f[k]
    if 'caisse_chemin' in f: d['caisse'] = f['caisse_chemin']   # (2026-11-30) BMW M5 : caisse réimportée restée dans _caisse/
    for k in ('couleurs', 'ouverture', 'inclinaison_siege'):
        if k in f: d[k] = f[k]
    # IK targets are already in Unreal centimetres (unlike the geometry metadata above).
    for k, valeur in f.items():
        if k.startswith('ik_'): d[k] = valeur
    for k in ('courbe_couple', 'asset_courbe_couple', 'rapport_arriere', 'temps_passage', 'rendement_boite'):
        if k in f: d[k] = f[k]
    json.dump(d, open(os.path.join(SORTIE, nom + '.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print(nom, 'siège', d['siege'], 'charnière', d['charniere'], 'rayon', d['rayon_roue'])
