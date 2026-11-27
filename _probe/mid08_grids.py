
from PIL import Image, ImageDraw
img = Image.open(r"spaceship_3view.jpg").convert("RGB")
def crop_grid(box, scale, out, step=10):
    x0,y0,x1,y1 = box
    c = img.crop(box).resize(((x1-x0)*scale,(y1-y0)*scale), Image.LANCZOS)
    d = ImageDraw.Draw(c)
    for x in range(x0 - x0%step, x1, step):
        px = (x-x0)*scale
        d.line([(px,0),(px,c.height)], fill=(0,255,255), width=1)
        d.text((px+1,1), str(x), fill=(0,255,255))
    for y in range(y0 - y0%step, y1, step):
        py = (y-y0)*scale
        d.line([(0,py),(c.width,py)], fill=(0,255,255), width=1)
        d.text((1,py+1), str(y), fill=(0,255,255))
    c.save(out)
crop_grid((395,480,680,660), 5, r"X:\General-Project\Space-Ship\_probe\mid08_side_grid.png")
crop_grid((940,485,1010,660), 6, r"X:\General-Project\Space-Ship\_probe\mid08_front_grid.png")
crop_grid((395,45,690,130), 6, r"X:\General-Project\Space-Ship\_probe\mid08_top_grid.png")
crop_grid((400,560,540,650), 8, r"X:\General-Project\Space-Ship\_probe\mid08_lower_grid.png")
print("ok")
