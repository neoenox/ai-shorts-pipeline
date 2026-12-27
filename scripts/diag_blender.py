import bpy, time, os
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'
ee=sc.eevee
print('EEVEE PROPS:', [p.identifier for p in ee.bl_rna.properties if not p.is_readonly])
print('VIEW TRANSFORMS:', [i.name for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items])
try: print('LOOKS:', [i.name for i in sc.view_settings.bl_rna.properties['look'].enum_items][:30])
except Exception as e: print('looks err',e)
print('FFMPEG FORMATS:', [i.name for i in sc.render.ffmpeg.bl_rna.properties['format'].enum_items][:30])
print('FFMPEG CODECS:', [i.name for i in sc.render.ffmpeg.bl_rna.properties['codec'].enum_items][:30])
print('SCENE PROPS:', [p.identifier for p in sc.bl_rna.properties if 'eevee' in p.identifier.lower() or 'node' in p.identifier.lower()])
