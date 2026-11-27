import bpy, time, json, os
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'OPTIX'
p.get_devices()
devs = []
for d in p.devices:
    d.use = (d.type == 'OPTIX')
    devs.append('%s|%s|%s' % (d.name, d.type, d.use))
scene.cycles.device = 'GPU'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 640
scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.9, location=(0,0,0.9))
bpy.context.object.data.shade_smooth()
m = bpy.data.materials.new('T')
m.use_nodes = True
b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.86,0.28,0.04,1)
b.inputs['Metallic'].default_value = 0.75
b.inputs['Roughness'].default_value = 0.3
bpy.context.object.data.materials.append(m)
bpy.ops.mesh.primitive_cube_add(size=1.4, location=(1.9,0.4,0.7))
c = bpy.context.object
mod = c.modifiers.new('bv','BEVEL')
mod.width = 0.06
mod.segments = 3
c.data.materials.append(m)
bpy.ops.object.light_add(type='AREA', location=(3,-3,4))
bpy.context.object.data.energy = 800
bpy.context.object.data.size = 4
bpy.ops.object.camera_add(location=(4.6,-4.6,2.6))
cam = bpy.context.object
cam.rotation_euler = (1.15, 0, 0.785)
scene.camera = cam
w = bpy.data.worlds.new('W')
scene.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.03,0.035,0.05,1)
out = r'X:\General-Project\Space-Ship\_probe\gpu_test.png'
scene.render.filepath = out
scene.render.image_settings.file_format = 'PNG'
t0 = time.time()
bpy.ops.render.render(write_still=True)
dt = time.time() - t0
print('DSH_RESULT ' + json.dumps({'seconds': round(dt,2), 'exists': os.path.exists(out), 'size': os.path.getsize(out) if os.path.exists(out) else 0, 'device': scene.cycles.device, 'compute': p.compute_device_type, 'devices': devs}))