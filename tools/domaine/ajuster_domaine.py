"""Ajuste une transformation colorimetrique qui rapproche le domaine de notre projet de
celui des references, puis la cuit dans une LUT 32x32x32 pour Unreal.

Trois corrections independantes, chacune melangee avec l'identite (force < 1) pour
eviter de plaquer une distribution mesuree sur du contenu different :

  1. Luminance  : rapprochement des quantiles de L* (niveau de noir, contraste, exposition).
  2. a* / b*    : moment matching (Reinhard) = balance des blancs + amplitude chromatique.
  3. Chroma     : rapport de la chroma moyenne par decile de luminance (reference / nous),
                  c'est ce qui retire l'aspect « trop sature » sans aplatir les visages.

Les trois etapes sont appliquees dans l'ordre, chacune sur le resultat de la precedente.
"""
import json
import os

import numpy as np
import cv2
from skimage.color import lab2rgb, rgb2lab

NB_PAS = 33

FORCE_L = 0.60       # droite de luminance (pente + decalage)
FORCE_TOE = 0.80     # releveur de noir (niveau de noir filmique)
FORCE_AB = 0.70      # moments a*, b*
FORCE_CHROMA = 0.75   # enveloppe de chroma teinte x luminance
FORCE_TEINTE = 0.70   # direction (a*, b*) moyenne par cellule teinte x luminance
# Plancher display de la LUT. Il se regle depuis le niveau de noir vise, pas a l'oeil :
# references L* p1 = 4,73 -> lineaire Y = 4,73/903,3 = 0,00524 (domaine lineaire de la base
# L*) -> encode sRGB = 12,92 x 0,00524 = 0,0677. Un plancher de 0,018 ne donnait que L* 1,3.
PLANCHER_NOIR = 0.068


def quantiles(x, nb=NB_PAS):
    q = np.quantile(x, (np.arange(nb) + 0.5) / nb)
    return np.maximum.accumulate(q)          # la courbe doit rester monotone


def envelope_chroma(L, quantile=0.50):
    """Chroma (percentile, defaut mediane) par case de luminance (L de 0 a 100, NB_PAS cases).

    On ne regle plus la chroma sur la moyenne : la moyenne est tiree vers le bas par la foule
    de pixels presque desatures (beton, ciel voille) et le ratio moyenne/moyenne ecrase la queue
    haute de chroma, celle que l'oeil lit comme « la couleur » de l'image.
    """
    l = np.clip(L[..., 0], 0, 99.99).reshape(-1)
    c = np.hypot(L[..., 1], L[..., 2]).reshape(-1)
    idx = (l / 100 * NB_PAS).astype(int).clip(0, NB_PAS - 1)
    cases = np.full(NB_PAS, np.nan)
    for i in range(NB_PAS):
        dans = idx == i
        if dans.sum() >= 50:
            cases[i] = np.quantile(c[dans], quantile)
    for i in range(1, NB_PAS):                # les cases vides heritent
        if np.isnan(cases[i]):
            cases[i] = cases[i - 1]
    for i in range(NB_PAS - 2, -1, -1):
        if np.isnan(cases[i]):
            cases[i] = cases[i + 1]
    return np.nan_to_num(cases, nan=1.0)


NB_TEINTE = 12          # cases de teinte (30 degres)
NB_LUM = 8              # cases de luminance


def teinte(L):
    """Teinte en degres (0 = rouge, 120 = vert, 240 = bleu), comme le cercle chromatique."""
    return (np.degrees(np.arctan2(L[..., 2], L[..., 1]))) % 360.0


def stats_cellules(L, minimum=250, qs=(0.50, 0.90)):
    """Distribution de chroma ET direction moyenne (a*, b*) par cellule teinte x luminance.

    Corriger seulement I'amplitude de chroma laisse la teintederapante : nos verts sont plus
    jaunes que ceux de la reference, et un gain radial ne peut pas tourner une teinte. On
    mesure donc aussi le vecteur moyen (a*, b*) de chaque cellule, source et cible.
    """
    l = np.clip(L[..., 0], 0, 99.99).reshape(-1)
    a = L[..., 1].reshape(-1)
    b = L[..., 2].reshape(-1)
    c = np.hypot(a, b)
    te = teinte(L).reshape(-1)
    ht = (te / (360.0 / NB_TEINTE)).astype(int) % NB_TEINTE
    hl = (l / (100.0 / NB_LUM)).astype(int).clip(0, NB_LUM - 1)
    idx = ht * NB_LUM + hl
    nb_cellules = NB_TEINTE * NB_LUM
    ordre = np.argsort(idx, kind='stable')
    bornes = np.searchsorted(np.sort(idx), np.arange(nb_cellules + 1))
    c_tri, a_tri, b_tri = c[ordre], a[ordre], b[ordre]
    med, p90, ma, mb = [], [], [], []
    for i in range(nb_cellules):
        d, f = bornes[i], bornes[i + 1]
        if f - d >= minimum:
            med.append(np.quantile(c_tri[d:f], qs[0]))
            p90.append(np.quantile(c_tri[d:f], qs[1]))
            ma.append(a_tri[d:f].mean())
            mb.append(b_tri[d:f].mean())
        else:
            med.append(np.nan); p90.append(np.nan); ma.append(np.nan); mb.append(np.nan)
    n = np.bincount(idx, minlength=nb_cellules)

    def completer(v, secours_par_defaut=0.0):
        """Cellules trop peu peuplees : mediane des cellules connues de la MEME bande de
        luminance, puis mediane globale en dernier recours."""
        v = np.array(v, dtype=np.float64)
        cases = np.arange(nb_cellules)
        for j in range(NB_LUM):
            dans = cases % NB_LUM == j
            si = dans & np.isnan(v)
            if si.any() and (dans & ~np.isnan(v)).any():
                v[si] = np.nanmedian(v[dans & ~np.isnan(v)])
        secours = float(np.nanmedian(v)) if np.isfinite(v).any() else secours_par_defaut
        return np.nan_to_num(v, nan=secours).reshape(NB_TEINTE, NB_LUM)

    med = np.maximum(completer(med, 0.5), 0.5)
    p90 = np.maximum(completer(p90, 5.0), med + 0.5)
    return (med, p90, completer(ma), completer(mb), n.reshape(NB_TEINTE, NB_LUM))


def envelope2d(L, minimum=150, quantile=0.75):
    """Chroma (p75) par (teinte x luminance), + nombre de pixels par case.

    Croiser teinte et luminance est indispensable : une enveloppe a une seule dimension ne
    distingue pas un vert de pelouse tres sature a L*=70 d'un enduit clair a la meme luminance,
    et toute la scene part dans la chroma de la reference (pelouse acide en plein jour).
    Le percentile (plutot que la moyenne) cible la queue haute, ce que l'oeil voit.
    """
    l = np.clip(L[..., 0], 0, 99.99).reshape(-1)
    c = np.hypot(L[..., 1], L[..., 2]).reshape(-1)
    te = teinte(L).reshape(-1)
    ht = (te / (360.0 / NB_TEINTE)).astype(int) % NB_TEINTE
    hl = (l / (100.0 / NB_LUM)).astype(int).clip(0, NB_LUM - 1)
    idx = ht * NB_LUM + hl
    n = np.bincount(idx, minlength=NB_TEINTE * NB_LUM).reshape(NB_TEINTE, NB_LUM)
    cases = np.full(NB_TEINTE * NB_LUM, np.nan)
    bornes = np.searchsorted(np.sort(idx), np.arange(NB_TEINTE * NB_LUM + 1))
    tri = np.argsort(idx, kind='stable')
    c_tri = c[tri]
    for i in range(NB_TEINTE * NB_LUM):
        d, f = bornes[i], bornes[i + 1]
        if f - d >= minimum:
            cases[i] = np.quantile(c_tri[d:f], quantile)
    cases = cases.reshape(NB_TEINTE, NB_LUM)
    # cases peu peuplees : percentile de toute la bande de luminance (1D)
    centres = (np.arange(NB_LUM) + 0.5) / NB_LUM * 100
    inter = np.array([np.quantile(c[hl == j], quantile) if (hl == j).sum() >= minimum else np.nan
                      for j in range(NB_LUM)])
    ok = ~np.isnan(inter)
    inter = (np.interp(centres, centres[ok], inter[ok]) if ok.sum() >= 2
             else np.full(NB_LUM, max(float(np.nanmedian(c)), 0.5)))
    cases = np.where(np.isnan(cases), inter[None, :], cases)
    # lissage 3x3 (le cercle des teintes est cyclique) pour eviter des sauts visibles
    lisse = cases.copy()
    for dt in (-1, 0, 1):
        for dl in (-1, 0, 1):
            if dt == 0 and dl == 0:
                continue
            lisse = lisse + np.roll(np.roll(cases, dt, axis=0), dl, axis=1) / 9.0
    return np.maximum(lisse, 0.5), n


class Transfert:
    """Transformation colorimetrique vers le domaine cible.

    1. Luminance : droite L' = k.L + b (k = ecart-type cible / notre ecart-type), ROBUSTE :
       une courbe de quantiles poollee sur tout un corpus depend de la composition du corpus
       (heures melees) et assombrissait systematiquement nos images claires.
    2. Releveur de noir : bonus exponentiel dans les basses lumieres pour retrouver le niveau
       de noir filmique des references (nos noirs sortent a 0, les leurs a ~4,7).
    3. a*, b* : moment matching.
    4. Chroma : gain mesure par (teinte x luminance), plafonne (corriger, pas agrementer).
    """

    def __init__(self, force_l=FORCE_L, force_ab=FORCE_AB, force_chroma=FORCE_CHROMA,
                 force_toe=FORCE_TOE, force_teinte=FORCE_TEINTE, plancher=PLANCHER_NOIR):
        self.fl, self.fab, self.fc, self.ft, self.fh = (force_l, force_ab, force_chroma,
                                                         force_toe, force_teinte)
        self.plancher = plancher
        self.k_l, self.b_l = 1.0, 0.0
        self.toe, self.toe_sigma, self.shoulder = 0.0, 12.0, 0.0
        self.mu_s = np.zeros(2)
        self.sd_s = np.ones(2)
        self.mu_t = np.zeros(2)
        self.sd_t = np.ones(2)
        self.lum = (np.arange(NB_LUM) + 0.5) / NB_LUM * 100
        ones = np.ones((NB_TEINTE, NB_LUM))
        zeros = np.zeros((NB_TEINTE, NB_LUM))
        self.cs_med, self.cs_p90 = ones.copy(), ones * 10
        self.ct_med, self.ct_p90 = ones.copy(), ones * 10
        self.cs_a, self.cs_b = zeros.copy(), zeros.copy()
        self.ct_a, self.ct_b = zeros.copy(), zeros.copy()

    def _courbe_l(self, l):
        """Droite + releveur de noir + epaule haute (les trois parametres ajustes ensemble)."""
        l2 = l + self.fl * ((self.k_l * l + self.b_l) - l)
        rel = self.toe * np.exp(-np.maximum(l2, 0.0) / self.toe_sigma)
        epa = self.shoulder * np.clip((np.maximum(l2, 0.0) - 70.0) / 25.0, 0.0, 1.0)
        return np.clip(l2 + self.ft * (rel + epa), 0.0, 100.0)

    def _lumiere_ab(self, nuage):
        """Etapes 1 et 2 (luminance puis moments a*/b*) : l'entree reelle de l'etape chroma."""
        L = nuage.copy()
        L[:, 0] = self._courbe_l(np.clip(L[:, 0], 0, 100))
        ab = L[:, 1:3]
        L[:, 1:3] = ab + self.fab * ((ab - self.mu_s) * (self.sd_t / self.sd_s) + self.mu_t - ab)
        return L

    def _stats(self, nuage):
        med, p90, ma, mb, _ = stats_cellules(nuage.reshape(-1, 1, 3))
        return med, p90, ma, mb

    def ajuster(self, nous, ref):
        l_n, l_r = nous[:, 0], ref[:, 0]
        self.k_l = float(np.clip(l_r.std() / max(l_n.std(), 1e-3), 0.6, 1.6))
        self.b_l = float(l_r.mean() - self.k_l * l_n.mean())
        base = self.k_l * l_n + self.b_l
        self.toe = float(np.clip(np.percentile(l_r, 1) - np.percentile(base, 1), 0.0, 12.0))
        self.shoulder = float(np.clip(np.percentile(l_r, 99.5) - np.percentile(base, 99.5),
                                      -15.0, 15.0))
        self.mu_s, self.sd_s = nous[:, 1:].mean(axis=0), nous[:, 1:].std(axis=0)
        self.mu_t, self.sd_t = ref[:, 1:].mean(axis=0), ref[:, 1:].std(axis=0)
        (self.cs_med, self.cs_p90, self.cs_a, self.cs_b) = self._stats(self._lumiere_ab(nous))
        (self.ct_med, self.ct_p90, self.ct_a, self.ct_b) = self._stats(ref)
        return self

    def ajuster_par_image(self, nuages, nuages_ref, reference, appariement_lumiere=True):
        """Ajustement image par image puis moyenne des parametres.

        Pooler toutes les images fausse tout : un corpus melant midi et crepusque etale les
        histogrammes, ce qui donne une chroma p95 sur-evaluee et une correction trop forte.
        `reference` = stats moyennes des frames cibles (calculees image par image aussi).

        appariement_lumiere : chaque capture est comparee aux seules frames cibles d'eclairage
        comparable (L* moyen le plus proche). Sans cela, on demande a nos vues de 16 h 30 de
        rejoindre des frames de plein midi, ce qui fait porter a la LUT un ecart de temperature
        de lumierte qui n'est pas de l'etalonnage mais de l'heure du jour.
        """
        stats_ref = [(float(n[:, 0].mean()), i) for i, n in enumerate(nuages_ref)]
        ps, bs, toes, epas, mus, sds = [], [], [], [], [], []
        src_cell, dst_cell = [], []
        for n in nuages:
            l_n = n[:, 0]
            if appariement_lumiere and len(stats_ref) >= 5:
                k_proches = min(max(3, len(stats_ref) // 8), 24)
                proches = sorted(stats_ref, key=lambda t: abs(t[0] - l_n.mean()))[:k_proches]
                subset = [nuages_ref[i] for _, i in proches]
                s_r = np.array([x[:, 0].std() for x in subset])
                l_r = np.array([x[:, 0].mean() for x in subset])
                p_r = np.array([np.percentile(x[:, 0], 1) for x in subset])
                q_r = np.array([np.percentile(x[:, 0], 99.5) for x in subset])
                ref_sel = np.vstack(subset)
            else:
                s_r = np.array([x[:, 0].std() for x in nuages_ref])
                l_r = np.array([x[:, 0].mean() for x in nuages_ref])
                p_r = np.array([np.percentile(x[:, 0], 1) for x in nuages_ref])
                q_r = np.array([np.percentile(x[:, 0], 99.5) for x in nuages_ref])
                ref_sel = np.vstack(nuages_ref)
            k = float(np.clip(s_r.mean() / max(l_n.std(), 1e-3), 0.6, 1.6))
            b = float(l_r.mean() - k * l_n.mean())
            base = k * l_n + b
            ps.append(k)
            bs.append(b)
            toes.append(float(np.clip(p_r.mean() - np.percentile(base, 1), 0.0, 12.0)))
            epas.append(float(np.clip(q_r.mean() - np.percentile(base, 99.5), -15.0, 15.0)))
            mus.append(n[:, 1:].mean(axis=0))
            sds.append(n[:, 1:].std(axis=0))
            src_cell.append(ref_sel)
            dst_cell.append(ref_sel)
        # deuxieme passe : cellules de chroma avec la cible appariee de chaque image
        self.k_l = float(np.mean(ps))
        self.b_l = float(np.mean(bs))
        self.toe = float(np.mean(toes))
        self.shoulder = float(np.mean(epas))
        self.mu_s = np.mean(mus, axis=0)
        self.sd_s = np.mean(sds, axis=0)
        self.mu_t = np.array([reference['a_moy'], reference['b_moy']])
        self.sd_t = np.array([reference['a_ecart'], reference['b_ecart']])
        # Les cellules teinte x luminance sont mesurees sur le POOL (assez de pixels par case) ;
        # seules les lois de luminance et les moments a*b* sont estimees image par image.
        intermediaire = np.vstack([self._lumiere_ab(n) for n in nuages])
        self.cs_med, self.cs_p90, self.cs_a, self.cs_b = self._stats(intermediaire)
        self.ct_med, self.ct_p90, self.ct_a, self.ct_b = self._stats(np.vstack(nuages_ref))
        return self

    def _cases(self, l, teinte_deg):
        ft = (teinte_deg / (360.0 / NB_TEINTE)) % NB_TEINTE
        fl = np.clip(l / (100.0 / NB_LUM), 0, NB_LUM - 1e-3)
        return np.floor(ft).astype(int), np.floor(fl).astype(int), ft % 1, fl % 1

    def appliquer_lab(self, L):
        out = L.astype(np.float64, copy=True)
        l = np.clip(out[..., 0], 0, 100)
        out[..., 0] = self._courbe_l(l)
        ab = out[..., 1:3]
        cible = (ab - self.mu_s) * (self.sd_t / self.sd_s) + self.mu_t
        out[..., 1:3] = ab + self.fab * (cible - ab)
        te = (np.degrees(np.arctan2(out[..., 2], out[..., 1]))) % 360.0
        i_t, i_l, w_t, w_l = self._cases(out[..., 0], te)
        t0, t1 = i_t, (i_t + 1) % NB_TEINTE
        l0, l1 = i_l, np.clip(i_l + 1, 0, NB_LUM - 1)

        def bilab(table):
            a = table[t0, l0] * (1 - w_t) + table[t1, l0] * w_t
            b = table[t0, l1] * (1 - w_t) + table[t1, l1] * w_t
            return a * (1 - w_l) + b * w_l

        # 3a. direction : ramener le vecteur moyen (a*, b*) de chaque cellule vers celui de
        #     la reference. Sans ca, un vert trop JAUNE reste trop jaune quelle que soit
        #     l'amplitude appliquee ensuite (mesure : b* bloque a ~3 contre 1,1 vise).
        # ATTENTION : les cellules teinte x luminance doivent etre mesurees sur le POOL des
        # images. Par image, presque aucune case n'atteint le seuil de 250 pixels et tombe sur
        # la mediane de sa bande de luminance — qui est CHAUDE chez les references (ombres
        # orangees) : appliquee a toutes les teintes sombres, y compris nos bleus, elle faisait
        # monter b* au lieu de le baisser (4,3 -> 6,5 mesure).
        decalage = np.stack([bilab(self.ct_a) - bilab(self.cs_a),
                             bilab(self.ct_b) - bilab(self.cs_b)], axis=-1)
        decalage = np.clip(decalage, -8.0, 8.0)
        pres = np.clip(bilab(self.cs_p90) / 12.0, 0.0, 1.0)      # rien sur les pixels gris
        out[..., 1:3] += (self.fh * decalage * pres[..., None])

        c = np.hypot(out[..., 1], out[..., 2])
        sm, sp = bilab(self.cs_med), bilab(self.cs_p90)
        tm, tp = bilab(self.ct_med), bilab(self.ct_p90)
        sp = np.maximum(sp, sm + 0.5)
        tp = np.maximum(tp, tm + 0.5)
        # application monotone par morceaux : 0 -> mediane -> p90 -> queue
        k1 = np.clip(tm / np.maximum(sm, 0.5), 0.25, 2.0)
        k2 = np.clip((tp - tm) / (sp - sm), 0.25, 2.0)
        k3 = np.clip(tp / np.maximum(sp, 0.5), 0.25, 1.6)
        neuve = np.where(c <= sm, c * k1,
                         np.where(c <= sp, tm + (c - sm) * k2, tp + (c - sp) * k3))
        neuve = np.clip(neuve, 0.0, 120.0)
        with np.errstate(divide='ignore', invalid='ignore'):
            gain = neuve / np.maximum(c, 1e-4)
        gain = np.where(c > 1e-3, 1.0 + self.fc * (gain - 1.0), 1.0)
        out[..., 1] *= gain
        out[..., 2] *= gain
        out[..., 0] = np.clip(out[..., 0], 0, 100)
        return out

    def appliquer_srgb(self, rgb01):
        out = np.clip(lab2rgb(self.appliquer_lab(rgb2lab(rgb01))), 0, 1)
        # plancher display : garantit que meme les pixels le plus ecremes (L* = 0) remontent au
        # niveau de noir des references (L* ~ 4,6). Sans lui, le 1er percentile mesure reste a
        # 0,6 alors que la cible est 4,7 — et la LUT ne peut rien pour les pixels deja a zero.
        if self.plancher > 0:
            out = self.plancher + (1.0 - self.plancher) * out
        return np.clip(out, 0, 1)

    def vers_json(self):
        return {'force_l': self.fl, 'force_ab': self.fab, 'force_chroma': self.fc,
                'force_toe': self.ft, 'force_teinte': self.fh,
                'pente_l': self.k_l, 'decalage_l': self.b_l,
                'releveur_noir': self.toe, 'sigma_noir': self.toe_sigma,
                'epaule_haute': self.shoulder,
                'mu_ab_source': self.mu_s.tolist(), 'sd_ab_source': self.sd_s.tolist(),
                'mu_ab_cible': self.mu_t.tolist(), 'sd_ab_cible': self.sd_t.tolist(),
                'chroma_source_mediane': self.cs_med.tolist(),
                'chroma_source_p90': self.cs_p90.tolist(),
                'chroma_cible_mediane': self.ct_med.tolist(),
                'chroma_cible_p90': self.ct_p90.tolist(),
                'direction_source_ab': [self.cs_a.tolist(), self.cs_b.tolist()],
                'direction_cible_ab': [self.ct_a.tolist(), self.ct_b.tolist()],
                'grille': {'teintes': NB_TEINTE, 'luminances': NB_LUM}}


def cuire_lut(tr, chemin):
    """Cuit la transformation en strip 32x1024 au format attendu par Unreal.

    Grille interne : cas [i, j, k] = (rouge = i, vert = j, bleu = k).
    Strip : ligne = index du vert, colonne = index du rouge, tranches de bleu cote a cote.
    """
    N = 32
    x = (np.arange(N) + 0.5) / N
    r3, g3, b3 = np.meshgrid(x, x, x, indexing='ij')
    rgb = np.stack([r3, g3, b3], axis=-1)
    out = tr.appliquer_srgb(rgb)
    lut = np.zeros((N, N * N, 3), dtype=np.uint8)
    for zi in range(N):
        bloc = out[:, :, zi]                              # [rouge, vert, 3]
        lut[:, zi * N:(zi + 1) * N, :] = np.clip(
            np.transpose(bloc, (1, 0, 2)) * 255 + 0.5, 0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    cv2.imwrite(chemin, cv2.cvtColor(lut, cv2.COLOR_RGB2BGR))
    return chemin


def test_orientation():
    """Une transformation identite doit restituer la rampe neutre attendue par Unreal."""
    import tempfile
    tr = Transfert(0, 0, 0)

    def identite(v):
        return v
    tr.appliquer_srgb = identite
    p = os.path.join(tempfile.gettempdir(), 'lut_test.png')
    cuire_lut(tr, p)
    lue = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
    N = 32
    e = 0.0
    for zi in (0, 7, 15, 24, 31):
        for y in (0, 8, 17, 31):
            for xi in (0, 9, 21, 31):
                cru = lue[y, zi * N + xi] / 255.0
                attendu = np.array([(xi + 0.5) / N, (y + 0.5) / N, (zi + 0.5) / N])
                e = max(e, float(np.abs(cru - attendu).max()))
    os.remove(p)
    return e
