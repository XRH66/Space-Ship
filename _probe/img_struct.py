import bpy, numpy as np, json
p = r'X:\General-Project\Space-Ship\spaceship_3view.jpg'
img = bpy.data.images.load(p)
w, h = img.size
buf = np.empty(w*h*4, dtype=np.float32)
img.pixels.foreach_get(buf)
arr = buf.reshape(h, w, 4)[::-1]
rgb = arr[:, :, :3]
bg = rgb[3,3]
diff = np.abs(rgb - bg).max(axis=2)
mask = diff > 0.06
col = mask.sum(axis=0).astype(int)
row = mask.sum(axis=1).astype(int)
def gaps(proj, thr, minlen):
    empty = proj < thr
    segs = []; s = None
    for i, e in enumerate(empty):
        if e and s is None: s = i
        elif not e and s is not None:
            segs.append([int(s), int(i-1)]); s = None
    if s is not None: segs.append([int(s), int(len(empty)-1)])
    return [g for g in segs if g[1]-g[0] >= minlen]
res = {'size':[w,h], 'bg':[round(float(x),4) for x in bg],
       'col_gaps': gaps(col, 2, 25), 'row_gaps': gaps(row, 2, 25),
       'col_nonzero': [int(np.argmax(col>2)), int(w-1-np.argmax(col[::-1]>2))],
       'row_nonzero': [int(np.argmax(row>2)), int(h-1-np.argmax(row[::-1]>2))]}
print('DSH_RESULT ' + json.dumps(res))