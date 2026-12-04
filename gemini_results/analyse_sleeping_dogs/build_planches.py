"""Construit 5 planches visuelles annotees haute resolution a partir des captures
en jeu reel de Sleeping Dogs: Definitive Edition."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

CAP_DIR = Path(r"C:\dev\game\gemini_results\analyse_sleeping_dogs\captures_session")
OUT_DIR = CAP_DIR
ART_DIR = Path(r"C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd")
ART_DIR.mkdir(parents=True, exist_ok=True)


def load_font(size: int, bold: bool = False):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def build_sheet(filename: str, title: str, subtitle: str, panels: list[tuple[str, str, str]]) -> Path:
    cols, rows = 3, 2
    pw, ph = 640, 360
    pad = 18
    cap_h = 54
    header_h = 84

    W = pad + cols * (pw + pad)
    H = header_h + rows * (ph + cap_h + pad) + pad

    canvas = Image.new("RGB", (W, H), (14, 16, 20))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(30, bold=True)
    f_sub = load_font(17, bold=False)
    f_label = load_font(17, bold=True)
    f_desc = load_font(14, bold=False)

    # Header bar
    draw.rectangle([0, 0, W, header_h - 6], fill=(22, 26, 33))
    draw.rectangle([0, header_h - 6, W, header_h - 2], fill=(218, 128, 38))
    draw.text((pad, 14), title, fill=(248, 245, 240), font=f_title)
    draw.text((pad, 52), subtitle, fill=(185, 195, 210), font=f_sub)

    for idx, (img_name, label, desc) in enumerate(panels[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (pw + pad)
        y0 = header_h + r * (ph + cap_h + pad)

        src = CAP_DIR / img_name
        im = Image.open(src).convert("RGB")
        # Crop Windows windowed titlebar/taskbar cleanly on windowed captures
        num_prefix = img_name.split("_", 1)[0]
        if img_name == "07_checkpoint_jackie.jpg" or (num_prefix.isdigit() and int(num_prefix) >= 177):
            w0, h0 = im.size
            top_px = int(round(h0 * 0.030))
            bot_px = int(round(h0 * 0.046))
            im = im.crop((0, top_px, w0, h0 - bot_px))
        im = im.resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0, y0))

        # Subtle border & caption strip
        draw.rectangle([x0, y0, x0 + pw - 1, y0 + ph + cap_h - 1], outline=(58, 65, 78), width=2)
        draw.rectangle([x0 + 1, y0 + ph, x0 + pw - 2, y0 + ph + cap_h - 2], fill=(24, 28, 36))

        # Index badge (top-right to avoid overlapping top-left HUD elements like Radio)
        badge = f"0{idx + 1}"
        bx0 = x0 + pw - 46
        draw.rectangle([bx0, y0 + 8, bx0 + 38, y0 + 34], fill=(218, 128, 38))
        draw.text((bx0 + 7, y0 + 11), badge, fill=(15, 15, 18), font=f_label)

        draw.text((x0 + 10, y0 + ph + 5), label, fill=(248, 206, 130), font=f_label)
        draw.text((x0 + 10, y0 + ph + 29), desc, fill=(205, 212, 222), font=f_desc)

    out_path = ART_DIR / filename
    canvas.save(out_path, quality=90)
    print(f"SAVED {out_path} ({W}x{H})")
    return out_path


SHEETS = [
    (
        "sd_planche_01_joueur_vetements_camera.jpg",
        "SLEEPING DOGS — 01. MOUVEMENT JOUEUR, CAMÉRA & VÊTEMENTS",
        "Captures en jeu réel (1080p Extrême) : posture, Foot IK escaliers, framing caméra, shaders cuir/tissu/peau",
        [
            ("01_idle_horizon_northpoint.jpg", "Posture Idle & Offset Caméra", "Caméra décalée à gauche (36%), 3 bandes de rugosité : cuir / peau / jean"),
            ("18_stairs_jackie.jpg", "Foot IK Escaliers (PNJ & Joueur)", "Pieds calés exactement sur marches #2 et #4, zéro flottement"),
            ("13_nightmarket_entry.jpg", "Rapprochement Caméra en Passage", "Pull-in dynamique en entrée de porte sans clipping, vitesse calée"),
            ("47_combat_paused_check.jpg", "Macro Veste Cuir & Peau", "Dents de zip, maillot côtelé, tatouage, veines mains, spéculaire sueur"),
            ("54_combat_cleared_check.jpg", "Dégâts Visuels & Expressions", "Ecchymoses/sang dynamiques sur joue & manche, blendshapes faciaux"),
            ("144_car_exterior_closeup.jpg", "Uniforme Police & Carrosserie", "Chemise coton mate, ceinturon, montre, peinture voiture clearcoat"),
        ],
    ),
    (
        "sd_planche_02_combats_animations.jpg",
        "SLEEPING DOGS — 02. COMBATS, CONTRE-ATTAQUES & FEEDBACK",
        "Caméra d'arène, aimantation, parade contour rouge Fresnel, empoignade environnementale, destructibles",
        [
            ("25_post_lobby.jpg", "Caméra d'Arène & IA par Jetons", "Recul auto + plongée ~20° : 1 attaquant actif, 2 en cercle d'attente"),
            ("34_combat_last_thug.jpg", "Impact, Particules & Vignette", "Gerbe de sang directionnelle, ragdoll au sol, vignette rouge santé"),
            ("84_counter_tutorial.jpg", "Télégraphie Contre-Attaque [E]", "Contour Fresnel rouge haute visibilité + sol béton humide spéculaire"),
            ("79_env_shutter_kill.jpg", "Empoignade [F] & Surbrillance", "Traînée vers décor surligné rouge (volet métallique de réception)"),
            ("80_shutter_finisher_done.jpg", "Exécution Environnementale", "Déformation physique du rideau métallique + réaction PNJ témoin"),
            ("55_apartment_unlocked.jpg", "Destructibles & Physique Sol", "Éclats de pots en terre cuite projetés au sol + ombres ventilateur"),
        ],
    ),
    (
        "sd_planche_03_trottoirs_asphalte_materiaux.jpg",
        "SLEEPING DOGS — 03. TROTTOIRS, ASPHALTE, MATÉRIAUX & DÉCORS",
        "Micro-détails urbains transposables à Casablanca : dalles, caniveaux, flaques, rideaux, clims, vitrines",
        [
            ("07_checkpoint_jackie.jpg", "Dalles Cassées & Grille Fonte", "Carreaux manquants révélant béton brut, auréoles d'eau, asphalte verni"),
            ("03_walk_to_street.jpg", "Rideaux Métalliques & Terrasses", "Rideaux ondulés + grilles ciseaux, rouille basse, tables/tabourets AO"),
            ("11_meet_jackie.jpg", "Encombrement Aérien (Type Casa)", "Linge rétroéclairé, câbles suspendus, clims empilées, menus lumineux"),
            ("02_street_view_northpoint.jpg", "Vitrines 3D & Grappes de Clims", "Intérieur 3D réel derrière vitre sale/réfléchissante, coulures sous clims"),
            ("83_outside_golden_koi.jpg", "Béton Humide à Angle Rasant", "Contraste rugosité mat/miroir, mousse verte dans creux, jean macro"),
            ("143_approach_car_door.jpg", "Caniveau Linéaire & Reflets Nuit", "Grille d'évacuation continue, reflets étirés sur bitume mouillé"),
        ],
    ),
    (
        "sd_planche_04_pietons_nuit_voitures.jpg",
        "SLEEPING DOGS — 04. PIÉTONS, AMBIANCE NUIT & VÉHICULES",
        "Foule ancrée à des props, lumière volumétrique/néons, bousculades, voitures, skidmarks & options Extrême",
        [
            ("16_follow_alley_right.jpg", "God Rays & Profondeur Urbaine", "Rayons volumétriques + haze de séparation + PNJ sur balcons/toits"),
            ("121_boulevard_night_arrived.jpg", "Marché Nocturne & Flaques Néons", "Stand nouilles vapeur, enseignes néon reflétées dans flaques bitume"),
            ("108_night_market_run.jpg", "Foule Vivante & Bousculades", "PNJ avec bouteille/sacs/photo + animations de trébuchement au contact"),
            ("153_yots_intersection_cars.jpg", "Micro-Activités PNJ (Téléphone)", "Écran smartphone émissif, cigarette fumée, sac à main, flux naturel"),
            ("158_car_entry_live.jpg", "Skidmarks, Saut Véhicule & Parc", "Traces noires de freinage sur asphalte, voitures garées, ragdoll saut"),
            ("62_advanced_graphics.jpg", "Pipeline Graphique Extrême", "FXAA+SSAA Élevé, SSAO Élevé, ombres filtrées, Motion Blur, Densité Max"),
        ],
    ),
    (
        "sd_planche_05_conduite_entree_sortie_son.jpg",
        "SLEEPING DOGS — 05. ENTRÉE/SORTIE VÉHICULE, CONDUITE PLUIE & AUDIO",
        "Tests conduite en direct (Central HK nuit/pluie) : entrée RHD, HUD radio, déformation chocs, drift, sortie",
        [
            ("172_police_suv_door_open.jpg", "Entrée SUV Police RHD (60°)", "Conduite à droite HK, portière articulée, boue bas de caisse, gyrophare"),
            ("234_coupe_door_entering.jpg", "Entrée Coupé Luxe & Ducking", "Tête baissée sous pavillon, IK main volant, habitacle cuir visible"),
            ("236_coupe_speed_radio.jpg", "Conduite Nuit & HUD Radio", "Station H-KLUB / Let Go (Wwise 2,16 Go SFX), trafic bus + feux stop"),
            ("237_coupe_highspeed_blur.jpg", "Collision & Dégâts Dynamiques", "Capot froissé en temps réel + extinction phare gauche après choc bus"),
            ("243_coupe_handbrake_slide.jpg", "Frein à Main, Skidmark & Pluie", "Trace gomme courbe, pare-brise brisé, flaque ridée par la pluie"),
            ("245_coupe_normal_exit.jpg", "Sortie Normale & Sol Mouillé", "Panneau intérieur porte, marquage STOP / SLOW, reflets feux stop sur bitume"),
        ],
    ),
]

if __name__ == "__main__":
    for fname, title, sub, panels in SHEETS:
        build_sheet(fname, title, sub, panels)
