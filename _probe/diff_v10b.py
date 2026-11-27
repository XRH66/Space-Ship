
from PIL import Image
import numpy as np, os
R = r"renders\sample"
a = np.asarray(Image.open(os.path.join(R,"mid08_v8r_fixed.png")).convert("RGB")).astype(np.float32)
b = np.asarray(Image.open(os.path.join(R,"mid08_v10b_fixed.png")).convert("RGB")).astype(np.float32)
H,W,_ = a.shape; ortho=15.2; mppx=ortho/W; cY=2.98; cZ=0.43
Y = cY+(np.arange(W)[None,:]-W/2)*mppx
Z = cZ+(H/2-np.arange(H)[:,None])*mppx
mask=np.ones((H,W),bool)
for (y0,y1,z0,z1) in [(-4.30,-2.90,-3.40,-1.65),(-3.35,-2.35,-0.45,0.80),(8.50,10.35,-3.45,4.35),(3.25,6.45,1.24,4.00)]:
    mask &= ~((Y>=y0)&(Y<=y1)&(Z>=z0)&(Z<=z1))
d=np.abs(a-b)
print("SIDE_MEAN_ALL %.3f  SIDE_MEAN_OUTSIDE_1-4 %.3f"%(d.mean(), d[mask].mean()))
om = ((a[:,:,0]>100)&(a[:,:,0]>a[:,:,2]+25)&(a[:,:,0]>a[:,:,1]+15)&(b[:,:,0]>100)&(b[:,:,0]>b[:,:,2]+25)&(b[:,:,0]>b[:,:,1]+15)) & mask
la=(0.2126*a[:,:,0]+0.7152*a[:,:,1]+0.0722*a[:,:,2]); lb=(0.2126*b[:,:,0]+0.7152*b[:,:,1]+0.0722*b[:,:,2])
print("SIDE_SHADING_NORM %.2f"%(np.abs(la[om]/la[om].mean()-lb[om]/lb[om].mean()).mean()*255))
# head dark pixels above local top
bg = a[5,5]
model = (np.abs(b-bg).max(axis=2) > 10)
dark = (b.max(axis=2) < 120)
z_top = np.where(Y < 1.21, 3.072 + (Y + 3.7506) * (4.174-3.072) / (1.702+3.7506), 4.174)
head = (Y > -4.25) & (Y < 1.21)
leak = model & dark & head & (Z > z_top + 0.02)
print("HEAD_DARK_ABOVE_TOP_PX", int(leak.sum()))
# oblique front crop
fa = np.asarray(Image.open(os.path.join(R,"mid08_v8r_obfront.png")).convert("RGB")).astype(np.float32)
fb = np.asarray(Image.open(os.path.join(R,"mid08_v10b_obfront.png")).convert("RGB")).astype(np.float32)
fd = np.abs(fa-fb); crop = fd[:, :int(W*0.55)]
print("OBLIQUE_FULL_MEAN %.3f  OBLIQUE_FRONT55_MEAN %.3f"%(fd.mean(), crop.mean()))
fom = ((fa[:,:,0]>100)&(fa[:,:,0]>fa[:,:,2]+25)&(fa[:,:,0]>fa[:,:,1]+15)&(fb[:,:,0]>100)&(fb[:,:,0]>fb[:,:,2]+25)&(fb[:,:,0]>fb[:,:,1]+15))[:, :int(W*0.55)]
fla=(0.2126*fa[:,:,0]+0.7152*fa[:,:,1]+0.0722*fa[:,:,2]); flb=(0.2126*fb[:,:,0]+0.7152*fb[:,:,1]+0.0722*fb[:,:,2])
if fom.sum(): print("OBLIQUE_FRONT55_SHADING_NORM %.2f"%(np.abs(fla[:,:int(W*0.55)][fom]/fla[:,:int(W*0.55)][fom].mean()-flb[:,:int(W*0.55)][fom]/flb[:,:int(W*0.55)][fom].mean()).mean()*255))
heat=np.clip(d.mean(axis=2)*4.0,0,255).astype(np.uint8)
Image.fromarray(heat,"L").convert("RGB").save(os.path.join(R,"mid08_v10b_diff.png"))
comp=Image.new("RGB",(W*3,H)); comp.paste(Image.fromarray(a.astype(np.uint8)),(0,0)); comp.paste(Image.fromarray(b.astype(np.uint8)),(W,0)); comp.paste(Image.fromarray(heat,"L").convert("RGB"),(W*2,0)); comp.save(os.path.join(R,"mid08_v10b_side_by_side.png"))
print("saved")
