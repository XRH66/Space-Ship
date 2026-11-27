from PIL import Image
import numpy as np
src = r'X:\General-Project\Space-Ship\spaceship_3view.jpg'
img = Image.open(src).convert('RGB')
a = np.asarray(img).astype(np.float32) / 255.0
# 驾驶舱玻璃所在区域（原图坐标），y 方向扫描
x0, x1 = 105, 215
y0, y1 = 480, 620
sub = a[y0:y1, x0:x1]
R, G, B = sub[:,:,0], sub[:,:,1], sub[:,:,2]
lum = (R + G + B) / 3.0
# 玻璃 = 明显比橙色暗、且接近中性灰（不是背影灰 0.64）
gray = (np.abs(R - G) < 0.14) & (np.abs(G - B) < 0.12) & (lum > 0.12) & (lum < 0.58)
rows = gray.sum(axis=1)
print('row  count  (y_orig)')
for i in range(0, len(rows), 4):
    print('%3d  %4d   %d' % (i, rows[i], y0 + i))
idx = np.where(rows > 25)[0]
if len(idx):
    print('GLASS_BAND y =', y0 + int(idx.min()), '..', y0 + int(idx.max()), ' height_px =', int(idx.max() - idx.min() + 1))
else:
    print('no band found, lower threshold needed')