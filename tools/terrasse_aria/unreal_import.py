# Unreal (ÉDITEUR, pas commandlet) — terrasse du café Aria (2026-12-01) :
#   1) importe le mobilier assets/terrasse_aria/*.glb dans /Game/Casa/TerrasseAria/SM_<nom> (Nanite, matériaux du glb) ;
#      collisions : chaises et tables = une boîte simple (on marche entre les tables), parasols = maillage exact (on passe
#      sous la toile), déco de table = aucune ;
#   2) réimporte le café sans sa terrasse floue (assets/godot/angle_cafe_light.glb) par la chaîne habituelle des repères
#      (tools/mur_foret/import_unreal.py : même chemin d'asset, acteur reposé à la matrice du manifeste, collision Nanite
#      complète), qui sauve et ferme l'éditeur.
#   "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" C:\dev\Casa\Casa.uproject -ExecCmds="py C:/dev/game/tools/terrasse_aria/unreal_import.py" -unattended -nosplash
# Les acteurs du mobilier ne sont pas dans le niveau : ACasaTerrasse (C++) les pose en instances (Donnees/terrasse_aria.json).
import os, sys, traceback
os.environ['CASA_ETAPES'] = 'aucune'; os.environ['CASA_REFAIRE'] = '0'
sys.path.insert(0, r'C:\dev\game\tools\unreal')
import unreal
A = r'C:\dev\game\assets\terrasse_aria'
D = '/Game/Casa/TerrasseAria'
journal = []
def log(*a): journal.append(' '.join(str(x) for x in a)); unreal.log('[terrasse] ' + journal[-1])
try:
    import import_ville as iv
    iv.REFAIRE = True
    biblio = unreal.EditorAssetLibrary
    sme = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    # (2026-12-02) + la bâche (tools/bache_aria) ; CASA_TERRASSE_SEULEMENT=bache_aria pour n'importer qu'elle
    fichiers = [(A, f) for f in sorted(os.listdir(A)) if f.endswith('.glb')] + [(os.path.join(r'C:\dev\game\assets', 'bache_aria'), 'bache_aria.glb')]
    seul = os.environ.get('CASA_TERRASSE_SEULEMENT')
    for dossier_src, f in fichiers:
        if seul and f[:-4] not in seul.split(','): continue
        nom = 'SM_' + f[:-4]
        dm = D + '/_import/' + nom
        if biblio.does_directory_exist(dm): biblio.delete_directory(dm)
        sm = iv.importer_glb(os.path.join(dossier_src, f), D, nom, avec_materiaux=True, nanite=True)
        if not sm: log(nom, 'RATÉ'); continue
        try: sme.remove_collisions(sm)
        except Exception as e: log('remove_collisions', e)
        bs = sm.get_editor_property('body_setup')
        if f.startswith('chaise') or f.startswith('table'):
            try: sme.add_simple_collisions(sm, unreal.ScriptCollisionShapeType.BOX)
            except Exception as e:
                log('add_simple_collisions (sous-système)', e)
                unreal.EditorStaticMeshLibrary.add_simple_collisions(sm, unreal.ScriptingCollisionShapeType.BOX)
            if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        elif f.startswith('parasol') or f.startswith('bache'):
            ns = sm.get_editor_property('nanite_settings'); ns.fallback_relative_error = 0.0; ns.fallback_percent_triangles = 1.0
            sm.set_editor_property('nanite_settings', ns)
            if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        if bs: sm.set_editor_property('body_setup', bs)
        biblio.save_loaded_asset(sm, False)
        # (2026-12-01) posés en instances (ACasaTerrasse) : sans ce drapeau la version cuite n'a pas la variante de shader
        # et montre le matériau par défaut (gris / damier) ; voir aussi materiaux_usage.py
        for sl in sm.static_materials:
            mi = sl.material_interface
            mb = mi.get_base_material() if mi else None
            if mb and mb.get_path_name().startswith('/Game/Casa/TerrasseAria'):
                for prop in ('used_with_instanced_static_meshes', 'used_with_nanite'): mb.set_editor_property(prop, True)
                unreal.MaterialEditingLibrary.recompile_material(mb); biblio.save_loaded_asset(mb, False)
        b = sm.get_bounding_box()
        log(nom, 'importé', 'boîte cm', round(b.max.x - b.min.x), round(b.max.y - b.min.y), round(b.max.z - b.min.z), 'z', round(b.min.z), round(b.max.z),
            'matériaux', len(sm.static_materials), 'collisions simples', sme.get_simple_collision_count(sm))
    biblio.save_directory(D, only_if_is_dirty=True, recursive=True)   # seulement le mobilier (pas les paquets des autres)
except Exception:
    log(traceback.format_exc())
open(r'C:\dev\game\tools\terrasse_aria\unreal_import.txt', 'w', encoding='utf8').write('\n'.join(journal))
# 2) le café (ferme l'éditeur à la fin)
os.environ['CASA_IMPORT_URLS'] = 'assets/godot/angle_cafe_light.glb'
exec(open(r'C:\dev\game\tools\mur_foret\import_unreal.py', encoding='utf-8').read())
