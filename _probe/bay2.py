
import bpy
bpy.ops.wm.open_mainfile(filepath=r"X:\General-Project\Space-Ship\build\samples\mid08_v10.blend")
ob = bpy.data.objects.get('MID_bay_01')
dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
low = [(round(p.center.x,2),round(p.center.y,2),round(p.center.z,2),round(p.area,3)) for p in me.polygons if p.center.x < 7.7]
print('LOWFACES', len(low), low[:12])
