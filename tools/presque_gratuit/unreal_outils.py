# Outils communs des scripts Unreal de tools/presque_gratuit (2026-11-23) : import de textures, création de matériaux.
import unreal
from pathlib import Path
E = unreal.MaterialEditingLibrary; lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
ICI = Path(r'C:\dev\game\tools\presque_gratuit'); D = '/Game/Casa/PresqueGratuit'; out = []
def log(*a): out.append(' '.join(str(x) for x in a))
def texture(nom, normale=False, donnees=False):
    t = unreal.AssetImportTask(); t.filename = str(ICI / 'textures' / (nom + '.png')); t.destination_path = D; t.destination_name = nom
    t.replace_existing = True; t.automated = True; t.save = True; tools.import_asset_tasks([t]); tx = unreal.load_asset(D + '/' + nom)
    if tx and normale: tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); tx.set_editor_property('srgb', False)
    if tx and donnees: tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS); tx.set_editor_property('srgb', False)
    if tx: lib.save_loaded_asset(tx, False)
    log('texture', nom, bool(tx)); return tx
def materiau(nom):
    m = unreal.load_asset(D + '/' + nom) or tools.create_asset(nom, D, unreal.Material, unreal.MaterialFactoryNew())
    E.delete_all_material_expressions(m); return m
def X(m, cls, x, y, **pr):
    e = E.create_material_expression(m, cls, x, y)
    for k, v in pr.items(): e.set_editor_property(k, v)
    return e
def C(m, v, x, y):
    if isinstance(v, (int, float)): e = X(m, unreal.MaterialExpressionConstant, x, y); e.set_editor_property('r', float(v)); return e
    e = X(m, unreal.MaterialExpressionConstant3Vector, x, y); e.set_editor_property('constant', unreal.LinearColor(v[0], v[1], v[2], 1)); return e
def op(m, cls, a, b, x, y, pa='', pb=''):
    e = X(m, cls, x, y); E.connect_material_expressions(a, pa, e, 'A'); E.connect_material_expressions(b, pb, e, 'B'); return e
def un(m, cls, a, x, y, pa=''):
    e = X(m, cls, x, y); E.connect_material_expressions(a, pa, e, ''); return e
def fin(m): E.recompile_material(m); lib.save_loaded_asset(m, False); log('matériau', m.get_name())
def uv_monde(m, metres, x, y):
    wp = X(m, unreal.MaterialExpressionWorldPosition, x, y)
    rg = X(m, unreal.MaterialExpressionComponentMask, x + 150, y, r=True, g=True, b=False, a=False); E.connect_material_expressions(wp, '', rg, '')
    return op(m, unreal.MaterialExpressionDivide, rg, C(m, metres * 100.0, x + 150, y + 80), x + 300, y), rg
