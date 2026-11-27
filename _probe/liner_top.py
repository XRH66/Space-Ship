
import bpy, json
bpy.ops.wm.open_mainfile(filepath=r"X:\General-Project\Space-Ship\build\samples\mid08_v10b.blend")
for nm in ('MID_liner_01','MID_frame_int_01','MID_bay_01'):
    ob = bpy.data.objects[nm]; dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    vs=[v.co for v in me.vertices]
    top = max(vs, key=lambda v: v.z)
    print(nm, 'zmax', round(top.z,3), 'at', round(top.x,2), round(top.y,2))
