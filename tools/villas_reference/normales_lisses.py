# « Reset Hard Normals » (tuto Pitchfork Academy, comparaisons/etude_video_Br-z0hE2HXk) appliqué par script :
# une seule normale moyenne par sommet (plus d'arêtes dures) sur les plantes des clôtures de villas et les palmiers.
# Pas sur les murs / bordures / maisons (arêtes vives voulues). Sauvegarde des .uasset avant modification.
#   UnrealEditor-Cmd.exe C:\dev\Casa\Casa.uproject -run=pythonscript -script=C:/dev/game/tools/villas_reference/normales_lisses.py
import unreal, shutil
from pathlib import Path
ICI = Path(r'C:\dev\game\tools\villas_reference'); SV = ICI / 'sauvegarde_normales'; SV.mkdir(exist_ok=True)
NOMS = ['CrotonA', 'CrotonB', 'CrotonC', 'Agave', 'BuissonDore', 'Massif', 'Retombee', 'Couronne', 'PalmierCanaries', 'PinNorfolk']
rapport = []
GS = unreal.GeometryScript_MeshAssetFunctions if hasattr(unreal, 'GeometryScript_MeshAssetFunctions') else None
rapport.append('GeometryScript : ' + ('oui' if GS else 'NON'))
for n in NOMS:
    chemin = '/Game/Casa/Modeles/SM_ClotureJardin_' + n; sm = unreal.load_asset(chemin)
    if not sm: rapport.append('absent ' + n); continue
    f = Path(r'C:\dev\Casa\Content\Casa\Modeles') / ('SM_ClotureJardin_' + n + '.uasset')
    if not (SV / f.name).exists(): shutil.copy2(f, SV / f.name)
    nlod = sm.get_num_lods()
    for lod in range(nlod):
        dm = unreal.DynamicMesh()
        opt = unreal.GeometryScriptCopyMeshFromAssetOptions(); req = unreal.GeometryScriptMeshReadLOD(); req.lod_index = lod
        dm, res = GS.copy_mesh_from_static_mesh(sm, dm, opt, req)
        if res != unreal.GeometryScriptOutcomePins.SUCCESS: rapport.append(f'{n} LOD{lod} lecture ratée'); continue
        # Reset Hard Normals : normales par sommet (aucune arête dure), recalculées en moyenne pondérée des faces
        unreal.GeometryScript_Normals.set_mesh_to_per_vertex_normals(dm)
        unreal.GeometryScript_Normals.recompute_normals(dm, unreal.GeometryScriptCalculateNormalsOptions())
        wo = unreal.GeometryScriptCopyMeshToAssetOptions(); wo.enable_recompute_normals = False; wo.enable_recompute_tangents = True
        wo.replace_materials = False; wo.emit_transaction = False
        tl = unreal.GeometryScriptMeshWriteLOD(); tl.lod_index = lod
        dm, res = GS.copy_mesh_to_static_mesh(dm, sm, wo, tl)
        rapport.append(f'{n} LOD{lod}/{nlod} ' + ('lissé' if res == unreal.GeometryScriptOutcomePins.SUCCESS else 'écriture ratée'))
    unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
(ICI / 'normales_lisses_rapport.txt').write_text('\n'.join(rapport), encoding='utf8')
