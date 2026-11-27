import bpy, bmesh, sys, os, importlib.util
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
col = bpy.data.collections.new("C"); bpy.context.scene.collection.children.link(col)
def try_clip(ob, solver):
    pr = m.silhouette_prism(col)
    md = ob.modifiers.new("CLIP", "BOOLEAN")
    md.operation = "INTERSECT"; md.solver = solver; md.object = pr
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=md.name); ob.select_set(False)
for solver in ("FAST", "EXACT"):
    ob = m.surface_patch("T_b1_" + solver, col, ["slope_lo","lip_lo","lip_lo_end"], m.Y_EDGE0 + m.WELD, m.YB - m.SM*0.5,
                         m.ZBAND - m.SM*0.5, None, 0.0, m.SHELL_T, 0, 0.0, True)
    try_clip(ob, solver)
    vs=[v.co for v in ob.data.vertices]
    print("B1", solver, "v", len(vs), ("y %.2f..%.2f z %.2f..%.2f" % (min(v[1] for v in vs), max(v[1] for v in vs), min(v[2] for v in vs), max(v[2] for v in vs))) if vs else "EMPTY")
# 用凸包平面做半平面裁剪对照
def hull(pts):
    ps = sorted(set(pts))
    def half(ps):
        out=[]
        for p in ps:
            while len(out)>=2 and (out[-1][0]-out[-2][0])*(p[1]-out[-2][1])-(out[-1][1]-out[-2][1])*(p[0]-out[-2][0])<=0:
                out.pop()
            out.append(p)
        return out
    lo=half(ps); up=half(ps[::-1])
    return lo[:-1]+up[:-1]
import spec
poly=[(spec.y_of(spec.t_of_px(px)), spec.z_of_px(py)) for px,py in spec.MID08["outline_px"]]
H=hull(poly)
print("HULL", [[round(a,2),round(b,2)] for a,b in H])
ob3 = m.surface_patch("T_b1_hull", col, ["slope_lo","lip_lo","lip_lo_end"], m.Y_EDGE0 + m.WELD, m.YB - m.SM*0.5,
                      m.ZBAND - m.SM*0.5, None, 0.0, m.SHELL_T, 0, 0.0, True)
bm = bmesh.new(); bm.from_mesh(ob3.data)
area = sum(H[i][0]*H[(i+1)%len(H)][1]-H[(i+1)%len(H)][0]*H[i][1] for i in range(len(H)))
if area < 0: H = H[::-1]
for i in range(len(H)):
    a=H[i]; b=H[(i+1)%len(H)]
    dx=b[0]-a[0]; dz=b[1]-a[1]; L=(dx*dx+dz*dz)**0.5
    nx, nz = -dz/L, dx/L
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6,
                           plane_co=(0.0,a[0],a[1]), plane_no=(0.0,nx,nz), clear_inner=True)
be=[e for e in bm.edges if len(e.link_faces)==1]
if be: bmesh.ops.holes_fill(bm, edges=be, sides=0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(ob3.data); bm.free()
vs=[v.co for v in ob3.data.vertices]
print("B1 HULL v", len(vs), ("y %.2f..%.2f z %.2f..%.2f" % (min(v[1] for v in vs), max(v[1] for v in vs), min(v[2] for v in vs), max(v[2] for v in vs))) if vs else "EMPTY")
print("DONE")
