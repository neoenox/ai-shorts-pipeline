import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
obj=bpy.data.objects.new('E',None); bpy.context.scene.collection.objects.link(obj)
bpy.context.preferences.edit.keyframe_new_interpolation_type='CONSTANT'
obj.location.z=-200; obj.keyframe_insert('location',index=2,frame=10)
obj.location.z=0; obj.keyframe_insert('location',index=2,frame=11)
ad=obj.animation_data; act=ad.action
print('action',act, 'fcurves attr', hasattr(act,'fcurves'), 'slot', getattr(ad,'action_slot',None))
try:
    fcs=act.fcurves
    print('fcurves',len(fcs))
    for fc in fcs:
        print(fc.data_path,fc.array_index,[(kp.co.x,kp.co.y,kp.interpolation) for kp in fc.keyframe_points])
except Exception as e: print('fcurve err',e)
sc=bpy.context.scene
for vt in ['AgX','Filmic','Standard']:
    try: sc.view_settings.view_transform=vt; print('set VT',vt)
    except Exception as e: print('VT err',vt,e)
for lk in ['AgX - Medium High Contrast','AgX - Base Contrast','Medium High Contrast','None']:
    try: sc.view_settings.look=lk; print('set LOOK',lk)
    except Exception as e: print('LOOK err',lk,str(e)[:100])
