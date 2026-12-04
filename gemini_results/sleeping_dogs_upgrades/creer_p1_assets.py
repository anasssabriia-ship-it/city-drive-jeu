"""Importe les 4 stations radio + 2 bruitages de pas (Lot P1), cree les materiaux parapluie/smartphone
pour les pietons, et enrichit MI_Casa_Fenetre avec un shader Interior Mapping 3D nocturne pilote par MPC_Casa_Meteo.Nuit."""
import unreal
from pathlib import Path

SRC_AUDIO = Path(r"C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\audio_p1")
OUT = Path(r"C:\dev\game\gemini_results\sleeping_dogs_upgrades\assets_p1.txt")
OUT.parent.mkdir(parents=True, exist_ok=True)
log = []

biblio = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mfac = unreal.MaterialFactoryNew()


def import_wav(wav_path: Path, dest_folder: str, asset_name: str, looping: bool):
    full = f"{dest_folder}/{asset_name}"
    task = unreal.AssetImportTask()
    task.filename = str(wav_path)
    task.destination_path = dest_folder
    task.destination_name = asset_name
    task.replace_existing = True
    task.automated = True
    task.save = True
    at.import_asset_tasks([task])
    sw = unreal.load_asset(full)
    if sw:
        try:
            sw.set_editor_property("looping", looping)
        except Exception:
            pass
        ok = biblio.save_loaded_asset(sw, False)
        log.append(f"WAV {full} loop={looping} -> {ok}")
        return ok
    log.append(f"ERR WAV {full} introuvable apres import")
    return False


# 1. Import 4 stations radio + 2 pas contextuels
ok_all = True
for name in ("S_Radio_CasaFM", "S_Radio_Corniche", "S_Radio_AnfaClub", "S_Radio_MaarifJazz"):
    ok_all &= import_wav(SRC_AUDIO / f"{name}.wav", "/Game/Casa/Audio/Radio", name, True)
for name in ("S_Casa_PasFlaque", "S_Casa_PasMetal"):
    ok_all &= import_wav(SRC_AUDIO / f"{name}.wav", "/Game/Casa/Audio/SFX", name, False)


# 2. Materiaux props pietons (parapluie pluie + ecran smartphone nuit + manche)
def make_umbrella_mat():
    full = "/Game/Casa/Effets/M_Casa_Parapluie"
    if biblio.does_asset_exist(full):
        biblio.delete_asset(full)
    mat = at.create_asset("M_Casa_Parapluie", "/Game/Casa/Effets", unreal.Material, mfac)
    mat.set_editor_property("two_sided", True)
    col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -320, -80)
    col.set_editor_property("parameter_name", "Couleur")
    col.set_editor_property("default_value", unreal.LinearColor(0.08, 0.12, 0.22, 1.0))
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 120)
    r.set_editor_property("r", 0.34)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    sp = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -320, 200)
    sp.set_editor_property("r", 0.62)
    mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(mat)
    ok = biblio.save_loaded_asset(mat, False)
    log.append(f"MAT {full} -> {ok}")
    return ok


def make_phone_mat():
    full = "/Game/Casa/Effets/M_Casa_EcranTel"
    if biblio.does_asset_exist(full):
        biblio.delete_asset(full)
    mat = at.create_asset("M_Casa_EcranTel", "/Game/Casa/Effets", unreal.Material, mfac)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", unreal.LinearColor(1.5, 2.2, 3.0, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    ok = biblio.save_loaded_asset(mat, False)
    log.append(f"MAT {full} -> {ok}")
    return ok


def make_handle_mat():
    full = "/Game/Casa/Effets/M_Casa_MancheParapluie"
    if biblio.does_asset_exist(full):
        biblio.delete_asset(full)
    mat = at.create_asset("M_Casa_MancheParapluie", "/Game/Casa/Effets", unreal.Material, mfac)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -40)
    c.set_editor_property("constant", unreal.LinearColor(0.05, 0.05, 0.06, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 100)
    r.set_editor_property("r", 0.45)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    ok = biblio.save_loaded_asset(mat, False)
    log.append(f"MAT {full} -> {ok}")
    return ok


ok_all &= make_umbrella_mat()
ok_all &= make_phone_mat()
ok_all &= make_handle_mat()


# 3. Interior Mapping 3D nocturne sur M_Casa_Fenetre_Interior + liaison sur MI_Casa_Fenetre
mpc = unreal.load_asset("/Game/Casa/Effets/MPC_Casa_Meteo")
if mpc:
    full_win = "/Game/Casa/Materiaux/M_Casa_Fenetre_Interior"
    if biblio.does_asset_exist(full_win):
        biblio.delete_asset(full_win)
    wm = at.create_asset("M_Casa_Fenetre_Interior", "/Game/Casa/Materiaux", unreal.Material, mfac)
    E = lambda cls, x, y: mel.create_material_expression(wm, cls, x, y)
    F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3

    wp = E(unreal.MaterialExpressionWorldPosition, -900, -100)
    cam = E(unreal.MaterialExpressionCameraPositionWS, -900, 60)
    nuit = E(unreal.MaterialExpressionCollectionParameter, -900, 220)
    nuit.set_editor_property("collection", mpc)
    nuit.set_editor_property("parameter_name", "Nuit")

    # Base glass color (dark architectural glass by day)
    glass_col = E(unreal.MaterialExpressionConstant3Vector, -320, -280)
    glass_col.set_editor_property("constant", unreal.LinearColor(0.025, 0.035, 0.048, 1.0))
    mel.connect_material_property(glass_col, "", unreal.MaterialProperty.MP_BASE_COLOR)

    glass_rough = E(unreal.MaterialExpressionConstant, -320, -140)
    glass_rough.set_editor_property("r", 0.07)
    mel.connect_material_property(glass_rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    glass_spec = E(unreal.MaterialExpressionConstant, -320, -60)
    glass_spec.set_editor_property("r", 0.85)
    mel.connect_material_property(glass_spec, "", unreal.MaterialProperty.MP_SPECULAR)

    # Procedural 3D Interior Mapping ray-box parallax in HLSL (0 extra geometry, lit at night)
    c_int = E(unreal.MaterialExpressionCustom, -360, 120)
    c_int.set_editor_property("output_type", F3)
    c_int.set_editor_property("code", """
if (N <= 0.02) return float3(0.0, 0.0, 0.0);
// Cellules de pieces 3.2m x 3.2m x 3.0m en espace monde
float3 roomSize = float3(320.0, 320.0, 300.0);
float3 cell = floor(WP / roomSize);
float3 uvw = frac(WP / roomSize);
float h1 = frac(sin(dot(cell, float3(127.1, 311.7, 74.7))) * 43758.5453);
float h2 = frac(sin(dot(cell + 13.7, float3(269.5, 183.3, 246.1))) * 43758.5453);
// Environ 56% des pieces allumees la nuit pour un rythme realiste de ville vivante
float lit = step(0.44, h1);
if (lit < 0.5) return float3(0.0, 0.0, 0.0);

// Rayon vue monde -> intersection boite interieure 3D (Interior Mapping)
float3 dir = normalize(WP - CAM) / roomSize;
float3 invD = 1.0 / (abs(dir) + 1e-4) * sign(dir + 1e-6);
float3 target = step(0.0, dir);
float3 t = (target - uvw) * invD;
float tMin = min(min(t.x, t.y), t.z);
float3 hit = saturate(uvw + dir * tMin);

// Eclairage interieur 3D : plafond plus lumineux, mur du fond, rideaux verticaux
float isCeil = step(0.95, hit.z);
float isFloor = step(hit.z, 0.05);
float wallShade = lerp(0.55, 1.05, hit.z) * (1.0 - 0.28 * isFloor) + 0.45 * isCeil;
float curtain = 1.0 - 0.35 * step(0.80, abs(hit.x - 0.5) * 2.0) * step(0.55, h2);

// Palette nocturne Casablanca : ambre chaud majoritaire, tungstene doux, quelques pieces bleutees/TV
float3 warm = float3(1.0, 0.66, 0.30);
float3 softW = float3(1.0, 0.86, 0.66);
float3 coolTV = float3(0.45, 0.72, 1.0);
float3 tint = (h2 < 0.62) ? warm : ((h2 < 0.86) ? softW : coolTV);
float intensity = lerp(1.1, 2.8, frac(h1 * 9.3));
return tint * wallShade * curtain * intensity * smoothstep(0.02, 0.65, N);
""")
    ins = []
    for n in ("WP", "CAM", "N"):
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c_int.set_editor_property("inputs", ins)
    mel.connect_material_expressions(wp, "", c_int, "WP")
    mel.connect_material_expressions(cam, "", c_int, "CAM")
    mel.connect_material_expressions(nuit, "", c_int, "N")
    mel.connect_material_property(c_int, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    for prop in ("used_with_nanite", "used_with_instanced_static_meshes"):
        try:
            wm.set_editor_property(prop, True)
        except Exception:
            pass
    mel.recompile_material(wm)
    ok_wm = biblio.save_loaded_asset(wm, False)
    log.append(f"MAT {full_win} -> {ok_wm}")
    ok_all &= ok_wm

    mi_win = unreal.load_asset("/Game/Casa/Materiaux/MI_Casa_Fenetre")
    if mi_win:
        mi_win.set_editor_property("parent", wm)
        mel.update_material_instance(mi_win)
        ok_mi = biblio.save_loaded_asset(mi_win, False)
        log.append(f"MI MI_Casa_Fenetre -> parent M_Casa_Fenetre_Interior ({ok_mi})")
    else:
        log.append("WARN MI_Casa_Fenetre introuvable")

if ok_all:
    log.append("ASSETS_P1_OK")
OUT.write_text("\n".join(log), encoding="utf8")
unreal.SystemLibrary.quit_editor()
