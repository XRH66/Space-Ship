
import bpy, os, math
from mathutils import Vector
ROOT = r"X:\General-Project\Space-Ship"
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'build/samples/mid08_v10.blend'))
sc = bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='GPU'; sc.cycles.samples=64; sc.cycles.use_denoising=True
sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard'; sc.view_settings.exposure = 1.2
for (loc,en) in (((3.2,2.2,0.9),1800),((3.0,5.6,0.8),1600)):
    ld = bpy.data.lights.new('fillL','POINT'); ld.energy=en; ld.shadow_soft_size=1.2
    lo = bpy.data.objects.new('fillL',ld); sc.collection.objects.link(lo); lo.location=loc
cam = bpy.data.objects.get('CAM')
if cam is None:
    cd=bpy.data.cameras.new('CAM'); cam=bpy.data.objects.new('CAM',cd); sc.collection.objects.link(cam)
sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=12.2; cam.data.sensor_fit='HORIZONTAL'
cam.location=(-10.0,1.9,0.6); cam.rotation_euler=(Vector((7.2,1.9,0.6))-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=os.path.join(ROOT,'renders/sample/mid08_v10_inner.png')
bpy.ops.render.render(write_still=True)
print('DSH_DONE')
