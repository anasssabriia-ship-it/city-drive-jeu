"""Agrandit une image x4 avec Real-ESRGAN x4plus (poids : ~/tools/realesrgan/RealESRGAN_x4plus.pth).
    python3 tools/upscale_x4.py in.png out.png
Architecture RRDBNet réécrite ici (identique à basicsr) ; traitement par tuiles de 256 px avec marge (VRAM 6 Go)."""
import sys, os
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image

class RDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__()
        s.conv1 = nn.Conv2d(nf, gc, 3, 1, 1); s.conv2 = nn.Conv2d(nf + gc, gc, 3, 1, 1)
        s.conv3 = nn.Conv2d(nf + 2 * gc, gc, 3, 1, 1); s.conv4 = nn.Conv2d(nf + 3 * gc, gc, 3, 1, 1)
        s.conv5 = nn.Conv2d(nf + 4 * gc, nf, 3, 1, 1); s.lrelu = nn.LeakyReLU(0.2, True)
    def forward(s, x):
        x1 = s.lrelu(s.conv1(x)); x2 = s.lrelu(s.conv2(torch.cat((x, x1), 1)))
        x3 = s.lrelu(s.conv3(torch.cat((x, x1, x2), 1))); x4 = s.lrelu(s.conv4(torch.cat((x, x1, x2, x3), 1)))
        return s.conv5(torch.cat((x, x1, x2, x3, x4), 1)) * 0.2 + x

class RRDB(nn.Module):
    def __init__(s, nf=64, gc=32):
        super().__init__(); s.rdb1 = RDB(nf, gc); s.rdb2 = RDB(nf, gc); s.rdb3 = RDB(nf, gc)
    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * 0.2 + x

class RRDBNet(nn.Module):
    def __init__(s, nf=64, nb=23, gc=32):
        super().__init__()
        s.conv_first = nn.Conv2d(3, nf, 3, 1, 1); s.body = nn.Sequential(*[RRDB(nf, gc) for _ in range(nb)])
        s.conv_body = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_up1 = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_up2 = nn.Conv2d(nf, nf, 3, 1, 1); s.conv_hr = nn.Conv2d(nf, nf, 3, 1, 1)
        s.conv_last = nn.Conv2d(nf, 3, 3, 1, 1); s.lrelu = nn.LeakyReLU(0.2, True)
    def forward(s, x):
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        f = s.lrelu(s.conv_up1(F.interpolate(f, scale_factor=2, mode='nearest')))
        f = s.lrelu(s.conv_up2(F.interpolate(f, scale_factor=2, mode='nearest')))
        return s.conv_last(s.lrelu(s.conv_hr(f)))

def main(src, dst, tile=256, pad=16):
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    net = RRDBNet()
    sd = torch.load(next(p for p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), 'poids', 'RealESRGAN_x4plus.pth'), os.path.expanduser('~/tools/realesrgan/RealESRGAN_x4plus.pth')) if os.path.exists(p)), map_location='cpu', weights_only=True)
    net.load_state_dict(sd.get('params_ema', sd.get('params', sd)), strict=True)
    net = net.to(dev).eval().half() if dev == 'cuda' else net.eval()
    img = np.asarray(Image.open(src).convert('RGB'), np.float32) / 255
    H, W, _ = img.shape; out = np.zeros((H * 4, W * 4, 3), np.float32)
    with torch.no_grad():
        for y in range(0, H, tile):
            for x in range(0, W, tile):
                y0, x0 = max(y - pad, 0), max(x - pad, 0); y1, x1 = min(y + tile + pad, H), min(x + tile + pad, W)
                t = torch.from_numpy(img[y0:y1, x0:x1].transpose(2, 0, 1)[None]).to(dev)
                t = t.half() if dev == 'cuda' else t
                r = net(t)[0].float().clamp(0, 1).cpu().numpy().transpose(1, 2, 0)
                ty, tx = (y - y0) * 4, (x - x0) * 4; h, w = (min(y + tile, H) - y) * 4, (min(x + tile, W) - x) * 4
                out[y * 4:y * 4 + h, x * 4:x * 4 + w] = r[ty:ty + h, tx:tx + w]
    Image.fromarray((out * 255 + .5).astype(np.uint8)).save(dst)
    print('written', dst, out.shape[1], 'x', out.shape[0])

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
