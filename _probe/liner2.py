
import bpy
bpy.ops.wm.open_mainfile(filepath=r"X:\General-Project\Space-Ship\build\samples\mid08_v10b.blend")
ob = bpy.data.objects['MID_liner_01']; dg=bpy.context.evaluated_depsgraph_get(); me=ob.evaluated_get(dg).to_mesh()
vs=[v.co for v in me.vertices]; front=[v for v in vs if v.y < 0]
print('LINER zmax_all', round(max(v.z for v in vs),3), 'zmax_y<0', round(max(v.z for v in front),3) if front else None, 'ymin', round(min(v.y for v in vs),3))
