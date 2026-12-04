"""The Collège Ibno Hazm's signs (and the Observatoire's board beside it) (tools/build_ibno_hazm.py), drawn with the
school's name in Arabic and French (the picture's boards, too small to cut
out): a blue-rimmed white board over the gate, a second one beside it.

    python3 tools/ibno_hazm_signs.py <out dir>
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
AR = '/usr/share/fonts/truetype/kacst/KacstNaskh.ttf'
FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
BLUE, NAVY, WHITE = (24, 92, 170), (20, 40, 110), (244, 244, 240)


def board(path, w, h, lines):
    im = Image.new('RGB', (w, h), WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), outline=BLUE, width=max(6, h // 25))
    y = h * 0.08
    for text, font, size, color in lines:
        f = ImageFont.truetype(font, size, layout_engine=ImageFont.Layout.RAQM)
        kw = {'direction': 'rtl', 'language': 'ar'} if font == AR else {}
        bb = d.textbbox((0, 0), text, font=f, **kw)
        d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), text, font=f, fill=color, **kw)
        y += (bb[3] - bb[1]) + h * 0.07
    # a little weathering: rust streaks from the top corners
    for x in (int(w * 0.03), int(w * 0.97)):
        for k in range(h // 3):
            im.putpixel((x, k), (150, 110, 80))
    im.save(path, quality=92)


board(os.path.join(out, 'board_gate.jpg'), 1024, 360, [
    ('المملكة المغربية   وزارة التربية الوطنية', AR, 40, NAVY),
    ('الثانوية الإعدادية ابن حزم', AR, 78, BLUE),
    ('Collège Ibno Hazm', FR, 62, NAVY)])
board(os.path.join(out, 'board_side.jpg'), 640, 300, [
    ('إعدادية ابن حزم', AR, 64, BLUE),
    ('Collège Ibno Hazm', FR, 44, NAVY),
    ('Casablanca   El Hank', FR, 30, NAVY)])
board(os.path.join(out, 'board_observatoire.jpg'), 1024, 300, [
    ('المرصد الجهوي', AR, 84, BLUE),
    ('OBSERVATOIRE', FR, 96, NAVY)])
print('signs written', out)
