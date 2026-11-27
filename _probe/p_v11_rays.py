import bpy, sys, os, math, json
from mathutils import Vector
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
import spec
scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
def hit(x,y,z,dx=-1.0):
    ok, loc, nor, idx, hob, mtx = scene.ray_cast(dg, Vector((x,y,z)), Vector((dx,0,0)))
    return (hob.name if hob else None, round(loc.x,3) if ok else None, [round(c,3) for c in nor] if ok else None)
print("RAYS")
for (y,z) in ((3.0,3.06),(3.5,3.2),(3.0,-2.16),(2.0,3.4),(6.0,-2.2),(4.0,3.0),(4.0,2.6),(4.0,2.0),(4.0,-2.0),(1.0,1.0)):
    print("  ", y, z, hit(20.0,y,z))
print("SECTION y=%.3f" % spec.y_of(spec.t_of_px(560.0)))
