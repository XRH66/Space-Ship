import bpy, bmesh, sys, os, importlib.util
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
col = bpy.data.collections.new("C"); bpy.context.scene.collection.children.link(col)
path = m.SEC.path_of(["slope_lo","lip_lo","lip_lo_end"], m.ZBAND - m.SM*0.5, None)
print("PATH", [[round(a,3),round(b,3)] for a,b in path])
a = m.offset_path(path, 0.0); b = m.offset_path(path, m.SHELL_T)
poly = m.dedupe_poly(a + b[::-1])
print("POLY", [[round(x,3),round(z,3)] for x,z in poly])
n=len(poly); bad=0
def cr(o,p,q): return (p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0])
def inter(a1,b1,c1,d1):
    d1_=cr(c1,d1,a1); d2=cr(c1,d1,b1); d3=cr(a1,b1,c1); d4=cr(a1,b1,d1)
    return ((d1_>1e-12)!=(d2>1e-12)) and ((d3>1e-12)!=(d4>1e-12))
for i in range(n):
    for j in range(i+1,n):
        if abs(i-j)<=1 or (i==0 and j==n-1): continue
        if inter(poly[i],poly[(i+1)%n],poly[j],poly[(j+1)%n]): bad+=1
print("SELFINT", bad, "area", round(sum(poly[i][0]*poly[(i+1)%n][1]-poly[(i+1)%n][0]*poly[i][1] for i in range(n))/2,4))
ob = m.surface_patch("T", col, ["slope_lo","lip_lo","lip_lo_end"], m.Y_EDGE0+m.WELD, m.YB-m.SM*0.5, m.ZBAND-m.SM*0.5, None, 0.0, m.SHELL_T, 0, 0.0, True)
vs=[v.co for v in ob.data.vertices]
print("PRE y %.2f..%.2f z %.2f..%.2f" % (min(v[1] for v in vs), max(v[1] for v in vs), min(v[2] for v in vs), max(v[2] for v in vs)))
bm = bmesh.new(); bm.from_mesh(ob.data)
bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6,
                      plane_co=(0.0, 0.0, -3.373), plane_no=(0.0, 0.0, 1.0), clear_inner=True)
bm.to_mesh(ob.data); bm.free()
vs=[v.co for v in ob.data.vertices]
print("ONEPLANE y %.2f..%.2f z %.2f..%.2f" % (min(v[1] for v in vs), max(v[1] for v in vs), min(v[2] for v in vs), max(v[2] for v in vs)))
print("DONE")
