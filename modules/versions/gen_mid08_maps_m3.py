# -*- coding: utf-8 -*-
"""tools/gen_mid08_maps.py —— 按 spec.py 精确坐标生成 08 模块 4K 几何对齐科幻贴图

输出（build/textures/）：
  1. mid08_tech_decal.png  (4096x2048 RGBA, sRGB)      科幻工业微标、L型角标、45°科技导引线、局部功能带
  2. mid08_wear_grime.png  (4096x2048 RGB,  Non-Color) R=定向油渍流痕(螺栓/百叶/缝下) G=锐利金属刮痕 B=工艺细刻槽Bump

坐标映射（与 modules/mat_B0_mid08.py 严格一致）：
  Y in [Y_MIN, Y_MAX] -> U in [0, 1] -> px_x = u * W
  Z in [Z_MIN, Z_MAX] -> V in [0, 1] -> px_y = (1 - v) * H  (Pillow 顶=0，Blender V顶=1)
"""
import os
import sys
import json
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec

W, H = 4096, 2048
Y_MIN, Y_MAX = -4.25, 10.21
Z_MIN, Z_MAX = -3.38, 4.24

OUT_DIR = os.path.join(ROOT, "build", "textures")
os.makedirs(OUT_DIR, exist_ok=True)


def yz_to_img(y, z):
    u = (y - Y_MIN) / (Y_MAX - Y_MIN)
    v = (z - Z_MIN) / (Z_MAX - Z_MIN)
    return u * W, (1.0 - v) * H


def refpx_to_img(rx, ry):
    y = spec.y_of(spec.t_of_px(rx))
    z = spec.z_of_px(ry)
    return yz_to_img(y, z)


def load_font(name, size):
    paths = [
        os.path.join(r"C:\Windows\Fonts", name),
        r"C:\Windows\Fonts\bahnschrift.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_l_corner(draw, x, y, dx, dy, length, width, color):
    """画 L 型定位角标，dx/dy ∈ {-1, +1} 指向框内。"""
    draw.line([(x, y), (x + dx * length, y)], fill=color, width=width)
    draw.line([(x, y), (x, y + dy * length)], fill=color, width=width)


def draw_barcode(draw, x0, y0, w, h, color, rng):
    x = x0
    while x < x0 + w:
        bw = rng.choice([3, 4, 6, 9, 12])
        gap = rng.choice([3, 5, 7])
        if x + bw > x0 + w:
            bw = int(x0 + w - x)
        if bw > 0:
            draw.rectangle([x, y0, x + bw, y0 + h], fill=color)
        x += bw + gap


def draw_hazard_ticks(draw, x0, y0, count, step, w, h, skew, color):
    """画一组极克制的 45° 小警示斜杠。"""
    for i in range(count):
        bx = x0 + i * step
        poly = [(bx, y0 + h), (bx + w, y0 + h), (bx + w + skew, y0), (bx + skew, y0)]
        draw.polygon(poly, fill=color)


def draw_chamfer_frame(draw, x0, y0, x1, y1, ch, width, color):
    """画 45° 切角科技细框线。"""
    pts = [
        (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch),
        (x1, y1 - ch), (x1 - ch, y1), (x0 + ch, y1),
        (x0, y1 - ch), (x0, y0 + ch), (x0 + ch, y0),
    ]
    draw.line(pts, fill=color, width=width)


def build_tech_decal_and_bump():
    rng = random.Random(20261127)
    decal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(decal)
    bump = Image.new("L", (W, H), 128)
    db = ImageDraw.Draw(bump)

    # 工业丝网印刷配色（克制：深炭灰为主，少量褪色暖白，极少量工业深红棕）
    INK_DARK = (22, 20, 20, 232)
    INK_SUB = (32, 29, 28, 190)
    INK_LIGHT = (224, 216, 202, 210)
    INK_FAINT = (28, 24, 22, 120)
    BAND_DARK = (28, 19, 15, 56)   # 极克制功能色带

    f_big = load_font("bahnschrift.ttf", 92)
    f_med = load_font("bahnschrift.ttf", 36)
    f_sm = load_font("consolab.ttf", 23)
    f_xs = load_font("consolab.ttf", 18)

    # ---- 1. 叠板（MID_raise_01）斜切区：顺着叠板下沿的工艺细线 + NO STEP 标 ----
    rx0, ry0 = refpx_to_img(438, 520)
    rx1, ry1 = refpx_to_img(494, 520)
    d.line([(rx0, ry0), (rx1, ry1)], fill=INK_FAINT, width=3)
    db.line([(rx0, ry0), (rx1, ry1)], fill=72, width=4)
    # 45° 折角引线
    d.line([(rx1, ry1), (rx1 + 38, ry1 - 38), (rx1 + 115, ry1 - 38)], fill=INK_FAINT, width=3)
    db.line([(rx1, ry1), (rx1 + 38, ry1 - 38), (rx1 + 115, ry1 - 38)], fill=72, width=4)
    tx, ty = refpx_to_img(458, 514)
    d.text((tx, ty), "NO STEP // ARMOR-R", fill=INK_SUB, font=f_xs)
    # 叠板后缘小警示斜杠
    hx, hy = refpx_to_img(494, 511)
    draw_hazard_ticks(d, hx, hy, 5, 16, 8, 16, 10, INK_SUB)

    # ---- 2. 上肩斜面（mid_raise 后方至检修门之间，x507..552, y510..530）----
    sx0, sy0 = refpx_to_img(509, 510)
    sx1, sy1 = refpx_to_img(548, 529)
    # 局部防滑/隔热浅暗带（不越过门框和 D1 圆盖 x553）
    d.polygon([(sx0, sy0), (sx1, sy0), (sx1 - 24, sy1), (sx0, sy1)], fill=BAND_DARK)
    d.line([(sx0, sy1 + 6), (sx1 - 26, sy1 + 6)], fill=INK_SUB, width=3)
    db.line([(sx0, sy1 + 6), (sx1 - 26, sy1 + 6)], fill=76, width=4)
    d.text((sx0 + 18, sy0 + 14), "SEC-08 / UPPER SHROUD", fill=INK_SUB, font=f_xs)
    draw_barcode(d, sx0 + 18, sy0 + 44, 140, 22, INK_SUB, rng)

    # ---- 3. 检修门（hatch x562..597, y518..558）周边 L 型定位角标 + 维护微标 ----
    hx0, hy0 = refpx_to_img(560.5, 516.5)
    hx1, hy1 = refpx_to_img(598.5, 559.5)
    draw_l_corner(d, hx0, hy0, 1, 1, 28, 4, INK_DARK)
    draw_l_corner(d, hx1, hy0, -1, 1, 28, 4, INK_DARK)
    draw_l_corner(d, hx0, hy1, 1, -1, 28, 4, INK_DARK)
    draw_l_corner(d, hx1, hy1, -1, -1, 28, 4, INK_DARK)
    # 检修门内下方留白（避开锁扣）
    mx, my = refpx_to_img(576, 549)
    d.text((mx, my), "ACCESS 08-A", fill=INK_SUB, font=f_xs)
    d.text((mx, my + 22), "TORQUE 140 N.m", fill=INK_FAINT, font=f_xs)
    # 门下方横导引线
    mx0, my0 = refpx_to_img(563, 563.5)
    mx1, my1 = refpx_to_img(597, 563.5)
    d.line([(mx0, my0), (mx1, my1)], fill=INK_SUB, width=3)
    db.line([(mx0, my0), (mx1, my1)], fill=78, width=4)
    d.text((mx0 + 6, my0 + 8), "PRESSURIZED BAY // LOCK BEFORE FLIGHT", fill=INK_SUB, font=f_xs)

    # ---- 4. 主立面中上留白（警示纹上方 x438..552, y542..562）----
    lx0, ly0 = refpx_to_img(442, 553)
    lx1, ly1 = refpx_to_img(518, 553)
    # 极克制的 45° 折角科技导引线（参考图此区域可见细暗横标）
    pts_tech = [(lx0, ly0 - 26), (lx0 + 26, ly0), (lx1, ly0), (lx1 + 26, ly0 + 26)]
    d.line(pts_tech, fill=INK_FAINT, width=3)
    db.line(pts_tech, fill=76, width=4)
    d.text((lx0 + 36, ly0 - 26), "HULL PLATE 08-R  //  CLASS-IV COMPOSITE", fill=INK_SUB, font=f_sm)
    # 细微刻度标尺
    for i in range(18):
        tx = lx0 + 40 + i * 28
        th = 12 if i % 5 == 0 else 6
        d.line([(tx, ly0 + 4), (tx, ly0 + 4 + th)], fill=INK_FAINT, width=2)

    # 主立面中下留白（警示纹下方、08 左侧，避开 D6 x460..467 y583..587、D7 x417..434 y595..603）
    bx0, by0 = refpx_to_img(476, 588)
    bx1, by1 = refpx_to_img(524, 603)
    draw_chamfer_frame(d, bx0, by0, bx1, by1, 14, 3, INK_FAINT)
    db.line([(bx0 + 14, by0), (bx1 - 14, by0), (bx1, by0 + 14), (bx1, by1 - 14),
             (bx1 - 14, by1), (bx0 + 14, by1), (bx0, by1 - 14), (bx0, by0 + 14), (bx0 + 14, by0)],
            fill=80, width=4)
    d.text((bx0 + 18, by0 + 14), "AUX CONDUIT // 08-L", fill=INK_SUB, font=f_xs)
    draw_barcode(d, bx0 + 18, by0 + 44, 175, 24, INK_SUB, rng)
    draw_hazard_ticks(d, bx0 + 215, by0 + 44, 6, 18, 9, 24, 12, INK_SUB)

    # ---- 5. 下斜面护带（band_01 x472..518, y620..636 与 band_02 x550..605, y620..636）----
    for (x_a, x_b, label) in [(475, 514, "DRAIN-01 // VENT"), (554, 602, "JACK POINT  ▲  MAX 42T")]:
        px0, py0 = refpx_to_img(x_a, 622)
        px1, py1 = refpx_to_img(x_b, 634)
        draw_l_corner(d, px0, py0, 1, 1, 22, 3, INK_LIGHT)
        draw_l_corner(d, px1, py1, -1, -1, 22, 3, INK_LIGHT)
        d.text((px0 + 14, py0 + 18), label, fill=INK_LIGHT, font=f_xs)
        d.line([(px0 + 14, py0 + 46), (px1 - 18, py0 + 46)], fill=INK_FAINT, width=2)

    # ---- 6. 端盖（cap x637..665, y502..638）—— 对照参考图左图位置！----
    # 6a. 参考图端盖上部标志性深色 "M" 微标（x641..653, y518..534）
    cx_m, cy_m = refpx_to_img(641.5, 518.5)
    d.text((cx_m, cy_m), "M", fill=INK_DARK, font=f_big)
    d.line([(cx_m - 6, cy_m + 96), (cx_m + 92, cy_m + 96)], fill=INK_DARK, width=5)
    d.text((cx_m, cy_m + 104), "08-AFT", fill=INK_SUB, font=f_xs)
    # 端盖肩部斜带（顺后上切角走势）
    cs0, cs1 = refpx_to_img(638, 504)
    cs2, cs3 = refpx_to_img(656, 515)
    d.rectangle([cs0, cs1, cs2, cs3], fill=BAND_DARK)

    # 6b. 参考图端盖中段横标（x644..663, y558..568，避开端盖竖警示纹 x638..642）
    cm0, cm1 = refpx_to_img(644.5, 558)
    d.text((cm0, cm1), "CAUTION // AFT", fill=INK_DARK, font=f_sm)
    draw_barcode(d, cm0, cm1 + 30, 155, 22, INK_SUB, rng)
    d.line([(cm0, cm1 - 8), (cm0 + 190, cm1 - 8)], fill=INK_FAINT, width=3)
    db.line([(cm0, cm1 - 8), (cm0 + 190, cm1 - 8)], fill=76, width=4)

    # 6c. 端盖下部微框（避开 D11 x643..653 y602..607）
    cl0, cl1 = refpx_to_img(646, 616)
    cl2, cl3 = refpx_to_img(660, 626)
    draw_chamfer_frame(d, cl0, cl1, cl2, cl3, 10, 3, INK_DARK)
    d.text((cl0 + 14, cl1 + 14), "CAP-08", fill=INK_SUB, font=f_xs)

    # ---- 7. 给丝网印刷加自然微磨损（高频小点蚀，打破矢量贴纸感）----
    arr = np.array(decal, dtype=np.float32)
    alpha = arr[:, :, 3]
    # 生成低+高两层随机磨损掩膜（确定性种子）
    nrng = np.random.default_rng(20261127)
    small = nrng.random((H // 16, W // 16), dtype=np.float32)
    wear_lo = np.array(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    fine = nrng.random((H // 4, W // 4), dtype=np.float32)
    wear_hi = np.array(Image.fromarray((fine * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    # 约 14% 局部轻度斑驳剥落
    keep = np.clip((wear_lo * 0.65 + wear_hi * 0.35 - 0.18) / 0.22, 0.22, 1.0)
    arr[:, :, 3] = alpha * keep
    decal = Image.fromarray(arr.astype(np.uint8), "RGBA")

    bump = bump.filter(ImageFilter.GaussianBlur(radius=1.0))
    return decal, bump


def build_wear_grime(bump_img):
    rng = random.Random(20261128)
    grime = Image.new("L", (W, H), 0)
    dg = ImageDraw.Draw(grime)
    scratch = Image.new("L", (W, H), 0)
    ds = ImageDraw.Draw(scratch)

    # ---- R 通道：物理定向油渍流痕（只在螺栓、百叶、主缝、D9 凹槽正下方）----
    anchors_path = os.path.join(OUT_DIR, "mid08_geom_anchors.json")
    bolts = []
    if os.path.exists(anchors_path):
        bolts = json.load(open(anchors_path, encoding="utf-8")).get("bolts", [])

    # 1) 真实螺栓正下方短流痕（挑 55% 螺栓，长短错落）
    for (by, bz) in bolts:
        if rng.random() > 0.55:
            continue
        bx, b_py = yz_to_img(by, bz)
        length = rng.uniform(28, 125)
        w0 = rng.uniform(5, 11)
        strength = rng.randint(55, 145)
        steps = 10
        for s in range(steps):
            t0 = s / steps
            t1 = (s + 1) / steps
            val = int(strength * ((1.0 - t0) ** 1.6))
            ww = max(1, int(w0 * (1.0 - 0.55 * t0)))
            jitter = rng.uniform(-1.5, 1.5)
            dg.line([(bx + jitter, b_py + t0 * length), (bx + jitter, b_py + t1 * length)],
                    fill=val, width=ww)

    # 2) 观察窗百叶（x563..595, y531）、D3 百叶（x600..613, y544）、D9 凹槽（x420..464, y620..640）下沿油渍
    vent_zones = [
        (563, 595, 531.5, 22, 70, 190),
        (600, 613, 544.5, 10, 55, 155),
        (420, 464, 619.5, 18, 45, 130),
        (420, 464, 640.0, 14, 35, 110),
    ]
    for (x0, x1, ry, n_str, lmin, lmax) in vent_zones:
        for _ in range(n_str):
            rx = rng.uniform(x0, x1)
            px, py = refpx_to_img(rx, ry)
            length = rng.uniform(lmin, lmax)
            ww = rng.randint(6, 16)
            st = rng.randint(65, 165)
            for s in range(12):
                t0 = s / 12.0
                t1 = (s + 1) / 12.0
                val = int(st * ((1.0 - t0) ** 1.5))
                dg.line([(px, py + t0 * length), (px, py + t1 * length)], fill=val, width=max(2, int(ww * (1 - 0.4 * t0))))

    # 3) 三条主分缝（肩缝 y535、警示缝 y573、band 缝 y610）沿线稀疏短油渍
    for (seam_y, count, lmin, lmax) in [(535.2, 26, 25, 95), (573.2, 34, 30, 115), (610.2, 30, 28, 100)]:
        for _ in range(count):
            rx = rng.uniform(416, 614)
            px, py = refpx_to_img(rx, seam_y)
            length = rng.uniform(lmin, lmax)
            ww = rng.randint(5, 14)
            st = rng.randint(45, 125)
            for s in range(8):
                t0 = s / 8.0
                t1 = (s + 1) / 8.0
                dg.line([(px, py + t0 * length), (px, py + t1 * length)],
                        fill=int(st * ((1.0 - t0) ** 1.7)), width=max(2, int(ww * (1 - 0.5 * t0))))

    # 模糊 + 乘细微噪点打破平滑笔刷感
    grime = grime.filter(ImageFilter.GaussianBlur(radius=4.5))
    g_arr = np.array(grime, dtype=np.float32)
    nrng = np.random.default_rng(20261129)
    n_tex = nrng.random((H // 8, W // 8), dtype=np.float32)
    n_up = np.array(Image.fromarray((n_tex * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    g_arr = np.clip(g_arr * (0.55 + 0.85 * n_up), 0, 255).astype(np.uint8)
    grime = Image.fromarray(g_arr, "L")

    # ---- G 通道：极细锐利金属微划痕（贴合迎流前缘/切角走势，两头渐细，不做蜡笔灰杠）----
    scratch_zones = [
        # (rx0, rx1, ry0, ry1, count, len_min, len_max, alpha_range, base_deg)
        (408, 442, 520, 640, 85,  14, 75,  (70, 175),  0.0),    # 迎流前缘
        (414, 492, 504, 526, 45,  16, 72,  (65, 165), -14.0),   # 顺着前上长斜切走势
        (420, 615, 612, 640, 65,  14, 65,  (60, 155),  0.0),    # 下部护带磕碰
        (430, 615, 535, 610, 35,  12, 55,  (45, 120),  0.0),    # 主立面极稀疏微划痕
        (637, 662, 508, 635, 38,  12, 58,  (60, 155),  0.0),    # 端盖
    ]
    for (x0, x1, y0, y1, cnt, lmin, lmax, (a0, a1), base_deg) in scratch_zones:
        for _ in range(cnt):
            rx = rng.uniform(x0, x1)
            ry = rng.uniform(y0, y1)
            px, py = refpx_to_img(rx, ry)
            ang = math.radians(base_deg + rng.uniform(-7.0, 7.0))
            L = rng.uniform(lmin, lmax)
            peak = rng.randint(a0, a1)
            segs = 5
            cx, cy = px, py
            for s in range(segs):
                t = (s + 0.5) / segs
                # 两头渐细渐淡（正弦包络）
                val = int(peak * math.sin(math.pi * t))
                step_l = L / segs
                ang += math.radians(rng.uniform(-3.0, 3.0))
                nx = cx + math.cos(ang) * step_l
                ny = cy + math.sin(ang) * step_l
                ds.line([(cx, cy), (nx, ny)], fill=val, width=1)
                cx, cy = nx, ny

    # 保持锐利，不做大模糊
    scratch = scratch.filter(ImageFilter.GaussianBlur(radius=0.35))

    wear_rgb = Image.merge("RGB", (grime, scratch, bump_img))
    return wear_rgb


def main():
    decal, bump = build_tech_decal_and_bump()
    wear = build_wear_grime(bump)
    p_decal = os.path.join(OUT_DIR, "mid08_tech_decal.png")
    p_wear = os.path.join(OUT_DIR, "mid08_wear_grime.png")
    decal.save(p_decal)
    wear.save(p_wear)
    print("GEN_MAPS_OK", p_decal, p_wear)


if __name__ == "__main__":
    main()
