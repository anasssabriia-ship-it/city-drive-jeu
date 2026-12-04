# Étape « nuit » (2026-12-01, plan Sleeping Dogs P1) : assets Unreal. Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/nuit/unreal_nuit.py
# CASA_NUIT_ETAPES=mpc,sphere,halo,fenetres,caniveau (défaut : toutes)
#  - mpc      : /Game/Casa/Lumiere/MPC_Casa_Nuit (Actif = 0 par défaut : rien ne change tant que le jeu ne l'allume pas)
#  - sphere   : SM_Casa_HaloSphere (copie de /Engine/BasicShapes/Sphere, cuite avec /Game/Casa/Lumiere)
#  - halo     : M_Casa_HaloLampe (additif, non éclairé, instances) : halo doux autour des têtes de lampadaires
#  - fenetres : M_Casa_FenetresNuit (post-process avant le bloom) : texels sombres des façades au-dessus de 4 m allumés
#               par cellules de 3,2 x 3,1 m tirées au sort (30-50 %), teintes chaudes / froides ; PAS de pièces en parallaxe
#  - caniveau : M_Casa_Caniveau = copie de M_Casa_Maitre dont la rugosité / la couleur deviennent mouillées la nuit
#               (plaques humides) et sous la pluie ; M_MR_Caniveau (bande de caniveau le long des bordures) y est rattaché.
#               Sauvegarde .avant_nuit de M_MR_Caniveau.uasset ; restaurer : CASA_NUIT_ETAPES=restaurer_caniveau
import os, shutil
import unreal
ETAPES = os.environ.get('CASA_NUIT_ETAPES', 'mpc,sphere,halo,fenetres,caniveau,vitrines').split(',')
LUM = '/Game/Casa/Lumiere'
outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
journal = []
def log(*a):
    t = '[nuit] ' + ' '.join(str(x) for x in a); unreal.log(t); journal.append(t)
def sauver_fichier(chemin_jeu):
    f = r'C:\dev\Casa\Content' + chemin_jeu[len('/Game'):].replace('/', '\\') + '.uasset'
    if os.path.exists(f) and not os.path.exists(f + '.avant_nuit'): shutil.copy2(f, f + '.avant_nuit'); log('sauvegarde', f + '.avant_nuit')
def custom(m, code, entrees, sortie, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property('code', code); e.set_editor_property('output_type', sortie)
    lst = []
    for n in entrees:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); lst.append(ci)
    e.set_editor_property('inputs', lst)
    return e
F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1; F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
def nouveau_materiau(nom):
    chemin = LUM + '/' + nom
    if biblio.does_asset_exist(chemin): biblio.delete_asset(chemin)
    return outils.create_asset(nom, LUM, unreal.Material, unreal.MaterialFactoryNew())
def ps(m, nom, v, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y); e.set_editor_property('parameter_name', nom); e.set_editor_property('default_value', v); return e
def pv(m, nom, v, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y); e.set_editor_property('parameter_name', nom); e.set_editor_property('default_value', unreal.LinearColor(*v)); return e

# ---------------------------------------------------------------- MPC
MPC = LUM + '/MPC_Casa_Nuit'
def mpc():
    if biblio.does_asset_exist(MPC): return unreal.load_asset(MPC)
    c = outils.create_asset('MPC_Casa_Nuit', LUM, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    lst = []
    for nom, v in (('Actif', 0.0), ('Humide', 0.6)):
        p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', nom); p.set_editor_property('default_value', v); lst.append(p)
    c.set_editor_property('scalar_parameters', lst)
    biblio.save_loaded_asset(c)
    log('MPC créé', MPC)
    return c
collection = mpc() if any(e in ETAPES for e in ('mpc', 'caniveau')) else None
METEO = unreal.load_asset('/Game/Casa/Effets/MPC_Casa_Meteo')
def pc(m, col, nom, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property('collection', col); e.set_editor_property('parameter_name', nom); return e

# ---------------------------------------------------------------- sphère du halo
if 'sphere' in ETAPES:
    c = LUM + '/SM_Casa_HaloSphere'
    if not biblio.does_asset_exist(c):
        biblio.duplicate_asset('/Engine/BasicShapes/Sphere', c)
    sm = unreal.load_asset(c)
    try:
        bs = sm.get_editor_property('body_setup')
        if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    except Exception: pass
    biblio.save_loaded_asset(sm, False); log('sphère', c, sm is not None)

# ---------------------------------------------------------------- halo des lampadaires
HALO_HLSL = r'''
// N : normale du sommet, V : vers la caméra ; coeur doux, bords nuls (sphère vue de partout)
float d = saturate(dot(normalize(N), normalize(V)));
return C * F * (pow(d, E) * 0.85 + pow(d, E * 6.0) * 0.6);
'''
if 'halo' in ETAPES:
    m = nouveau_materiau('M_Casa_HaloLampe')
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    n = E(unreal.MaterialExpressionVertexNormalWS, -900, 0)
    v = E(unreal.MaterialExpressionCameraVectorWS, -900, 100)
    col = pv(m, 'Couleur', (1.0, 0.62, 0.30, 1.0), -900, 200)
    f = ps(m, 'Force', 6.0, -900, 300)
    ex = ps(m, 'Exposant', 2.5, -900, 400)
    cu = custom(m, HALO_HLSL, ['N', 'V', 'C', 'F', 'E'], F3, -550, 100)
    for a, b in ((n, 'N'), (v, 'V'), (col, 'C'), (f, 'F'), (ex, 'E')): mel.connect_material_expressions(a, '', cu, b)
    df = E(unreal.MaterialExpressionDepthFade, -550, 350)
    df.set_editor_property('fade_distance_default', 60.0)
    mul = E(unreal.MaterialExpressionMultiply, -250, 150)
    mel.connect_material_expressions(cu, '', mul, 'A'); mel.connect_material_expressions(df, '', mul, 'B')
    mel.connect_material_property(mul, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # (2026-12-02) halo plus gros au loin (sinon un point d'un pixel), jusqu'à x2,5 : fait ici (WPO) et plus en C++
    wp = E(unreal.MaterialExpressionWorldPosition, -900, 600)
    wp.set_editor_property('world_position_shader_offset', unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    op = E(unreal.MaterialExpressionObjectPositionWS, -900, 700)
    cp = E(unreal.MaterialExpressionCameraPositionWS, -900, 800)
    cr = ps(m, 'Croissance', 25000.0, -900, 900)
    wpo = custom(m, 'float3 r = WP - OP; return r * min(length(OP - CP) / max(C, 1.0), 1.5);', ['WP', 'OP', 'CP', 'C'], F3, -550, 700)
    for a_, n_ in ((wp, 'WP'), (op, 'OP'), (cp, 'CP'), (cr, 'C')): mel.connect_material_expressions(a_, '', wpo, n_)
    mel.connect_material_property(wpo, '', unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    mel.recompile_material(m); biblio.save_loaded_asset(m); log('halo OK')

# ---------------------------------------------------------------- fenêtres allumées (post-process)
FENETRES_HLSL = r'''
// S : scène (pré-exposée), BC : couleur de base, WN : normale monde, D : profondeur (cm), P : position monde (cm)
// A : x Force, y part allumée, z seuil de luminance de la couleur de base ; SolZ : sol du joueur (cm)
// B : x largeur de cellule (cm), y hauteur d'étage (cm), z distance max (cm) ; Att : distance d'atténuation (cm)
float3 c = S.rgb;
float Dp = D.r;
if (A.x <= 0.0 || Dp > B.z) return c;
float3 n = normalize(WN.xyz);
float vert = 1.0 - smoothstep(0.2, 0.35, abs(n.z));
if (vert <= 0.0) return c;
float3 bc = BC.rgb;
float lum = dot(bc, float3(0.3, 0.59, 0.11));
float mx = max(bc.r, max(bc.g, bc.b)), mn = min(bc.r, min(bc.g, bc.b));
float sat = (mx - mn) / max(mx, 0.02);
float zr = (P.z - SolZ) / 100.0;
float m = vert * (1.0 - smoothstep(A.z, A.z * 1.6, lum)) * smoothstep(5.2, 5.8, zr) * (1.0 - smoothstep(0.28, 0.5, sat));
if (m <= 0.001) return c;
// (v2) motif de fenêtre : un mur clair doit entourer le texel sombre à ~1,2 m dans au moins 3 directions sur 4
// (gauche, droite, haut, bas). Les grands pans sombres (dessous d'auvent du café Aria, arcades, scans très sombres)
// n'ont pas de bord clair sur les côtés : exclus.
float3 w3 = float3(0.3, 0.59, 0.11);
float refl = max(lum * 2.5, A.z * 1.6);
float nb = step(refl, dot(N1.rgb, w3)) + step(refl, dot(N2.rgb, w3)) + step(refl, dot(N3.rgb, w3)) + step(refl, dot(N4.rgb, w3));
if (nb < 2.5) return c;
// cellule « fenêtre / pièce » : grille du monde 3D (indépendante de la normale, qui porte les normal maps)
float3 cel = floor(float3(P.x / B.x, P.y / B.x, P.z / B.y));
float h1 = frac(sin(dot(cel, float3(12.9898, 78.233, 37.719))) * 43758.5453);
if (h1 > A.y) return c;
float h2 = frac(h1 * 91.37 + 0.123);
float h3 = frac(h1 * 57.13 + 0.71);
float3 col = h2 < 0.42 ? float3(1.0, 0.62, 0.30)      // tungstène / sodium intérieur
           : h2 < 0.74 ? float3(1.0, 0.78, 0.52)      // blanc chaud
           : h2 < 0.92 ? float3(0.80, 0.90, 1.0)      // néon froid
           :             float3(0.45, 0.62, 1.0);     // télévision
float fv = frac(P.z / B.y);
// fenêtre dans la cellule : un rectangle (les grandes taches sombres des scans deviennent des fenêtres, pas des pans entiers)
float fu = frac(dot(P.xy, normalize(float2(-n.y, n.x) + 1e-4)) / B.x);
float fx = max(frac(P.x / B.x), 0.0); float fy = frac(P.y / B.x);
float ax = abs(n.x) > abs(n.y) ? fy : fx;
float rect = smoothstep(0.12, 0.2, ax) * (1.0 - smoothstep(0.8, 0.88, ax)) * smoothstep(0.18, 0.26, fv) * (1.0 - smoothstep(0.86, 0.93, fv));
m *= rect;
float k = A.x * lerp(0.35, 1.2, h3) * m * lerp(0.75, 1.05, smoothstep(0.1, 0.8, fv)) * exp(-Dp / Att);
return c + col * k * View.PreExposure;
'''
def localisation_avant_bloom():
    # (avant le DOF : encore à la résolution de rendu, avant l'agrandissement TSR ; « avant le bloom » lisait
    # PostProcessInput0 décalé : cadre de texture parasite au bord de l'image)
    for nom in ('BL_SCENE_COLOR_BEFORE_DOF', 'BL_SCENE_COLOR_BEFORE_BLOOM', 'BL_SceneColorBeforeBloom', 'BL_BEFORE_BLOOM'):
        if hasattr(unreal.BlendableLocation, nom): return getattr(unreal.BlendableLocation, nom)
    log('BlendableLocation disponibles :', [x for x in dir(unreal.BlendableLocation) if x.startswith('BL')])
    return None
def scene_tex(m, ident, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, x, y)
    e.set_editor_property('scene_texture_id', getattr(unreal.SceneTextureId, ident)); return e
if 'fenetres' in ETAPES:
    m = nouveau_materiau('M_Casa_FenetresNuit')
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
    loc = localisation_avant_bloom()
    if loc is not None: m.set_editor_property('blendable_location', loc)
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    s = scene_tex(m, 'PPI_POST_PROCESS_INPUT0', -900, 0)
    bc = scene_tex(m, 'PPI_BASE_COLOR', -900, 120)
    wn = scene_tex(m, 'PPI_WORLD_NORMAL', -900, 240)
    d = scene_tex(m, 'PPI_SCENE_DEPTH', -900, 360)
    p = E(unreal.MaterialExpressionWorldPosition, -900, 480)
    a = pv(m, 'A', (0.0, 0.4, 0.07, 0.0), -900, 600)
    b = pv(m, 'B', (320.0, 310.0, 60000.0, 0.0), -900, 720)
    solz = ps(m, 'SolZ', 0.0, -900, 840)
    att = ps(m, 'Att', 45000.0, -900, 960)
    cu = custom(m, FENETRES_HLSL, ['S', 'BC', 'WN', 'D', 'P', 'A', 'B', 'SolZ', 'Att', 'N1', 'N2', 'N3', 'N4'], F3, -450, 300)
    ecran = E(unreal.MaterialExpressionScreenPosition, -1500, 1100)
    for k, (dx, dy) in enumerate(((-1, 0), (1, 0), (0, -1), (0, 1))):
        off = custom(m, '''float r = 120.0 / max(D.r, 50.0);
float2 o = float2(%d.0 * r * View.ViewToClip[0][0], %d.0 * r * View.ViewToClip[1][1]) * 0.5;
return UV + clamp(o, -0.15, 0.15);''' % (dx, dy),
                     ['UV', 'D'], unreal.CustomMaterialOutputType.CMOT_FLOAT2, -1250, 1100 + 120 * k)
        mel.connect_material_expressions(ecran, '', off, 'UV'); mel.connect_material_expressions(d, 'Color', off, 'D')
        nt = scene_tex(m, 'PPI_BASE_COLOR', -1000, 1100 + 120 * k)
        mel.connect_material_expressions(off, '', nt, 'UVs')
        mel.connect_material_expressions(nt, 'Color', cu, 'N%d' % (k + 1))
    for e_, nom in ((s, 'S'), (bc, 'BC'), (wn, 'WN'), (d, 'D')): mel.connect_material_expressions(e_, 'Color', cu, nom)
    for e_, nom in ((p, 'P'), (a, 'A'), (b, 'B'), (solz, 'SolZ'), (att, 'Att')): mel.connect_material_expressions(e_, '', cu, nom)
    mel.connect_material_property(cu, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); biblio.save_loaded_asset(m); log('fenêtres OK, localisation', loc)

# ---------------------------------------------------------------- caniveau mouillé
MASQUE_HLSL = r'''
// P : pluie (0-1), N : nuit (0/1), A : actif (MPC_Casa_Nuit), H : humidité de nuit, W : position monde (cm)
if (A <= 0.0 || (P <= 0.0 && N <= 0.0)) return 0.0;
float2 g = W.xy / 140.0;
float2 i = floor(g), f = frac(g); f = f * f * (3.0 - 2.0 * f);
float h00 = frac(sin(dot(i, float2(127.1, 311.7))) * 43758.5453);
float h10 = frac(sin(dot(i + float2(1, 0), float2(127.1, 311.7))) * 43758.5453);
float h01 = frac(sin(dot(i + float2(0, 1), float2(127.1, 311.7))) * 43758.5453);
float h11 = frac(sin(dot(i + float2(1, 1), float2(127.1, 311.7))) * 43758.5453);
float nz = lerp(lerp(h00, h10, f.x), lerp(h01, h11, f.x), f.y);
float nuit = N * H * smoothstep(0.3, 0.6, nz);
return A * saturate(max(P * lerp(0.8, 1.0, nz), nuit));
'''
if 'caniveau' in ETAPES:
    SOURCE = '/Game/Casa/Materiaux/M_Casa_Maitre'; CIBLE = '/Game/Casa/Materiaux/M_Casa_Caniveau'
    if biblio.does_asset_exist(CIBLE): biblio.delete_asset(CIBLE)
    m = biblio.duplicate_asset(SOURCE, CIBLE)
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    r0 = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_ROUGHNESS)
    b0 = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_BASE_COLOR)
    pl = pc(m, METEO, 'Pluie', -1400, 2000); nu = pc(m, METEO, 'Nuit', -1400, 2100)
    ac = pc(m, collection, 'Actif', -1400, 2200); hu = pc(m, collection, 'Humide', -1400, 2300)
    w = E(unreal.MaterialExpressionWorldPosition, -1400, 2400)
    mq = custom(m, MASQUE_HLSL, ['P', 'N', 'A', 'H', 'W'], F1, -1000, 2200)
    for e_, nom in ((pl, 'P'), (nu, 'N'), (ac, 'A'), (hu, 'H'), (w, 'W')): mel.connect_material_expressions(e_, '', mq, nom)
    cr = custom(m, 'return lerp(R, lerp(0.40, 0.07, saturate(P)), M);', ['R', 'P', 'M'], F1, -600, 2000)
    mel.connect_material_expressions(r0, '', cr, 'R'); mel.connect_material_expressions(pl, '', cr, 'P'); mel.connect_material_expressions(mq, '', cr, 'M')
    cb = custom(m, 'return B * lerp(1.0, lerp(0.78, 0.55, saturate(P)), M);', ['B', 'P', 'M'], F3, -600, 2200)
    mel.connect_material_expressions(b0, '', cb, 'B'); mel.connect_material_expressions(pl, '', cb, 'P'); mel.connect_material_expressions(mq, '', cb, 'M')
    mel.connect_material_property(cr, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(cb, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m); biblio.save_loaded_asset(m)
    CAN = '/Game/Casa/Materiaux/M_MR_Caniveau'
    sauver_fichier(CAN)
    mi = unreal.load_asset(CAN)
    mi.set_editor_property('parent', m)
    mel.update_material_instance(mi); biblio.save_loaded_asset(mi, False)
    log('caniveau OK : M_MR_Caniveau ->', mi.get_editor_property('parent').get_path_name())

# ---------------------------------------------------------------- vitrines zb_*1 (étape rues) : correction de compilation
# Le HLSL des vitrines v2 (tools/rues_facades/unreal_rue.py) déclarait deux variables « v » (float puis float3) : les 10
# matériaux zb_*1 ne compilaient pas (« Default Material will be used in game »). On renomme la première.
if 'vitrines' in ETAPES:
    for chemin in sorted(biblio.list_assets('/Game/Casa/Batiments/_Materiaux', recursive=False, include_folder=False)):
        base = chemin.split('.')[0]; nom = base.split('/')[-1]
        if not nom.startswith('zb_'): continue
        m = unreal.load_asset(base)
        if not isinstance(m, unreal.Material): continue
        em = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        a_voir = [em] if em else []
        corrige = False
        while a_voir:
            e = a_voir.pop()
            if e is None: continue
            if e.get_class().get_name() == 'MaterialExpressionCustom':
                code = e.get_editor_property('code')
                if 'float v = frac(UV.y);' in code:
                    code = code.replace('float v = frac(UV.y);', 'float vu = frac(UV.y);').replace('step(VMin, v) * step(v, VMax)', 'step(VMin, vu) * step(vu, VMax)')
                    e.set_editor_property('code', code); corrige = True
                continue
            try: a_voir += list(mel.get_inputs_for_material_expression(m, e))
            except Exception: pass
        if corrige:
            sauver_fichier(base)
            mel.recompile_material(m); biblio.save_loaded_asset(m); log('vitrine corrigée :', nom)
if 'restaurer_caniveau' in ETAPES:
    mi = unreal.load_asset('/Game/Casa/Materiaux/M_MR_Caniveau')
    mi.set_editor_property('parent', unreal.load_asset('/Game/Casa/Materiaux/M_Casa_Maitre'))
    mel.update_material_instance(mi); biblio.save_loaded_asset(mi, False); log('caniveau restauré (parent M_Casa_Maitre)')
log('FINI')
open(r'C:\dev\game\tools\nuit\unreal_nuit.txt', 'w', encoding='utf8').write('\n'.join(journal))
