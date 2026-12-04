# (2026-12-01, étape personnage P2 du plan Sleeping Dogs) matériau de peau du joueur.
#  1. l'ancien morocco_tissu reste tel quel (-CasaPersoAvant) ;
#  2. import de /Game/Casa/Personnage/MoroccoPeau/morocco_peau depuis morocco_peau.glb (peau et cheveux lissés, tools/personnage/lisser_peau.py), même
#     chaîne que tools/tissu/unreal_tissu.py (tissu Chaos du t-shirt recréé à l'identique)
#  3. textures (tools/personnage/textures_peau.py), profil SSS SP_Casa_Peau, matériau M_Casa_PeauJoueur (Subsurface
#     Profile, masques peau / cheveux / yeux / brillance, pores en tuile, mèches) + MI_Casa_PeauJoueur sur la section
#     « model » (corps) ; le t-shirt garde le matériau d'origine.
#   UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=C:/dev/game/tools/personnage/unreal_peau.py
#   CASA_PEAU_MAILLAGE=0 : seulement textures + matériau (pas de réimport)
import unreal, os, traceback
B = unreal.EditorAssetLibrary; MEL = unreal.MaterialEditingLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
TEX = r'C:\dev\game\tools\personnage\tex'
DP = '/Game/Casa/Personnage/Peau'
LOG = open(r'C:\dev\game\tools\personnage\unreal_peau.log', 'w', encoding='utf8')
def L(*a):
    m = ' '.join(str(x) for x in a); LOG.write(m + '\n'); LOG.flush(); unreal.log('[peau] ' + m)
FAIRE_MAILLAGE = os.environ.get('CASA_PEAU_MAILLAGE', '1') == '1'
try:
    # --- 1. l'ancien maillage reste intact (/Game/Casa/Personnage/MoroccoTissu/morocco_tissu, -CasaPersoAvant) ; le
    #     nouveau va dans son propre dossier (remplacer un maillage chargé échoue : RenameAsset « already exists »)
    DN = '/Game/Casa/Personnage/MoroccoPeau'
    # --- 2. réimport
    if FAIRE_MAILLAGE:
        src = open(r'C:\dev\game\tools\tissu\unreal_tissu.py', encoding='utf8').read()
        src = src.replace(r"GLB = r'C:\dev\game\assets\characters\morocco\morocco_tissu.glb'", r"GLB = r'C:\dev\game\assets\characters\morocco\morocco_peau.glb'")
        src = src.replace(r"r'C:\dev\game\tools\tissu\unreal_tissu.log'", r"r'C:\dev\game\tools\personnage\unreal_tissu_peau.log'")
        src = src.replace("D = '/Game/Casa/Personnage/MoroccoTissu'", "D = '/Game/Casa/Personnage/MoroccoPeau'")
        src = src.replace("D + '/morocco_tissu'", "D + '/morocco_peau'")
        assert 'morocco_peau.glb' in src and 'unreal_tissu_peau.log' in src and "D + '/morocco_peau'" in src and 'MoroccoPeau' in src
        exec(compile(src, 'unreal_tissu_peau', 'exec'), {'__name__': 'tissu_peau'})
        L('réimport fait (voir unreal_tissu_peau.log)')
    # --- 3. textures
    def importer(nom, normal=False, srgb=True):
        t = unreal.AssetImportTask(); t.filename = os.path.join(TEX, nom + '.png'); t.destination_path = DP; t.destination_name = nom
        t.replace_existing = True; t.automated = True; t.save = False
        AT.import_asset_tasks([t]); x = unreal.load_asset(DP + '/' + nom)
        if normal:
            x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            x.set_editor_property('srgb', False); x.set_editor_property('flip_green_channel', True)
        elif not srgb:
            x.set_editor_property('srgb', False)
        B.save_loaded_asset(x); L('texture', nom, x.blueprint_get_size_x()); return x
    tCoul = importer('T_Morocco_Couleur'); tMasq = importer('T_Morocco_Masques', srgb=False)
    tCh = importer('T_Morocco_CheveuxN', normal=True); tPo = importer('T_Pores_N', normal=True)
    tMR = unreal.load_asset('/Game/Casa/Personnage/Morocco/morocco/Textures/texture_metallic-texture_roughness')
    tN = unreal.load_asset('/Game/Casa/Personnage/Morocco/morocco/Textures/texture_normal')
    # --- profil SSS
    sp_ch = DP + '/SP_Casa_Peau'
    sp = unreal.load_asset(sp_ch) if B.does_asset_exist(sp_ch) else None
    if not sp:
        try: sp = AT.create_asset('SP_Casa_Peau', DP, unreal.SubsurfaceProfile, unreal.SubsurfaceProfileFactory())
        except Exception as e: L('profil SSS (fabrique)', e); sp = None
    if sp:
        try:
            s = sp.get_editor_property('settings')
            for k, v in (('surface_albedo', unreal.LinearColor(0.91, 0.52, 0.36, 1)), ('mean_free_path_color', unreal.LinearColor(1.0, 0.36, 0.20, 1)),
                         ('mean_free_path_distance', 0.6), ('world_unit_scale', 0.1), ('extinction_scale', 1.0)):
                try: s.set_editor_property(k, v)
                except Exception as e: L('  sss', k, e)
            sp.set_editor_property('settings', s); B.save_loaded_asset(sp); L('profil SSS', sp.get_path_name())
        except Exception as e: L('profil SSS réglages', e)
    # --- matériau
    mch = DP + '/M_Casa_PeauJoueur'
    if B.does_asset_exist(mch): B.delete_asset(mch)
    m = AT.create_asset('M_Casa_PeauJoueur', DP, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_SUBSURFACE_PROFILE)
    if sp: m.set_editor_property('subsurface_profile', sp)
    m.set_editor_property('two_sided', True)
    m.set_editor_property('used_with_skeletal_mesh', True); m.set_editor_property('used_with_clothing', True)
    E = lambda cls, x, y: MEL.create_material_expression(m, cls, x, y)
    def tex(nom, t, typ, x, y, uv=None):
        e = E(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        e.set_editor_property('parameter_name', nom); e.set_editor_property('texture', t); e.set_editor_property('sampler_type', typ)
        if uv is not None: MEL.connect_material_expressions(uv, '', e, 'UVs')
        return e
    def sca(nom, v, x, y):
        e = E(unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property('parameter_name', nom); e.set_editor_property('default_value', v); return e
    ST = unreal.MaterialSamplerType
    cCoul = tex('Couleur', tCoul, ST.SAMPLERTYPE_COLOR, -900, -300)
    cMR = tex('MetalRugosite', tMR, ST.SAMPLERTYPE_LINEAR_COLOR, -900, 0)
    cMk = tex('Masques', tMasq, ST.SAMPLERTYPE_LINEAR_COLOR, -900, 250)
    cN = tex('Normale', tN, ST.SAMPLERTYPE_NORMAL, -900, 500)
    cCh = tex('Meches', tCh, ST.SAMPLERTYPE_NORMAL, -900, 750)
    tc = E(unreal.MaterialExpressionTextureCoordinate, -1300, 1000)
    tuile = sca('TuilePores', 14.0, -1300, 1100)
    uvp = E(unreal.MaterialExpressionMultiply, -1100, 1000); MEL.connect_material_expressions(tc, '', uvp, 'A'); MEL.connect_material_expressions(tuile, '', uvp, 'B')
    cPo = tex('Pores', tPo, ST.SAMPLERTYPE_NORMAL, -900, 1000, uvp)
    p = {n: sca(n, v, -700, 1300 + 70 * i) for i, (n, v) in enumerate((('RugPeau', 0.5), ('Brillance', 0.15), ('RugCheveux', 0.45), ('RugYeux', 0.08),
        ('SpecPeau', 0.42), ('SpecBrille', 0.6), ('SpecCheveux', 0.55), ('SpecYeux', 0.7), ('ForcePores', 0.4), ('ForceMeches', 1.0), ('ForceSSS', 0.8)))}
    def custom(code, sortie, entrees, x, y):
        c = E(unreal.MaterialExpressionCustom, x, y)
        c.set_editor_property('code', code); c.set_editor_property('output_type', sortie)
        ins = []
        for nom, _ in entrees:
            ci = unreal.CustomInput(); ci.set_editor_property('input_name', nom); ins.append(ci)
        c.set_editor_property('inputs', ins)
        for nom, (s_, so) in entrees: MEL.connect_material_expressions(s_, so, c, nom)
        return c
    CO = unreal.CustomMaterialOutputType
    rug = custom('float pe = Mk.r, ch = Mk.g, ye = Mk.b, br = Mk.a;\nfloat r = lerp(MR, RugPeau - br * Brillance, pe);\nr = lerp(r, RugCheveux, ch);\nreturn lerp(r, RugYeux, ye);',
                 CO.CMOT_FLOAT1, [('Mk', (cMk, 'RGBA')), ('MR', (cMR, 'G')), ('RugPeau', (p['RugPeau'], '')), ('Brillance', (p['Brillance'], '')),
                                  ('RugCheveux', (p['RugCheveux'], '')), ('RugYeux', (p['RugYeux'], ''))], -300, 0)
    spec = custom('float pe = Mk.r, ch = Mk.g, ye = Mk.b, br = Mk.a;\nfloat s = lerp(0.5, lerp(SpecPeau, SpecBrille, br), pe);\ns = lerp(s, SpecCheveux, ch);\nreturn lerp(s, SpecYeux, ye);',
                  CO.CMOT_FLOAT1, [('Mk', (cMk, 'RGBA')), ('SpecPeau', (p['SpecPeau'], '')), ('SpecBrille', (p['SpecBrille'], '')),
                                   ('SpecCheveux', (p['SpecCheveux'], '')), ('SpecYeux', (p['SpecYeux'], ''))], -300, 200)
    nrm = custom('float3 a = N0;\nfloat3 b = lerp(float3(0,0,1), NP, saturate(Mk.r * (1 - Mk.b) * FP));\nfloat3 c = lerp(float3(0,0,1), NC, saturate(Mk.g * FM));\nreturn normalize(float3(a.xy + b.xy + c.xy, a.z * b.z * c.z));',
                 CO.CMOT_FLOAT3, [('N0', (cN, 'RGB')), ('NP', (cPo, 'RGB')), ('NC', (cCh, 'RGB')), ('Mk', (cMk, 'RGBA')), ('FP', (p['ForcePores'], '')), ('FM', (p['ForceMeches'], ''))], -300, 450)
    met = custom('return MR * (1 - Mk.r) * (1 - Mk.g);', CO.CMOT_FLOAT1, [('MR', (cMR, 'B')), ('Mk', (cMk, 'RGBA'))], -300, -150)
    sss = custom('return saturate(Mk.r * (1 - Mk.b) * F);', CO.CMOT_FLOAT1, [('Mk', (cMk, 'RGBA')), ('F', (p['ForceSSS'], ''))], -300, 650)
    MP = unreal.MaterialProperty
    MEL.connect_material_property(cCoul, 'RGB', MP.MP_BASE_COLOR)
    MEL.connect_material_property(met, '', MP.MP_METALLIC)
    MEL.connect_material_property(rug, '', MP.MP_ROUGHNESS)
    MEL.connect_material_property(spec, '', MP.MP_SPECULAR)
    MEL.connect_material_property(nrm, '', MP.MP_NORMAL)
    MEL.connect_material_property(sss, '', MP.MP_OPACITY)
    MEL.recompile_material(m); B.save_loaded_asset(m); L('matériau', m.get_path_name())
    mich = DP + '/MI_Casa_PeauJoueur'
    if B.does_asset_exist(mich): mi = unreal.load_asset(mich)
    else: mi = AT.create_asset('MI_Casa_PeauJoueur', DP, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, m); B.save_loaded_asset(mi)
    # --- affectation (section du corps seulement)
    sk = unreal.load_asset(DN + '/morocco_peau')
    ms = sk.get_editor_property('materials')
    for i in range(len(ms)):
        nom = str(ms[i].get_editor_property('material_slot_name')); L('slot', i, nom, ms[i].get_editor_property('material_interface').get_path_name())
        if 'tshirt' not in nom.lower():
            x = ms[i]; x.set_editor_property('material_interface', mi); ms[i] = x; L('  -> MI_Casa_PeauJoueur')
    sk.modify(); sk.set_editor_property('materials', ms); L('sauvé', B.save_loaded_asset(sk, False))
    L('vérif', [x.get_editor_property('material_interface').get_name() for x in unreal.load_asset(DN + '/morocco_peau').get_editor_property('materials')])
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    L('FINI')
except Exception:
    L('ERREUR', traceback.format_exc())
LOG.close()
