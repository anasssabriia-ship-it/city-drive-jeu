"""Draw crisp, UV-projected kit graphics in model-space decal sheets."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"C:\dev\game\resultats_codex\personnage_reference_match_20261203")
OUT.mkdir(parents=True, exist_ok=True)
W = H = 1024
XMIN, XMAX = -.32, .32
ZMIN, ZMAX = .95, 1.65
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_IMPACT = r"C:\Windows\Fonts\impact.ttf"
WHITE = (244, 241, 229, 255)

def point(x, z):
    return ((x - XMIN) / (XMAX - XMIN) * (W - 1),
            (ZMAX - z) / (ZMAX - ZMIN) * (H - 1))

def center_text(draw, text, x, z, font, fill):
    px, py = point(x, z)
    box = draw.textbbox((0, 0), text, font=font, stroke_width=0)
    draw.text((px - (box[2] - box[0]) / 2, py - (box[3] - box[1]) / 2 - box[1]), text, font=font, fill=fill)

def star_points(cx, cy, radius, inner, count=5, angle=-90):
    import math
    result=[]
    for i in range(count*2):
        a=math.radians(angle+i*180/count)
        r=radius if i%2==0 else inner
        result.append((cx+math.cos(a)*r,cy+math.sin(a)*r))
    return result

front = Image.new("RGBA", (W, H), (0, 0, 0, 0))
fd = ImageDraw.Draw(front)
try: number_font = ImageFont.truetype(FONT_IMPACT, 220)
except OSError: number_font = ImageFont.truetype(FONT_BOLD, 200)
# Keep the existing front 2; projected replacements misalign with its raised UV glyph.
front.save(OUT/"decal_maillot_face.png")

back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(back)
center_text(bd,"MAROC",0,1.455,ImageFont.truetype(FONT_BOLD,78),WHITE)
try: back_number = ImageFont.truetype(FONT_IMPACT, 235)
except OSError: back_number = ImageFont.truetype(FONT_BOLD, 210)
center_text(bd,"2",0,1.298,ImageFont.truetype(FONT_IMPACT, 305),WHITE)
sx,sy=point(0,1.565)
scale = W/(XMAX-XMIN)
bd.polygon(star_points(sx,sy,.009*scale,.0038*scale),fill=(201,45,46,255))
back.save(OUT/"decal_maillot_dos.png")
# Clear-lens black frames projected onto the front face UVs.
glasses=Image.new("RGBA",(512,384),(0,0,0,0)); gd=ImageDraw.Draw(glasses)
def gp(x,z): return (int((x+.16)/.32*511),(1.78-z)/.30*383)
frame=(24,20,19,255); lens=(27,39,48,42)
for cx in (-.036,.036):
    a=gp(cx-.031,1.695); b=gp(cx+.031,1.655)
    gd.rounded_rectangle((a[0],a[1],b[0],b[1]),radius=11,fill=lens,outline=frame,width=5)
gd.line([gp(-.005,1.678),gp(.005,1.678)],fill=frame,width=5)
gd.line([gp(-.068,1.68),gp(-.060,1.682)],fill=frame,width=4)
gd.line([gp(.060,1.682),gp(.068,1.68)],fill=frame,width=4)
glasses.save(OUT/"decal_lunettes.png")
print("Decals ready:", OUT)
