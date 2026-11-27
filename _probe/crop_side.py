
from PIL import Image, ImageDraw
img = Image.open(r"renders\sample\mid08_v9_side.png").convert("RGB")
# crop rear/hatch area and upscale 2x
c = img.crop((620, 60, 1120, 480)).resize((1000, 840), Image.LANCZOS)
d = ImageDraw.Draw(c)
for x in range(0,1000,100):
    d.line([(x,0),(x,840)], fill=(0,255,255), width=1)
    d.text((x+2,2), str(620+x//2), fill=(0,255,255))
for y in range(0,840,100):
    d.line([(0,y),(1000,y)], fill=(0,255,255), width=1)
    d.text((2,y+2), str(60+y//2), fill=(0,255,255))
c.save(r"_probe\mid08_side_hatch.png")
print("ok")
