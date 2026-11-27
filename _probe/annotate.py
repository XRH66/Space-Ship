from PIL import Image, ImageDraw, ImageFont
import os
p = r'X:\General-Project\Space-Ship\_probe\glass_wide.png'
img = Image.open(p).convert('RGB')
d = ImageDraw.Draw(img)
def font(sz):
    for n in ('arialbd.ttf','arial.ttf','segoeui.ttf'):
        try: return ImageFont.truetype(n, sz)
        except Exception: pass
    return ImageFont.load_default()
# 我认为的「人形」区域
d.rectangle([88, 268, 218, 352], outline=(255, 40, 40), width=3)
d.text((88, 244), 'A  my earlier guess: person', fill=(255, 40, 40), font=font(18))
# 窗的上/下边界（量窗高用）
d.line([(8, 150), (330, 150)], fill=(60, 200, 255), width=2)
d.line([(8, 380), (330, 380)], fill=(60, 200, 255), width=2)
d.text((12, 120), 'B  window top', fill=(60, 200, 255), font=font(18))
d.text((12, 388), 'C  window bottom', fill=(60, 200, 255), font=font(18))
out = r'X:\General-Project\Space-Ship\_probe\glass_annotated.png'
img.save(out)
print('OK', out)