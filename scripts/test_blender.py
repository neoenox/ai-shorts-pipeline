import bpy, sys, time
print('VERSION', bpy.app.version_string)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
print('ENGINES', [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.render.resolution_x=270; sc.render.resolution_y=480; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
bpy.ops.mesh.primitive_cube_add(size=1)
bpy.ops.object.light_add(type='SUN', location=(3,-3,5)); bpy.context.object.data.energy=3
bpy.ops.object.camera_add(location=(5,-5,4), rotation=(1.1,0,0.78)); sc.camera=bpy.context.object
sc.render.filepath='//test_render.png'
t=time.time()
try:
    bpy.ops.render.render(write_still=True)
    print('RENDER_OK', round(time.time()-t,2))
except Exception as e:
    print('RENDER_FAIL', repr(e))
