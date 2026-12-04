# Repère du café Aria : relevé (m, x/y du glb Blender, h au-dessus du sol de la terrasse) -> Unreal (cm), et lacets.
# Matrice du repère : export_unreal/manifeste.json (assets/godot/angle_cafe_light.glb) ; Unreal = 100 * (x, z, y) du jeu.
import json, math
import numpy as np
S = 33.687; Z0 = -0.3144
def _matrice():
    man = json.load(open(r'C:\dev\game\export_unreal\manifeste.json', encoding='utf-8'))
    m16 = next(r['matrice'] for r in man['reperes'] if r['url'] == 'assets/godot/angle_cafe_light.glb')
    return np.array(m16, float).reshape(4, 4).T          # colonne par colonne -> matrice
M = _matrice()
def jeu(mx, my, h=0.0):
    bx, by, bz = mx/S, my/S, h/S + Z0                    # Blender local
    p = np.array([bx, bz, -by, 1.0])                     # glTF local (y en haut)
    return (M @ p)[:3]
def ue(mx, my, h=0.0):
    g = jeu(mx, my, h); return np.array([g[0]*100, g[2]*100, g[1]*100])
def lacet_ue(yaw_modele_deg):
    """Direction du plan du relevé (degrés, 0 = +x) -> lacet Unreal (degrés)."""
    a = math.radians(yaw_modele_deg)
    p0 = ue(0, 0); p1 = ue(math.cos(a), math.sin(a))
    d = p1 - p0; return math.degrees(math.atan2(d[1], d[0]))
if __name__ == '__main__':
    print('origine terrasse', ue(0, 0), 'coin', ue(-13, 0.8), ue(0, -14))
    print('lacet +x', lacet_ue(0), '+y', lacet_ue(90), '-y (vers la rue)', lacet_ue(-90))
