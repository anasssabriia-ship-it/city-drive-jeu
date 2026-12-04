"""Planches avant / après de l'affinage (2026-12-02) : une par modèle (façade, trois-quarts, rez-de-chaussée, toit).
    python tools/zone24_affine/planches.py <dossier comparaisons>"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; data = json.load(open(r'C:\dev\game\comparaisons\quartier_populaire_20261130\data.json'))['modules']
try: F = ImageFont.truetype('arial.ttf', 22); G = ImageFont.truetype('arial.ttf', 30)
except Exception: F = G = ImageFont.load_default()
def vue(dossier, cle, v, w, h):
    p = os.path.join(D, dossier, '%s_%s.png' % (cle, v))
    if not os.path.exists(p): return Image.new('RGB', (w, h), (230, 230, 230))
    im = Image.open(p).convert('RGB'); im.thumbnail((w, h)); c = Image.new('RGB', (w, h), (235, 237, 240)); c.paste(im, ((w - im.size[0]) // 2, (h - im.size[1]) // 2)); return c
for m in data:
    cle = m['cle']
    if not os.path.exists(os.path.join(D, 'apres', cle + '_f.png')): continue
    W = 760; rangs = [('f', 860), ('r', 560), ('rdc', 320), ('toit', 520)]
    H = 70 + sum(h + 40 for _, h in rangs); P = Image.new('RGB', (2 * W + 30, H), 'white'); d = ImageDraw.Draw(P)
    d.text((14, 16), '%s  %s  (%d poses)' % (m['num'], cle, m['poses']), fill=(20, 20, 20), font=G)
    y = 70
    for v, h in rangs:
        d.text((10, y), 'AVANT — ' + {'f': 'façade', 'r': 'trois-quarts', 'rdc': 'rez-de-chaussée', 'toit': 'toit'}[v], fill=(150, 30, 30), font=F)
        d.text((W + 30, y), 'APRÈS', fill=(20, 110, 40), font=F)
        P.paste(vue('avant', cle, v, W, h), (0, y + 30)); P.paste(vue('apres', cle, v, W, h), (W + 30, y + 30)); y += h + 40
    P.save(os.path.join(D, 'planche_%s_%s.jpg' % (m['num'], cle)), quality=86); print('planche', m['num'], cle)
