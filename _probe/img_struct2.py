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
mask = diff > 0.10
# 去掉稀疏细线：3x3 邻域里至少一半是前景才保留
m = mask.astype(np.uint8)
nb = np.zeros_like(m, dtype=np.int16)
for dy in (-1,0,1):
    for dx in (-1,0,1):
        nb += np.roll(np.roll(m, dy, axis=0), dx, axis=1)
solid = nb >= 6
col = solid.sum(axis=0).astype(int)
row = solid.sum(axis=1).astype(int)
def gaps(proj, thr, minlen):
    empty = proj < thr
    segs = []; s = None
    for i, e in enumerate(empty):
        if e and s is None: s = i
        elif not e and s is not None:
            segs.append([int(s), int(i-1)]); s = None
    if s is not None: segs.append([int(s), int(len(empty)-1)])
    return [g for g in segs if g[1]-g[0] >= minlen]
res = {'col_peak': int(col.max()), 'row_peak': int(row.max()),
       'col_gaps_t4': gaps(col, 4, 30), 'row_gaps_t4': gaps(row, 4, 30),
       'col_gaps_t10': gaps(col, 10, 30), 'row_gaps_t10': gaps(row, 10, 30)}
print('DSH_RESULT ' + json.dumps(res))