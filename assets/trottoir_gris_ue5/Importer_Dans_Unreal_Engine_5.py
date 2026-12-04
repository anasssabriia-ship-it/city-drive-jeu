# Run inside Unreal Editor: Tools > Execute Python Script...
# Enable the plugins "Python Editor Script Plugin" and "Editor Scripting Utilities" if needed.
# UE 5.x script, executed by the Unreal Editor, not a standalone system Python.
import os
import unreal

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Textures')
DEST = '/Game/CasaStreets/Materials/Trottoir_Beton_Gris'
ASSET_NAME = 'M_Trottoir_Beton_Gris'
INSTANCE_NAME = 'MI_Trottoir_Beton_Gris'

unreal.EditorAssetLibrary.make_directory(DEST)
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()


def import_texture(filename, compression='default', srgb=False):
    name = os.path.splitext(filename)[0]
    dest_asset = f'{DEST}/{name}'
    file_path = os.path.join(SRC, filename)
    if not os.path.isfile(file_path):
        raise RuntimeError(f'Texture not found: {file_path}')
    task=unreal.AssetImportTask()
    task.set_editor_property('filename',file_path)
    task.set_editor_property('destination_path',DEST)
    task.set_editor_property('destination_name',name)
    task.set_editor_property('automated',True)
    task.set_editor_property('replace_existing',True)
    task.set_editor_property('save',True)
    asset_tools.import_asset_tasks([task])
    tex=unreal.EditorAssetLibrary.load_asset(dest_asset)
    if tex is None:
        raise RuntimeError('Import failed: '+dest_asset)
    tex.set_editor_property('srgb',srgb)
    if compression == 'normal':
        tex.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_NORMALMAP)
    elif compression == 'masks':
        tex.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_MASKS)
    unreal.EditorAssetLibrary.save_loaded_asset(tex)
    return tex

alb=import_texture('T_Trottoir_Beton_BaseColor.png',srgb=True)
nrm=import_texture('T_Trottoir_Beton_Normal.png','normal',False)
orf=import_texture('T_Trottoir_Beton_ORM.png','masks',False)
# Height is provided separately for optional displacement workflows.

mat_path=f'{DEST}/{ASSET_NAME}'
mat=unreal.EditorAssetLibrary.load_asset(mat_path)
if mat is None:
    mat=asset_tools.create_asset(ASSET_NAME,DEST,unreal.Material,unreal.MaterialFactoryNew())
else:
    unreal.MaterialEditingLibrary.delete_all_material_expressions(mat)
if mat is None:
    raise RuntimeError('Failed to create material')

ml=unreal.MaterialEditingLibrary

def create(expr, x, y):
    return ml.create_material_expression(mat,expr,x,y)

uv=create(unreal.MaterialExpressionTextureCoordinate,-1000,0)
tile=create(unreal.MaterialExpressionScalarParameter,-1000,200)
tile.set_editor_property('parameter_name','UV_Tiling')
tile.set_editor_property('default_value',1.0)
uvscale=create(unreal.MaterialExpressionMultiply,-780,0)
ml.connect_material_expressions(uv,'',uvscale,'A')
ml.connect_material_expressions(tile,'',uvscale,'B')


def add_sample(name,texture,y,sampler=None):
    node=create(unreal.MaterialExpressionTextureSampleParameter2D,-450,y)
    node.set_editor_property('parameter_name',name)
    node.set_editor_property('texture',texture)
    if sampler is not None:
        try: node.set_editor_property('sampler_type',sampler)
        except Exception as e: unreal.log_warning(str(e))
    ml.connect_material_expressions(uvscale,'',node,'UVs')
    return node

base_node=add_sample('BaseColor_Texture',alb,-260)
normal_sampler=getattr(unreal.MaterialSamplerType,'SAMPLERTYPE_NORMAL',None)
normal_node=add_sample('Normal_Texture',nrm,50,normal_sampler)
mask_node=add_sample('ORM_Texture',orf,360)

ml.connect_material_property(base_node,'RGB',unreal.MaterialProperty.MP_BASE_COLOR)
ml.connect_material_property(normal_node,'RGB',unreal.MaterialProperty.MP_NORMAL)
ml.connect_material_property(mask_node,'R',unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
ml.connect_material_property(mask_node,'G',unreal.MaterialProperty.MP_ROUGHNESS)
ml.connect_material_property(mask_node,'B',unreal.MaterialProperty.MP_METALLIC)

ml.layout_material_expressions(mat)
ml.recompile_material(mat)
unreal.EditorAssetLibrary.save_loaded_asset(mat)

mi=unreal.EditorAssetLibrary.load_asset(f'{DEST}/{INSTANCE_NAME}')
if mi is None:
    mi=asset_tools.create_asset(INSTANCE_NAME,DEST,unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew())
if mi:
    ml.set_material_instance_parent(mi,mat)
    ml.set_material_instance_scalar_parameter_value(mi,'UV_Tiling',1.0)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)

unreal.log('Trottoir material created: '+mat_path)
unreal.log('Instance available: '+DEST+'/'+INSTANCE_NAME)
