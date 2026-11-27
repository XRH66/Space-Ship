import bpy, os, sys, importlib.util
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = r"X:\General-Project\Space-Ship"
sys.path.insert(0, ROOT); sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "build/samples/mid08_v13c.blend"))
deps = bpy.context.evaluated_depsgraph_get()
o = Vector((9.8, 2.66, -1.881)); d = Vector((-1.0, 0.0, 0.0))
res = []
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    bvh = BVHTree.FromObject(ob, deps)
    hit, nor, idx, dist = bvh.ray_cast(o, d, 5.0)
    if hit is not None:
        res.append((round(hit.x, 3), ob.name, round(nor.x, 2), round(nor.z, 2)))
for r in sorted(res):
    print("HIT", r)
print("DONE")
