"""Fiche de reconstruction de la rangée « immeuble résidentiel urbain » (scan Hi3D de l'utilisateur), relevée à la main sur
la vue orthographique albedo (kit/orthos/avant.png, grilles kit/grille_avant_*.png) comme dans l'algorithme Gemini.
u = mètres depuis le bord gauche de la façade, z = mètres depuis le sol. Couleurs des murs : relevé automatique (layout.json).
Arrière et pignons : murs lisses (demande de l'utilisateur du 03/12 : « qu'un mur, comme les immeubles du quartier populaire »)."""
BRUN, BRUN2, ROUGE, GRIS, BLANC, GRIS_R, BRUN_R = (0.36, 0.2, 0.13), (0.42, 0.25, 0.16), (0.42, 0.12, 0.14), (0.42, 0.44, 0.45), (0.9, 0.9, 0.88), (0.5, 0.5, 0.49), (0.45, 0.26, 0.17)
SOMBRE = (0.12, 0.11, 0.1)
def bandes(u0, u1, zs, ep=0.18, s=0.1, c=None):
    return [('bande', u0, z, u1, z + ep, c, s) for z in zs]
def paire(us, z0, z1, typ, c=None):
    return [(typ, a, z0, b, z1, c) for (a, b) in us]
def appuis_linteaux(us, z0, z1):
    out = []
    for (a, b) in us: out += [('bande', a - 0.12, z0 - 0.16, b + 0.12, z0, None, 0.09), ('bande', a - 0.15, z1, b + 0.15, z1 + 0.18, None, 0.12)]
    return out

IMMEUBLES = [
    dict(nom='blanc', u0=0.35, u1=6.05, haut=23.0, seg=0, elements=
         paire([(0.85, 2.45), (3.35, 4.95)], 19.55, 21.3, 'volets', ROUGE) + [('fenetre_volets', 0.7, 13.9, 2.15, 15.9, ROUGE), ('volets', 3.4, 13.9, 4.8, 15.9, ROUGE)]
         + paire([(0.7, 2.15), (3.35, 4.8)], 8.4, 10.5, 'volets', ROUGE)
         + bandes(0.55, 5.1, [21.35, 15.95, 10.6]) + bandes(0.55, 5.1, [19.3, 13.7, 8.2], 0.12, 0.08) + bandes(0.35, 6.05, [18.85], 0.15, 0.06)
         + [('bande', 0.35, 22.75, 6.05, 23.0, None, 0.18), ('bande', 0.35, 5.8, 6.05, 6.3, None, 0.2),
            ('auvent', 0.0, 3.2, 2.8, 4.15, GRIS), ('rideau', 0.45, 0.3, 2.25, 3.1, (0.22, 0.22, 0.23)), ('porte', 2.85, 0.3, 4.0, 3.9, SOMBRE),
            ('panneau', 4.3, 0.2, 5.5, 3.9, (0.86, 0.62, 0.68)), ('image', 1.0, 4.75, 2.0, 5.4), ('image', 3.1, 4.2, 4.2, 5.4)]),
    dict(nom='beige', u0=6.05, u1=10.7, haut=19.4, seg=1, elements=
         [('volets', 6.45, 13.9, 7.6, 15.85, BRUN), ('volets', 9.0, 13.9, 10.25, 15.85, BRUN),
          ('fenetre_volets', 6.35, 8.15, 7.7, 10.4, BRUN), ('volets', 9.0, 8.15, 10.25, 10.4, BRUN)]
         + bandes(6.05, 10.7, [18.6, 15.95, 13.55, 10.5, 7.95], 0.2, 0.1)
         + [('bande', 6.05, 5.8, 10.7, 6.3, None, 0.2), ('image', 6.3, 4.5, 7.4, 5.3), ('porte', 6.2, 0.2, 7.6, 3.8, (0.32, 0.33, 0.34)),
            ('rideau', 8.0, 0.2, 10.2, 3.8, BRUN_R), ('parabole', 7.0, 19.4)]),
    dict(nom='creme_bas', u0=10.7, u1=15.95, haut=22.6, seg=2, elements=
         [('fenetre_volets', 11.15, 17.6, 12.85, 19.2, BRUN), ('fenetre_volets', 13.35, 17.6, 15.1, 19.2, BRUN),
          ('fenetre_volets', 10.95, 13.15, 12.35, 15.1, BLANC), ('volets', 13.5, 13.2, 14.8, 15.1, BLANC),
          ('fenetre_volets', 10.9, 8.3, 13.0, 10.2, GRIS), ('fenetre_volets', 13.05, 8.3, 15.3, 10.2, GRIS)]
         + bandes(10.95, 15.3, [19.3, 15.2, 10.3]) + bandes(11.05, 15.2, [17.4, 12.95, 8.1], 0.13, 0.08)
         + [('bande', 10.8, 21.85, 15.5, 22.1, None, 0.15), ('bande', 10.7, 5.8, 15.95, 6.3, None, 0.2),
            ('panneau', 10.75, 0.0, 14.75, 5.8, (0.66, 0.72, 0.86)), ('image', 11.2, 0.2, 12.9, 3.9), ('porte', 13.5, 0.2, 14.8, 3.9, SOMBRE),
            ('image', 13.45, 4.55, 14.35, 5.4)]),
    dict(nom='creme_haut', u0=15.95, u1=20.95, haut=26.5, seg=3, elements=
         paire([(16.8, 17.9), (19.2, 20.3)], 22.0, 23.0, 'verre') + paire([(16.8, 17.9), (19.2, 20.3)], 17.8, 19.6, 'volets', GRIS)
         + paire([(16.6, 18.3), (19.0, 20.6)], 13.4, 15.2, 'fenetre_volets', BRUN) + paire([(16.6, 18.3), (19.0, 20.6)], 8.4, 10.4, 'fenetre_volets', BRUN)
         + appuis_linteaux([(16.8, 17.9), (19.2, 20.3)], 22.0, 23.0) + appuis_linteaux([(16.8, 17.9), (19.2, 20.3)], 17.8, 19.6)
         + appuis_linteaux([(16.6, 18.3), (19.0, 20.6)], 13.4, 15.2) + appuis_linteaux([(16.6, 18.3), (19.0, 20.6)], 8.4, 10.4)
         + [('bande', 15.95, 26.1, 20.95, 26.5, None, 0.15), ('bande', 15.95, 5.8, 20.95, 6.25, None, 0.2),
            ('porte', 16.3, 0.2, 17.4, 3.9, SOMBRE), ('image', 16.4, 4.6, 17.4, 5.5), ('rideau', 19.0, 0.2, 20.8, 3.8, (0.55, 0.5, 0.44))]),
    dict(nom='blanc_loggias', u0=20.95, u1=28.1, haut=22.8, seg=4, elements=
         [('loggia', 21.0, 7.2, 23.3, 10.0), ('loggia', 21.0, 12.0, 23.3, 14.6), ('loggia', 21.0, 16.15, 23.3, 18.6),
          ('fenetre_volets', 23.7, 7.6, 25.9, 9.6, GRIS), ('verre', 24.05, 12.1, 25.25, 13.9), ('verre', 24.05, 16.45, 25.4, 17.9),
          ('loggia', 26.1, 7.3, 28.0, 10.0), ('verre', 26.15, 12.05, 27.95, 14.6), ('verre', 26.15, 16.4, 27.95, 18.3),
          ('loggia', 21.05, 20.6, 28.0, 22.5)]
         + bandes(20.95, 28.1, [6.95, 11.8, 15.95, 20.3], 0.22, 0.25, GRIS)
         + [('clim', 22.1, 10.4), ('clim', 22.1, 14.8), ('clim', 22.1, 18.8), ('clim', 26.9, 14.8), ('clim', 26.9, 18.8),
            ('bande', 20.95, 5.8, 28.1, 6.3, None, 0.2), ('image', 21.3, 3.9, 28.0, 4.6), ('verre', 21.5, 0.2, 22.7, 3.8),
            ('rideau', 22.9, 0.2, 26.4, 3.8, (0.16, 0.17, 0.18)), ('verre', 26.6, 0.2, 27.9, 3.8)]),
    dict(nom='rose', u0=28.1, u1=35.2, haut=21.2, seg=5, elements=
         paire([(29.0, 29.9), (30.2, 31.1), (33.6, 34.5)], 16.9, 18.6, 'volets', BRUN) + [('fenetre_volets', 32.2, 16.9, 33.25, 18.6, BRUN)]
         + paire([(29.0, 29.9), (30.2, 31.1), (32.4, 33.3), (33.7, 34.6)], 13.0, 14.8, 'volets', BRUN)
         + paire([(29.0, 29.9), (30.15, 31.1), (32.2, 33.2), (33.6, 34.6)], 8.4, 10.2, 'volets', BRUN)
         + bandes(28.9, 31.35, [18.6, 14.85, 10.25]) + bandes(32.15, 34.75, [18.6, 14.85, 10.25]) + bandes(28.95, 31.3, [16.75, 12.85, 8.25], 0.13, 0.08)
         + bandes(32.15, 34.7, [16.75, 12.85, 8.25], 0.13, 0.08)
         + [('bande', 28.1, 5.8, 35.2, 6.3, None, 0.2), ('rideau', 28.4, 0.2, 31.4, 3.8, (0.45, 0.45, 0.45)), ('porte', 32.5, 0.2, 33.6, 3.8, BRUN),
            ('image', 29.2, 4.85, 30.6, 5.25), ('image', 32.3, 4.85, 33.4, 5.25)]
         + [('image', u, 20.35, u + 0.3, 20.7) for u in (29.25, 30.5, 31.7, 32.6, 33.6)]),
]
