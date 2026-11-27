import bpy, numpy as np, json, os
src = r'X:\General-Project\Space-Ship\spaceship_3view.jpg'
outdir = r'X:\General-Project\Space-Ship\ref\views'
os.makedirs(outdir, exist_ok=True)
img = bpy.data.images.load(src)
w, h = img.size
buf = np.empty(w*h*4, dtype=np.float32)
img.pixels.foreach_get(buf)
arr = buf.reshape(h, w, 4)[::-1].copy()
rgb = arr[:, :, :3]
bg = rgb[3,3]
diff = np.abs(rgb - bg).max(axis=2)
mask = diff > 0.10
def erode(m, k):
    out = m.copy()
    for _ in range(k):
        e = out.copy()
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                e &= np.roll(np.roll(out, dy, 0), dx, 1)
        out = e
    return out
core = erode(mask, 2)
regions = {'top':(60,900,53,376), 'side':(60,900,429,728), 'front':(958,1316,429,728)}
res = {}
for name,(x0,x1,y0,y1) in regions.items():
    sub = core[y0:y1+1, x0:x1+1]
    ys, xs = np.nonzero(sub)
    if len(xs)==0:
        res[name] = {'error':'empty'}
        continue
    bx0,bx1 = int(xs.min())+x0, int(xs.max())+x0
    by0,by1 = int(ys.min())+y0, int(ys.max())+y0
    pad = 6
    cx0,cx1,cy0,cy1 = max(0,bx0-pad), min(w-1,bx1+pad), max(0,by0-pad), min(h-1,by1+pad)
    crop = arr[cy0:cy1+1, cx0:cx1+1]
    ch, cw = crop.shape[0], crop.shape[1]
    ni = bpy.data.images.new('c_'+name, width=cw, height=ch, alpha=True)
    ni.pixels.foreach_set(crop[::-1].reshape(-1).astype(np.float32))
    fp = os.path.join(outdir, name + '.png')
    ni.filepath_raw = fp
    ni.file_format = 'PNG'
    ni.save()
    res[name] = {'core_bbox':[bx0,by0,bx1,by1], 'w':bx1-bx0+1, 'h':by1-by0+1,
                 'crop':[cx0,cy0,cx1,cy1], 'file':fp, 'core_px':int(sub.sum())}
print('DSH_RESULT ' + json.dumps(res))