# Mer et réglages d'ambiance du niveau de la ville (2026-11-12).
# La mer du jeu (src/ocean.js) n'est pas dans les tuiles : ici un grand plan au niveau de la mer du jeu (-0,35 m,
# sous la terre à -0,02 m : la côte le cache) avec un matériau d'eau (M_Casa_Mer : bleu, peu rugueux, deux normales
# de vaguelettes qui défilent). Ambiance (ciel, soleil, brume) toujours chargée.
import json, os, time
import unreal

EXPORT = os.environ.get('CASA_EXPORT', r'C:\dev\game\export_unreal')
NIVEAU = os.environ.get('CASA_NIVEAU', '/Game/Maps/Casa')
P = json.load(open(os.path.join(EXPORT, 'etalonnage', 'P_unreal.json')))['P']
mel = unreal.MaterialEditingLibrary
outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
t0 = time.time()
def log(*a): unreal.log('[casa] %5.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a)))
def ue(x, y, z): return unreal.Vector(*[sum(P[i][k] * v for k, v in enumerate((x, y, z))) for i in range(3)])

JEU = os.environ.get('CASA_JEU', r'C:\dev\game')
def texture_rivage():
    """assets/map/shore.png du jeu : distance au rivage côté mer (1 niveau = 1 m), 0 sur la terre."""
    chemin = '/Game/Casa/Textures/T_Rivage'
    t = unreal.load_asset(chemin)
    if t: return t
    tache = unreal.AssetImportTask()
    tache.filename = os.path.join(JEU, 'assets', 'map', 'shore.png'); tache.destination_path = '/Game/Casa/Textures'
    tache.destination_name = 'T_Rivage'; tache.automated = True; tache.replace_existing = True; tache.save = True
    outils.import_asset_tasks([tache])
    t = unreal.load_asset(chemin)
    t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_GRAYSCALE)
    t.set_editor_property('srgb', False)
    t.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); t.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    t.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    biblio.save_loaded_asset(t)
    return t

def materiau_mer():
    # (masquée par la carte du rivage du jeu : pas de mer sur la terre ni dans les trémies, que le plan inondait)
    chemin = '/Game/Casa/Materiaux/M_Casa_Mer'
    if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
    m = outils.create_asset('M_Casa_Mer', '/Game/Casa/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    E = lambda c, x, y: mel.create_material_expression(m, c, x, y)
    carte = json.load(open(os.path.join(JEU, 'assets', 'map', 'map.json'), encoding='utf8'))
    # UV de la carte = ((x_jeu - minX) / size, (z_jeu - minZ) / size), x_jeu = X/100, z_jeu = Y/100 (Unreal, cm)
    wp = E(unreal.MaterialExpressionWorldPosition, -1400, -500)
    msk = E(unreal.MaterialExpressionComponentMask, -1200, -500); msk.set_editor_property('r', True); msk.set_editor_property('g', True)
    mel.connect_material_expressions(wp, '', msk, '')
    dec = E(unreal.MaterialExpressionConstant2Vector, -1200, -400)
    dec.set_editor_property('r', carte['minX'] * 100.0); dec.set_editor_property('g', carte['minZ'] * 100.0)
    sub = E(unreal.MaterialExpressionSubtract, -1000, -500); mel.connect_material_expressions(msk, '', sub, 'A'); mel.connect_material_expressions(dec, '', sub, 'B')
    div = E(unreal.MaterialExpressionDivide, -850, -500); div.set_editor_property('const_b', carte['size'] * 100.0)
    mel.connect_material_expressions(sub, '', div, 'A')
    riv = E(unreal.MaterialExpressionTextureSample, -650, -500); riv.set_editor_property('texture', texture_rivage())
    riv.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    mel.connect_material_expressions(div, '', riv, 'UVs')
    seuil = E(unreal.MaterialExpressionMultiply, -450, -500); seuil.set_editor_property('const_b', 400.0)   # > 0,5 m -> 1
    mel.connect_material_expressions(riv, 'R', seuil, 'A')
    mel.connect_material_property(seuil, '', unreal.MaterialProperty.MP_OPACITY_MASK)
    coul = E(unreal.MaterialExpressionConstant3Vector, -400, -200); coul.set_editor_property('constant', unreal.LinearColor(0.012, 0.06, 0.09, 1))
    mel.connect_material_property(coul, '', unreal.MaterialProperty.MP_BASE_COLOR)
    rug = E(unreal.MaterialExpressionConstant, -400, 0); rug.set_editor_property('r', 0.06)
    mel.connect_material_property(rug, '', unreal.MaterialProperty.MP_ROUGHNESS)
    spec = E(unreal.MaterialExpressionConstant, -400, 80); spec.set_editor_property('r', 0.6)
    mel.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
    # vaguelettes : deux normales de l'Engine (eau) qui défilent en sens contraires, à l'échelle du monde
    norm = unreal.load_asset('/Engine/EngineMaterials/T_Default_Material_Grid_N') or unreal.load_asset('/Engine/EngineMaterials/DefaultNormal')
    for k, (vx, vy, ech) in enumerate(((0.02, 0.01, 0.0009), (-0.015, 0.02, 0.0023))):
        wp = E(unreal.MaterialExpressionWorldPosition, -1400, 300 + 300 * k)
        msk = E(unreal.MaterialExpressionComponentMask, -1200, 300 + 300 * k); msk.set_editor_property('r', True); msk.set_editor_property('g', True)
        mel.connect_material_expressions(wp, '', msk, '')
        mul = E(unreal.MaterialExpressionMultiply, -1000, 300 + 300 * k); mul.set_editor_property('const_b', ech)
        mel.connect_material_expressions(msk, '', mul, 'A')
        pan = E(unreal.MaterialExpressionPanner, -800, 300 + 300 * k); pan.set_editor_property('speed_x', vx); pan.set_editor_property('speed_y', vy)
        mel.connect_material_expressions(mul, '', pan, 'Coordinate')
        t = E(unreal.MaterialExpressionTextureSample, -600, 300 + 300 * k); t.set_editor_property('texture', norm)
        t.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        mel.connect_material_expressions(pan, '', t, 'UVs')
        if k == 0: premier = t
        else:
            som = E(unreal.MaterialExpressionAdd, -300, 450); mel.connect_material_expressions(premier, 'RGB', som, 'A'); mel.connect_material_expressions(t, 'RGB', som, 'B')
            nrm = E(unreal.MaterialExpressionNormalize, -150, 450); mel.connect_material_expressions(som, '', nrm, '')
            plat = E(unreal.MaterialExpressionConstant3Vector, -150, 600); plat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
            lerp = E(unreal.MaterialExpressionLinearInterpolate, 0, 500); lerp.set_editor_property('const_alpha', 0.35)
            mel.connect_material_expressions(plat, '', lerp, 'A'); mel.connect_material_expressions(nrm, '', lerp, 'B')
            mel.connect_material_property(lerp, '', unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(m); biblio.save_loaded_asset(m)
    return m

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level(NIVEAU)
for a in acteurs.get_all_level_actors():
    if 'casa_mer' in [str(t) for t in a.tags]: acteurs.destroy_actor(a)
mer = acteurs.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), ue(0, -0.35, 0))
mer.set_actor_scale3d(unreal.Vector(400, 400, 1))     # plan de 1 m -> 40 km
mer.set_actor_location(ue(0, -0.35, 0) + unreal.Vector(0, 0, 0), False, False)
mer.get_component_by_class(unreal.StaticMeshComponent).set_material(0, materiau_mer())
mer.set_actor_label('Mer'); mer.set_folder_path('Casa/Ambiance'); mer.tags = ['casa_mer', 'casa_ambiance']
try: mer.set_editor_property('is_spatially_loaded', False)   # toujours chargée (World Partition)
except Exception as e: log('(mer toujours chargée :', e, ')')
log('mer posée')
# éléments d'ambiance toujours chargés (World Partition)
for a in acteurs.get_all_level_actors():
    try:
        if isinstance(a, unreal.SkyAtmosphere) or isinstance(a, unreal.VolumetricCloud) or isinstance(a, unreal.ExponentialHeightFog) \
                or isinstance(a, unreal.DirectionalLight) or isinstance(a, unreal.SkyLight) or isinstance(a, unreal.PostProcessVolume):
            a.set_editor_property('is_spatially_loaded', False)
    except Exception: pass
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('ambiance finie')
if os.environ.get('CASA_QUITTER') == '1': unreal.SystemLibrary.quit_editor()
