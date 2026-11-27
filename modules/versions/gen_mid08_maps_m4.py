# -*- coding: utf-8 -*-
"""tools/gen_mid08_maps.py —— 按 spec.py 精确坐标生成 08 模块 4K 几何对齐科幻与管线贴图（m4）

输出（build/textures/）：
  1. mid08_tech_decal.png   (4096x2048 RGBA, sRGB)      科幻工业微标、L型角标、45°科技引线、螺栓垫片/扭矩线、铭牌蚀刻、第三色工业点缀
  2. mid08_wear_grime.png   (4096x2048 RGB,  Non-Color) R=定向油渍+百叶尾流熏痕 G=沿走势渐细微划痕+锁扣磨损 B=工艺细刻槽+螺栓沉孔Bump
  3. mid08_neck_conduit.png (4096x2048 RGBA, sRGB)      连接颈 N1-N8 重工管线束、波纹软管、液压硬管、卡箍与工业色环
  4. mid08_neck_height.png  (4096x2048 RGB,  Non-Color) R=高精度半圆管道/波纹/卡箍高度图 G=管间深槽AO压暗 B=管件粗糙度/反光分化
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
    for i in range(count):
        bx = x0 + i * step
        poly = [(bx, y0 + h), (bx + w, y0 + h), (bx + w + skew, y0), (bx + skew, y0)]
        draw.polygon(poly, fill=color)


def draw_chamfer_frame(draw, x0, y0, x1, y1, ch, width, color):
    pts = [
        (x0 + ch, y0), (x1 - ch, y0), (x1, y0 + ch),
        (x1, y1 - ch), (x1 - ch, y1), (x0 + ch, y1),
        (x0, y1 - ch), (x0, y0 + ch), (x0 + ch, y0),
    ]
    draw.line(pts, fill=color, width=width)


def _load_bolts():
    anchors_path = os.path.join(OUT_DIR, "mid08_geom_anchors.json")
    if os.path.exists(anchors_path):
        return json.load(open(anchors_path, encoding="utf-8")).get("bolts", [])
    return []


# ==============================================================================
# 1. 科幻工业微标 + 螺栓垫片/扭矩线 + 铭牌蚀刻 + 第三色航空点缀
# ==============================================================================
def build_tech_decal_and_bump(bolts):
    rng = random.Random(20261127)
    decal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(decal)
    bump = Image.new("L", (W, H), 128)
    db = ImageDraw.Draw(bump)

    INK_DARK = (22, 20, 20, 232)
    INK_SUB = (32, 29, 28, 192)
    INK_LIGHT = (224, 216, 202, 210)
    INK_FAINT = (28, 24, 22, 122)
    BAND_DARK = (28, 19, 15, 56)
    # 极克制的航空第三色点缀（面积 < 0.5%）
    ACCENT_RED = (148, 26, 22, 225)
    ACCENT_YEL = (196, 156, 48, 215)
    TORQUE_WHT = (222, 214, 192, 185)
    WASHER_RING = (24, 20, 18, 130)

    f_big = load_font("bahnschrift.ttf", 92)
    f_sm = load_font("consolab.ttf", 23)
    f_xs = load_font("consolab.ttf", 18)
    f_micro = load_font("consolab.ttf", 13)

    # ---- 1. 叠板（MID_raise_01）：工艺引线 + NO STEP + 暗红警示小框 ----
    rx0, ry0 = refpx_to_img(438, 520)
    rx1, ry1 = refpx_to_img(494, 520)
    d.line([(rx0, ry0), (rx1, ry1)], fill=INK_FAINT, width=3)
    db.line([(rx0, ry0), (rx1, ry1)], fill=72, width=4)
    d.line([(rx1, ry1), (rx1 + 38, ry1 - 38), (rx1 + 115, ry1 - 38)], fill=INK_FAINT, width=3)
    db.line([(rx1, ry1), (rx1 + 38, ry1 - 38), (rx1 + 115, ry1 - 38)], fill=72, width=4)
    tx, ty = refpx_to_img(458, 514)
    # 极小暗红禁止竖条 + NO STEP
    d.rectangle([tx - 14, ty + 2, tx - 6, ty + 18], fill=ACCENT_RED)
    d.text((tx, ty), "NO STEP // ARMOR-R", fill=INK_SUB, font=f_xs)
    hx, hy = refpx_to_img(494, 511)
    draw_hazard_ticks(d, hx, hy, 5, 16, 8, 16, 10, INK_SUB)

    # ---- 2. 上肩斜面（x509..548, y510..529）----
    sx0, sy0 = refpx_to_img(509, 510)
    sx1, sy1 = refpx_to_img(548, 529)
    d.polygon([(sx0, sy0), (sx1, sy0), (sx1 - 24, sy1), (sx0, sy1)], fill=BAND_DARK)
    d.line([(sx0, sy1 + 6), (sx1 - 26, sy1 + 6)], fill=INK_SUB, width=3)
    db.line([(sx0, sy1 + 6), (sx1 - 26, sy1 + 6)], fill=76, width=4)
    d.text((sx0 + 18, sy0 + 14), "SEC-08 / UPPER SHROUD", fill=INK_SUB, font=f_xs)
    draw_barcode(d, sx0 + 18, sy0 + 44, 140, 22, INK_SUB, rng)

    # ---- 3. 检修门（hatch x562..597, y518..558）周边角标 + 第三色锁定小三角 ----
    hx0, hy0 = refpx_to_img(560.5, 516.5)
    hx1, hy1 = refpx_to_img(598.5, 559.5)
    draw_l_corner(d, hx0, hy0, 1, 1, 28, 4, INK_DARK)
    draw_l_corner(d, hx1, hy0, -1, 1, 28, 4, INK_DARK)
    draw_l_corner(d, hx0, hy1, 1, -1, 28, 4, INK_DARK)
    draw_l_corner(d, hx1, hy1, -1, -1, 28, 4, INK_DARK)
    mx, my = refpx_to_img(576, 549)
    # 暗工业红锁定三角（2.5 cm 宽，极克制点缀）
    d.polygon([(mx - 22, my + 10), (mx - 8, my + 3), (mx - 8, my + 17)], fill=ACCENT_RED)
    d.text((mx, my), "ACCESS 08-A", fill=INK_SUB, font=f_xs)
    d.text((mx, my + 22), "TORQUE 140 N.m", fill=INK_FAINT, font=f_xs)
    mx0, my0 = refpx_to_img(563, 563.5)
    mx1, my1 = refpx_to_img(597, 563.5)
    d.line([(mx0, my0), (mx1, my1)], fill=INK_SUB, width=3)
    db.line([(mx0, my0), (mx1, my1)], fill=78, width=4)
    d.text((mx0 + 6, my0 + 8), "PRESSURIZED BAY // LOCK BEFORE FLIGHT", fill=INK_SUB, font=f_xs)

    # ---- 4. 主立面留白 ----
    lx0, ly0 = refpx_to_img(442, 553)
    lx1, ly1 = refpx_to_img(518, 553)
    pts_tech = [(lx0, ly0 - 26), (lx0 + 26, ly0), (lx1, ly0), (lx1 + 26, ly0 + 26)]
    d.line(pts_tech, fill=INK_FAINT, width=3)
    db.line(pts_tech, fill=76, width=4)
    d.text((lx0 + 36, ly0 - 26), "HULL PLATE 08-R  //  CLASS-IV COMPOSITE", fill=INK_SUB, font=f_sm)
    for i in range(18):
        tx = lx0 + 40 + i * 28
        th = 12 if i % 5 == 0 else 6
        d.line([(tx, ly0 + 4), (tx, ly0 + 4 + th)], fill=INK_FAINT, width=2)

    bx0, by0 = refpx_to_img(476, 588)
    bx1, by1 = refpx_to_img(524, 603)
    draw_chamfer_frame(d, bx0, by0, bx1, by1, 14, 3, INK_FAINT)
    db.line([(bx0 + 14, by0), (bx1 - 14, by0), (bx1, by0 + 14), (bx1, by1 - 14),
             (bx1 - 14, by1), (bx0 + 14, by1), (bx0, by1 - 14), (bx0, by0 + 14), (bx0 + 14, by0)],
            fill=80, width=4)
    d.text((bx0 + 18, by0 + 14), "AUX CONDUIT // 08-L", fill=INK_SUB, font=f_xs)
    draw_barcode(d, bx0 + 18, by0 + 44, 175, 24, INK_SUB, rng)
    draw_hazard_ticks(d, bx0 + 215, by0 + 44, 6, 18, 9, 24, 12, INK_SUB)

    # ---- 5. 下斜面护带 ----
    for (x_a, x_b, label) in [(475, 514, "DRAIN-01 // VENT"), (554, 602, "JACK POINT  ▲  MAX 42T")]:
        px0, py0 = refpx_to_img(x_a, 622)
        px1, py1 = refpx_to_img(x_b, 634)
        draw_l_corner(d, px0, py0, 1, 1, 22, 3, INK_LIGHT)
        draw_l_corner(d, px1, py1, -1, -1, 22, 3, INK_LIGHT)
        d.text((px0 + 14, py0 + 18), label, fill=INK_LIGHT, font=f_xs)
        d.line([(px0 + 14, py0 + 46), (px1 - 18, py0 + 46)], fill=INK_FAINT, width=2)

    # ---- 6. 端盖（cap x637..665）+ 暗黄工业小色标 ----
    cx_m, cy_m = refpx_to_img(641.5, 518.5)
    d.text((cx_m, cy_m), "M", fill=INK_DARK, font=f_big)
    d.line([(cx_m - 6, cy_m + 96), (cx_m + 92, cy_m + 96)], fill=INK_DARK, width=5)
    d.text((cx_m, cy_m + 104), "08-AFT", fill=INK_SUB, font=f_xs)
    cs0, cs1 = refpx_to_img(638, 504)
    cs2, cs3 = refpx_to_img(656, 515)
    d.rectangle([cs0, cs1, cs2, cs3], fill=BAND_DARK)

    cm0, cm1 = refpx_to_img(644.5, 558)
    d.rectangle([cm0, cm1 - 16, cm0 + 42, cm1 - 10], fill=ACCENT_YEL)
    d.text((cm0, cm1), "CAUTION // AFT", fill=INK_DARK, font=f_sm)
    draw_barcode(d, cm0, cm1 + 30, 155, 22, INK_SUB, rng)
    d.line([(cm0, cm1 - 8), (cm0 + 190, cm1 - 8)], fill=INK_FAINT, width=3)
    db.line([(cm0, cm1 - 8), (cm0 + 190, cm1 - 8)], fill=76, width=4)

    cl0, cl1 = refpx_to_img(646, 616)
    cl2, cl3 = refpx_to_img(660, 626)
    draw_chamfer_frame(d, cl0, cl1, cl2, cl3, 10, 3, INK_DARK)
    d.text((cl0 + 14, cl1 + 14), "CAP-08", fill=INK_SUB, font=f_xs)

    # ---- 7. 铭牌蚀刻微字（D6 / D7 / D8 / D11，也供 M_LabelGrey 叠用）----
    plates = [
        ((460, 583, 467, 587), "P-06", "HV"),
        ((417, 595, 434, 603), "ID-08-FWD", "SER 4401"),
        ((601, 603.5, 614, 607.5), "SYS-08B", "OK"),
        ((643, 602, 653, 607), "CAP-11", "AFT"),
    ]
    for ((x0, y0, x1, y1), line1, line2) in plates:
        px0, py0 = refpx_to_img(x0 + 0.8, y0 + 0.7)
        px1, py1 = refpx_to_img(x1 - 0.8, y1 - 0.7)
        if px1 > px0 + 12 and py1 > py0 + 8:
            d.rectangle([px0, py0, px1, py1], outline=(24, 24, 26, 200), width=2)
            d.text((px0 + 6, py0 + 4), line1, fill=(22, 22, 24, 220), font=f_micro)
            if py1 - py0 > 24:
                d.text((px0 + 6, py0 + 20), line2, fill=(38, 36, 36, 185), font=f_micro)
                draw_barcode(d, px0 + 8, py1 - 14, min(70, int(px1 - px0 - 16)), 8, (26, 26, 28, 190), rng)

    # ---- 8. 172 颗真实螺栓：垫片沉孔暗圈 + 微凹 Bump + 25% 防松扭矩校验漆线 ----
    for (by, bz) in bolts:
        bx, b_py = yz_to_img(by, bz)
        r_out = 9.0
        r_in = 5.5
        # 沉孔暗圈
        d.ellipse([bx - r_out, b_py - r_out, bx + r_out, b_py + r_out], outline=WASHER_RING, width=2)
        db.ellipse([bx - r_out, b_py - r_out, bx + r_out, b_py + r_out], outline=82, width=2)
        # 约 25% 螺栓画一条 3.5 cm 极细防松扭矩漆线（Torque Stripe）
        if rng.random() < 0.25:
            ang = math.radians(rng.uniform(-35, 35) + rng.choice([0, 90]))
            col_t = TORQUE_WHT if rng.random() < 0.7 else ACCENT_YEL
            x_s = bx + math.cos(ang) * r_in
            y_s = b_py + math.sin(ang) * r_in
            x_e = bx + math.cos(ang) * (r_out + 7.0)
            y_e = b_py + math.sin(ang) * (r_out + 7.0)
            d.line([(x_s, y_s), (x_e, y_e)], fill=col_t, width=2)

    # ---- 9. 丝网印刷自然微磨损（14% 轻微斑驳剥落）----
    arr = np.array(decal, dtype=np.float32)
    alpha = arr[:, :, 3]
    nrng = np.random.default_rng(20261127)
    small = nrng.random((H // 16, W // 16), dtype=np.float32)
    wear_lo = np.array(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    fine = nrng.random((H // 4, W // 4), dtype=np.float32)
    wear_hi = np.array(Image.fromarray((fine * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    keep = np.clip((wear_lo * 0.65 + wear_hi * 0.35 - 0.16) / 0.22, 0.28, 1.0)
    arr[:, :, 3] = alpha * keep
    decal = Image.fromarray(arr.astype(np.uint8), "RGBA")

    bump = bump.filter(ImageFilter.GaussianBlur(radius=0.8))
    return decal, bump


# ==============================================================================
# 2. 定向油渍 + 百叶后方尾流熏痕 + 迎流微砂蚀 + 渐细划痕
# ==============================================================================
def build_wear_grime(bump_img, bolts):
    rng = random.Random(20261128)
    grime = Image.new("L", (W, H), 0)
    dg = ImageDraw.Draw(grime)
    scratch = Image.new("L", (W, H), 0)
    ds = ImageDraw.Draw(scratch)

    # 1) 真实螺栓正下方短油渍流痕（55% 螺栓）
    for (by, bz) in bolts:
        if rng.random() > 0.55:
            continue
        bx, b_py = yz_to_img(by, bz)
        length = rng.uniform(26, 120)
        w0 = rng.uniform(5, 10)
        strength = rng.randint(55, 140)
        for s in range(10):
            t0, t1 = s / 10.0, (s + 1) / 10.0
            val = int(strength * ((1.0 - t0) ** 1.6))
            ww = max(1, int(w0 * (1.0 - 0.55 * t0)))
            jit = rng.uniform(-1.2, 1.2)
            dg.line([(bx + jit, b_py + t0 * length), (bx + jit, b_py + t1 * length)], fill=val, width=ww)

    # 2) 百叶 / D9 凹槽下沿短油渍
    vent_zones = [
        (563, 595, 531.5, 22, 65, 175),
        (600, 613, 544.5, 10, 50, 145),
        (420, 464, 619.5, 18, 45, 125),
        (420, 464, 640.0, 14, 35, 105),
    ]
    for (x0, x1, ry, n_str, lmin, lmax) in vent_zones:
        for _ in range(n_str):
            rx = rng.uniform(x0, x1)
            px, py = refpx_to_img(rx, ry)
            length = rng.uniform(lmin, lmax)
            ww = rng.randint(6, 15)
            st = rng.randint(65, 160)
            for s in range(12):
                t0, t1 = s / 12.0, (s + 1) / 12.0
                dg.line([(px, py + t0 * length), (px, py + t1 * length)],
                        fill=int(st * ((1.0 - t0) ** 1.5)), width=max(2, int(ww * (1 - 0.4 * t0))))

    # 3) 新增：观察窗百叶 & D3 百叶后侧沿船尾 (+Y) 淡炭黑尾流排气熏痕
    for (rx_start, ry0, ry1, n_plume, l_min, l_max, st_max) in [
        (595.5, 520, 531, 16, 45, 130, 95),   # 观察窗百叶后方
        (612.5, 538.5, 544, 10, 22, 65, 115), # D3 门右百叶后方
    ]:
        for _ in range(n_plume):
            ry = rng.uniform(ry0, ry1)
            px, py = refpx_to_img(rx_start, ry)
            plen = rng.uniform(l_min, l_max)
            ww = rng.randint(8, 22)
            st = rng.randint(35, st_max)
            for s in range(10):
                t0, t1 = s / 10.0, (s + 1) / 10.0
                dg.line([(px + t0 * plen, py), (px + t1 * plen, py)],
                        fill=int(st * ((1.0 - t0) ** 1.8)), width=max(3, int(ww * (1 + 0.5 * t0))))

    # 4) 三条主分缝稀疏短油渍
    for (seam_y, count, lmin, lmax) in [(535.2, 24, 24, 90), (573.2, 32, 28, 110), (610.2, 28, 26, 95)]:
        for _ in range(count):
            rx = rng.uniform(416, 614)
            px, py = refpx_to_img(rx, seam_y)
            length = rng.uniform(lmin, lmax)
            ww = rng.randint(5, 13)
            st = rng.randint(45, 120)
            for s in range(8):
                t0, t1 = s / 8.0, (s + 1) / 8.0
                dg.line([(px, py + t0 * length), (px, py + t1 * length)],
                        fill=int(st * ((1.0 - t0) ** 1.7)), width=max(2, int(ww * (1 - 0.5 * t0))))

    grime = grime.filter(ImageFilter.GaussianBlur(radius=4.5))
    g_arr = np.array(grime, dtype=np.float32)
    nrng = np.random.default_rng(20261129)
    n_tex = nrng.random((H // 8, W // 8), dtype=np.float32)
    n_up = np.array(Image.fromarray((n_tex * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    g_arr = np.clip(g_arr * (0.55 + 0.85 * n_up), 0, 255).astype(np.uint8)
    grime = Image.fromarray(g_arr, "L")

    # ---- G 通道：沿迎流与切角走势的两头渐细 1px 金属微划痕 + 门锁周边手触细擦痕 ----
    scratch_zones = [
        (408, 442, 520, 640, 85,  14, 75,  (70, 175),  0.0),
        (414, 492, 504, 526, 45,  16, 72,  (65, 165), -14.0),
        (420, 615, 612, 640, 65,  14, 65,  (60, 155),  0.0),
        (430, 615, 535, 610, 35,  12, 55,  (45, 120),  0.0),
        (637, 662, 508, 635, 38,  12, 58,  (60, 155),  0.0),
    ]
    for (x0, x1, y0, y1, cnt, lmin, lmax, (a0, a1), base_deg) in scratch_zones:
        for _ in range(cnt):
            rx = rng.uniform(x0, x1)
            ry = rng.uniform(y0, y1)
            px, py = refpx_to_img(rx, ry)
            ang = math.radians(base_deg + rng.uniform(-7.0, 7.0))
            L = rng.uniform(lmin, lmax)
            peak = rng.randint(a0, a1)
            cx, cy = px, py
            for s in range(5):
                t = (s + 0.5) / 5.0
                val = int(peak * math.sin(math.pi * t))
                step_l = L / 5.0
                ang += math.radians(rng.uniform(-3.0, 3.0))
                nx, ny = cx + math.cos(ang) * step_l, cy + math.sin(ang) * step_l
                ds.line([(cx, cy), (nx, ny)], fill=val, width=1)
                cx, cy = nx, ny

    # 门锁周边细微擦痕（检修门左侧两个锁扣附近）
    for (lrx, lry) in [(573.5, 537.5), (573.5, 550.5)]:
        lx, ly = refpx_to_img(lrx, lry)
        for _ in range(18):
            ang = rng.uniform(0, 2 * math.pi)
            r0 = rng.uniform(6, 26)
            L = rng.uniform(6, 18)
            x0, y0 = lx + math.cos(ang) * r0, ly + math.sin(ang) * r0
            x1, y1 = x0 + math.cos(ang + 1.2) * L, y0 + math.sin(ang + 1.2) * L
            ds.line([(x0, y0), (x1, y1)], fill=rng.randint(55, 130), width=1)

    scratch = scratch.filter(ImageFilter.GaussianBlur(radius=0.35))
    return Image.merge("RGB", (grime, scratch, bump_img))


# ==============================================================================
# 3. 连接颈（N1-N8 + P1-P2）重工管线束 / 波纹软管 / 液压硬管 / 卡箍 4K 贴图
# ==============================================================================
def build_neck_conduit_maps():
    """在连接颈 x 614..638 区间内，按 spec.MID08_NECK_BLOCKS 逐块生成高精度管线材质图。"""
    col = np.zeros((H, W, 4), dtype=np.float32)       # RGBA (0..255)
    height = np.full((H, W), 0.15, dtype=np.float32)   # 0..1 立体高度
    ao_map = np.ones((H, W), dtype=np.float32)         # 0..1 (低=深槽暗影)
    rough_m = np.full((H, W), 0.50, dtype=np.float32)  # 0..1 目标粗糙度信号

    nx0_f, _ = refpx_to_img(614.0, 503.0)
    nx1_f, _ = refpx_to_img(638.0, 503.0)
    nx0, nx1 = max(0, int(math.floor(nx0_f))), min(W, int(math.ceil(nx1_f)))
    xs = np.arange(nx0, nx1, dtype=np.float32)
    u_x = (xs - nx0) / max(1.0, float(nx1 - nx0))     # 0..1 沿颈宽 Y 方向

    def paint_pipe_band(y0, y1, kind, base_rgb, rough_val, corrug_freq=0.0, stripe_u=None, stripe_rgb=None):
        """在 [y0, y1) 行画一根水平圆柱管（精确半圆剖面高度 + 管间暗槽 + 可选波纹/色环）。"""
        y0i = max(0, int(round(y0)))
        y1i = min(H, int(round(y1)))
        if y1i <= y0i + 3:
            return
        ys = np.arange(y0i, y1i, dtype=np.float32)
        # 归一化半径坐标 [-1, 1]
        v = 2.0 * (ys - y0i) / max(1.0, float(y1i - y0i - 1)) - 1.0
        # 管间留 10% 深沟
        r_eff = np.clip(v / 0.90, -1.0, 1.0)
        cyl = np.sqrt(np.clip(1.0 - r_eff * r_eff, 0.0, 1.0))     # 半圆剖面 0..1
        inside = (np.abs(v) <= 0.92).astype(np.float32)

        # 2D 网格
        H2 = cyl[:, None] * np.ones_like(u_x)[None, :]
        # 波纹软管（高频竖向肋纹）
        if corrug_freq > 0.0:
            rib = 0.5 + 0.5 * np.sin(2.0 * math.pi * corrug_freq * u_x[None, :])
            H2 = H2 * (0.76 + 0.24 * rib)
            ao_cor = 0.72 + 0.28 * rib
        else:
            ao_cor = 1.0

        # 管间深沟 AO（边缘发暗、管顶亮）
        ao2 = (0.18 + 0.82 * (cyl[:, None] ** 0.55)) * ao_cor
        ao2 = np.where(inside[:, None] > 0.5, ao2, 0.10)

        # 颜色（底色 + 略带顶部微亮梯度 + 可选工业管道色环）
        c2 = np.zeros((y1i - y0i, nx1 - nx0, 3), dtype=np.float32)
        for ch in range(3):
            c2[:, :, ch] = base_rgb[ch] * (0.85 + 0.25 * cyl[:, None])
        if stripe_u is not None and stripe_rgb is not None:
            for (su0, su1) in stripe_u:
                m_st = (u_x[None, :] >= su0) & (u_x[None, :] <= su1) & (inside[:, None] > 0.5)
                for ch in range(3):
                    c2[:, :, ch] = np.where(m_st, stripe_rgb[ch], c2[:, :, ch])

        # 写入总图
        sub_h = height[y0i:y1i, nx0:nx1]
        height[y0i:y1i, nx0:nx1] = np.maximum(sub_h, 0.12 + 0.78 * H2 * inside[:, None])
        ao_map[y0i:y1i, nx0:nx1] = np.minimum(ao_map[y0i:y1i, nx0:nx1], ao2)
        rough_m[y0i:y1i, nx0:nx1] = np.where(inside[:, None] > 0.5, rough_val, 0.75)
        col[y0i:y1i, nx0:nx1, :3] = np.where(inside[:, None, None] > 0.5, c2, 16.0)
        col[y0i:y1i, nx0:nx1, 3] = 255.0

    def paint_clamps(y0, y1, u_positions, width_u=0.055, clamp_rgb=(98, 102, 110)):
        """在指定横向 u 位置画竖向金属管箍/扎带（包在管子外层，略高出管面 + 亮钢边）。"""
        y0i = max(0, int(round(y0)))
        y1i = min(H, int(round(y1)))
        if y1i <= y0i + 2:
            return
        for uc in u_positions:
            m_x = np.abs(u_x - uc) <= (width_u * 0.5)
            m_edge = (np.abs(u_x - uc) >= (width_u * 0.36)) & m_x
            if not np.any(m_x):
                continue
            # 卡箍比管面略隆起，边缘压出清晰棱线
            height[y0i:y1i, nx0:nx1][:, m_x] = 0.96
            height[y0i:y1i, nx0:nx1][:, m_edge] = 0.80
            ao_map[y0i:y1i, nx0:nx1][:, m_x] = 0.95
            ao_map[y0i:y1i, nx0:nx1][:, m_edge] = 0.35
            rough_m[y0i:y1i, nx0:nx1][:, m_x] = 0.24
            for ch in range(3):
                col[y0i:y1i, nx0:nx1, ch][:, m_x] = clamp_rgb[ch]
            col[y0i:y1i, nx0:nx1, 3][:, m_x] = 255.0

    def paint_machined_beam(y0, y1, base_rgb=(128, 134, 144)):
        """给 N2 / N7 亮横梁画精铣减重槽与横向加强筋（保持桥梁感）。"""
        y0i = max(0, int(round(y0)))
        y1i = min(H, int(round(y1)))
        if y1i <= y0i + 4:
            return
        h_span = y1i - y0i
        col[y0i:y1i, nx0:nx1, :3] = base_rgb
        col[y0i:y1i, nx0:nx1, 3] = 255.0
        height[y0i:y1i, nx0:nx1] = 0.78
        ao_map[y0i:y1i, nx0:nx1] = 0.92
        rough_m[y0i:y1i, nx0:nx1] = 0.26
        # 中间 3 个精铣长圆减重凹槽
        sy0 = y0i + int(h_span * 0.28)
        sy1 = y0i + int(h_span * 0.72)
        for (u0, u1) in [(0.08, 0.32), (0.38, 0.62), (0.68, 0.92)]:
            mx = (u_x >= u0) & (u_x <= u1)
            height[sy0:sy1, nx0:nx1][:, mx] = 0.32
            ao_map[sy0:sy1, nx0:nx1][:, mx] = 0.48
            rough_m[sy0:sy1, nx0:nx1][:, mx] = 0.44
            for ch in range(3):
                col[sy0:sy1, nx0:nx1, ch][:, mx] = base_rgb[ch] * 0.68

    # 逐块读取 spec.MID08_NECK_BLOCKS 精准铺设管线！
    for (nid, ry0, ry1, _d0, _mat, _src) in spec.MID08_NECK_BLOCKS:
        _, py0 = refpx_to_img(625.0, ry0)
        _, py1 = refpx_to_img(625.0, ry1)
        span = py1 - py0
        if nid == "N1":
            # 3 根平行重工液压硬管 + 2 道金属卡箍
            for k in range(3):
                paint_pipe_band(py0 + span * k / 3.0, py0 + span * (k + 1) / 3.0,
                                "rigid", (62, 66, 74), 0.30, corrug_freq=0.0,
                                stripe_u=[(0.72, 0.76)] if k == 1 else None, stripe_rgb=(162, 74, 34))
            paint_clamps(py0, py1, [0.24, 0.78], width_u=0.055)
        elif nid in ("N2", "N7"):
            # 亮钢结构桥梁 + 精铣减重槽
            paint_machined_beam(py0, py1)
        elif nid == "N3":
            # 中部主连接腔（最醒目）：上粗波纹软管 + 中双联液压硬管(带暗橙色环) + 下密集线缆束 + 卡箍
            paint_pipe_band(py0, py0 + span * 0.34, "flex", (46, 48, 54), 0.56, corrug_freq=26.0)
            paint_pipe_band(py0 + span * 0.35, py0 + span * 0.55, "rigid", (74, 78, 86), 0.25,
                            corrug_freq=0.0, stripe_u=[(0.30, 0.35), (0.37, 0.39)], stripe_rgb=(178, 86, 36))
            paint_pipe_band(py0 + span * 0.56, py0 + span * 0.74, "rigid", (64, 68, 76), 0.28,
                            corrug_freq=0.0, stripe_u=[(0.62, 0.67)], stripe_rgb=(188, 152, 52))
            # 下排 3 根细编织电缆
            for k in range(3):
                y_a = py0 + span * (0.76 + 0.08 * k)
                y_b = py0 + span * (0.76 + 0.08 * (k + 1))
                paint_pipe_band(y_a, y_b, "cable", (38, 40, 44), 0.62, corrug_freq=42.0)
            paint_clamps(py0, py1, [0.18, 0.50, 0.82], width_u=0.052, clamp_rgb=(96, 100, 108))
        elif nid in ("N4", "N5"):
            # 双联高压导流管 + 中央卡箍
            for k in range(2):
                paint_pipe_band(py0 + span * k / 2.0, py0 + span * (k + 1) / 2.0,
                                "rigid", (66, 70, 78), 0.28, corrug_freq=0.0)
            paint_clamps(py0, py1, [0.32, 0.68], width_u=0.055)
        elif nid == "N6":
            # 粗波纹冷却管 + 散热细管
            paint_pipe_band(py0, py0 + span * 0.52, "flex", (44, 46, 52), 0.58, corrug_freq=24.0)
            paint_pipe_band(py0 + span * 0.54, py1, "rigid", (60, 64, 70), 0.32, corrug_freq=0.0)
            paint_clamps(py0, py1, [0.25, 0.75], width_u=0.055)
        elif nid == "N8":
            # 底部双管路
            for k in range(2):
                paint_pipe_band(py0 + span * k / 2.0, py0 + span * (k + 1) / 2.0,
                                "flex", (48, 50, 56), 0.54, corrug_freq=28.0)
            paint_clamps(py0, py1, [0.50], width_u=0.06)

    # 轻微叠加金属拉丝与油渍变化，避免管子太干净
    nrng = np.random.default_rng(20261130)
    n_s = nrng.random((H // 12, W // 12), dtype=np.float32)
    n_up = np.array(Image.fromarray((n_s * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    col[:, :, :3] = np.clip(col[:, :, :3] * (0.86 + 0.24 * n_up[:, :, None]), 0, 255)

    conduit_img = Image.fromarray(col.astype(np.uint8), "RGBA")
    h_u8 = np.clip(height * 255.0, 0, 255).astype(np.uint8)
    a_u8 = np.clip(ao_map * 255.0, 0, 255).astype(np.uint8)
    r_u8 = np.clip(rough_m * 255.0, 0, 255).astype(np.uint8)
    # 高度图极轻微平滑消除锯齿
    h_pil = Image.fromarray(h_u8, "L").filter(ImageFilter.GaussianBlur(radius=0.8))
    neck_height_img = Image.merge("RGB", (h_pil, Image.fromarray(a_u8, "L"), Image.fromarray(r_u8, "L")))
    return conduit_img, neck_height_img


def main():
    bolts = _load_bolts()
    decal, bump = build_tech_decal_and_bump(bolts)
    wear = build_wear_grime(bump, bolts)
    neck_col, neck_h = build_neck_conduit_maps()

    p_decal = os.path.join(OUT_DIR, "mid08_tech_decal.png")
    p_wear = os.path.join(OUT_DIR, "mid08_wear_grime.png")
    p_neck_c = os.path.join(OUT_DIR, "mid08_neck_conduit.png")
    p_neck_h = os.path.join(OUT_DIR, "mid08_neck_height.png")
    decal.save(p_decal)
    wear.save(p_wear)
    neck_col.save(p_neck_c)
    neck_h.save(p_neck_h)
    print("GEN_MAPS_M4_OK", p_decal, p_wear, p_neck_c, p_neck_h)


if __name__ == "__main__":
    main()
