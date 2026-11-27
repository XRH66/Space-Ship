
from PIL import Image
import numpy as np
a = np.asarray(Image.open(r"renders\sample\mid08_v8r_fixed.png").convert("RGB")).astype(np.float32)
b = np.asarray(Image.open(r"renders\sample\mid08_v10_fixed.png").convert("RGB")).astype(np.float32)
H, W, _ = a.shape
ortho = 15.2; cY = 2.98; cZ = 0.43
mppx = ortho / W
Y = cY + (np.arange(W)[None, :] - W/2) * mppx
Z = cZ + (H/2 - np.arange(H)[:, None]) * (ortho * H / W) / H
mask = np.ones((H, W), dtype=bool)
for (y0,y1,z0,z1) in [(-4.30,-2.90,-3.40,-1.65),(-3.35,-2.35,-0.45,0.80),(8.50,10.35,-3.45,4.35),(3.25,6.45,1.70,3.98)]:
    mask &= ~((Y >= y0) & (Y <= y1) & (Z >= z0) & (Z <= z1))
d = np.abs(a-b)
print("MEAN_ALL %.3f  MEAN_OUTSIDE_1-4 %.3f" % (d.mean(), d[mask].mean()))
om = ((a[:,:,0]>100)&(a[:,:,0]>a[:,:,2]+25)&(a[:,:,0]>a[:,:,1]+15)&(b[:,:,0]>100)&(b[:,:,0]>b[:,:,2]+25)&(b[:,:,0]>b[:,:,1]+15)) & mask
la = (0.2126*a[:,:,0]+0.7152*a[:,:,1]+0.0722*a[:,:,2]); lb = (0.2126*b[:,:,0]+0.7152*b[:,:,1]+0.0722*b[:,:,2])
na = la[om]/la[om].mean(); nb = lb[om]/lb[om].mean()
print("SHADING_NORM_DIFF_255 %.2f" % (np.abs(na-nb).mean()*255.0))
heat = np.clip(d.mean(axis=2)*4.0,0,255).astype(np.uint8)
Image.fromarray(heat,"L").convert("RGB").save(r"renders\sample\mid08_v10_diff.png")
comp = Image.new("RGB",(W*3,H)); comp.paste(Image.fromarray(a.astype(np.uint8)),(0,0)); comp.paste(Image.fromarray(b.astype(np.uint8)),(W,0)); comp.paste(Image.fromarray(heat,"L").convert("RGB"),(W*2,0)); comp.save(r"renders\sample\mid08_v10_side_by_side.png")
print("saved")
