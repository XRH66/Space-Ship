from PIL import Image
import os
src = r'X:\General-Project\Space-Ship\spaceship_3view.jpg'
outdir = r'X:\General-Project\Space-Ship\_probe'
img = Image.open(src)
print('size', img.size)
# 玻璃内部区域（原图坐标）
boxes = {
    'glass_wide': (100, 490, 200, 590),
    'glass_zoom': (130, 505, 180, 570),
}
for name, box in boxes.items():
    c = img.crop(box)
    scale = 10 if name == 'glass_zoom' else 6
    c2 = c.resize((c.width*scale, c.height*scale), Image.LANCZOS)
    p = os.path.join(outdir, name + '.png')
    c2.save(p)
    print(name, box, '->', c2.size, p)