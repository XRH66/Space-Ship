
from PIL import Image
import numpy as np
im = np.asarray(Image.open(r"spaceship_3view.jpg").convert("RGB")).astype(float)
# rows: mean luminance over orange body columns, front and rear zones
for x0,x1,tag in [(420,495,'front'),(510,600,'rear'),(420,600,'all')]:
    print('ZONE',tag,x0,x1)
    rows=[]
    for y in range(500,646):
        seg=im[y,x0:x1]
        mask=(seg[:,0]>110)&(seg[:,0]-seg[:,2]>35)
        if mask.sum()<10: continue
        lum=(0.2126*seg[:,0]+0.7152*seg[:,1]+0.0722*seg[:,2])[mask].mean()
        rows.append((y,lum))
    # print local minima
    for i in range(1,len(rows)-1):
        y,l=rows[i]
        if l<rows[i-1][1]-1.0 and l<rows[i+1][1]-1.0:
            print('  min y=%d lum=%.1f (prev %.1f next %.1f)'%(y,l,rows[i-1][1],rows[i+1][1]))
print('COLUMNS lower band y615-636')
for x in range(410,620):
    seg=im[615:636,x]
    mask=(seg[:,0]>90)&(seg[:,0]-seg[:,2]>25)
    if mask.sum()<8: continue
    lum=(0.2126*seg[:,0]+0.7152*seg[:,1]+0.0722*seg[:,2])[mask].mean()
    if lum<95: print('  x=%d lum=%.1f n=%d'%(x,lum,mask.sum()))
