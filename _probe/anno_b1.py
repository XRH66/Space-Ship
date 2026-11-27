from PIL import Image, ImageDraw, ImageFont
src = r'X:\General-Project\Space-Ship\spaceship_3view.jpg'
img = Image.open(src).convert('RGB')
# 取侧视图区域并放大 1.6 倍便于标注
x0, y0, x1, y1 = 40, 440, 920, 720
crop = img.crop((x0, y0, x1, y1))
s = 1.6
crop = crop.resize((int(crop.width*s), int(crop.height*s)), Image.LANCZOS)
d = ImageDraw.Draw(crop)
def font(sz):
    for n in ('arialbd.ttf','arial.ttf','segoeui.ttf'):
        try: return ImageFont.truetype(n, sz)
        except Exception: pass
    return ImageFont.load_default()
boxes = [
    ('FWD_wedge', 64, 458, 275, 625, (255, 60, 60)),
    ('SPD_keel', 100, 455, 720, 535, (60, 200, 255)),
    ('MID_plate', 195, 490, 615, 670, (120, 255, 120)),
    ('ENG_housing', 600, 465, 900, 700, (255, 210, 60)),
]
for name, bx0, by0, bx1, by1, col in boxes:
    X0 = (bx0 - x0) * s; Y0 = (by0 - y0) * s
    X1 = (bx1 - x0) * s; Y1 = (by1 - y0) * s
    d.rectangle([X0, Y0, X1, Y1], outline=col, width=3)
    d.text((X0 + 6, Y0 + 4), name, fill=col, font=font(20))
out = r'X:\General-Project\Space-Ship\gate\crops\_B1_layout.png'
crop.save(out)
print('OK', out, crop.size)