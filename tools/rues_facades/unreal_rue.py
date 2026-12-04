# Étape « rues et façades » (2026-12-01) : assets Unreal. Commandlet :
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/rues_facades/unreal_rue.py
# CASA_RUE_ETAPES=kit,interieurs,usure,mpc,vitrines (défaut : toutes).
#  - kit        : assets/rues_facades/kit/*.glb -> /Game/Casa/Rue/Kit/SM_<nom> (clim, applique, compteur, ...)
#  - interieurs : assets/rues_facades/interieurs/*.glb -> /Game/Casa/Rue/Interieurs/SM_boutique_<k> (pack 99.Miles CC BY)
#  - usure      : décalque M_Casa_Usure (bande de saleté au pied des murs, coulures, patine ; masque par normale)
#  - mpc        : MPC_Casa_Rue (UsureForce, VitrineLum) réglé par le jeu (ACasaRue, Donnees/rue.ini)
#  - vitrines   : intérieur « peint en profondeur » (interior mapping, atlas des boutiques) ajouté aux texels sombres
#                 sous 4 m des matériaux de rez-de-chaussée : M_Casa_Maitre (interrupteur statique « Vitrine », allumé
#                 sur les instances des façades de boutiques v3) et les matériaux des blocs indépendants zb_*.
#                 Sauvegardes .avant_rue des .uasset modifiés (C:\dev\Casa\Content\...).
import os, sys, shutil, glob
import unreal
sys.path.insert(0, r'C:\dev\game\tools\unreal')
J = r'C:\dev\game'
ETAPES = os.environ.get('CASA_RUE_ETAPES', 'kit,interieurs,usure,mpc,vitrines').split(',')
if 'atlas' in ETAPES: pass   # (étape seule : réimporte l'atlas T_Casa_Boutiques, voir plus bas)
RUE = '/Game/Casa/Rue'
outils = unreal.AssetToolsHelpers.get_asset_tools()
biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
def log(*a): unreal.log('[rue] ' + ' '.join(str(x) for x in a))
def sauver_fichier(chemin_jeu):
    """copie .avant_rue du .uasset d'un asset (une seule fois)"""
    f = r'C:\dev\Casa\Content' + chemin_jeu[len('/Game'):].replace('/', '\\') + '.uasset'
    if os.path.exists(f) and not os.path.exists(f + '.avant_rue'): shutil.copy2(f, f + '.avant_rue')

# ---------------------------------------------------------------- kit et intérieurs
if 'kit' in ETAPES or 'interieurs' in ETAPES:
    import import_ville as iv
    iv.REFAIRE = True
    for etape, dossier, cible in (('kit', 'kit', RUE + '/Kit'), ('interieurs', 'interieurs', RUE + '/Interieurs')):
        if etape not in ETAPES: continue
        for f in sorted(glob.glob(os.path.join(J, 'assets', 'rues_facades', dossier, '*.glb'))):
            nom = 'SM_' + os.path.splitext(os.path.basename(f))[0]
            sm = iv.importer_glb(f, cible, nom, avec_materiaux=True, nanite=False)
            if sm:
                # petites pièces : pas de collision, ombres gardées
                try:
                    bs = sm.get_editor_property('body_setup')
                    if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
                except Exception: pass
                biblio.save_loaded_asset(sm)
            log(etape, nom, 'ok' if sm else 'ÉCHEC')
        # (commandlet : les matériaux et textures importés avec le maillage restent en mémoire si on ne les enregistre pas)
        biblio.save_directory(cible, only_if_is_dirty=False, recursive=True)
        log(etape, 'dossier enregistré', cible, len(biblio.list_assets(cible, recursive=True, include_folder=False)), 'assets')

# ---------------------------------------------------------------- MPC
MPC = RUE + '/MPC_Casa_Rue'
def mpc():
    if biblio.does_asset_exist(MPC): return unreal.load_asset(MPC)
    c = outils.create_asset('MPC_Casa_Rue', RUE, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    ps = []
    for nom, v in (('UsureForce', 1.0), ('VitrineLum', 1.0)):
        p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', nom); p.set_editor_property('default_value', v); ps.append(p)
    c.set_editor_property('scalar_parameters', ps)
    biblio.save_loaded_asset(c)
    return c
if 'mpc' in ETAPES or 'usure' in ETAPES or 'vitrines' in ETAPES:
    collection = mpc(); log('MPC', collection.get_path_name())

def param_collection(m, nom, x, y, dans_fonction=None):
    e = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property('collection', collection)
    e.set_editor_property('parameter_name', nom)
    return e

def custom(m, code, entrees, sortie, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property('code', code)
    e.set_editor_property('output_type', sortie)
    lst = []
    for n in entrees:
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', n); lst.append(ci)
    e.set_editor_property('inputs', lst)
    return e

# ---------------------------------------------------------------- décalque d'usure
USURE_HLSL = r'''
struct Outils {
  float h(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
    return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + float2(1, 1)), f.x), f.y); }
  float fbm(float2 p) { return 0.5 * n(p) + 0.3 * n(p * 2.03 + 7.1) + 0.2 * n(p * 4.11 + 3.7); }
};
Outils o;
// DC (couleur du décalque, float3) : r = sol (m, z monde), g = graine, b = haut de la façade (m)
float3 ax = normalize(float3(A.xy, 0) + 1e-5);
// normale du GBuffer (reprojetée en DBuffer) ; si elle manque, on suppose un mur face au décalque
float3 Nw = dot(N.xyz, N.xyz) > 0.25 ? normalize(N.xyz) : -ax;
float vert = 1 - smoothstep(0.30, 0.55, abs(Nw.z));
float face = smoothstep(0.50, 0.80, abs(dot(Nw.xy, ax.xy)));
float msk = vert * face * smoothstep(0.0, 0.03, UV.y) * smoothstep(1.0, 0.97, UV.y);
float h = P.z * 0.01 - DC.r;
float top = DC.b - DC.r;
float2 t2 = float2(-ax.y, ax.x);
float u = dot(P.xy * 0.01, t2) + DC.g * 997.0;
// bande de saleté / humidité au pied du mur (0,3 à 0,8 m, bord irrégulier)
float bord = 0.30 + 0.50 * o.fbm(float2(u * 0.35, 3.1));
float bande = (1 - smoothstep(bord - 0.25, bord + 0.05, h)) * (0.55 + 0.45 * o.fbm(float2(u * 2.3, h * 2.0)));
bande = saturate(bande + (1 - smoothstep(0.0, 0.12, h)) * 0.35) * step(-0.08, h);
// coulures sous les appuis de fenêtres (étages de 3,1 m à partir de 3,4 m, appui à 0,95 m du plancher)
float etage = 3.1;
float hl = h - 3.4;
float fe = frac(hl / etage) * etage;
float d = (fe < 0.95) ? (0.95 - fe) : (0.95 + etage - fe);
float col = floor(u / 1.1);
float hc = o.h(float2(col, floor(hl / etage) + DC.g * 13.0));
float L = 0.35 + 1.2 * hc * hc;
float stries = o.n(float2(u * 7.0, h * 0.4));
float coul = smoothstep(0.66, 0.88, stries) * (1 - smoothstep(0.0, L, d)) * step(0.4, hc) * step(3.3, h);
// coulures sous l'acrotère (haut de la façade)
float dt = top - h;
float coulH = smoothstep(0.55, 0.85, o.n(float2(u * 5.0, h * 0.25))) * (1 - smoothstep(0.0, 0.8 + 1.6 * o.n(float2(u * 1.3, 2.0)), dt)) * step(0.0, dt) * step(3.0, h);
// patine (très légère, un peu plus jaune vers le haut)
float pat = o.fbm(float2(u * 0.15, h * 0.2));
float aB = bande * 0.58, aC = max(coul, coulH) * 0.17, aP = (0.012 + 0.028 * pat) * saturate(0.4 + h / 15.0);
float3 cB = float3(0.15, 0.13, 0.10), cC = float3(0.23, 0.21, 0.18), cP = float3(0.55, 0.49, 0.38);
float s = aB + aC + aP + 1e-4;
float3 c = (cB * aB + cC * aC + cP * aP) / s;
float a = 1 - (1 - aB) * (1 - aC) * (1 - aP);
if (F > 5.0) return float4(1, 0, 0, msk * 0.8);   // diagnostic (UsureForce > 5) : pan entier en rouge
return float4(c, saturate(a * msk * (0.8 + 0.4 * frac(DC.g * 7.31)) * F));
'''
if 'usure' in ETAPES:
    chemin = RUE + '/M_Casa_Usure'
    if biblio.does_asset_exist(chemin): sauver_fichier(chemin); biblio.delete_asset(chemin)
    m = outils.create_asset('M_Casa_Usure', RUE, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_DEFERRED_DECAL)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    try: m.set_editor_property('decal_blend_mode', unreal.DecalBlendMode.DBM_DBUFFER_TRANSLUCENT_COLOR_ROUGHNESS)
    except Exception as e: log('(decal_blend_mode :', e, ')')
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    pos = E(unreal.MaterialExpressionWorldPosition, -900, -200)
    st = E(unreal.MaterialExpressionSceneTexture, -900, 0); st.set_editor_property('scene_texture_id', unreal.SceneTextureId.PPI_WORLD_NORMAL)
    ori = E(unreal.MaterialExpressionObjectOrientation, -900, 150)
    dc = E(unreal.MaterialExpressionDecalColor, -900, 300)
    uv = E(unreal.MaterialExpressionTextureCoordinate, -900, 450)
    f = param_collection(m, 'UsureForce', -900, 600)
    cu = custom(m, USURE_HLSL, ['P', 'N', 'A', 'DC', 'UV', 'F'], unreal.CustomMaterialOutputType.CMOT_FLOAT4, -500, 0)
    mel.connect_material_expressions(pos, '', cu, 'P'); mel.connect_material_expressions(st, 'Color', cu, 'N')
    mel.connect_material_expressions(ori, '', cu, 'A'); mel.connect_material_expressions(dc, '', cu, 'DC')
    mel.connect_material_expressions(uv, '', cu, 'UV'); mel.connect_material_expressions(f, '', cu, 'F')
    rgb = E(unreal.MaterialExpressionComponentMask, -200, -100); rgb.set_editor_property('r', True); rgb.set_editor_property('g', True); rgb.set_editor_property('b', True)
    al = E(unreal.MaterialExpressionComponentMask, -200, 100); al.set_editor_property('a', True)
    mel.connect_material_expressions(cu, '', rgb, ''); mel.connect_material_expressions(cu, '', al, '')
    rug = E(unreal.MaterialExpressionConstant, -200, 250); rug.set_editor_property('r', 0.9)
    mel.connect_material_property(rgb, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rug, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(al, '', unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    biblio.save_loaded_asset(m)
    log('M_Casa_Usure créé ; domaine', m.get_editor_property('material_domain'), 'mélange', m.get_editor_property('blend_mode'))

# ---------------------------------------------------------------- vitrines (interior mapping)
VITRINE_HLSL = r'''
// R : position relative à la caméra (cm), P : position monde (cm), N : normale du sommet, BC : couleur de base,
// Tex : atlas 4 x 2 des boutiques (rendus « une perspective, fond à mi-taille »), Lum : MPC VitrineLum
float lum = dot(BC, float3(0.3, 0.59, 0.11));
float3 n = normalize(N + float3(0, 0, 1e-4));
float z = P.z * 0.01;
float vu = frac(UV.y);
float m = step(VMin, vu) * step(vu, VMax) * (1 - smoothstep(0.25, 0.4, abs(n.z))) * (1 - smoothstep(Seuil, Seuil * 1.8, lum)) * (1 - smoothstep(3.2, 3.5, z)) * step(0.15, z);
if (m <= 0.001 || Lum <= 0.0) return float3(0, 0, 0);
float3 t = normalize(float3(-n.y, n.x, 0));
float3 v = normalize(R);
float W = 400.0, H = 380.0, D = 320.0;
float px_ = dot(P.xyz, t) / W, py_ = P.z / H;
float3 r = float3(dot(v, t) / W, v.z / H, dot(v, -n) / D);
float3 o = float3(frac(px_), frac(py_), 0);
float tx = (r.x > 0 ? (1 - o.x) : -o.x) / (abs(r.x) > 1e-6 ? r.x : 1e-6);
float ty = (r.y > 0 ? (1 - o.y) : -o.y) / (abs(r.y) > 1e-6 ? r.y : 1e-6);
float tz = 1.0 / max(r.z, 1e-6);
float tt = min(min(tx, ty), tz);
float3 hit = saturate(o + r * tt);
float2 uv = 0.5 + (hit.xy - 0.5) / (1 + hit.z);
float2 cell = floor(float2(px_, py_));
float k = floor(frac(sin(dot(cell + float2(floor(dot(P.xyz, n) / 300.0), 0), float2(12.9898, 78.233))) * 43758.5453) * 8.0);
float2 at = float2((fmod(k, 4.0) + uv.x) / 4.0, (floor(k / 4.0) + 1 - uv.y) / 2.0);
float3 c = Texture2DSampleLevel(Tex, TexSampler, at, 0).rgb;
return c * Lum * m * (0.65 + 0.35 * (1 - hit.z));
'''
ATLAS = RUE + '/T_Casa_Boutiques'
def atlas():
    if biblio.does_asset_exist(ATLAS): return unreal.load_asset(ATLAS)
    t = unreal.AssetImportTask(); t.filename = J + r'\assets\interiors\shops_atlas.jpg'; t.destination_path = RUE; t.destination_name = 'T_Casa_Boutiques'
    t.automated = True; t.replace_existing = True
    t.save = True
    outils.import_asset_tasks([t])
    tex = unreal.load_asset(ATLAS)
    if tex: biblio.save_loaded_asset(tex, False)
    log('atlas des boutiques', 'importé' if tex else 'ÉCHEC')
    return tex

def ajouter_vitrine(m, bc_noeud, bc_sortie, em_noeud, em_sortie, interrupteur):
    """branche l'intérieur sur l'émissif du matériau m (BC = couleur de base) ; interrupteur : paramètre statique"""
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    rel = E(unreal.MaterialExpressionWorldPosition, -1500, 1500)
    rel.set_editor_property('world_position_shader_offset', unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    pos = E(unreal.MaterialExpressionWorldPosition, -1500, 1600)
    nor = E(unreal.MaterialExpressionVertexNormalWS, -1500, 1700)
    tex = E(unreal.MaterialExpressionTextureObject, -1500, 1800); tex.set_editor_property('texture', atlas())
    lum = param_collection(m, 'VitrineLum', -1500, 1950)
    seuil = E(unreal.MaterialExpressionScalarParameter, -1500, 2050); seuil.set_editor_property('parameter_name', 'VitrineSeuil'); seuil.set_editor_property('default_value', 0.075)
    uvn = E(unreal.MaterialExpressionTextureCoordinate, -1500, 2150)
    vmin = E(unreal.MaterialExpressionScalarParameter, -1500, 2250); vmin.set_editor_property('parameter_name', 'VitrineVMin'); vmin.set_editor_property('default_value', BANDE[0])
    vmax = E(unreal.MaterialExpressionScalarParameter, -1500, 2350); vmax.set_editor_property('parameter_name', 'VitrineVMax'); vmax.set_editor_property('default_value', BANDE[1])
    cu = custom(m, VITRINE_HLSL, ['R', 'P', 'N', 'BC', 'Tex', 'Lum', 'Seuil', 'UV', 'VMin', 'VMax'], unreal.CustomMaterialOutputType.CMOT_FLOAT3, -1100, 1700)
    for e, n in ((rel, 'R'), (pos, 'P'), (nor, 'N'), (tex, 'Tex'), (lum, 'Lum'), (seuil, 'Seuil'), (uvn, 'UV'), (vmin, 'VMin'), (vmax, 'VMax')): mel.connect_material_expressions(e, '', cu, n)
    mel.connect_material_expressions(bc_noeud, bc_sortie, cu, 'BC')
    plus = E(unreal.MaterialExpressionAdd, -800, 1600)
    if em_noeud: mel.connect_material_expressions(em_noeud, em_sortie, plus, 'A')
    else:
        z = E(unreal.MaterialExpressionConstant3Vector, -1100, 1550); mel.connect_material_expressions(z, '', plus, 'A')
    mel.connect_material_expressions(cu, '', plus, 'B')
    sortie = plus
    if interrupteur:
        sw = E(unreal.MaterialExpressionStaticSwitchParameter, -600, 1500)
        sw.set_editor_property('parameter_name', 'Vitrine'); sw.set_editor_property('default_value', False)
        mel.connect_material_expressions(plus, '', sw, 'True')
        if em_noeud: mel.connect_material_expressions(em_noeud, em_sortie, sw, 'False')
        else:
            z2 = E(unreal.MaterialExpressionConstant3Vector, -800, 1450); mel.connect_material_expressions(z2, '', sw, 'False')
        sortie = sw
    mel.connect_material_property(sortie, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)

def entree(m, prop):
    n = mel.get_material_property_input_node(m, prop)
    s = ''
    try: s = mel.get_material_property_input_node_output_name(m, prop)
    except Exception: pass
    return n, s

DEJA = 'VitrineSeuil'
def a_vitrine(m):
    try: return DEJA in [str(x) for x in mel.get_scalar_parameter_names(m)]
    except Exception as e: log('(get_scalar_parameter_names :', e, ')'); return False

# (2026-12-01, v2) bande d'UV des devantures dans l'atlas zb_* (rangée des boutiques, v 0,24-0,40) : ni les arcades / portes
# du bas de l'atlas, ni les soubassements ; plus rien sur M_Casa_Maitre (le sol des tuiles l'utilise : terre-plein blanc)
BANDE = (0.235, 0.405)
if 'vitrines' in ETAPES and os.environ.get('CASA_RUE_MAITRE', '0') == '1':
    # 1) M_Casa_Maitre
    MAITRE = '/Game/Casa/Materiaux/M_Casa_Maitre'
    m = unreal.load_asset(MAITRE)
    if a_vitrine(m): log('maître : vitrine déjà là')
    else:
        sauver_fichier(MAITRE)
        bc, bcs = entree(m, unreal.MaterialProperty.MP_BASE_COLOR); em, ems = entree(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        ajouter_vitrine(m, bc, bcs, em, ems, True)
        mel.recompile_material(m); biblio.save_loaded_asset(m); log('maître : vitrine ajoutée (interrupteur statique Vitrine)')
    # instances des façades de boutiques (textures v3 de rez-de-chaussée)
    import json
    man = json.load(open(J + r'\export_unreal\manifeste.json', encoding='utf8'))
    BOUT = ('g_cafe', 'g_rideaux', 'g_vitrines', 'g_volets_bleus', 'g_rose', 'g_portes', 'g_grilles', 'maroc_arcs', 'maroc_arcs_g', 'cafe_beige', 'mixte_rose', 'mixte_arcs', 'coursives')
    n = 0
    for nom, d in man['materiaux'].items():
        f = (d.get('map') or {}).get('fichier', '') if isinstance(d.get('map'), dict) else ''
        if not any('/v3/%s.' % b in f for b in BOUT): continue
        chemin = '/Game/Casa/Materiaux/' + nom
        mi = unreal.load_asset(chemin)
        if not mi: continue
        sauver_fichier(chemin)
        mel.set_material_instance_static_switch_parameter_value(mi, 'Vitrine', True)
        mel.update_material_instance(mi); biblio.save_loaded_asset(mi); n += 1
    log('instances du maître avec vitrine :', n)
if 'vitrines' in ETAPES:
    # 2) matériaux des blocs indépendants (Bourgogne / Zerktouni) : toutes les façades zb_*
    for chemin in sorted(biblio.list_assets('/Game/Casa/Batiments/_Materiaux', recursive=False, include_folder=False)):
        base = chemin.split('.')[0]; nom = base.split('/')[-1]
        if not nom.startswith('zb_'): continue
        m = unreal.load_asset(base)
        if not isinstance(m, unreal.Material): log('  (pas un matériau :', nom, type(m).__name__, ')'); continue
        if a_vitrine(m): continue
        sauver_fichier(base)
        bc, bcs = entree(m, unreal.MaterialProperty.MP_BASE_COLOR); em, ems = entree(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        if not bc: log('  ! pas de couleur de base :', nom); continue
        ajouter_vitrine(m, bc, bcs, em, ems, False)
        mel.recompile_material(m); biblio.save_loaded_asset(m); log('  vitrine :', nom, '(couleur', bcs, ', émissif', em is not None, ems, ')')
if 'atlas' in ETAPES: atlas()
log('FINI')
