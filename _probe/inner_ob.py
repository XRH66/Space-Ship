
import bpy, os
from mathutils import Vector
ROOT = r"X:\General-Project\Space-Ship"
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'build/samples/mid08_v10.blend'))
sc = bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='GPU'; sc.cycles.samples=64; sc.cycles.use_denoising=True
sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard'; sc.view_settings.exposure = 0.6
for (loc,en) in (((2.5,-1.0,1.2),900),((2.0,4.0,0.8),900),((2.0,7.0,1.0),700)):
    ld = bpy.data.lights.new('fillL','POINT'); ld.energy=en; ld.shadow_soft_size=0.8
    lo = bpy.data.objects.new('fillL',ld); sc.collection.objects.link(lo); lo.location=loc
cam = bpy.data.objects.get('CAM')
if cam is None:
    cd=bpy.data.cameras.new('CAM'); cam=bpy.data.objects.new('CAM',cd); sc.collection.objects.link(cam)
sc.camera=cam; cam.data.type='PERSP'; cam.data.lens=55; cam.data.sensor_width=36
cam.location=(-7.5,-4.5,2.2)
cam.rotation_euler=(Vector((7.3,2.2,0.6))-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=os.path.join(ROOT,'renders/sample/mid08_v10_inner.png')
bpy.ops.render.render(write_still=True)
print('DSH_DONE')
