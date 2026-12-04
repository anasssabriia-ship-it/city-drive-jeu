# Import de la ville exportée (tools/unreal/export_ville.mjs) dans un projet Unreal Engine 5 (2026-11-12).
# À lancer DANS l'éditeur Unreal (plugin « Python Editor Script Plugin » activé) :
#   Outils > Exécuter un script Python… > ce fichier,   ou dans la console Python :  exec(open(r'C:\dev\game\tools\unreal\import_ville.py', encoding='utf8').read())
# Réglages : variables d'environnement (avant de lancer l'éditeur) ou la section RÉGLAGES ci-dessous.
#   CASA_EXPORT  dossier de l'export (défaut C:\dev\game\export_unreal)
#   CASA_JEU     dossier du jeu (images d'origine, glb des repères ; défaut C:\dev\game)
#   CASA_ZONE    "x0,z0,x1,z1" en coordonnées du jeu pour n'importer qu'un quartier (défaut : autour de la mosquée)
#                "tout" pour toute la ville
#   CASA_ETAPES  étapes à faire, dans l'ordre : etalonnage,textures,materiaux,maillages,tuiles,reperes,instances
#   CASA_REFAIRE 1 : supprime d'abord les acteurs posés par ce script (étiquette « casa ») dans le niveau ouvert
# Le niveau ouvert reçoit les acteurs (créer d'abord un niveau « Open World » pour World Partition).
# Écrit sans Unreal sous la main : premier lancement à surveiller dans le journal de sortie (Output Log, « [casa] »).
import json, math, os, time
import unreal

# ---------------------------------------------------------------- RÉGLAGES
EXPORT = os.environ.get('CASA_EXPORT', r'C:\dev\game\export_unreal')
JEU = os.environ.get('CASA_JEU', r'C:\dev\game')
_zone = os.environ.get('CASA_ZONE', '-400,-700,400,100')
ZONE = None if _zone == 'tout' else [float(v) for v in _zone.split(',')]
ETAPES = os.environ.get('CASA_ETAPES', 'etalonnage,niveau,textures,materiaux,tuiles,reperes,instances').split(',')
REFAIRE = os.environ.get('CASA_REFAIRE', '0') == '1'
# refaire seulement les assets de ces étapes (ex. materiaux), sans toucher au reste
REFAIRE_ETAPES = os.environ.get('CASA_REFAIRE_ETAPES', '').split(',')
RACINE = '/Game/Casa'
CELLULE = float(os.environ.get('CASA_CELLULE', '500'))   # m : instances regroupées par case (un acteur par modèle et par case, pour World Partition)
NANITE = True          # repères (les modèles répétés : sans, ils sont petits)
NANITE_TUILES = os.environ.get('CASA_NANITE_TUILES', '0') == '1'   # tuiles : sol et bâtiments simples, sans Nanite (import 3x plus long avec)
# ----------------------------------------------------------------

outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
t0 = time.time()

def log(*a):
    unreal.log('[casa] %5.0f s  %s' % (time.time() - t0, ' '.join(str(x) for x in a)))

def nom_asset(s):
    return ''.join(c if c.isalnum() or c == '_' else '_' for c in s)[:60]

man = json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))
INSTANCES = json.load(open(os.path.join(EXPORT, man['instances']), encoding='utf8'))

def dans_zone(x0, x1, z0, z1):
    return ZONE is None or (x1 >= ZONE[0] and x0 <= ZONE[2] and z1 >= ZONE[1] and z0 <= ZONE[3])

# ---------------------------------------------------------------- import glTF (Interchange)
_pipelines = {}
def pipeline(avec_materiaux, nanite):
    """Pipeline Interchange : maillages fusionnés en un seul Static Mesh par fichier (transformations des noeuds
    appliquées), matériaux importés ou non (non : les emplacements gardent les noms M_xxx de la table)."""
    cle = (avec_materiaux, nanite)
    if cle in _pipelines: return _pipelines[cle]
    chemin = '%s/Pipelines/P_%s_%s' % (RACINE, 'mat' if avec_materiaux else 'sansmat', 'nanite' if nanite else 'simple')
    p = unreal.load_asset(chemin)
    if p is None:
        # (en ligne de commande le registre des assets ne voit pas les plugins : chargé directement puis copié)
        source = unreal.load_asset('/Interchange/Pipelines/DefaultAssetsPipeline')
        p = outils.duplicate_asset(chemin.split('/')[-1], chemin.rsplit('/', 1)[0], source)
    def regle(obj, prop, val):
        try: obj.set_editor_property(prop, val)
        except Exception as e: log('  (pipeline : %s non réglé : %s)' % (prop, e))
    mp = p.get_editor_property('mesh_pipeline')
    regle(mp, 'combine_static_meshes_behavior', unreal.InterchangeCombineStaticMeshesBehavior.ALL)
    regle(mp, 'import_skeletal_meshes', False)
    regle(mp, 'build_nanite', nanite)
    regle(p.get_editor_property('common_meshes_properties'), 'import_lods', False)
    matp = p.get_editor_property('material_pipeline')
    regle(matp, 'material_import', unreal.InterchangeMaterialImportOption.IMPORT_AS_MATERIALS)
    regle(matp, 'import_materials', avec_materiaux)
    if not avec_materiaux:
        try: regle(matp.get_editor_property('texture_pipeline'), 'import_textures', False)
        except Exception as e: log('  (texture_pipeline : %s)' % e)
    regle(p.get_editor_property('common_meshes_properties'), 'recompute_normals', False)
    try: regle(p, 'import_offset_translation', unreal.Vector(0, 0, 0))
    except Exception: pass
    biblio.save_loaded_asset(p)
    _pipelines[cle] = chemin
    return chemin

def importer_glb(fichier, dossier, nom, avec_materiaux=False, nanite=False):
    """Importe un glb, rend le Static Mesh (fusionné)."""
    cible = '%s/%s' % (dossier, nom)
    if biblio.does_asset_exist(cible) and not REFAIRE:
        return biblio.load_asset(cible)
    params = unreal.ImportAssetParameters()
    params.is_automated = True
    params.replace_existing = True
    params.override_pipelines.append(unreal.SoftObjectPath(pipeline(avec_materiaux, nanite)))
    gestion = unreal.InterchangeManager.get_interchange_manager_scripted()
    source = unreal.InterchangeManager.create_source_data(fichier)
    # (dossier à part : le Static Mesh prend le nom du fichier ou de sa scène ; on le renomme ensuite)
    tmp = '%s/_import/%s' % (dossier, nom)
    objets = gestion.import_asset(tmp, source, params) or []
    sm = None
    for o in objets:
        if isinstance(o, unreal.StaticMesh): sm = o
    if sm is None:
        for a in biblio.list_assets(tmp, recursive=True, include_folder=False):
            o = unreal.load_asset(a.split('.')[0])
            if isinstance(o, unreal.StaticMesh): sm = o
    if sm is None:
        log('  ! aucun Static Mesh pour', fichier); return None
    # le Static Mesh rangé sous son nom ; ses matériaux et textures (repères d'origine) restent dans _import/<nom>
    if biblio.does_asset_exist(cible): biblio.delete_asset(cible)
    biblio.rename_asset(sm.get_path_name().split('.')[0], cible)
    return biblio.load_asset(cible)

# ---------------------------------------------------------------- étalonnage des axes
# Les glb sont en coordonnées du jeu (m, Y en haut, repère direct). L'importeur glTF d'Unreal convertit (axes, cm) :
# on mesure sa conversion P sur trois cubes posés à x = 5, y = 7, z = 9, plutôt que de la supposer.
P = None
def etalonner():
    global P
    cols = []
    for axe, d in (('x', 5.0), ('y', 7.0), ('z', 9.0)):
        sm = importer_glb(os.path.join(EXPORT, 'etalonnage', 'cube_%s.glb' % axe), RACINE + '/Etalonnage', 'cube_' + axe)
        b = sm.get_bounding_box()
        c = [(b.min.x + b.max.x) / 2 / d, (b.min.y + b.max.y) / 2 / d, (b.min.z + b.max.z) / 2 / d]
        cols.append(c)
    P = [[cols[j][i] for j in range(3)] for i in range(3)]   # P[i][j] : composante i (Unreal) de l'axe j du jeu
    det = (P[0][0] * (P[1][1] * P[2][2] - P[1][2] * P[2][1]) - P[0][1] * (P[1][0] * P[2][2] - P[1][2] * P[2][0])
           + P[0][2] * (P[1][0] * P[2][1] - P[1][1] * P[2][0]))
    log('étalonnage : P =', [[round(v, 3) for v in r] for r in P], 'det', round(det, 1))
    if abs(det) < 1:
        raise RuntimeError('étalonnage raté (cubes ramenés à l\'origine ?) : vérifier combine_static_meshes du pipeline')
    json.dump({'P': P}, open(os.path.join(EXPORT, 'etalonnage', 'P_unreal.json'), 'w'))

def charger_P():
    global P
    if P is None:
        P = json.load(open(os.path.join(EXPORT, 'etalonnage', 'P_unreal.json')))['P']
    return P

def mul(A, B): return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def inv(A):
    a, b, c = A[0]; d, e, f = A[1]; g, h, i = A[2]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    return [[(e * i - f * h) / det, (c * h - b * i) / det, (b * f - c * e) / det],
            [(f * g - d * i) / det, (a * i - c * g) / det, (c * d - a * f) / det],
            [(d * h - e * g) / det, (b * g - a * h) / det, (a * e - b * d) / det]]
def vec(M, v): return [sum(M[i][k] * v[k] for k in range(3)) for i in range(3)]

def transform_unreal(m16=None, origine=None):
    """Transformation Unreal d'un objet du jeu : matrice 4x4 du jeu (colonne par colonne) ou simple décalage."""
    Pm = charger_P()
    if m16 is None:
        t = vec(Pm, origine or [0, 0, 0])
        return unreal.Transform(unreal.Vector(*t), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1))
    A = [[m16[0], m16[4], m16[8]], [m16[1], m16[5], m16[9]], [m16[2], m16[6], m16[10]]]
    B = mul(mul(Pm, A), inv(Pm))
    t = vec(Pm, [m16[12], m16[13], m16[14]])
    # Unreal : vecteurs en ligne (v * M), une ligne par axe
    M = unreal.Matrix(unreal.Plane(B[0][0], B[1][0], B[2][0], 0), unreal.Plane(B[0][1], B[1][1], B[2][1], 0),
                      unreal.Plane(B[0][2], B[1][2], B[2][2], 0), unreal.Plane(t[0], t[1], t[2], 1))
    return unreal.MathLibrary.conv_matrix_to_transform(M)

# ---------------------------------------------------------------- textures
def materiaux_utiles():
    """Les matériaux qu'utilisent les glb de la zone (pour ne pas tout importer en test)."""
    return man['materiaux']   # (la table entière : quelques centaines d'entrées)

CARTES_LINEAIRES = ('normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'alphaMap', 'bumpMap')
_textures = {}
def chemin_texture(ref):
    return os.path.join(JEU, ref['fichier']) if 'fichier' in ref else os.path.join(EXPORT, ref['extrait'])
def nom_texture(ref):
    # T_assets_… (images du jeu) ou T_textures_… (extraites dans l'export)
    rel = ref['fichier'] if 'fichier' in ref else ref['extrait']
    return 'T_' + nom_asset(os.path.splitext(rel)[0].replace('/', '_').replace(os.sep, '_'))

def importer_textures():
    usages, noms = {}, {}
    for d in materiaux_utiles().values():
        for k, ref in d.items():
            if isinstance(ref, dict) and ('fichier' in ref or 'extrait' in ref):
                usages.setdefault(chemin_texture(ref), set()).add(k)
                noms[chemin_texture(ref)] = nom_texture(ref)
    log('textures :', len(usages))
    taches = []
    for chemin, ks in usages.items():
        if not os.path.exists(chemin): log('  ! absente', chemin); continue
        nom = noms[chemin]
        if biblio.does_asset_exist(RACINE + '/Textures/' + nom) and not REFAIRE: continue
        t = unreal.AssetImportTask()
        t.filename = chemin; t.destination_path = RACINE + '/Textures'; t.destination_name = nom
        t.automated = True; t.replace_existing = True; t.save = False
        taches.append((t, ks))
    for i in range(0, len(taches), 50):
        outils.import_asset_tasks([t for t, _ in taches[i:i + 50]])
        for t, ks in taches[i:i + 50]:
            tex = biblio.load_asset(RACINE + '/Textures/' + t.destination_name)
            if not tex: continue
            if 'normalMap' in ks:
                tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property('srgb', False)
            elif ks <= set(CARTES_LINEAIRES):
                tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
                tex.set_editor_property('srgb', False)
            biblio.save_loaded_asset(tex)
        log('  textures %d/%d' % (min(i + 50, len(taches)), len(taches)))

def texture_de(ref):
    nom = nom_texture(ref)
    if nom not in _textures: _textures[nom] = unreal.load_asset(RACINE + '/Textures/' + nom)
    return _textures[nom]

# ---------------------------------------------------------------- matériau maître et instances
MAITRE = RACINE + '/Materiaux/M_Casa_Maitre'
def blanc_lineaire():
    """Texture blanche 4x4 linéaire (Masks) : valeur par défaut des échantillonneurs ORM / métal."""
    chemin = RACINE + '/Materiaux/T_Blanc_Lineaire'
    if unreal.load_asset(chemin): return chemin
    import struct, zlib
    png = os.path.join(EXPORT, 'etalonnage', 'T_Blanc_Lineaire.png')
    brut = b''.join(bytes([0]) + bytes([255]) * 12 for _ in range(4))
    def bloc(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    entete = bytes([137, 80, 78, 71, 13, 10, 26, 10])
    open(png, 'wb').write(entete + bloc(b'IHDR', struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)) + bloc(b'IDAT', zlib.compress(brut)) + bloc(b'IEND', b''))
    t = unreal.AssetImportTask(); t.filename = png; t.destination_path = RACINE + '/Materiaux'; t.destination_name = 'T_Blanc_Lineaire'
    t.automated = True; t.replace_existing = True
    outils.import_asset_tasks([t])
    tex = unreal.load_asset(chemin)
    tex.set_editor_property('srgb', False); tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
    biblio.save_loaded_asset(tex)
    return chemin

def creer_maitre():
    """Le matériau standard du jeu (MeshStandardMaterial de three.js) : couleur × texture (× couleurs des sommets),
    rugosité × canal G, métal × canal B (cartes ORM du jeu), normale, émission, opacité ; transformation des UV
    du jeu (répétition, décalage, sens de l'image)."""
    if biblio.does_asset_exist(MAITRE) and not (REFAIRE or 'maitre' in REFAIRE_ETAPES): return unreal.load_asset(MAITRE)
    blanc_lin = blanc_lineaire()
    if biblio.does_asset_exist(MAITRE): biblio.delete_asset(MAITRE)
    m = outils.create_asset('M_Casa_Maitre', RACINE + '/Materiaux', unreal.Material, unreal.MaterialFactoryNew())
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    def param_s(nom, v, x, y):
        e = E(unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property('parameter_name', nom); e.set_editor_property('default_value', v); return e
    def param_v(nom, v, x, y):
        e = E(unreal.MaterialExpressionVectorParameter, x, y); e.set_editor_property('parameter_name', nom)
        e.set_editor_property('default_value', unreal.LinearColor(*v)); return e
    # UV du jeu : uv * répétition + décalage, puis le sens de l'image (flipY de three.js)
    uv = E(unreal.MaterialExpressionTextureCoordinate, -1600, 0)
    # (paramètres scalaires : un paramètre vectoriel arrive en float3 dans un noeud Custom)
    params_uv = [param_s(n, v, -1600, 150 + 100 * k) for k, (n, v) in enumerate((('RepeatU', 1), ('RepeatV', 1), ('OffsetU', 0), ('OffsetV', 0), ('FlipV', 0)))]
    cu = E(unreal.MaterialExpressionCustom, -1300, 100)
    cu.set_editor_property('code', 'float2 r = float2(UV.x * RU + OU, UV.y * RV + OV); r.y = lerp(r.y, 1 - r.y, F); return r;')
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    entrees = []
    for n in ('UV', 'RU', 'RV', 'OU', 'OV', 'F'):
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); entrees.append(ci)
    cu.set_editor_property('inputs', entrees)
    mel.connect_material_expressions(uv, '', cu, 'UV')
    for n, e in zip(('RU', 'RV', 'OU', 'OV', 'F'), params_uv):
        mel.connect_material_expressions(e, '', cu, n)
    def tex(nom, defaut, y, type_echantillon=None):
        e = E(unreal.MaterialExpressionTextureSampleParameter2D, -1000, y)
        e.set_editor_property('parameter_name', nom)
        e.set_editor_property('texture', unreal.load_asset(defaut))
        if type_echantillon is not None: e.set_editor_property('sampler_type', type_echantillon)
        mel.connect_material_expressions(cu, '', e, 'UVs')
        return e
    blanc = '/Engine/EngineResources/WhiteSquareTexture'
    t_coul = tex('BaseColorTex', blanc, -400)
    # (cartes ORM importées en Masks, linéaires : échantillonneur Masks et texture blanche linéaire par défaut)
    t_orm = tex('ORMTex', blanc_lin, 0, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    t_met = tex('MetalTex', blanc_lin, 300, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    t_nor = tex('NormalTex', '/Engine/EngineMaterials/DefaultNormal', 600, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    teinte = param_v('Tint', (1, 1, 1, 1), -700, -600)
    vc = E(unreal.MaterialExpressionVertexColor, -700, -800)
    use_vc = param_s('UseVertexColor', 0, -700, -900)
    lerp_vc = E(unreal.MaterialExpressionLinearInterpolate, -450, -800)
    un = E(unreal.MaterialExpressionConstant3Vector, -700, -1000); un.set_editor_property('constant', unreal.LinearColor(1, 1, 1, 1))
    mel.connect_material_expressions(un, '', lerp_vc, 'A'); mel.connect_material_expressions(vc, '', lerp_vc, 'B'); mel.connect_material_expressions(use_vc, '', lerp_vc, 'Alpha')
    m1 = E(unreal.MaterialExpressionMultiply, -450, -500); mel.connect_material_expressions(t_coul, 'RGB', m1, 'A'); mel.connect_material_expressions(teinte, '', m1, 'B')
    m2 = E(unreal.MaterialExpressionMultiply, -250, -500); mel.connect_material_expressions(m1, '', m2, 'A'); mel.connect_material_expressions(lerp_vc, '', m2, 'B')
    mel.connect_material_property(m2, '', unreal.MaterialProperty.MP_BASE_COLOR)
    rug = param_s('Roughness', 0.5, -700, 0); m3 = E(unreal.MaterialExpressionMultiply, -250, 0)
    mel.connect_material_expressions(t_orm, 'G', m3, 'A'); mel.connect_material_expressions(rug, '', m3, 'B')
    mel.connect_material_property(m3, '', unreal.MaterialProperty.MP_ROUGHNESS)
    met = param_s('Metalness', 0, -700, 300); m4 = E(unreal.MaterialExpressionMultiply, -250, 300)
    mel.connect_material_expressions(t_met, 'B', m4, 'A'); mel.connect_material_expressions(met, '', m4, 'B')
    mel.connect_material_property(m4, '', unreal.MaterialProperty.MP_METALLIC)
    # normale : intensité (normalScale) par mélange avec la normale plate
    plat = E(unreal.MaterialExpressionConstant3Vector, -700, 750); plat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
    ns = param_s('NormalScale', 1, -700, 850); ln = E(unreal.MaterialExpressionLinearInterpolate, -250, 650)
    mel.connect_material_expressions(plat, '', ln, 'A'); mel.connect_material_expressions(t_nor, 'RGB', ln, 'B'); mel.connect_material_expressions(ns, '', ln, 'Alpha')
    mel.connect_material_property(ln, '', unreal.MaterialProperty.MP_NORMAL)
    em = param_v('Emissive', (0, 0, 0, 1), -700, 1000); emi = param_s('EmissiveIntensity', 1, -700, 1150)
    m5 = E(unreal.MaterialExpressionMultiply, -250, 1000); mel.connect_material_expressions(em, '', m5, 'A'); mel.connect_material_expressions(emi, '', m5, 'B')
    mel.connect_material_property(m5, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # opacité : alpha de la texture × opacité (sert en Masked et en Translucent, choisis par instance)
    op = param_s('Opacity', 1, -700, -1200); m6 = E(unreal.MaterialExpressionMultiply, -250, -1200)
    mel.connect_material_expressions(t_coul, 'A', m6, 'A'); mel.connect_material_expressions(op, '', m6, 'B')
    mel.connect_material_property(m6, '', unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.connect_material_property(m6, '', unreal.MaterialProperty.MP_OPACITY)
    m.set_editor_property('used_with_nanite', True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    mel.recompile_material(m)
    biblio.save_loaded_asset(m)
    return m

def creer_instances_materiaux():
    maitre = creer_maitre()
    faits = 0
    for nom, d in materiaux_utiles().items():
        chemin = RACINE + '/Materiaux/' + nom
        if biblio.does_asset_exist(chemin) and not (REFAIRE or 'materiaux' in REFAIRE_ETAPES): continue
        if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
        mi = outils.create_asset(nom, RACINE + '/Materiaux', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, maitre)
        c = d.get('couleur', [1, 1, 1])
        mel.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(c[0], c[1], c[2], 1))
        mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', d.get('roughness', 0.5))
        mel.set_material_instance_scalar_parameter_value(mi, 'Metalness', d.get('metalness', 0))
        mel.set_material_instance_scalar_parameter_value(mi, 'Opacity', d.get('opacity', 1))
        if d.get('couleursSommets'): mel.set_material_instance_scalar_parameter_value(mi, 'UseVertexColor', 1)
        if 'emissive' in d:
            e = d['emissive']; mel.set_material_instance_vector_parameter_value(mi, 'Emissive', unreal.LinearColor(e[0], e[1], e[2], 1))
            mel.set_material_instance_scalar_parameter_value(mi, 'EmissiveIntensity', d.get('emissiveIntensity', 1))
        ref_uv = None
        for k, param in (('map', 'BaseColorTex'), ('roughnessMap', 'ORMTex'), ('metalnessMap', 'MetalTex'), ('normalMap', 'NormalTex')):
            ref = d.get(k)
            if not (isinstance(ref, dict) and ('fichier' in ref or 'extrait' in ref)): continue
            tex = texture_de(ref)
            if tex: mel.set_material_instance_texture_parameter_value(mi, param, tex)
            ref_uv = ref_uv or ref
        if 'normalScale' in d: mel.set_material_instance_scalar_parameter_value(mi, 'NormalScale', min(1.0, d['normalScale'][0]))
        if ref_uv:
            r, o = ref_uv['repeat'], ref_uv['offset']
            for n, v in (('RepeatU', r[0]), ('RepeatV', r[1]), ('OffsetU', o[0]), ('OffsetV', o[1])):
                mel.set_material_instance_scalar_parameter_value(mi, n, v)
            # glb (flipY faux) : même convention qu'Unreal ; images chargées par le jeu (flipY vrai) : v retourné
            mel.set_material_instance_scalar_parameter_value(mi, 'FlipV', 1 if ref_uv.get('flipY') else 0)
        # mode de mélange et double face : propriétés de base surchargées par instance
        bp = mi.get_editor_property('base_property_overrides')
        if d.get('alphaTest', 0) > 0:
            bp.set_editor_property('override_blend_mode', True); bp.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
            bp.set_editor_property('override_opacity_mask_clip_value', True); bp.set_editor_property('opacity_mask_clip_value', d['alphaTest'])
        elif d.get('transparent') and d.get('opacity', 1) < 0.99:
            bp.set_editor_property('override_blend_mode', True); bp.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        elif d.get('transparent') and isinstance(d.get('map'), dict):
            bp.set_editor_property('override_blend_mode', True); bp.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        if d.get('doubleFace'):
            bp.set_editor_property('override_two_sided', True); bp.set_editor_property('two_sided', True)
        mi.set_editor_property('base_property_overrides', bp)
        mel.update_material_instance(mi)
        biblio.save_loaded_asset(mi)
        faits += 1
        if faits % 100 == 0: log('  matériaux', faits)
    log('matériaux : %d créés' % faits)

def appliquer_table(sm):
    """Les emplacements de matériaux nommés M_xxx reçoivent l'instance de la table."""
    # (en une seule fois : set_material par emplacement reconstruisait le maillage et son champ de distance à
    # chaque appel, 5,5 s x 30 emplacements par tuile)
    mats = sm.get_editor_property('static_materials')
    change = False
    for i in range(len(mats)):
        s = mats[i]   # (un élément de tableau de structures est une copie : on la remet après modification)
        base = str(s.get_editor_property('material_slot_name')).split('.')[0]
        if base in man['materiaux']:
            mi = unreal.load_asset(RACINE + '/Materiaux/' + base)
            if mi and s.get_editor_property('material_interface') != mi:
                s.set_editor_property('material_interface', mi); mats[i] = s; change = True
    if change:
        sm.set_editor_property('static_materials', mats)
        biblio.save_loaded_asset(sm)

# ---------------------------------------------------------------- acteurs
DOSSIER = 'Casa'
def poser(sm, transform, dossier, etiquette):
    a = acteurs.spawn_actor_from_object(sm, transform.translation)
    a.set_actor_transform(transform, False, False)
    a.set_folder_path(DOSSIER + '/' + dossier)
    a.set_actor_label(etiquette)
    a.tags = ['casa']
    return a

# (2026-11-30) modifications faites à la main dans l'éditeur (tools/independants/regles.py, LISEZMOI.md) — RÈGLE :
#   - on ne supprime que des acteurs GÉRÉS (étiquette « casa ») : jamais ce que l'utilisateur a posé lui-même ;
#   - on repose en respectant assets/independants/editions.json (relu par tools/independants/relire_editeur.py) :
#     un objet supprimé à la main n'est pas reposé, un objet déplacé l'est à sa nouvelle place.
import sys as _sys
_sys.path.insert(0, 'C:/dev/game/tools/independants')
import regles
def geres(liste): return [a for a in liste if regles.gere(a)]
def reposer(nom, sm, dossier, liste, par_etiquette=None):
    """Remplace les acteurs gérés d'étiquette nom par des neufs ; liste [(id, transform prévu)] ; rend (posés, sautés)."""
    vieux = par_etiquette.get(nom, []) if par_etiquette is not None else [a for a in acteurs.get_all_level_actors() if a.get_actor_label() == nom]
    for a in geres(vieux): acteurs.destroy_actor(a)
    return regles.poser_avec_editions(poser, sm, liste, dossier, nom)

def tout_charger():
    try:
        descs = unreal.WorldPartitionBlueprintLibrary.get_actor_descs()
        unreal.WorldPartitionBlueprintLibrary.load_actors([d.guid for d in descs])
        log('acteurs World Partition chargés :', len(descs))
    except Exception as e: log('(chargement World Partition :', e, ')')

def sauver():
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

def supprimer_anciens():
    tout_charger()
    vieux = [a for a in acteurs.get_all_level_actors() if 'casa' in [str(t) for t in a.tags]]
    for a in vieux: acteurs.destroy_actor(a)
    log('anciens acteurs supprimés :', len(vieux))

def faire_tuiles():
    tuiles = [t for t in man['tuiles'] if dans_zone(*t['bornes'])]
    log('tuiles :', len(tuiles))
    for k, t in enumerate(tuiles):
        nom = 'SM_' + nom_asset(os.path.basename(t['fichier'])[:-4])
        sm = importer_glb(os.path.join(EXPORT, t['fichier']), RACINE + '/Tuiles', nom, nanite=NANITE_TUILES)
        if not sm: continue
        appliquer_table(sm)
        if 'poser' in ETAPES or 'tuiles' in ETAPES:
            poser(sm, transform_unreal(origine=t['origine']), 'Tuiles', nom)
        log('  tuile %d/%d %s' % (k + 1, len(tuiles), nom))
        if (k + 1) % 20 == 0: sauver()

def faire_reperes():
    traites = [r for r in man['reperesTraites'] if not r['bornes'] or dans_zone(r['bornes'][0][0], r['bornes'][1][0], r['bornes'][0][2], r['bornes'][1][2])]
    for r in traites:
        nom = 'SM_' + nom_asset(os.path.basename(r['fichier'])[:-4])
        sm = importer_glb(os.path.join(EXPORT, r['fichier']), RACINE + '/ReperesTraites', nom, nanite=NANITE)
        if not sm: continue
        appliquer_table(sm)
        poser(sm, transform_unreal(origine=r['origine']), 'Reperes', nom)
    reperes = [r for r in man['reperes'] if not r['bornes'] or dans_zone(r['bornes'][0][0], r['bornes'][1][0], r['bornes'][0][2], r['bornes'][1][2])]
    log('repères : %d traités, %d depuis leur glb' % (len(traites), len(reperes)))
    meshes = {}
    for r in reperes:
        if r['url'] not in meshes:
            chemin = os.path.join(JEU, r['url'])
            if not os.path.exists(chemin): log('  ! absent', chemin); meshes[r['url']] = None; continue
            nom = 'SM_' + nom_asset(r['url'].replace('assets/', '').replace('.glb', '').replace('/', '_'))
            meshes[r['url']] = importer_glb(chemin, RACINE + '/Reperes', nom, avec_materiaux=True, nanite=NANITE)
        sm = meshes[r['url']]
        if sm: poser(sm, transform_unreal(r['matrice']), 'Reperes', sm.get_name())
        if len(meshes) % 20 == 0: sauver()

def importer_modeles():
    """Les modèles répétés en Static Mesh (SM_I_xxx), sans les poser : ACasaInstances (C++) les pose à l'exécution."""
    n = 0
    for m in man['modeles']:
        sm = unreal.load_asset(RACINE + '/Modeles/SM_' + m['nom'])
        if not sm or REFAIRE:
            sm = importer_glb(os.path.join(EXPORT, m['fichier']), RACINE + '/Modeles', 'SM_' + m['nom'], nanite=False)
        if not sm: log('  ! modèle', m['nom']); continue
        appliquer_table(sm); n += 1
    log('modèles :', n, '/', len(man['modeles']))

def faire_instances():
    if os.environ.get('CASA_VIDER_INSTANCES') == '1':
        tout_charger()
        vieux = [a for a in acteurs.get_all_level_actors() if str(a.get_folder_path()).startswith(DOSSIER + '/Instances')]
        for a in vieux: acteurs.destroy_actor(a)
        log('anciennes instances supprimées :', len(vieux))
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    total = 0
    for m in man['modeles']:
        mats = INSTANCES.get(m['nom'], [])
        cases = {}
        for m16 in mats:
            x, z = m16[12], m16[14]
            if ZONE and not (ZONE[0] <= x <= ZONE[2] and ZONE[1] <= z <= ZONE[3]): continue
            cases.setdefault((math.floor(x / CELLULE), math.floor(z / CELLULE)), []).append(m16)
        if not cases: continue
        sm = importer_glb(os.path.join(EXPORT, m['fichier']), RACINE + '/Modeles', 'SM_' + m['nom'], nanite=False)
        if not sm: continue
        appliquer_table(sm)
        for (cx, cz), liste in cases.items():
            centre = [(cx + 0.5) * CELLULE, 0, (cz + 0.5) * CELLULE]
            porteur = acteurs.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*vec(charger_P(), centre)))
            porteur.set_folder_path(DOSSIER + '/Instances/' + (m['sorte'] or 'divers'))
            porteur.set_actor_label('%s_%s_%d_%d' % (m['sorte'] or 'inst', m['nom'], cx, cz))
            porteur.tags = ['casa']
            racine = sds.k2_gather_subobject_data_for_instance(porteur)[0]
            poignee, _ = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=racine, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
            comp = lib.get_object(lib.get_data(poignee))
            comp.set_static_mesh(sm)
            # (transformations dans le monde : world_space vrai)
            comp.add_instances([transform_unreal(m16) for m16 in liste], False, True)
            total += len(liste)
        log('  %s (%s) : %d instances' % (m['nom'], m['sorte'], sum(len(l) for l in cases.values())))
        sauver()
    log('instances posées :', total)

# ---------------------------------------------------------------- niveau
NIVEAU = os.environ.get('CASA_NIVEAU', '/Game/Maps/Casa')
def faire_niveau():
    """Charge le niveau de la ville (World Partition), le crée s'il n'existe pas : ciel, soleil, brouillard, départ."""
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if biblio.does_asset_exist(NIVEAU):
        les.load_level(NIVEAU); log('niveau chargé', NIVEAU); return
    les.new_level(NIVEAU, True)
    P0 = charger_P()
    def place(cls, loc=(0, 0, 0), rot=(0, 0, 0), label=None):
        a = acteurs.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))
        a.set_folder_path(DOSSIER + '/Ambiance'); a.tags = ['casa_ambiance']
        if label: a.set_actor_label(label)
        return a
    soleil = place(unreal.DirectionalLight, (0, 0, 10000), (0, -40, 35), 'Soleil')
    c = soleil.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_editor_property('atmosphere_sun_light', True); c.set_editor_property('intensity', 10.0)
    place(unreal.SkyAtmosphere, label='Ciel')
    sl = place(unreal.SkyLight, label='Lumiere_ciel')
    slc = sl.get_component_by_class(unreal.SkyLightComponent)
    slc.set_editor_property('real_time_capture', True); slc.set_editor_property('mobility', unreal.ComponentMobility.MOVABLE)
    place(unreal.ExponentialHeightFog, label='Brume')
    place(unreal.VolumetricCloud, label='Nuages')
    place(unreal.PostProcessVolume, label='Post').set_editor_property('unbound', True)
    # départ du joueur : celui du jeu (main.js playerSpawn -37,5 / -88), 2 m au-dessus du sol
    dep = vec(P0, [-37.5, 2.0, -88.0])
    place(unreal.PlayerStart, tuple(dep), label='Depart')
    les.save_current_level()
    log('niveau créé', NIVEAU)

# ---------------------------------------------------------------- déroulé
# (2026-11-16) seulement quand ce fichier est lancé lui-même : importé par un autre script (import_unreal.py, reposer_tuiles,
# dedoublonner...), il refaisait tout l'import de la zone par défaut et reposait une copie de chaque tuile / repère du centre
if __name__ == '__main__':
    log('export', EXPORT, '— zone', ZONE or 'toute la ville', '— étapes', ETAPES)
    # le niveau de la ville d'abord (le nettoyage ci-dessous doit se faire dans ce niveau, pas dans celui de démarrage)
    if biblio.does_asset_exist(NIVEAU) and any(e in ETAPES for e in ('niveau', 'tuiles', 'reperes', 'instances')):
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(NIVEAU)
    if REFAIRE or os.environ.get('CASA_VIDER') == '1': supprimer_anciens()
    if os.environ.get('CASA_VIDER_DOSSIERS'):
        # seulement les acteurs de ces dossiers (ex. Reperes) : on reprend une étape sans toucher au reste
        tout_charger()
        dossiers = tuple(DOSSIER + '/' + d for d in os.environ['CASA_VIDER_DOSSIERS'].split(','))
        vieux = [a for a in acteurs.get_all_level_actors() if str(a.get_folder_path()).startswith(dossiers)]
        for a in vieux: acteurs.destroy_actor(a)
        log('acteurs retirés de', dossiers, ':', len(vieux))
    with unreal.ScopedSlowTask(len(ETAPES), 'Import de la ville (Casa)') as tache:
        tache.make_dialog(True)
        for e in ETAPES:
            if tache.should_cancel(): break
            tache.enter_progress_frame(1, e)
            if e == 'etalonnage': etalonner()
            elif e == 'textures': importer_textures()
            elif e == 'materiaux': creer_instances_materiaux()
            elif e == 'niveau': faire_niveau()
            elif e == 'tuiles': faire_tuiles()
            elif e == 'reperes': faire_reperes()
            elif e == 'instances': faire_instances()
            elif e == 'modeles': importer_modeles()
            elif e == 'maillages': pass   # (importés avec leurs étapes)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    try: unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    except Exception as e: log('sauvegarde du niveau :', e)
    log('fini')
    if os.environ.get('CASA_QUITTER') == '1':
        unreal.SystemLibrary.quit_editor()
