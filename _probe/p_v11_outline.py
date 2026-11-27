import bpy, sys, os, math, json
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
import spec
M = spec.MID08
MPX = spec.M_PER_PX
poly = [(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px, py in M["outline_px"]]
y_max = spec.y_of(spec.t_of_px(616.5)) + 0.005
def seg_dist(p, a2, b2):
    px_, pz = p; ax, az = a2; bx, bz = b2
    dx, dz = bx - ax, bz - az; L2 = dx*dx + dz*dz
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((px_-ax)*dx + (pz-az)*dz)/L2))
    return math.hypot(px_-(ax+t*dx), pz-(az+t*dz))
def inside(p, pg):
    x, y = p; c = False; n = len(pg)
    for i in range(n):
        x0, y0 = pg[i]; x1, y1 = pg[(i+1)%n]
        if ((y0 > y) != (y1 > y)) and (x < (x1-x0)*(y-y0)/(y1-y0)+x0): c = not c
    return c
dg = bpy.context.evaluated_depsgraph_get()
cloud = []
for ob in bpy.data.objects:
    if ob.type != "MESH": continue
    oe = ob.evaluated_get(dg); me = oe.to_mesh()
    for v in me.vertices:
        w = oe.matrix_world @ v.co
        if w.y <= y_max: cloud.append((w.y, w.z))
    for f in me.polygons:
        c = oe.matrix_world @ f.center
        if c.y <= y_max: cloud.append((c.y, c.z))
    oe.to_mesh_clear()
out = [p for p in cloud if not inside(p, poly)]
worst = 0.0; ex = None
for p in out:
    dd = min(seg_dist(p, poly[i], poly[(i+1)%len(poly)]) for i in range(len(poly)))
    if dd > worst: worst, ex = dd, [round(p[0],2), round(p[1],2)]
print("OUTLINE", json.dumps({"n": len(out), "max_px": round(worst/MPX, 2), "worst": ex}))
