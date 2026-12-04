import unreal, json
L=[]
for v in ('vehCar_vehicle02','vehCar_vehicle03','vehVan_vehicle01','vehBus_vehicle10'):
    b=unreal.load_asset('/Game/Vehicle/%s/Mesh/SM_%s_No_Wheel'%(v,v))
    w=unreal.load_asset('/Game/Vehicle/%s/Mesh/SM_Wheel_Front_L_%s'%(v,v))
    sk=unreal.load_asset('/Game/Vehicle/%s/Mesh/SKM_%s'%(v,v))
    L.append('%s corps %s ; roue %s' % (v, b.get_bounding_box() if b else None, w.get_bounding_box() if w else None))
    if sk:
        try:
            ref=sk.get_editor_property('skeleton')
            L.append('  squelette %s' % ref.get_name())
        except Exception as e: L.append('  ? %s'%e)
open(r'C:\dev\game\export_unreal\diag_city_vehicules.txt','w').write('\n'.join(L))
