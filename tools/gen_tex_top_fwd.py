# -*- coding: utf-8 -*-
"""tools/gen_tex_top_fwd.py -- 前船体顶甲板 4K 2.5D 表面细节 v2

读取 guide_top_fwd.png 仅用于取得甲板材质轮廓与预览叠图，
所有分缝、Logo、丝印坐标均由世界坐标 (X,Y) 直接映射到 4096x2048。

投影盒（与着色器 1:1）：
  Y -23.0 .. 8.4  ->  u 0 .. 4096   （图左 = 船头 -Y）
  X -6.8 .. 6.8   ->  v 0 .. 2048   （图上 = 左舷 -X，无翻转）

输出：
  build/textures/top_fwd_relief.png   4096x2048 RGB   R=Height 128  G=AO 255  B=Curvature 0
  build/textures/top_fwd_col.png      4096x2048 RGBA  装甲微色差 + 暗钢凹槽
  build/textures/top_fwd_decal.png    4096x2048 RGBA  单侧 Logo + 丝印
  build/textures/top_fwd_preview.png  2048x1024 RGB   叠在 guide_top_fwd 上自检
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

T0 = time.time()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "build", "textures")
GUIDE = os.path.join(TEX, "guide_top_fwd.png")
OUT_RELIEF = os.path.join(TEX, "top_fwd_relief.png")
OUT_COL = os.path.join(TEX, "top_fwd_col.png")
OUT_DECAL = os.path.join(TEX, "top_fwd_decal.png")
OUT_PREVIEW = os.path.join(TEX, "top_fwd_preview.png")

W, H = 4096, 2048
Y_MIN, Y_MAX = -23.0, 8.4
X_MIN, X_MAX = -6.8, 6.8
SS = 2
W2, H2 = W * SS, H * SS
PX_U = W / (Y_MAX - Y_MIN)          # 130.45 px/m @4K
PX_V = H / (X_MAX - X_MIN)          # 150.59 px/m @4K
PX_U2, PX_V2 = PX_U * SS, PX_V * SS


def p4(x, y):
    return ((y - Y_MIN) / (Y_MAX - Y_MIN) * W,
            (x - X_MIN) / (X_MAX - X_MIN) * H)


def p2(x, y):
    return ((y - Y_MIN) / (Y_MAX - Y_MIN) * W2,
            (x - X_MIN) / (X_MAX - X_MIN) * H2)


def psmall(x, y, w=1024, h=512):
    return ((y - Y_MIN) / (Y_MAX - Y_MIN) * w,
            (x - X_MIN) / (X_MAX - X_MIN) * h)


def chamfer_rect(cx, cy, hx, hy, c):
    """45 度切角矩形，返回世界坐标 (x,y)。"""
    c = min(c, hx * 0.8, hy * 0.8)
    return [
        (cx - hx + c, cy - hy), (cx + hx - c, cy - hy),
        (cx + hx, cy - hy + c), (cx + hx, cy + hy - c),
        (cx + hx - c, cy + hy), (cx - hx + c, cy + hy),
        (cx - hx, cy + hy - c), (cx - hx, cy - hy + c),
    ]


def mirror_pts(pts):
    return [(-x, y) for x, y in pts]


# ------------------------------------------------------------------ 分缝网络
# 主缝：从船首前缘 45° 阶梯外折，经驾驶舱 -> 前主甲板 -> 翼肩入口。
# 全程无 X=0 直线；中央大板完整跨过中轴。
PORT_MAIN = [
    (-0.85, -22.32),
    (-1.95, -21.22),
    (-1.35, -20.62),
    (-2.45, -19.52),
    (-1.85, -18.92),
    (-2.95, -17.82),
    (-3.55, -17.22),
    (-4.65, -16.12),
    (-3.80, -15.27),
    (-4.90, -14.17),
    (-4.05, -13.32),
    (-5.15, -12.22),
    (-4.30, -11.37),
    (-5.40, -10.27),
    (-4.55, -9.42),
]

# 翼肩中段 45° Z 字折线（右舷 +X，左舷镜像）：串起 3D 小凹口，
# 从 Y=-3.0 一气呵成到 Y=+4.4，始终避开 Logo 2 的 X=+4.4 区域。
WING_Z = [
    (3.05, -3.00), (3.70, -2.35), (3.40, -2.05), (3.95, -1.50),
    (3.65, -1.20), (4.10, -0.75), (3.80, -0.45), (4.15, -0.10),
    (3.85, 0.20), (4.20, 0.55), (3.90, 0.85), (4.25, 1.20),
    (3.95, 1.50), (4.30, 1.85), (4.00, 2.15), (4.35, 2.50),
    (4.05, 2.80), (4.40, 3.15), (4.10, 3.45), (4.45, 3.80),
    (4.15, 4.10), (4.45, 4.40),
]

PART_SEAMS = [PORT_MAIN, mirror_pts(PORT_MAIN), WING_Z, mirror_pts(WING_Z)]

# 翼缘 Y[-6.8,-3.5] 45° 内切梯形缺口（右舷；左舷镜像）
WING_NOTCH = [
    (6.15, -6.60), (5.55, -6.00), (5.35, -4.50), (6.15, -3.70),
]

# 功能暗槽 / 检修口
POCKETS = [chamfer_rect(1.55, -14.70, 0.31, 0.47, 0.12),
           chamfer_rect(-1.55, -14.70, 0.31, 0.47, 0.12)]
MICRO_PLATES = [chamfer_rect(0.85, -21.85, 0.19, 0.33, 0.075),
                chamfer_rect(-0.85, -21.85, 0.19, 0.33, 0.075)]
SENSOR_SLOT = [(-0.50, -22.12), (0.0, -22.22), (0.50, -22.12)]

FRONT_LOUVERS = []
for yy in (-10.15, -9.98, -9.81):
    FRONT_LOUVERS.append(chamfer_rect(1.70, yy, 0.28, 0.026, 0.018))
    FRONT_LOUVERS.append(chamfer_rect(-1.70, yy, 0.28, 0.026, 0.018))

REAR_LOUVER_FRAME = [chamfer_rect(4.40, 6.35, 0.40, 0.52, 0.10),
                     chamfer_rect(-4.40, 6.35, 0.40, 0.52, 0.10)]
REAR_LOUVERS = []
for yy in (6.08, 6.22, 6.36, 6.50, 6.64):
    REAR_LOUVERS.append(chamfer_rect(4.40, yy, 0.29, 0.024, 0.016))
    REAR_LOUVERS.append(chamfer_rect(-4.40, yy, 0.29, 0.024, 0.016))

# 警示斜杠 /////（右舷 +X；左舷镜像）；位置避开 Z 缝与 NO STEP
HAZARD_BARS = []
for i, yy in enumerate((2.18, 2.37, 2.56, 2.75, 2.94)):
    HAZARD_BARS.append(((4.72 - 0.16, yy - 0.16), (4.72 + 0.16, yy + 0.16)))
    HAZARD_BARS.append(((-4.72 + 0.16, yy - 0.16), (-4.72 - 0.16, yy + 0.16)))


# ------------------------------------------------------------------ 材质轮廓
def surface_mask():
    """从 guide 取橙色甲板 + 蓝灰驾驶舱顶，去掉绿甲板/黑空腔/亮灰机械。"""
    g = np.asarray(Image.open(GUIDE).convert("RGB")).astype(np.int16)
    r, gg, b = g[..., 0], g[..., 1], g[..., 2]
    orange = (r > gg) & (gg >= b - 3) & (r > 55) & (gg > 33) & (b < 72) & ((r - b) > 16)
    blue = (b > gg - 2) & (gg >= r - 2) & (b > 52) & (r < 136) & (np.abs(b - r) < 72)
    m = orange | blue
    m = ndi.binary_closing(m, structure=np.ones((9, 9)))
    m = ndi.binary_opening(m, structure=np.ones((5, 5)))
    m = ndi.binary_closing(m, structure=np.ones((13, 13)))
    lab, n = ndi.label(m)
    if n:
        sizes = ndi.sum(m, lab, range(1, n + 1))
        keep = np.zeros_like(m)
        for i, s in enumerate(sizes, 1):
            if s > 4500:
                keep |= lab == i
        m = keep
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_erosion(m, structure=np.ones((3, 3)))
    up = Image.fromarray((m.astype(np.uint8) * 255)).resize((W, H), Image.BICUBIC)
    a = np.asarray(up).astype(np.float32) / 255.0
    a = np.clip((a - 0.45) / 0.28, 0.0, 1.0)
    return a


# ------------------------------------------------------------------ 绘制工具
def new_mask():
    return Image.new("L", (W2, H2), 0)


def draw_line(d, pts, width, value=255):
    xy = [p2(x, y) for x, y in pts]
    d.line(xy, fill=value, width=max(1, int(round(width))), joint="curve")
    # 补硬折角
    rr = max(1, int(round(width * 0.5)))
    for u, v in xy:
        d.ellipse([u - rr, v - rr, u + rr, v + rr], fill=value)


def draw_poly(d, pts, value=255):
    d.polygon([p2(x, y) for x, y in pts], fill=value)


def down_mask(img):
    im = img.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    return np.clip(a, 0.0, 1.0)


def blur(a, s):
    return ndi.gaussian_filter(a, s, mode="nearest")


# ------------------------------------------------------------------ 主流程
def main():
    mask = surface_mask()
    mask_small = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((1024, 512), Image.BILINEAR)).astype(np.float32) / 255.0
    mask_small = (mask_small > 0.55)

    # ---- 分缝/细节掩膜（2x 绘制 -> 4K 下采样）
    lip_img = new_mask()
    groove_img = new_mask()
    dl = ImageDraw.Draw(lip_img)
    dg = ImageDraw.Draw(groove_img)
    w_lip = 0.075 * PX_U2     # 0.075m bevel band
    w_groove = 0.038 * PX_U2  # 0.038m seam
    for pts in PART_SEAMS:
        draw_line(dl, pts, w_lip)
        draw_line(dg, pts, w_groove)
    # 缺口轮廓 / 检修口 / 传感器
    for poly in [WING_NOTCH, mirror_pts(WING_NOTCH)]:
        draw_line(dl, poly, w_lip * 0.85)
        draw_line(dg, poly, w_groove * 0.8)
    for poly in POCKETS:
        draw_line(dl, poly, w_lip * 0.9)
        draw_line(dg, poly, w_groove * 0.85)
    draw_line(dl, SENSOR_SLOT, w_lip * 0.55)
    draw_line(dg, SENSOR_SLOT, w_groove * 0.55)

    lip = down_mask(lip_img)
    groove = down_mask(groove_img)
    lip = blur(lip, 0.55)
    groove = blur(groove, 0.45)
    lip_only = np.clip(lip - groove, 0.0, 1.0)

    # 填充类掩膜
    recess_img = new_mask()
    raise_img = new_mask()
    bay_img = new_mask()
    louver_img = new_mask()
    frame_img = new_mask()
    dr = ImageDraw.Draw(recess_img)
    dq = ImageDraw.Draw(raise_img)
    db = ImageDraw.Draw(bay_img)
    dv = ImageDraw.Draw(louver_img)
    df = ImageDraw.Draw(frame_img)
    for poly in POCKETS:
        draw_poly(dr, poly)
    for poly in MICRO_PLATES:
        draw_poly(dq, poly)
    for poly in [WING_NOTCH, mirror_pts(WING_NOTCH)]:
        draw_poly(db, poly)
    for poly in FRONT_LOUVERS + REAR_LOUVERS:
        draw_poly(dv, poly)
    for poly in REAR_LOUVER_FRAME:
        draw_poly(df, poly)
    # 百叶框架先挖浅槽，再把槽条压深
    recess = down_mask(recess_img)
    raise_ = down_mask(raise_img)
    bay = down_mask(bay_img)
    louver = down_mask(louver_img)
    frame = down_mask(frame_img)
    recess = blur(recess, 0.75)
    raise_ = blur(raise_, 0.8)
    bay = blur(bay, 0.8)
    louver = blur(louver, 0.5)
    frame = blur(frame, 0.7)

    # ---- Height / AO / Curvature
    rng = np.random.default_rng(20261128)
    low = ndi.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), 55)
    low = low / (np.abs(low).max() + 1e-6) * 2.6
    fine = ndi.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), 1.6)
    fine = fine / (np.abs(fine).max() + 1e-6) * 1.5
    R = 128.0 + (low + fine) * mask

    # 凹槽：先按沟槽压深，再叠唇边；最后功能凹口/凸板
    R = R * (1.0 - groove) + 47.0 * groove
    R = R * (1.0 - frame * 0.55) + 108.0 * (frame * 0.55)
    R = R * (1.0 - louver) + 39.0 * louver
    R = R * (1.0 - bay) + 116.0 * bay
    R = R * (1.0 - recess) + 41.0 * recess
    R = R * (1.0 - raise_) + 173.0 * raise_
    R = R + lip_only * 38.0
    R = blur(R, 0.65)
    R = np.clip(R, 32.0, 214.0)
    R = np.where(mask > 0.002, R, 128.0).astype(np.float32)

    # AO：中性 255，槽/口袋轻微变暗
    cav = np.clip((128.0 - R) / 92.0, 0.0, 1.0)
    G = 255.0 - blur(cav, 2.4) * 44.0 - recess * 12.0 - louver * 8.0
    G = np.clip(G, 196.0, 255.0)

    # Curvature：Laplacian 正峰 -> 倒角唇边
    lap = ndi.laplace(R.astype(np.float32))
    B = np.clip(lap * 3.2, 0.0, 205.0)
    B = blur(B, 0.55) * mask
    B = np.clip(B, 0.0, 205.0)

    relief = np.dstack([R, G, B]).clip(0, 255).astype(np.uint8)
    Image.fromarray(relief, "RGB").save(OUT_RELIEF)

    # ---- 板块 ID / 微色差
    barrier = Image.new("L", (1024, 512), 0)
    dbw = ImageDraw.Draw(barrier)
    for pts in PART_SEAMS:
        xy = [psmall(x, y) for x, y in pts]
        dbw.line(xy, fill=255, width=3, joint="curve")
        for u, v in xy:
            dbw.ellipse([u - 2, v - 2, u + 2, v + 2], fill=255)
    labels, nlab = ndi.label(mask_small & (np.asarray(barrier) == 0))
    tint = np.zeros((512, 1024, 3), np.float32)
    alpha = np.zeros((512, 1024), np.float32)
    base_warm = np.array([166.0, 151.0, 136.0], np.float32)
    base_cool = np.array([139.0, 151.0, 164.0], np.float32)
    rng2 = np.random.default_rng(81)
    central = set()
    for i in range(1, nlab + 1):
        sel = labels == i
        if sel.sum() < 90:
            continue
        cy, cx = ndi.center_of_mass(sel)
        wx = X_MIN + (cx / 1024.0) * (X_MAX - X_MIN)
        wy = Y_MIN + (cy / 512.0) * (Y_MAX - Y_MIN)
        base = base_cool if wy < -16.9 else base_warm
        if abs(wx) < 1.2 and -16.5 < wy < -9.5:
            off = np.array([0.035, 0.025, 0.015])  # 中央跨轴板略亮
            a = 28.0
            central.add(i)
        elif abs(wx) > 4.6:
            off = np.array([-0.045, -0.035, -0.02])  # 外缘板略暗
            a = 42.0
        else:
            off = rng2.uniform(-0.055, 0.055, 3)
            a = float(rng2.uniform(29.0, 41.0))
        tint[sel] = base * (1.0 + off)
        alpha[sel] = a
    # 大板块边界自然过渡（不出现块状硬边）
    for k in range(3):
        tint[..., k] = ndi.gaussian_filter(tint[..., k], 9.0)
    alpha = ndi.gaussian_filter(alpha, 4.0)
    tint4 = np.asarray(Image.fromarray(np.clip(tint, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32)
    alpha4 = np.asarray(Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32)

    col_rgb = tint4
    col_a = alpha4 * mask
    # 唇边微亮 + 暗钢凹槽
    l3 = lip_only[..., None]
    g3 = groove[..., None]
    r3 = recess[..., None]
    v3 = louver[..., None]
    b3 = bay[..., None]
    u3 = raise_[..., None]
    col_rgb = col_rgb * (1 - l3) + np.array([128, 132, 138], np.float32) * l3
    col_a = np.maximum(col_a, lip_only * 58.0)
    col_rgb = col_rgb * (1 - g3) + np.array([48, 52, 58], np.float32) * g3
    col_a = np.maximum(col_a, groove * 202.0)
    # 口袋 / 百叶 / 缺口
    col_rgb = col_rgb * (1 - r3) + np.array([17, 19, 23], np.float32) * r3
    col_a = np.maximum(col_a, recess * 232.0)
    col_rgb = col_rgb * (1 - v3) + np.array([22, 24, 28], np.float32) * v3
    col_a = np.maximum(col_a, louver * 224.0)
    col_rgb = col_rgb * (1 - b3) + np.array([96, 90, 83], np.float32) * b3
    col_a = np.maximum(col_a, bay * 48.0)
    col_rgb = col_rgb * (1 - u3) + np.array([196, 189, 177], np.float32) * u3
    col_a = np.maximum(col_a, raise_ * 38.0)
    col_a = np.clip(col_a * mask, 0, 255)
    col = np.dstack([col_rgb.clip(0, 255), col_a]).astype(np.uint8)
    Image.fromarray(col, "RGBA").save(OUT_COL)

    # ---- Decal（2x 绘制，文字/Logo 抗锯齿）
    dec = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dec)
    ink = (25, 27, 29, 218)
    ink2 = (25, 27, 29, 205)
    FONT_B = r"C:/Windows/Fonts/bahnschrift.ttf"
    FONT_C = r"C:/Windows/Fonts/consolab.ttf"

    def text_at(txt, x, y, h_m, max_w_m, fill=ink, font_path=FONT_B):
        size = max(8, int(round(h_m * PX_V2)))
        while size > 8:
            f = ImageFont.truetype(font_path, size)
            tw = dd.textlength(txt, font=f)
            if max_w_m is None or tw <= max_w_m * PX_U2:
                break
            size -= 1
        f = ImageFont.truetype(font_path, max(8, size))
        dd.text(p2(x, y), txt, font=f, fill=fill, anchor="mm")

    def outline(pts, width_m, fill=ink, closed=False):
        xy = [p2(x, y) for x, y in pts]
        if closed:
            xy = xy + [xy[0]]
        dd.line(xy, fill=fill, width=max(1, int(round(width_m * PX_U2))), joint="curve")

    # 微凸补强板 + 传感器暗槽（驾驶舱）
    for poly in MICRO_PLATES:
        outline(poly, 0.028, ink2, closed=True)
    outline(SENSOR_SLOT, 0.05, (18, 20, 22, 228))

    # Logo 1：左舷单侧，六边形双箭头 + HHL-08 // HEAVY TUG
    def logo_hex(cx, cy):
        w, h = 0.82, 0.98
        bx, by = cx, cy - 0.18
        pts = [(bx, by - h / 2), (bx + w / 2, by - h / 4),
               (bx + w / 2, by + h / 4), (bx, by + h / 2),
               (bx - w / 2, by + h / 4), (bx - w / 2, by - h / 4)]
        outline(pts, 0.045, ink, closed=True)
        outline([(bx - 0.21, by + h * 0.19), (bx, by + h * 0.02), (bx + 0.21, by + h * 0.19)], 0.055, ink)
        outline([(bx - 0.21, by - h * 0.19), (bx, by - h * 0.02), (bx + 0.21, by - h * 0.19)], 0.055, ink)
        outline([(bx - 0.25, by), (bx + 0.25, by)], 0.045, ink)
        text_at("HHL-08 //", cx, cy + 0.40, 0.155, 1.02)
        text_at("HEAVY TUG", cx, cy + 0.585, 0.125, 1.02, ink2)
    logo_hex(-3.40, -14.20)

    # Logo 2：右舷单侧，斜向工业菱形翼徽 + SEC-08 / HAULAGE
    def logo_diamond(cx, cy):
        bx, by = cx, cy - 0.17
        w, h = 0.96, 1.16
        pts = [(bx, by - h / 2), (bx + w / 2, by), (bx, by + h / 2), (bx - w / 2, by)]
        outline(pts, 0.045, ink, closed=True)
        for s in (-1, 1):
            for k in (0.10, 0.24, 0.38):
                outline([(bx + s * (0.11 + k * 0.45), by - 0.43 + k),
                         (bx + s * (0.30 + k * 0.45), by - 0.43 + k),
                         (bx + s * (0.11 + k * 0.45), by - 0.43 + k + 0.22)], 0.038, ink)
        outline([(bx - 0.28, by + 0.02), (bx + 0.28, by + 0.02)], 0.05, ink)
        text_at("SEC-08 /", cx, cy + 0.44, 0.155, 1.04)
        text_at("HAULAGE", cx, cy + 0.625, 0.125, 1.04, ink2)
    logo_diamond(4.40, -1.80)

    # 丝印
    text_at("001", -1.15, -21.55, 0.30, 0.52, ink)
    text_at("NO STEP", -2.85, -19.90, 0.155, 1.00, ink2)
    text_at("FWD DECK", -2.55, -15.70, 0.20, 1.35, ink)
    text_at("ACCESS", -2.35, -14.75, 0.14, 0.75, ink2)
    text_at("ACCESS", 2.35, -14.75, 0.14, 0.75, ink2)
    text_at("NO STEP", 4.00, 3.75, 0.15, 0.90, ink2)
    text_at("NO STEP", -4.00, 3.75, 0.15, 0.90, ink2)

    # 警示斜杠 /////
    for (a, b) in HAZARD_BARS:
        outline([a, b], 0.095, ink, closed=False)

    dec_small = dec.resize((W, H), Image.LANCZOS)
    dec_small.save(OUT_DECAL)

    # ---- Preview：guide + 高度浮雕 + col + decal
    guide = Image.open(GUIDE).convert("RGB").resize((2048, 1024), Image.LANCZOS)
    gnp = np.asarray(guide).astype(np.float32)
    rsmall = np.asarray(Image.fromarray(R.astype(np.uint8)).resize((2048, 1024), Image.LANCZOS)).astype(np.float32) / 255.0
    gy, gx = np.gradient(rsmall)
    shade = np.clip(0.82 + 0.30 * rsmall + 1.1 * (-gx * 0.7 - gy * 0.7), 0.55, 1.32)
    out = gnp * shade[..., None]
    c = np.asarray(Image.fromarray(col, "RGBA").resize((2048, 1024), Image.LANCZOS)).astype(np.float32)
    ca = (c[..., 3:4] / 255.0) * 0.82
    out = out * (1 - ca) + c[..., :3] * ca
    d = np.asarray(dec_small.resize((2048, 1024), Image.LANCZOS)).astype(np.float32)
    da = d[..., 3:4] / 255.0
    out = out * (1 - da) + d[..., :3] * da
    out = np.clip(out, 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGB").save(OUT_PREVIEW)

    # ---- 汇总
    for path in (OUT_RELIEF, OUT_COL, OUT_DECAL, OUT_PREVIEW):
        im = Image.open(path)
        print(f"{path}  {im.size[0]}x{im.size[1]} {im.mode}  {os.path.getsize(path)} bytes")
    print(f"elapsed {time.time() - T0:.2f}s")


if __name__ == "__main__":
    main()
