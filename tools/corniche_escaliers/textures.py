"""Béton vieilli de la jardinière des escaliers (planche) -> assets/corniche_escaliers/tex_beton_vieilli.jpg
    python tools/corniche_escaliers/textures.py"""
import numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'assets/corniche_escaliers'; OUT.mkdir(exist_ok=True)
TXE = ROOT / 'assets/models_touche_claude/escalier_cloture_paysager/textures'
def tex_vieilli():
    """Béton de la jardinière (planche) : le béton clair de l'escalier, salissures montant du pied, coulures sous le chaperon."""
    from PIL import Image, ImageFilter
    W_, H_ = 1024, 512; rg = np.random.default_rng(3)
    b = np.array(Image.open(TXE / 'beton.jpg').convert('RGB').resize((W_, H_)), np.float32)
    def br(n, fl): return np.array(Image.fromarray((rg.random((H_ // n, W_ // n)) * 255).astype(np.uint8)).resize((W_, H_), Image.BICUBIC).filter(ImageFilter.GaussianBlur(fl)), np.float32) / 255
    h = (H_ - np.arange(H_, dtype=np.float32))[:, None] / H_ * 2.0      # 2 m de haut
    pied = np.clip(1 - h / (.35 + .3 * br(32, 6)), 0, 1) ** 1.4
    coul = np.clip(1 - (2.0 - h) / 1.2, 0, 1) * np.clip(br(2, 1)[:1].repeat(H_, 0) * 1.6 - .6, 0, 1)
    tache = np.clip((br(48, 10) - .7) * 4, 0, 1) * .18
    k = 1 - .45 * pied - .3 * coul - tache
    img = b * k[..., None] + np.array([70, 66, 52], np.float32) * (1 - k[..., None]) * .6
    f = OUT / 'tex_beton_vieilli.jpg'; Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(f, quality=90); return f



print(tex_vieilli())
