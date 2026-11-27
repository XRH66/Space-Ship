
from PIL import Image
import numpy as np
a = np.asarray(Image.open(r"renders\sample\mid08_v8r_fixed.png").convert("RGB")).astype(np.float32)
b = np.asarray(Image.open(r"renders\sample\mid08_v10_fixed.png").convert("RGB")).astype(np.float32)
H, W, _ = a.shape; ortho=15.2; cY=2.98; cZ=0.43; mppx=ortho/W
Y = cY + (np.arange(W)[None,:]-W/2)*mppx
Z = cZ + (H/2-np.arange(H)[:,None])*(ortho*H/W)/H
mask=np.ones((H,W),bool)
for (y0,y1,z0,z1) in [(-4.30,-2.90,-3.40,-1.65),(-3.35,-2.35,-0.45,0.80),(8.50,10.35,-3.45,4.35),(3.25,6.45,1.70,3.98)]:
    mask &= ~((Y>=y0)&(Y<=y1)&(Z>=z0)&(Z<=z1))
om = ((a[:,:,0]>100)&(a[:,:,0]>a[:,:,2]+25)&(a[:,:,0]>a[:,:,1]+15)) | ((b[:,:,0]>100)&(b[:,:,0]>b[:,:,2]+25)&(b[:,:,0]>b[:,:,1]+15))
d=np.abs(a-b)
print("NON_ORANGE_MEAN %.3f  px %d" % (d[mask & ~om].mean(), (mask & ~om).sum()))
