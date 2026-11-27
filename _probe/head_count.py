
from PIL import Image
import numpy as np
for tag in ('v8r','v10b'):
    b = np.asarray(Image.open(r"renders\sample\mid08_%s_fixed.png"%tag).convert("RGB")).astype(np.float32)
    H,W,_=b.shape; mppx=15.2/W; cY=2.98; cZ=0.43
    Y=cY+(np.arange(W)[None,:]-W/2)*mppx; Z=cZ+(H/2-np.arange(H)[:,None])*mppx
    bg=b[5,5]; model=(np.abs(b-bg).max(axis=2)>10); dark=(b.max(axis=2)<120)
    z_top=np.where(Y<1.21, 3.072+(Y+3.7506)*(4.174-3.072)/(1.702+3.7506), 4.174)
    head=(Y>-4.25)&(Y<1.21); leak=model&dark&head&(Z>z_top+0.02)
    print(tag, int(leak.sum()), 'model_head', int((model&head).sum()))
