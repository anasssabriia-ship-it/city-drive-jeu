# Génère des LODs automatiques pour les arbres, palmiers et végétation (2026-11-17).
# Les modèles sont nommés par identifiants (I_xxx) : on filtre par matériaux et par nombre de triangles.
import unreal

sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
assets = unreal.EditorAssetLibrary.list_assets('/Game/Casa/Modeles', recursive=True, include_folder=False)
print('[lod] assets', len(assets))

MOTS = ('phoenix', 'palm', 'tree', 'leaf', 'feuille', 'foliage', 'ixora', 'haie', 'veget')
faits = 0
erreurs = 0
ignores = 0
for path in assets:
    sm = unreal.load_asset(path)
    if not isinstance(sm, unreal.StaticMesh):
        continue
    try:
        tris = sm.get_num_triangles(0)
    except Exception:
        tris = 0
    noms = []
    try:
        for i in range(max(1, sm.get_num_sections(0))):
            m = sm.get_material(i)
            if m:
                noms.append(m.get_name().lower())
    except Exception:
        pass
    texte = ' '.join(noms)
    arbre = any(m in texte for m in MOTS)
    if not arbre and tris < 10000:
        ignores += 1
        continue
    try:
        opts = unreal.StaticMeshReductionOptions()
        settings = []
        for pct, screen in ((1.0, 1.0), (0.5, 0.5), (0.25, 0.25)):
            s = unreal.StaticMeshReductionSettings()
            s.set_editor_property('percent_triangles', pct)
            s.set_editor_property('screen_size', screen)
            settings.append(s)
        opts.set_editor_property('reduction_settings', settings)
        count = sub.set_lods(sm, opts)
        unreal.EditorAssetLibrary.save_loaded_asset(sm, False)
        print('[lod]', path.split('/')[-1], tris, 'tri ->', count, 'LODs', '(arbre)' if arbre else '')
        faits += 1
    except Exception as e:
        print('[lod] échec', path, e)
        erreurs += 1

print('[lod] terminé :', faits, 'faits,', erreurs, 'erreurs,', ignores, 'ignorés')
unreal.SystemLibrary.quit_editor()
