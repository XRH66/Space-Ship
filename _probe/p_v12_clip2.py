import bpy, bmesh, sys, os, importlib.util, math
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
col = bpy.data.collections.new("C"); bpy.context.scene.collection.children.link(col)
import spec
M = spec.MID08
poly = [(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px, py in M["outline_px"]]
area = sum(poly[i][0]*poly[(i+1)%len(poly)][1] - poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))
if area < 0: poly = poly[::-1]
band = m.SEC.band("face", m.ZSTRIPE + m.SM*0.5, m.ZS - m.SM*0.5, 0.0, m.SHELL_T)
ob = m.extrude("T_up", col, band, m.Y_EDGE0, m.Y_REAR, 0, 0.0)
bm = bmesh.new(); bm.from_mesh(ob.data)
def stats(tag):
    vs=[v.co for v in bm.verts]
    print("ST", tag, "v", len(vs), "y", round(min(v[1] for v in vs),2), round(max(v[1] for v in vs),2),
          "z", round(min(v[2] for v in vs),2), round(max(v[2] for v in vs),2))
stats("start")
for i in range(len(poly)):
    a = poly[i]; b = poly[(i+1)%len(poly)]
    dx = b[0]-a[0]; dz = b[1]-a[1]; L = math.hypot(dx,dz)
    nx, nz = -dz/L, dx/L
    r = bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6,
                               plane_co=(0.0, a[0], a[1]), plane_no=(0.0, nx, nz), clear_inner=True)
    bm.verts.ensure_lookup_table()
    stats("plane%d a=(%.2f,%.2f) n=(%.2f,%.2f)" % (i, a[0], a[1], nx, nz))
bm.free()
print("DONE")
