from PIL import Image
import os
src = r'X:\General-Project\Space-Ship\spaceship_3view.jpg'
basedir = r'X:\General-Project\Space-Ship\_probe'
img = Image.open(src)
crops = {
  'mid_side_A': (300, 495, 560, 690, 5),
  'mid_side_B': (430, 495, 690, 690, 5),
  'fwd_side':   (60, 455, 300, 640, 5),
}
for name, (x0,y0,x1,y1,s) in crops.items():
    c = img.crop((x0,y0,x1,y1))
    c = c.resize((c.width*s, c.height*s), Image.LANCZOS)
    p = os.path.join(basedir, name + '.png')
    c.save(p)
    print(name, c.size, p)