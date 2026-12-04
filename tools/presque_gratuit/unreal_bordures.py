# Trottoirs et bordures d'après la photo de l'utilisateur (resultats_codex/2048.webp, 2026-11-23) — commandlet :
#  - M_Trottoir_Briques (parent du matériau des trottoirs des tuiles M_8i8j9i) : dalles de pierre grise mouchetée 40 x 40 cm
#    (T_Dalles / T_Dalles_N, coordonnées du monde, 2 m par répétition) ;
#  - M_Bordure (parent du matériau des bordures des tuiles M_ihuu3v) : bordure peinte en jaune, peinture usée qui laisse voir
#    le béton, crasse ; par cases de 120 m tirées au hasard (1 sur 5) bandes rouges et blanches d'1 m.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/presque_gratuit/unreal_bordures.py
import unreal
from pathlib import Path
import importlib.util as iu
s = iu.spec_from_file_location('pg', r'C:\dev\game\tools\presque_gratuit\unreal_outils.py'); pg = iu.module_from_spec(s); s.loader.exec_module(pg)
E, lib, X, C, op, un, uv_monde, materiau, fin, texture, log = pg.E, pg.lib, pg.X, pg.C, pg.op, pg.un, pg.uv_monde, pg.materiau, pg.fin, pg.texture, pg.log
TD = texture('T_Dalles'); TDN = texture('T_Dalles_N', normale=True); TBo = texture('T_Bordure', donnees=True)
# --- dalles
m = materiau('M_Trottoir_Briques')
uv, rg = uv_monde(m, 2.0, -1200, 0)
t = X(m, unreal.MaterialExpressionTextureSample, -800, 0, texture=TD); E.connect_material_expressions(uv, '', t, 'UVs')
tn = X(m, unreal.MaterialExpressionTextureSample, -800, 300, texture=TDN, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); E.connect_material_expressions(uv, '', tn, 'UVs')
E.connect_material_property(t, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR); E.connect_material_property(tn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
E.connect_material_property(C(m, 0.82, -400, 200), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)
# --- bordure
# --- bordure (2026-11-23, « ajoute les briques sur les bords du trottoir ») : la vraie pierre de bordure des tuiles
# (curb_grey.jpg, UV0 de la bordure : 3 pierres par répétition, joints en creux) sous une peinture usée ; les bandes
# rouges / blanches suivent les pierres (une sur deux)
for src, nom in ((r'C:\dev\game\assets\textures\sidewalk\curb_grey.jpg', 'T_Bordure_Pierre'), (r'C:\dev\game\assets\textures\sidewalk\curb_grey_n.jpg', 'T_Bordure_Pierre_N')):
    t_ = unreal.AssetImportTask(); t_.filename = src; t_.destination_path = pg.D; t_.destination_name = nom; t_.replace_existing = True; t_.automated = True; t_.save = True
    pg.tools.import_asset_tasks([t_])
TP = unreal.load_asset(pg.D + '/T_Bordure_Pierre'); TPN = unreal.load_asset(pg.D + '/T_Bordure_Pierre_N')
TPN.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); TPN.set_editor_property('srgb', False); lib.save_loaded_asset(TPN, False)
m = materiau('M_Bordure')
tc = X(m, unreal.MaterialExpressionTextureCoordinate, -1900, -300)
pierre = X(m, unreal.MaterialExpressionTextureSample, -1500, -400, texture=TP); E.connect_material_expressions(tc, '', pierre, 'UVs')
pn = X(m, unreal.MaterialExpressionTextureSample, -1500, 700, texture=TPN, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); E.connect_material_expressions(tc, '', pn, 'UVs')
uvp = op(m, unreal.MaterialExpressionMultiply, tc, X(m, unreal.MaterialExpressionConstant2Vector, -1800, -150, r=3.0, g=1.0), -1650, -200)
tb = X(m, unreal.MaterialExpressionTextureSample, -1400, 0, texture=TBo, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS); E.connect_material_expressions(uvp, '', tb, 'UVs')
uv, rg = uv_monde(m, 1.0, -1900, 300)
cell = un(m, unreal.MaterialExpressionFloor, op(m, unreal.MaterialExpressionDivide, rg, C(m, 12000.0, -1600, 400), -1500, 360), -1350, 360)
k2 = X(m, unreal.MaterialExpressionConstant2Vector, -1350, 440, r=12.9898, g=78.233)
sn = X(m, unreal.MaterialExpressionSine, -1050, 360, period=6.2831853); E.connect_material_expressions(op(m, unreal.MaterialExpressionDotProduct, cell, k2, -1200, 360), '', sn, '')
hs = un(m, unreal.MaterialExpressionFrac, op(m, unreal.MaterialExpressionMultiply, sn, C(m, 43758.5453, -1050, 440), -900, 360), -780, 360)
zone = un(m, unreal.MaterialExpressionSaturate, op(m, unreal.MaterialExpressionMultiply, op(m, unreal.MaterialExpressionSubtract, hs, C(m, 1.5, -780, 440), -650, 360), C(m, 200.0, -650, 440), -520, 360), -400, 360)
# pierre une sur deux : floor(u * 3 - 0,018) pair / impair
u = X(m, unreal.MaterialExpressionComponentMask, -1700, 560, r=True, g=False, b=False, a=False); E.connect_material_expressions(tc, '', u, '')
ip = un(m, unreal.MaterialExpressionFloor, op(m, unreal.MaterialExpressionSubtract, op(m, unreal.MaterialExpressionMultiply, u, C(m, 3.0, -1600, 620), -1500, 560), C(m, 0.018, -1500, 640), -1400, 560), -1300, 560)
par = un(m, unreal.MaterialExpressionAbs, op(m, unreal.MaterialExpressionFmod, ip, C(m, 2.0, -1200, 640), -1150, 560), -1050, 560)
jaune = C(m, (0.654, 0.295, 0.002), -800, -250); rouge = C(m, (0.50, 0.025, 0.02), -800, -170); blanc = C(m, (0.80, 0.80, 0.77), -800, -90)   # (jaune du modèle route_avenue_lite.glb)
rb = X(m, unreal.MaterialExpressionLinearInterpolate, -600, -150); E.connect_material_expressions(blanc, '', rb, 'A'); E.connect_material_expressions(rouge, '', rb, 'B'); E.connect_material_expressions(par, '', rb, 'Alpha')
peint = X(m, unreal.MaterialExpressionLinearInterpolate, -450, -200); E.connect_material_expressions(jaune, '', peint, 'A'); E.connect_material_expressions(rb, '', peint, 'B'); E.connect_material_expressions(zone, '', peint, 'Alpha')
# relief de la pierre (joints en creux) gardé sous la peinture : luminance de la pierre / 0,45
relief = un(m, unreal.MaterialExpressionSaturate, op(m, unreal.MaterialExpressionDivide, pierre, C(m, 0.30, -1300, -300), -1200, -350, pa='R'), -1100, -350)   # (joints discrets)
peint_r = op(m, unreal.MaterialExpressionMultiply, peint, relief, -350, -250)
cl = X(m, unreal.MaterialExpressionLinearInterpolate, -250, -150); beton_c = op(m, unreal.MaterialExpressionMultiply, pierre, C(m, 1.3, -500, -100), -380, -100, pa='RGB')   # (béton plus clair, comme la photo)
E.connect_material_expressions(beton_c, '', cl, 'A'); E.connect_material_expressions(peint_r, '', cl, 'B'); E.connect_material_expressions(tb, 'R', cl, 'Alpha')
sale = op(m, unreal.MaterialExpressionSubtract, C(m, 1.0, -450, 80), op(m, unreal.MaterialExpressionMultiply, tb, C(m, 0.35, -500, 140), -400, 120, pa='G'), -300, 80)
bc = op(m, unreal.MaterialExpressionMultiply, cl, sale, -100, -60)
# (2026-11-23, « aux bordures il y a des briques », modèle route_avenue_lite.glb) blocs de 60 cm (u : 1 = 3 m -> 5 blocs),
# joints sombres de ~1,5 cm, teinte un peu différente par bloc
ub = op(m, unreal.MaterialExpressionMultiply, u, C(m, 5.0, -700, 760), -600, 720)
fb = un(m, unreal.MaterialExpressionFrac, ub, -500, 720)
dj = op(m, unreal.MaterialExpressionMin, fb, un(m, unreal.MaterialExpressionOneMinus, fb, -450, 800), -380, 740)
joint = un(m, unreal.MaterialExpressionSaturate, op(m, unreal.MaterialExpressionMultiply, op(m, unreal.MaterialExpressionSubtract, dj, C(m, 0.012, -350, 820), -300, 760), C(m, 40.0, -300, 840), -240, 760), -180, 760)
ib = un(m, unreal.MaterialExpressionFloor, ub, -500, 900)
sb = X(m, unreal.MaterialExpressionSine, -420, 900, period=6.2831853); E.connect_material_expressions(op(m, unreal.MaterialExpressionMultiply, ib, C(m, 12.9898, -460, 960), -440, 900), '', sb, '')
vb = op(m, unreal.MaterialExpressionAdd, op(m, unreal.MaterialExpressionMultiply, un(m, unreal.MaterialExpressionFrac, op(m, unreal.MaterialExpressionMultiply, sb, C(m, 43758.5, -380, 960), -340, 900), -300, 900), C(m, 0.25, -260, 960), -240, 900), C(m, 0.85, -240, 980), -180, 900)
bloc = op(m, unreal.MaterialExpressionMultiply, bc, vb, -60, 300)
bcj = X(m, unreal.MaterialExpressionLinearInterpolate, 40, 300); E.connect_material_expressions(C(m, (0.02, 0.02, 0.02), -60, 420), '', bcj, 'A'); E.connect_material_expressions(bloc, '', bcj, 'B'); E.connect_material_expressions(joint, '', bcj, 'Alpha')
E.connect_material_property(bcj, '', unreal.MaterialProperty.MP_BASE_COLOR); E.connect_material_property(pn, 'RGB', unreal.MaterialProperty.MP_NORMAL)
E.connect_material_property(C(m, 0.8, -60, 150), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m)
mb = unreal.load_asset('/Game/Casa/Materiaux/M_ihuu3v'); log('M_ihuu3v', mb.get_class().get_name() if mb else None)
if isinstance(mb, unreal.MaterialInstanceConstant):
    mb.set_editor_property('parent', m); lib.save_loaded_asset(mb, False); log('M_ihuu3v -> parent M_Bordure')
Path(r'C:\dev\game\tools\presque_gratuit\unreal_bordures.txt').write_text('\n'.join(pg.out), encoding='utf8')
