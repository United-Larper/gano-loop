import bpy
import sys
from mathutils import Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=sys.argv[-2])
only, _, view = sys.argv[-1].partition(':')
if only != 'all':
    for obj in list(bpy.context.scene.objects):
        if obj.type == 'MESH' and obj.name not in only.split(','):
            bpy.data.objects.remove(obj, do_unlink=True)
camera_data = bpy.data.cameras.new('Top camera')
camera = bpy.data.objects.new('Top camera', camera_data)
bpy.context.collection.objects.link(camera)
if view == 'angle':
    camera.location = (0, -1.1, 0.55)
    camera.rotation_euler = (Vector((0, 0, 0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
else:
    camera.location = (0, 0, 2)
    camera.rotation_euler = (0, 0, 0)
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 1.4 if view != 'angle' else 1.15
bpy.context.scene.camera = camera
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.render.resolution_x = 1000
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.filepath = sys.argv[-3]
bpy.ops.render.render(write_still=True)
