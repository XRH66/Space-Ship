#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_tex_side_eng.py

尾巴上引擎舱 ENG_upper + 尾暗舱 ENG_pod_upper_01 / ENG_pod_lower_01 的右舷 SIDE_YZ
2.5D 侧视贴图组。投影盒 Y[10.2,23.2] Z[-3.5,7.0] -> 4096x3328，45deg 硬转折，70% 留素。

输出：
  build/textures/side_eng_relief.png   4096x3328 RGB  高度(Non-Color)
  build/textures/side_eng_col.png      4096x3328 RGBA 底色(sRGB)
  build/textures/side_eng_decal.png    4096x3328 RGBA 双侧通用丝印
  build/textures/side_eng_logo_r.png   4096x3328 RGBA 仅右舷 Logo4
  build/textures/side_eng_preview.png  2048x1664 RGB  对 guide 自检
"""
import os
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, 'build', 'textures')
os.makedirs(TEX, exist_ok=True)

W, H = 4096, 3328
S = 2
W2, H2 = W * S, H * S
YA, YB = 10.2, 23.2
ZA, ZB = -3.5, 7.0
KY = W / (YB - YA)
KZ = H / (ZB - ZA)


def yz(y, z):
    return (y - YA) * KY, H - (z - ZA) * KZ


def yz2(y, z):
    u, v = yz(y, z)
    return u * S, v * S


# ---------------------------------------------------------------- palette
PAL = np.array([
    [36, 38, 41],     # 0 bg
    [62, 67, 74],     # 1 mid hull band
    [46, 49, 52],     # 2 intake collar (dark charcoal)
    [186, 78, 26],    # 3 engine core (orange)
    [166, 68, 22],    # 4 core lower strip
    [96, 101, 109],   # 5 pod-upper front, upper half (lit)
    [79, 83, 90],     # 6 pod-upper front, lower half
    [86, 91, 98],     # 7 pod-upper back block
    [70, 74, 81],     # 8 pod-upper cut corner
    [58, 62, 69],     # 9 pod-lower base
    [53, 57, 64],     # 10 pod-lower right/lower (darker)
    [23, 24, 26],     # 11 recess gap
], dtype=np.float32) * (1.0 / 255.0)

# ---------------------------------------------------------------- region index
IDX = Image.new('L', (W, H), 0)
dI = ImageDraw.Draw(IDX)


def F(pts, k):
    dI.polygon([yz(y, z) for y, z in pts], fill=k)


def R(y0, y1, z0, z1, k):
    u0, v0 = yz(y0, z1)
    u1, v1 = yz(y1, z0)
    dI.rectangle([u0, v0, u1, v1], fill=k)


# mid hull band between upper bay and rear pod armor
R(10.30, 21.62, 2.35, 4.60, 1)

# upper engine bay band (recess gap first, then the two panels)
R(10.58, 21.42, 4.60, 6.75, 11)
R(10.60, 15.30, 4.85, 6.65, 2)      # intake collar
R(15.45, 21.40, 4.85, 6.65, 3)      # orange core
R(15.45, 21.40, 4.85, 4.99, 4)      # core lower strip

# pod upper armor: front block split by Z-fold (upper=lit)
R(13.75, 20.50, 0.45, 2.35, 11)
F([(14.0, 2.35), (17.05, 2.35), (17.05, 1.60), (15.64, 1.60),
   (15.06, 1.02), (14.0, 1.02)], 5)
F([(14.0, 1.02), (15.06, 1.02), (15.64, 1.60), (17.05, 1.60),
   (17.05, 0.45), (14.0, 0.45)], 6)
F([(17.25, 0.45), (20.30, 0.45), (20.30, 2.35), (17.25, 2.35)], 7)
F([(19.97, 0.45), (20.30, 0.78), (20.30, 0.45)], 8)

# pod lower armor
R(13.75, 20.50, -3.05, -1.05, 11)
R(13.78, 20.47, -3.02, -1.08, 9)
F([(17.62, -1.18), (18.16, -1.18), (18.94, -1.96), (20.47, -1.96),
   (20.47, -3.02), (17.62, -3.02)], 10)

# ---------------------------------------------------------------- line masks (2x)
Ddeep = Image.new('L', (W2, H2), 0)
Dlite = Image.new('L', (W2, H2), 0)
Dbolt = Image.new('L', (W2, H2), 0)
Ddec = Image.new('L', (W2, H2), 0)
Dlogo = Image.new('L', (W2, H2), 0)
Dsoft = Image.new('L', (W2, H2), 0)
dsf = ImageDraw.Draw(Dsoft)
dd = ImageDraw.Draw(Ddeep)
dl = ImageDraw.Draw(Dlite)
db = ImageDraw.Draw(Dbolt)
ddec = ImageDraw.Draw(Ddec)
dlo = ImageDraw.Draw(Dlogo)


def L(dr, pts, w, fill=255):
    q = [yz2(y, z) for y, z in pts]
    dr.line(q, fill=fill, width=max(1, int(round(w * S))), joint='curve')


def seam(pts, w=9, hi=5):
    """硬表面凹缝：宽缓坡 -> 窄深槽 -> 槽下沿单侧反光（非对称，避免描边感）。"""
    L(dsf, pts, int(w * 3))
    L(dd, pts, w)
    if hi:
        L(dl, [(y, z - 0.014) for y, z in pts], hi)


def frame(y0, y1, z0, z1, w=7, hi=0):
    p = [(y0, z0), (y1, z0), (y1, z1), (y0, z1), (y0, z0)]
    L(dsf, p, int(w * 2.6))
    L(dd, p, w)


def bolt(y, z, r=15, slot=True):
    u, v = yz2(y, z)
    rr = r * S
    dd.ellipse([u - rr - 3.2 * S, v - rr - 3.2 * S, u + rr + 3.2 * S, v + rr + 3.2 * S],
               outline=255, width=max(1, int(2.0 * S)))
    db.ellipse([u - rr, v - rr, u + rr, v + rr], fill=255)
    dl.arc([u - rr * 0.82, v - rr * 0.82, u + rr * 0.82, v + rr * 0.82],
           196, 344, fill=255, width=max(1, int(1.6 * S)))
    if slot:
        dd.line([(u - rr * 0.60, v), (u + rr * 0.60, v)], fill=255,
                width=max(1, int(1.8 * S)))


# ---- ENG_upper : intake collar -------------------------------------------
frame(10.60, 15.30, 4.85, 6.65, 7)
seam([(10.78, 5.52), (11.62, 5.52), (12.02, 5.92), (15.22, 5.92)], 11)
seam([(10.75, 5.18), (13.55, 5.18), (13.73, 5.00), (15.24, 5.00)], 3, 0)
for i in range(4):
    bolt(11.00 + i * 0.125, 5.03, 13)
for i in range(4):
    bolt(14.28 + i * 0.125, 5.03, 13)

# ---- ENG_upper : orange core ---------------------------------------------
frame(15.45, 21.40, 4.85, 6.65, 7)
seam([(17.66, 6.44), (19.60, 6.44), (20.35, 5.69), (21.36, 5.69)], 12)
frame(16.28, 17.62, 5.88, 6.52, 6)
for yy, zz in ((16.12, 6.66), (17.78, 6.66), (16.12, 5.74), (17.78, 5.74)):
    bolt(yy, zz, 8, slot=False)
seam([(15.72, 4.99), (20.55, 4.99)], 3, 0)
for yy in (17.06, 18.32):
    L(dd, [(yy, 4.94), (yy, 5.04)], 3)

# ---- ENG_pod_upper_01 ---------------------------------------------------
frame(13.75, 20.50, 0.45, 2.35, 7)
seam([(14.02, 1.02), (15.06, 1.02), (15.64, 1.60), (17.02, 1.60)], 11)
seam([(17.15, 0.47), (17.15, 2.33)], 8, 4)
seam([(19.97, 0.45), (20.30, 0.78)], 9, 4)
for yy, zz in ((17.58, 0.84), (19.94, 0.84), (17.58, 1.96), (19.94, 1.96)):
    bolt(yy, zz, 13)
for yy, zz in ((14.24, 2.12), (16.80, 2.12)):
    bolt(yy, zz, 10, slot=False)

# ---- ENG_pod_lower_01 ---------------------------------------------------
frame(13.75, 20.50, -3.05, -1.05, 7)
seam([(17.62, -1.18), (18.16, -1.18), (18.94, -1.96), (20.46, -1.96)], 11)
seam([(17.62, -1.18), (17.62, -1.46)], 3, 0)
seam([(13.82, -2.86), (14.12, -2.86), (14.30, -2.68), (14.62, -2.68)], 7, 4)
for yy, zz in ((13.96, -1.28), (20.28, -1.28), (20.28, -2.84), (14.92, -2.84)):
    bolt(yy, zz, 10, slot=False)

print('masks done  %.2fs' % (time.time() - T0))

# ---------------------------------------------------------------- fonts
FONTS = {
    'tech': ('bahnschrift.ttf', 'arialbd.ttf'),
    'bold': ('ariblk.ttf', 'arialbd.ttf'),
    'mono': ('consolab.ttf', 'courbd.ttf'),
}
_FC = {}


def fnt(kind, px):
    key = (kind, int(px))
    if key not in _FC:
        f = None
        for n in FONTS[kind]:
            p = os.path.join('C:/Windows/Fonts', n)
            if os.path.exists(p):
                try:
                    f = ImageFont.truetype(p, int(px) * S)
                    break
                except Exception:
                    continue
        if f is None:
            f = ImageFont.load_default()
        _FC[key] = f
    return _FC[key]


def T(dr, y, z, s, px, kind='tech', tracking=0):
    u, v = yz2(y, z)
    f = fnt(kind, px)
    for ch in s:
        dr.text((u, v), ch, font=f, fill=255, anchor='ls')
        u += dr.textlength(ch, font=f) + tracking * S


def chevron(dr, y, z, ln=0.13, hh=0.05, w=3):
    L(dr, [(y, z + hh), (y + ln, z), (y, z - hh)], w)


def dot(dr, y, z, r=3.5):
    u, v = yz2(y, z)
    rr = r * S
    dr.ellipse([u - rr, v - rr, u + rr, v + rr], fill=255)


# ---------------------------------------------------------------- decal (both sides)
# intake collar
T(ddec, 14.18, 5.36, 'INTAKE-04', 30, 'tech', 3)
for i in range(3):
    chevron(ddec, 10.88 + i * 0.26, 6.14, 0.12, 0.045, 3)
for i in range(2):
    for j in range(2):
        dot(ddec, 10.90 + i * 0.085, 4.97 - j * 0.085, 3.2)

# orange core
u0, v0 = yz2(16.42, 5.63)
u1, v1 = yz2(16.99, 5.41)
ddec.rectangle([u0, v0, u1, v1], outline=255, width=max(1, int(1.8 * S)))
T(ddec, 16.47, 5.468, 'SVC-01', 25, 'tech', 2)
for i in range(6):
    chevron(ddec, 15.82 + i * 0.145, 5.24, 0.075, 0.052, 3)
for i in range(8):
    yy = 18.55 + i * 0.058
    hh = 0.10 if i % 2 == 0 else 0.055
    L(ddec, [(yy, 6.26), (yy, 6.26 - hh)], 3)
T(ddec, 20.72, 5.47, 'CAUTION // HOT', 24, 'tech', 2)

# pod upper
T(ddec, 18.36, 0.62, 'THRUST-U', 34, 'tech', 5)
T(ddec, 16.24, 0.90, 'A2 // 07', 28, 'tech', 3)

# pod lower (keeps A1.A zone clear)
T(ddec, 19.62, -2.42, 'GND', 30, 'tech', 4)
L(ddec, [(19.72, -2.62), (19.72, -2.74)], 4)
L(ddec, [(19.68, -2.74), (19.76, -2.74)], 4)
L(ddec, [(19.695, -2.785), (19.745, -2.785)], 3)
L(ddec, [(19.71, -2.83), (19.73, -2.83)], 3)
u0, v0 = yz2(13.90, -2.28)
u1, v1 = yz2(14.24, -2.47)
ddec.rectangle([u0, v0, u1, v1], outline=255, width=max(1, int(1.5 * S)))
T(ddec, 13.945, -2.412, 'LIFT', 19, 'tech', 2)

# ---------------------------------------------------------------- logo 4 (right side only)
L(dlo, [(18.10, 5.62), (18.66, 5.62), (18.80, 5.48), (18.80, 5.30),
        (18.66, 5.16), (18.10, 5.16), (18.10, 5.62)], 5)
L(dlo, [(18.18, 5.26), (18.44, 5.26), (18.54, 5.36), (18.72, 5.36)], 4)
L(dlo, [(18.655, 5.415), (18.72, 5.36), (18.655, 5.305)], 3)
L(dlo, [(18.17, 5.40), (18.36, 5.40), (18.46, 5.50), (18.62, 5.50)], 4)
L(dlo, [(18.15, 5.22), (18.15, 5.44)], 4)
T(dlo, 18.98, 5.315, 'V-08 // DRIVE', 40, 'tech', 4)
T(dlo, 18.99, 5.165, 'STBD // THRUST VECTOR', 19, 'tech', 2)

print('decal+logo drawn  %.2fs' % (time.time() - T0))


# ---------------------------------------------------------------- downsample
def down(img):
    return np.asarray(img.resize((W, H), Image.Resampling.BOX),
                      dtype=np.float32) * (1.0 / 255.0)


mdeep = down(Ddeep)
mlite = down(Dlite)
mbolt = down(Dbolt)
mdec = down(Ddec)
mlog = down(Dlogo)
msoft = down(Dsoft)
Ddeep = Dlite = Dbolt = Ddec = Dlogo = Dsoft = None

rng = np.random.default_rng(11)


def nz(scale):
    sw = max(4, int(round(W / scale)))
    sh = max(4, int(round(H / scale)))
    a = rng.random((sh, sw), dtype=np.float32)
    im = Image.fromarray((a * 255.0).astype(np.uint8), 'L').resize(
        (W, H), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) * (1.0 / 255.0)


n1 = nz(96)
n2 = nz(9)
n3 = nz(2)

# ---------------------------------------------------------------- colour
idx = np.asarray(IDX, dtype=np.uint8)
IDX = None
col = PAL[idx]
shade = 1.0 + 0.115 * (n1 - 0.5) + 0.05 * (n2 - 0.5) + 0.022 * (n3 - 0.5)
col *= shade[..., None]

SEAMC = np.array([20, 21, 23], np.float32) * (1.0 / 255.0)
HILIT = np.array([255, 240, 209], np.float32) * (1.0 / 255.0)
BOLTC = np.array([138, 142, 148], np.float32) * (1.0 / 255.0)

ams = (0.24 * msoft)[..., None]
col *= (1.0 - ams)
ad = mdeep[..., None]
col = col * (1.0 - ad) + SEAMC * ad
al = (0.17 * mlite)[..., None]
col = col * (1.0 - al) + HILIT * al
ab = (0.55 * mbolt)[..., None]
col = col * (1.0 - ab) + BOLTC * ab

# 局部油污 / 热区积垢：低频斑块，只落在装甲与橙舱
grime = np.clip((n2 - 0.645) * 2.6, 0.0, 1.0)
for _k in (3, 4, 9, 10):
    _m = idx == _k
    col[_m] *= (1.0 - 0.11 * grime[_m])[:, None]

# ---------------------------------------------------------------- warning strip
def hazard(y0, y1, z0, z1):
    u0, v0 = yz(y0, z1)
    u1, v1 = yz(y1, z0)
    iu0, iv0 = int(round(u0)), int(round(v0))
    iu1, iv1 = int(round(u1)), int(round(v1))
    w = iu1 - iu0
    h = iv1 - iv0
    ss = 8
    gx, gy = np.meshgrid(np.arange(w * ss, dtype=np.float32) / ss,
                         np.arange(h * ss, dtype=np.float32) / ss)
    pat = ((gx + gy) / 10.0) % 2.0
    edge = np.minimum(np.minimum(gx, w - gx), np.minimum(gy, h - gy))
    inside = (edge >= 2.2).astype(np.float32)
    yellow = ((pat < 1.0) & (edge >= 2.2)).astype(np.float32)
    a_in = np.asarray(Image.fromarray((inside * 255).astype(np.uint8), 'L')
                      .resize((w, h), Image.Resampling.LANCZOS), np.float32) / 255.0
    a_y = np.asarray(Image.fromarray((yellow * 255).astype(np.uint8), 'L')
                     .resize((w, h), Image.Resampling.LANCZOS), np.float32) / 255.0
    sub = col[iv0:iv1, iu0:iu1]
    HAZ = np.array([228, 182, 36], np.float32) * (1.0 / 255.0)
    BLK = np.array([26, 26, 27], np.float32) * (1.0 / 255.0)
    base = BLK[None, None, :] * (1.0 - a_y[..., None]) + HAZ[None, None, :] * a_y[..., None]
    sub[:] = sub * (1.0 - a_in[..., None]) + base * a_in[..., None]


hazard(20.72, 21.34, 5.12, 5.38)

# ---------------------------------------------------------------- relief (R=Height, G=AO, B=Curvature)
rel_h = np.clip(0.5 + 0.008 * (n1 - 0.5) - 0.11 * msoft - 0.26 * mdeep
                + 0.075 * mlite + 0.09 * mbolt, 0.0, 1.0)
rel_ao = np.clip(1.0 - 0.34 * msoft - 0.76 * mdeep - 0.14 * mbolt, 0.18, 1.0)
rel_curv = np.clip(0.62 * mlite + 0.56 * mbolt, 0.0, 1.0)

print('composited  %.2fs' % (time.time() - T0))


# ---------------------------------------------------------------- output
def u8(a):
    return np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)


out = {}

img = Image.fromarray(np.dstack([u8(rel_h), u8(rel_ao), u8(rel_curv)]), 'RGB')
p = os.path.join(TEX, 'side_eng_relief.png')
img.save(p, compress_level=3)
out['side_eng_relief.png'] = os.path.getsize(p)
del img

# Col RGBA: 仅在分缝/铆钉/警示条处高透明叠加，大面仅 16% 微色差，完整保留底层程序化材质与 A1.A 丝印！
cg = u8(col)
col_alpha = np.where(idx > 0, 0.16, 0.0).astype(np.float32)
col_alpha = np.maximum(col_alpha, np.clip(mdeep * 0.85 + mbolt * 0.55, 0.0, 0.90))
# 警示条区域完全显示
u0h, v0h = yz(20.72, 5.38)
u1h, v1h = yz(21.34, 5.12)
col_alpha[int(round(v0h)):int(round(v1h)), int(round(u0h)):int(round(u1h))] = 0.96
rgba = np.empty((H, W, 4), np.uint8)
rgba[..., :3] = cg
rgba[..., 3] = u8(col_alpha)
img = Image.fromarray(rgba, 'RGBA')
p = os.path.join(TEX, 'side_eng_col.png')
img.save(p, compress_level=3)
out['side_eng_col.png'] = os.path.getsize(p)
del rgba, cg, img

da = np.clip(mdec * (0.80 + 0.30 * (n2 - 0.5) + 0.12 * (n3 - 0.5)), 0.0, 1.0)
rgba = np.empty((H, W, 4), np.uint8)
rgba[..., :3] = np.array([234, 237, 238], np.uint8)
rgba[..., 3] = u8(da)
img = Image.fromarray(rgba, 'RGBA')
p = os.path.join(TEX, 'side_eng_decal.png')
img.save(p, compress_level=3)
out['side_eng_decal.png'] = os.path.getsize(p)
del rgba, da, img

la = np.clip(mlog * 0.985, 0.0, 1.0)
rgba = np.empty((H, W, 4), np.uint8)
rgba[..., :3] = np.array([28, 28, 30], np.uint8)
rgba[..., 3] = u8(la)
img = Image.fromarray(rgba, 'RGBA')
p = os.path.join(TEX, 'side_eng_logo_r.png')
img.save(p, compress_level=3)
out['side_eng_logo_r.png'] = os.path.getsize(p)
del rgba, la, img

# ---------------------------------------------------------------- preview
guide_p = os.path.join(TEX, 'guide_side_eng.png')
guide = Image.open(guide_p).convert('RGB').resize((W // 2, H // 2), Image.Resampling.BOX)
col_img = Image.fromarray(u8(col))
dec_img = Image.open(os.path.join(TEX, 'side_eng_decal.png'))
log_img = Image.open(os.path.join(TEX, 'side_eng_logo_r.png'))
pv = Image.blend(guide, col_img.resize((W // 2, H // 2), Image.Resampling.BOX), 0.60)
pv = pv.convert('RGBA')
pv.alpha_composite(dec_img.resize((W // 2, H // 2), Image.Resampling.BOX))
pv.alpha_composite(log_img.resize((W // 2, H // 2), Image.Resampling.BOX))
p = os.path.join(TEX, 'side_eng_preview.png')
pv.convert('RGB').save(p, compress_level=3)
out['side_eng_preview.png'] = os.path.getsize(p)

# ---------------------------------------------------------------- report
print('')
for name in ('side_eng_relief.png', 'side_eng_col.png', 'side_eng_decal.png',
             'side_eng_logo_r.png', 'side_eng_preview.png'):
    print('%-24s %9.1f KB  %s' % (name, out[name] / 1024.0,
                                  os.path.join('build', 'textures', name)))
print('total %.2fs' % (time.time() - T0))
