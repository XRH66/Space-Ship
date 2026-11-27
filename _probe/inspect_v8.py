
import bpy, json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"X:\General-Project\Space-Ship\build\samples\mid08_v8.blend")
out = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH':
        continue
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    bb = [[round(min(v[i] for v in vs), 4) for i in range(3)], [round(max(v[i] for v in vs), 4) for i in range(3)]]
    out[ob.name] = {'bbox': bb, 'verts': len(me.vertices), 'polys': len(me.polygons),
                    'mats': [m.name if m else None for m in me.materials],
                    'mods': [m.type for m in ob.modifiers]}
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
print('DSH_RESULT ' + json.dumps(out))
