import bpy, bmesh, sys, os, importlib.util, math
from mathutils import Vector
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
col = bpy.data.collections.new("C"); bpy.context.scene.collection.children.link(col)
import spec
poly = [(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px, py in spec.MID08["outline_px"]]
area = sum(poly[i][0]*poly[(i+1)%len(poly)][1] - poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))
print("AREA", round(area,2))
if area < 0: poly = poly[::-1]
band = m.SEC.band("face", m.ZSTRIPE + m.SM*0.5, m.ZS - m.SM*0.5, 0.0, m.SHELL_T)
ob = m.extrude("T_up", col, band, m.Y_EDGE0, m.Y_REAR, 0, 0.0)
for i in range(len(poly)):
    a = poly[i]; b = poly[(i+1)%len(poly)]
    dx = b[0]-a[0]; dz = b[1]-a[1]; L = math.hypot(dx,dz)
    nx, nz = -dz/L, dx/L
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6,
                           plane_co=(0.0, a[0], a[1]), plane_no=(0.0, nx, nz), clear_inner=True)
    bm.to_mesh(ob.data); bm.free()
    vs=[v.co for v in ob.data.vertices]
    print("PLANE", i, [round(c,2) for c in a], "n", [round(nx,2), round(nz,2)], "verts", len(vs),
          ([round(min(v[0] for v in vs),2), round(max(v[0] for v in vs),2)] if vs else None))
print("DONE")
