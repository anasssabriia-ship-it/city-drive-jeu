"""Active les flags d'usage manquants sur les materiaux signales par le log runtime.

Usage :
  UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript \
    -script=C:/dev/game/tools/unreal/corriger_flags_materiaux.py -unattended -nop4 -nosplash

Contexte : 16 materiaux GEN_* (batiments mohammed_v) n'ont pas "Used with Nanite"
et 6 materiaux /Game/Casa/Tram/ n'ont pas "Used with Instanced Static Meshes".
Le moteur affiche alors le materiau par defaut et compile des PSO supplementaires
a la volee (900 ms de blocage cumules mesures dans le log du 20/11).

Le script decouvre le nom exact des proprietes (les noms Python changent entre
versions) : il n'ecrit que les proprietes effectivement presentes et existantes.
"""
import unreal
import os

RAPPORT = r'C:\dev\game\resultats_opencode\flags_materiaux_20261120.txt'

PREFIXE_GEN = '/Game/Casa/Genere/_import/mohammed_v/'
NOMS_GEN = [
    'GEN_rdc_g_vitrines', 'GEN_toit', 'GEN_plancher', 'GEN_coeur',
    'GEN_rdc_g_rideaux', 'GEN_rdc_g_grilles', 'GEN_etage_coursives',
    'GEN_acrotere', 'GEN_rdc_g_portes', 'GEN_etage_mixte_rose',
    'GEN_etage_cafe_beige', 'GEN_etage_maroc_arcs_g', 'GEN_etage_maroc_arcs',
    'GEN_rdc_g_volets_bleus', 'GEN_rdc_g_cafe', 'GEN_etage_mixte_arcs',
]
NOMS_TRAM = ['M_bed', 'M_rail', 'M_tram_dark', 'M_platform', 'M_edge', 'M_orange']

CANDIDATS_NANITE = ['used_with_nanite', 'b_used_with_nanite', 'bUsedWithNanite']
CANDIDATS_INSTANCE = [
    'used_with_instanced_static_meshes',
    'b_used_with_instanced_static_meshes',
    'bUsedWithInstancedStaticMeshes',
]

lignes = []
modifies = 0
introuvables = []


def trouver_propriete(objet, candidats):
    for nom in candidats:
        try:
            objet.get_editor_property(nom)
            return nom
        except Exception:
            pass
    return None


def traiter(chemin, candidats, libelle):
    global modifies
    asset = unreal.load_asset(chemin)
    nom_court = chemin.rsplit('/', 1)[-1]
    if not asset:
        lignes.append('%s : INTROUVABLE' % nom_court)
        introuvables.append(nom_court)
        unreal.log_error('[flags] INTROUVABLE ' + chemin)
        return
    prop = trouver_propriete(asset, candidats)
    if not prop:
        lignes.append('%s : propriete %s absente' % (nom_court, libelle))
        introuvables.append(nom_court)
        unreal.log_error('[flags] propriete absente sur ' + chemin)
        return
    try:
        avant = bool(asset.get_editor_property(prop))
        if not avant:
            asset.set_editor_property(prop, True)
            unreal.EditorAssetLibrary.save_loaded_asset(asset, False)
        apres = bool(asset.get_editor_property(prop))
        lignes.append('%s : %s %s -> %s' % (nom_court, libelle, avant, apres))
        if apres and not avant:
            modifies += 1
        unreal.log('[flags] %s %s=%s' % (nom_court, prop, apres))
    except Exception as exc:
        lignes.append('%s : ERREUR %s' % (nom_court, exc))
        introuvables.append(nom_court)
        unreal.log_error('[flags] erreur sur %s : %s' % (chemin, exc))


# La premiere passe sert a journaliser le nom de propriete retenu.
probe = unreal.load_asset(PREFIXE_GEN + NOMS_GEN[0])
prop_nanite = trouver_propriete(probe, CANDIDATS_NANITE) if probe else None
probe_tram = unreal.load_asset('/Game/Casa/Tram/' + NOMS_TRAM[0])
prop_instance = trouver_propriete(probe_tram, CANDIDATS_INSTANCE) if probe_tram else None
lignes.append('propriete Nanite retenue : %s' % prop_nanite)
lignes.append('propriete InstancedStaticMeshes retenue : %s' % prop_instance)

for nom in NOMS_GEN:
    traiter(PREFIXE_GEN + nom, CANDIDATS_NANITE, 'UsedWithNanite')
for nom in NOMS_TRAM:
    traiter('/Game/Casa/Tram/' + nom, CANDIDATS_INSTANCE, 'UsedWithInstancedStaticMeshes')

lignes.append('MODIFIES=%d' % modifies)
lignes.append('ECHECS=%d' % len(introuvables))
with open(RAPPORT, 'w', encoding='utf8') as f:
    f.write('\n'.join(lignes) + '\n')
unreal.log('[flags] rapport ecrit : ' + RAPPORT + ' (modifies=%d)' % modifies)
