
import bpy, os
from mathutils import Vector
ROOT = r"X:\General-Project\Space-Ship"
def setup():
    sc = bpy.context.scene
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'; p.get_devices()
    for d in p.devices: d.use = (d.type=='OPTIX')
    sc.render.engine='CYCLES'; sc.cycles.device='GPU'; sc.cycles.samples=64; sc.cycles.use_denoising=True
    sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.render.resolution_percentage=100
    sc.view_settings.view_transform='Standard'
    cam = bpy.data.objects.get('CAM')
    if cam is None:
        cd=bpy.data.cameras.new('CAM'); cam=bpy.data.objects.new('CAM',cd); sc.collection.objects.link(cam)
    sc.camera=cam; return sc, cam
def look(cam, loc, tgt):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
for tag, blend in (('v8r','build/samples/mid08_v8r.blend'),('v10b','build/samples/mid08_v10b.blend')):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, blend))
    sc, cam = setup()
    cam.data.type='ORTHO'; cam.data.ortho_scale=15.2; cam.data.sensor_fit='HORIZONTAL'
    look(cam,(40.0,2.98,0.43),(8.8,2.98,0.43))
    sc.render.filepath=os.path.join(ROOT,'renders/sample/mid08_%s_fixed.png'%tag); bpy.ops.render.render(write_still=True)
    cam.data.type='PERSP'; cam.data.lens=55; cam.data.sensor_width=36
    look(cam,(18.0,-12.0,7.0),(8.8,0.0,1.6))
    sc.render.filepath=os.path.join(ROOT,'renders/sample/mid08_%s_obfront.png'%tag); bpy.ops.render.render(write_still=True)
print('DSH_DONE')
