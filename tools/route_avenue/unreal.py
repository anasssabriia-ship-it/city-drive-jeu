# Routes, trottoirs et bordures d'après le modèle route_avenue_lite.glb (2026-11-23) — commandlet :
#  - M_Route_Avenue (asphalte sombre usé du modèle, 3 m et 8,3 m mélangés) : parent de M_102865n (chaussées des tuiles) ;
#  - M_Trottoir_Avenue (béton gris du modèle, 0,75 m et 2,9 m mélangés) : parent de M_8i8j9i (trottoirs ET sol des tuiles) ;
#  - M_Bordure : jaune seul (jaune du modèle), plus de rouge / blanc (unreal_bordures.py, ZONE_RB = False).
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/route_avenue/unreal.py
import unreal
from pathlib import Path
import importlib.util as iu
s = iu.spec_from_file_location('pg', r'C:\dev\game\tools\presque_gratuit\unreal_outils.py'); pg = iu.module_from_spec(s); s.loader.exec_module(pg)
E, lib, X, C, op, un, uv_monde, materiau, fin, log = pg.E, pg.lib, pg.X, pg.C, pg.op, pg.un, pg.uv_monde, pg.materiau, pg.fin, pg.log
T = Path(r'C:\dev\game\tools\route_avenue\textures')
def tex(nom, normale=False):
    t = unreal.AssetImportTask(); t.filename = str(T / (nom + '.png')); t.destination_path = pg.D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; pg.tools.import_asset_tasks([t]); x = unreal.load_asset(pg.D + '/' + nom)
    if normale: x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); x.set_editor_property('srgb', False); lib.save_loaded_asset(x, False)
    return x
def sol(nom, tc, tn, m1, m2, rough, clair=1.0):
    m = materiau(nom)
    uv1, rg = uv_monde(m, m1, -1600, 0)
    uv2 = op(m, unreal.MaterialExpressionDivide, rg, C(m, m2 * 100.0, -1300, 200), -1150, 200)
    a = X(m, unreal.MaterialExpressionTextureSample, -900, 0, texture=tc); E.connect_material_expressions(uv1, '', a, 'UVs')
    b = X(m, unreal.MaterialExpressionTextureSample, -900, 250, texture=tc); E.connect_material_expressions(uv2, '', b, 'UVs')
    n = X(m, unreal.MaterialExpressionTextureSample, -900, 500, texture=tn, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL); E.connect_material_expressions(uv1, '', n, 'UVs')
    l = X(m, unreal.MaterialExpressionLinearInterpolate, -600, 100); E.connect_material_expressions(a, 'RGB', l, 'A'); E.connect_material_expressions(b, 'RGB', l, 'B'); E.connect_material_expressions(C(m, 0.45, -700, 300), '', l, 'Alpha')
    lc = op(m, unreal.MaterialExpressionMultiply, l, C(m, clair, -500, 250), -400, 100)   # (2026-11-23 : asphalte moins sombre)
    E.connect_material_property(lc, '', unreal.MaterialProperty.MP_BASE_COLOR); E.connect_material_property(n, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    E.connect_material_property(C(m, rough, -400, 300), '', unreal.MaterialProperty.MP_ROUGHNESS); fin(m); return m
ma = sol('M_Route_Avenue', tex('T_Avenue_Asphalte'), tex('T_Avenue_Asphalte_N', True), 3.0, 8.3, 0.9, clair=1.45)
mt = sol('M_Trottoir_Avenue', tex('T_Avenue_Trottoir'), tex('T_Avenue_Trottoir_N', True), 0.75, 2.9, 0.85)
for nom, par in (('M_102865n', ma), ('M_8i8j9i', mt)):
    mi = unreal.load_asset('/Game/Casa/Materiaux/' + nom)
    if isinstance(mi, unreal.MaterialInstanceConstant):
        log(nom, 'ancien parent', mi.get_editor_property('parent').get_path_name())
        mi.set_editor_property('parent', par); lib.save_loaded_asset(mi, False); log(nom, '->', par.get_name())
Path(r'C:\dev\game\tools\route_avenue\unreal.txt').write_text('\n'.join(pg.out), encoding='utf8')
