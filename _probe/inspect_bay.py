
import bpy, json
bpy.ops.wm.open_mainfile(filepath=r"X:\General-Project\Space-Ship\build\samples\mid08_v10.blend")
ob = bpy.data.objects.get('MID_bay_01')
dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
vs = [v.co for v in me.vertices]
print('BBOX', min(v.x for v in vs), max(v.x for v in vs), len(me.polygons))
big = [p for p in me.polygons if p.area > 2.0]
print('BIG_FACES', len(big), [(round(p.center.x,2), round(p.center.y,2), round(p.center.z,2), round(p.area,2)) for p in big[:8]])
