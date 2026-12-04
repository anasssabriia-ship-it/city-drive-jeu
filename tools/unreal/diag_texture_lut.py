# Lit les reglages reels de T_Casa_Lut (sRGB, compression, filtrage, adresses, taille) :
# c'est la LUT appliquee par M_Casa_Rendu, il faut lui injecter la LUT ajustee au meme format.
import unreal

CHEMINS = ['/Game/Casa/Lumiere/T_Casa_Lut', '/Game/Casa/PostProcess/T_LUT_GTA6']
for c in CHEMINS:
    t = unreal.load_asset(c)
    if t is None:
        print('[tex] INTROUVABLE', c)
        continue
    print('[tex]', c, t.get_class().get_name())
    for p in ('srgb', 'compression_settings', 'lod_group', 'filter', 'address_x', 'address_y',
              'mip_gen_settings', 'b_flip_green_channels', 'use_adaptive_distance_field_resolution'):
        try:
            print('      %-32s %s' % (p, t.get_editor_property(p)))
        except Exception:
            pass
    # taille : via les platform data ou le source
    try:
        pd = t.get_editor_property('platform_data')
        print('      platform_data:', pd[0].get_class().get_name() if pd else None)
    except Exception:
        pass
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    ad = reg.get_asset_by_object_path(c)
    if ad:
        try:
            tags = ad.object_tags
            for k in ('SizeX', 'SizeY', 'Srgb', 'Compression', 'LODGroup', 'TextureColorSpace'):
                if k in tags:
                    print('      tag %-18s %s' % (k, tags[k]))
        except Exception as e:
            print('      tags indisponibles', e)

M = unreal.load_asset('/Game/Casa/Lumiere/M_Casa_Rendu')
if M:
    for p in ('blendable_location', 'b_blendableblendable', 'game_blending', 'b_used_with_post_process_material',
              'material_domain', 'blend_mode'):
        try:
            print('[m] %-34s %s' % (p, M.get_editor_property(p)))
        except Exception:
            pass

unreal.SystemLibrary.quit_editor()
