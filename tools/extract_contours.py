import bpy, numpy as np, json
src = r'X:\General-Project\Space-Ship\spaceship_3view.jpg'
img = bpy.data.images.load(src)
w, h = img.size
buf = np.empty(w*h*4, dtype=np.float32)
img.pixels.foreach_get(buf)
arr = buf.reshape(h, w, 4)[::-1]
rgb = arr[:, :, :3]
bg = rgb[3,3]
mask = (np.abs(rgb - bg).max(axis=2) > 0.10)
regions = {'top':(62,895,55,374), 'side':(64,898,458,695), 'front':(960,1314,454,698)}
def runs(col):
    segs=[]; s=None
    for i,v in enumerate(col):
        if v and s is None: s=i
        elif not v and s is not None: segs.append((s,i-1)); s=None
    if s is not None: segs.append((s,len(col)-1))
    return segs
out={}
for name,(x0,x1,y0,y1) in regions.items():
    cols=[]
    for x in range(x0,x1+1):
        rs=runs(mask[y0:y1+1,x])
        if not rs: continue
        a,b=max(rs,key=lambda r:r[1]-r[0])
        if b-a>=4: cols.append([int(x),int(y0+a),int(y0+b)])
    if not cols: continue
    xs=[c[0] for c in cols]
    out[name]={'x0':min(xs),'x1':max(xs),'y0':min(c[1] for c in cols),'y1':max(c[2] for c in cols),'cols':cols}
    o=out[name]; o['w']=o['x1']-o['x0']+1; o['h']=o['y1']-o['y0']+1
with open(r'X:\General-Project\Space-Ship\ref\measured.json','w',encoding='utf-8') as f: json.dump(out,f)
# 摘要：每 5% 站位的 top/bottom（相对视图 bbox 归一化）
summ={}
for name,o in out.items():
    L=o['w']; base=o['x0']
    pts=[]
    for frac in [i/20 for i in range(21)]:
        tx=base+int(round(frac*(L-1)))
        cand=[c for c in o['cols'] if c[0]<=tx]
        if not cand: continue
        c=cand[-1]
        pts.append([round(frac,2), c[1]-o['y0'], c[2]-o['y0']])
    summ[name]={'w':L,'h':o['h'],'profile':pts}
print('DSH_RESULT ' + json.dumps(summ))