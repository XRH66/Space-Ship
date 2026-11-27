import bpy, numpy as np, os
P = os.path.join(r"X:\General-Project\Space-Ship", "_probe/side_fixed_mid08_v13.png")
print("EXISTS", os.path.exists(P))
img = bpy.data.images.load(P)
w,h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(h,w,4)[::-1,:,:3]
srgb = np.where(px<=0.0031308, px*12.92, 1.055*np.power(np.clip(px,0,1),1/2.4)-0.055)*255
sub = srgb[480:600, 560:700]
dark = sub.mean(axis=2) < 60
print("DARKPIX", int(dark.sum()))
if dark.sum():
    ys,xs = np.nonzero(dark)
    print("BBOX_px", int(xs.min())+560, int(xs.max())+560, int(ys.min())+480, int(ys.max())+480)
    print("MEAN_BRIGHT", round(float(sub[dark].mean()),1))
print("REGION_MEAN", round(float(sub.mean()),1))
