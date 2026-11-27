import bpy, numpy as np, os, sys
ROOT = r"X:\General-Project\Space-Ship"
sys.path.insert(0, ROOT); sys.path.insert(0, r"C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts")
import spec
PXM = 1280/16.05
def w2p(y,z): return (640+(y-2.978)*PXM, 360-(z-0.428)*PXM)
img = bpy.data.images.load(os.path.join(ROOT, "_probe/side_fixed_mid08_v13c.png"))
w,h = img.size
a = np.array(img.pixels[:], dtype=np.float32).reshape(h,w,4)[::-1,:,:3]
s = np.where(a<=0.0031308, a*12.92, 1.055*np.power(np.clip(a,0,1),1/2.4)-0.055)*255
y0b = spec.y_of(spec.t_of_px(525.0)) + spec.STANDARD["seam_main"]*0.5
z0b = spec.MID08["lower_z"] - spec.STANDARD["seam_main"]*0.5
jog = spec.MID08["band_seam_jog"]
cy = y0b + jog/3.0; cz = z0b - jog/3.0
cx, cyy = w2p(cy, cz)
print("centroid_world %.3f %.3f  px %.1f %.1f" % (cy, cz, cx, cyy))
win = s[int(cyy)-20:int(cyy)+20, int(cx)-20:int(cx)+20]
print("win min %.0f max %.0f mean %.1f" % (win.min(), win.max(), win.mean()))
print("dark<50:", int((win.mean(axis=2) < 50).sum()))
for dy in range(-1,2):
    row = []
    for dx in range(-1,2):
        row.append(int(s[int(cyy)+dy, int(cx)+dx].mean()))
    print("row", dy, row)
# 全图找最暗的 200 个像素位置（限制在 y 2..3.2, z -2.4..-1.4）
xv0, yv0 = w2p(2.0, -1.4); xv1, yv1 = w2p(3.2, -2.4)
sub = s[int(yv0):int(yv1), int(xv0):int(xv1)]
flat = sub.mean(axis=2)
idx = np.unravel_index(np.argsort(flat.ravel())[:5], flat.shape)
print("darkest5", [(int(i), int(j), int(flat[i,j])) for i,j in zip(*idx)])
