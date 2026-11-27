import bpy, sys, os, math, importlib.util
ROOT = os.path.abspath(".")
sys.path.insert(0, ROOT)
sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
bpy.ops.wm.read_factory_settings(use_empty=True)
sp = importlib.util.spec_from_file_location("m", os.path.join(ROOT, "modules", "mod_B0_mid08.py"))
m = importlib.util.module_from_spec(sp); sys.modules["m"] = m; sp.loader.exec_module(m)
import spec
ya = spec.y_of(spec.t_of_px(404.0)); YF = spec.y_of(spec.t_of_px(413.0))
z636 = spec.z_of_px(636.0); z632 = spec.z_of_px(632.0)
def zt(y):
    return z636 + (y - ya) / (YF - ya) * (z632 - z636)
for yy in (ya, spec.y_of(spec.t_of_px(407.0)), YF + 0.02):
    px = m.px_of_y(yy)
    poly = m.dedupe_poly(m.clip_z(m.sec_low_band(px, m.Z_BAND1), -12.0, zt(yy)))
    print("POLY", round(yy,3), "n=", len(poly))
    print("   ", [[round(p[0],4), round(p[1],4)] for p in poly])
    print("   ear_clip tris:", len(m.ear_clip(poly)))
    # 自交检测
    def inter(a,b,c,d):
        def cr(o,p,q): return (p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0])
        d1=cr(c,d,a); d2=cr(c,d,b); d3=cr(a,b,c); d4=cr(a,b,d)
        return ((d1>1e-12)!=(d2>1e-12)) and ((d3>1e-12)!=(d4>1e-12))
    n=len(poly); bad=0
    for i in range(n):
        for j in range(i+1,n):
            if abs(i-j)<=1 or (i==0 and j==n-1): continue
            if inter(poly[i],poly[(i+1)%n],poly[j],poly[(j+1)%n]): bad+=1
    print("   self-intersections:", bad)
print("DONE")
