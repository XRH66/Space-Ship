#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_tex_side_fwd_pod.py

前翼肩侧边 FWD_cheek_01 + 前橙舱 POD_a1a_shell_01 的 4K 2.5D 侧视表面细节贴图。

输出 (4096x2816, 右舷 SIDE_YZ 投影, 船头 -Y 在左, +Z 朝上):
  build/textures/side_fwd_pod_relief.png   RGB Non-Color  R=Height(128中性) G=AO B=Curvature
  build/textures/side_fwd_pod_col.png      RGBA sRGB      工业橙烤漆 + 深暗凹槽冷钢
  build/textures/side_fwd_pod_decal.png    RGBA sRGB      工业微标 / 导引线 / 斜杠（不画 A1.A）
  build/textures/side_fwd_pod_preview.png  2048x1408 RGB  叠 guide_side_fwd_pod.png 自检

严禁修改 .blend 与 mat_ship_core.py。
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

T0 = time.perf_counter()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, 'build', 'textures')
GUIDE = os.path.join(TEX, 'guide_side_fwd_pod.png')
FONT_DIR = 'C:/Windows/Fonts'

W, H = 4096, 2816
Y_MIN, Y_MAX = -17.5, -5.0
Z_MIN, Z_MAX = -3.5, 5.2


def px_y(y):
    return (y - Y_MIN) / (Y_MAX - Y_MIN) * W


def px_z(z):
    return (1.0 - (z - Z_MIN) / (Z_MAX - Z_MIN)) * H


def sstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def make_win(y0, y1, z0, z1, pad=18):
    ya, yb = (y0, y1) if y0 <= y1 else (y1, y0)
    za, zb = (z0, z1) if z0 <= z1 else (z1, z0)
    u0 = int(max(0, math.floor(px_y(ya) - pad)))
    u1 = int(min(W, math.ceil(px_y(yb) + pad)))
    v0 = int(max(0, math.floor(px_z(zb) - pad)))
    v1 = int(min(H, math.ceil(px_z(za) + pad)))
    return (slice(v0, v1), slice(u0, u1))


def win_for_pts(pts, pad=18):
    ys = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return make_win(min(ys), max(ys), min(zs), max(zs), pad)


def win_grid(ws):
    v0, v1 = ws[0].start, ws[0].stop
    u0, u1 = ws[1].start, ws[1].stop
    PX = (np.arange(u0, u1, dtype=np.float32) + 0.5)[None, :]
    PY = (np.arange(v0, v1, dtype=np.float32) + 0.5)[:, None]
    return PX, PY


def seg_d(PX, PY, a, b):
    ax, ay = px_y(a[0]), px_z(a[1])
    bx, by = px_y(b[0]), px_z(b[1])
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        return np.hypot(PX - ax, PY - ay)
    t = np.clip(((PX - ax) * dx + (PY - ay) * dy) / L2, 0.0, 1.0)
    return np.hypot(PX - (ax + t * dx), PY - (ay + t * dy))


def poly_d(PX, PY, pts):
    d = None
    for i in range(len(pts) - 1):
        s = seg_d(PX, PY, pts[i], pts[i + 1])
        d = s if d is None else np.minimum(d, s)
    return d


def obox_d(PX, PY, cy, cz, hl_px, hw_px, deg):
    cx, cyy = px_y(cy), px_z(cz)
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    du = PX - cx
    dv = -(PY - cyy)
    a = du * c + dv * s
    b = -du * s + dv * c
    qx = np.abs(a) - hl_px
    qy = np.abs(b) - hw_px
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0)


def poly_mask(ws, pts, blur=2.0):
    v0, v1 = ws[0].start, ws[0].stop
    u0, u1 = ws[1].start, ws[1].stop
    img = Image.new('L', (u1 - u0, v1 - v0), 0)
    dr = ImageDraw.Draw(img)
    dr.polygon([(px_y(y) - u0, px_z(z) - v0) for (y, z) in pts], fill=255)
    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(img, dtype=np.float32) / 255.0


# ---------------------------------------------------------------- 绘制基元
def groove(hm, aom, cavm, pts, half_px=3.2, depth=62.0, taper=2.6,
           ao_k=0.50, cav_k=0.70, pad=26):
    ws = win_for_pts(pts, pad)
    PX, PY = win_grid(ws)
    d = poly_d(PX, PY, pts)
    prof = sstep((half_px + taper - d) / taper)
    base = hm[ws]
    hm[ws] = np.minimum(base, base * (1.0 - prof) - depth * prof)
    near = np.clip((half_px + 26.0 - d) / 26.0, 0.0, 1.0)
    aom[ws] = np.minimum(aom[ws], 1.0 - ao_k * prof - 0.16 * near)
    cavm[ws] = np.maximum(cavm[ws], cav_k * prof)


def slot(hm, aom, cavm, y0, y1, z, half_px=3.0, depth=52.0, fade=0.05,
         ao_k=0.45, cav_k=0.62):
    ws = make_win(y0 - fade, y1 + fade, z - 0.02, z + 0.02, pad=26)
    PX, PY = win_grid(ws)
    d = seg_d(PX, PY, (y0, z), (y1, z))
    prof = sstep((half_px + 2.4 - d) / 2.4)
    Yw = Y_MIN + PX * ((Y_MAX - Y_MIN) / W)
    prof = prof * sstep((Yw - y0) / fade) * sstep((y1 - Yw) / fade)
    base = hm[ws]
    hm[ws] = np.minimum(base, base * (1.0 - prof) - depth * prof)
    aom[ws] = np.minimum(aom[ws], 1.0 - ao_k * prof - 0.14 * np.clip((half_px + 18.0 - d) / 18.0, 0.0, 1.0))
    cavm[ws] = np.maximum(cavm[ws], cav_k * prof)


def louver(hm, aom, cavm, cy, cz, hl_px, hw_px, depth=88.0, lip=6.0):
    half_h = 0.12
    ws = make_win(cy - half_h, cy + half_h, cz - half_h, cz + half_h, pad=30)
    PX, PY = win_grid(ws)
    d = obox_d(PX, PY, cy, cz, hl_px, hw_px, 45.0)
    prof = sstep((2.6 - d) / 2.6)
    ring = np.clip(sstep((3.4 - d) / 2.0) - sstep((-1.4 - d) / 2.0), 0.0, 1.0)
    base = hm[ws]
    hm[ws] = np.minimum(base, base + (-depth - base) * prof + lip * ring)
    aom[ws] = np.minimum(aom[ws], 1.0 - 0.64 * prof - 0.10 * ring)
    cavm[ws] = np.maximum(cavm[ws], 0.98 * prof)


def rivet(hm, aom, cavm, y, z, r_px=8.0, depth=11.0):
    ws = make_win(y - 0.06, y + 0.06, z - 0.06, z + 0.06, pad=26)
    PX, PY = win_grid(ws)
    d = np.hypot(PX - px_y(y), PY - px_z(z))
    prof = sstep((r_px - d) / 1.8)
    ring = np.clip(sstep((r_px + 2.8 - d) / 2.2) - sstep((r_px - 0.8 - d) / 2.2), 0.0, 1.0)
    hm[ws] = hm[ws] - depth * prof + 5.0 * ring
    aom[ws] = np.minimum(aom[ws], 1.0 - 0.42 * prof)
    cavm[ws] = np.maximum(cavm[ws], 0.45 * prof)


def pad_up(hm, aom, pts, height=48.0, blur=2.2):
    ws = win_for_pts(pts, 16)
    m = poly_mask(ws, pts, blur)
    hm[ws] = hm[ws] * (1.0 - m) + height * m
    edge = np.clip(m * (1.0 - m) * 4.0, 0.0, 1.0)
    aom[ws] = np.minimum(aom[ws], 1.0 - 0.04 * edge)


def fill_poly(col, pts, rgb, blur=2.0):
    ws = win_for_pts(pts, 8)
    m = poly_mask(ws, pts, blur)[..., None]
    sub = col[ws]
    col[ws] = sub * (1.0 - m) + np.asarray(rgb, np.float32) * m


def load_font(names, size):
    for n in names:
        p = os.path.join(FONT_DIR, n)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def txt(dr, y, z, s, font, fill, track=3.0):
    x = px_y(y)
    v = px_z(z)
    for ch in s:
        dr.text((x, v), ch, font=font, fill=fill, anchor='lt')
        x += font.getlength(ch) + track
    return x


# ---------------------------------------------------------------- 参数区
BASE_ORANGE = np.array([0.742, 0.376, 0.138], np.float32)
STEEL = np.array([0.112, 0.128, 0.148], np.float32)

CH_Y0, CH_Y1 = -16.30, -6.20
CH_Z0, CH_Z1 = 3.24, 4.37
PD_Y0, PD_Y1 = -15.95, -9.90
PD_Z0, PD_Z1 = -2.70, 2.65

SHOULDER_SEAM = [(-11.42, 4.02), (-10.92, 3.52), (-6.98, 3.52), (-6.44, 4.06)]
LOUVER_Y = [-13.18, -12.88, -12.58, -12.28]
LOUVER_Z = 3.65

POD_SEAM = [(-13.80, 2.27), (-13.50, 1.97), (-10.34, 1.97), (-10.34, -0.46),
            (-10.55, -0.67), (-10.55, -2.18), (-13.36, -2.18), (-13.70, -1.84)]

COL_SEAM_UP = [(-15.90, 1.62), (-15.64, 1.88), (-14.22, 1.88)]
COL_SEAM_DN = [(-15.90, -1.92), (-15.64, -1.66), (-14.22, -1.66)]

BL_Y0, BL_Y1 = -13.10, -10.40
BL_Z0, BL_Z1 = -1.95, -0.55


def build():
    print('[*] 4096x2816 生成中 ...')
    h = np.zeros((H, W), np.float32)
    ao = np.ones((H, W), np.float32)
    cav = np.zeros((H, W), np.float32)
    col = np.empty((H, W, 3), np.float32)
    col[:] = BASE_ORANGE

    # ---------------- 分板底色（相邻大板 ±6% 微色差） ----------------
    fill_poly(col, [(CH_Y0, CH_Z0), (CH_Y1, CH_Z0), (CH_Y1, CH_Z1), (CH_Y0, CH_Z1)],
              BASE_ORANGE * 1.035)
    fill_poly(col, [(CH_Y0, CH_Z0), (CH_Y1, CH_Z0), (CH_Y1, 3.52), (CH_Y0, 3.52)],
              BASE_ORANGE * 0.945)
    fill_poly(col, [(PD_Y0, PD_Z0), (PD_Y1, PD_Z0), (PD_Y1, PD_Z1), (PD_Y0, PD_Z1)],
              BASE_ORANGE * 0.92)
    fill_poly(col, [(-14.15, PD_Z0), (PD_Y1, PD_Z0), (PD_Y1, PD_Z1), (-14.15, PD_Z1)],
              BASE_ORANGE * 1.0)
    fill_poly(col, [(-15.95, 1.88), (-14.15, 1.88), (-14.15, 2.55), (-15.95, 2.55)],
              BASE_ORANGE * 0.955)
    fill_poly(col, [(BL_Y0, BL_Z0), (BL_Y1, BL_Z0), (BL_Y1, BL_Z1), (BL_Y0, BL_Z1)],
              BASE_ORANGE * 0.84)

    # ================= 先铺所有凸起（凹槽最后画，避免被覆盖） =================
    # 肩部楔形斜切装甲盖板
    cap = [(-11.42, 4.02), (-10.92, 3.52), (-6.98, 3.52), (-6.44, 4.06),
           (-6.44, 4.34), (-11.42, 4.34)]
    pad_up(h, ao, cap, height=22.0, blur=2.8)
    fill_poly(col, cap, BASE_ORANGE * 1.045, blur=2.6)

    # POD 主装甲盖板（分缝包围区）微凸
    plate = list(POD_SEAM)
    pad_up(h, ao, plate, height=7.0, blur=3.0)
    fill_poly(col, plate, BASE_ORANGE * 1.012, blur=2.6)

    # 微色差叠甲块（避开 A1.A 留白区 Y[-13.6,-11.0] Z[0.1,1.8]）
    pad_up(h, ao, [(-12.62, -0.40), (-11.96, -0.40), (-11.96, 0.02), (-12.62, 0.02)],
           height=50.0, blur=2.4)
    fill_poly(col, [(-12.62, -0.40), (-11.96, -0.40), (-11.96, 0.02), (-12.62, 0.02)],
              BASE_ORANGE * 1.055, blur=2.2)

    pad_up(h, ao, [(-10.78, -0.24), (-10.50, -0.24), (-10.50, 1.86), (-10.78, 1.86)],
           height=56.0, blur=2.4)
    fill_poly(col, [(-10.78, -0.24), (-10.50, -0.24), (-10.50, 1.86), (-10.78, 1.86)],
              BASE_ORANGE * 1.06, blur=2.2)

    pad_up(h, ao, [(-12.92, -2.60), (-12.02, -2.60), (-12.02, -2.32), (-12.92, -2.32)],
           height=42.0, blur=2.4)
    fill_poly(col, [(-12.92, -2.60), (-12.02, -2.60), (-12.02, -2.32), (-12.92, -2.32)],
              BASE_ORANGE * 1.045, blur=2.2)

    # ================= 凹槽 / 孔 / 铆钉 =================
    # 肩部折缝
    groove(h, ao, cav, SHOULDER_SEAM, half_px=3.6, depth=64.0, taper=2.8,
           ao_k=0.52, cav_k=0.72)
    for yc in LOUVER_Y:
        louver(h, ao, cav, yc, LOUVER_Z, hl_px=52.0, hw_px=5.8, depth=88.0)
    for (ry, rz) in [(-11.02, 3.78), (-9.86, 3.78), (-8.70, 3.78),
                     (-7.54, 3.78), (-6.62, 3.92)]:
        rivet(h, ao, cav, ry, rz, r_px=7.5, depth=10.0)

    # 立柱折线 + 紧固件
    groove(h, ao, cav, COL_SEAM_UP, half_px=3.0, depth=50.0, taper=2.4,
           ao_k=0.46, cav_k=0.60)
    groove(h, ao, cav, COL_SEAM_DN, half_px=3.0, depth=50.0, taper=2.4,
           ao_k=0.46, cav_k=0.60)
    for (fy, fz) in [(-15.10, 1.34), (-15.10, 0.52), (-15.10, -0.52), (-15.10, -1.34)]:
        rivet(h, ao, cav, fy, fz, r_px=8.5, depth=9.0)

    # 立柱与主面板缝
    groove(h, ao, cav, [(-14.115, -2.65), (-14.115, 2.55)], half_px=4.0,
           depth=76.0, taper=2.6, ao_k=0.58, cav_k=0.80)

    # POD 主装甲轮廓分缝
    groove(h, ao, cav, POD_SEAM, half_px=3.5, depth=62.0, taper=2.9,
           ao_k=0.52, cav_k=0.70)

    # 中下部散热百叶：9 条水平叶片槽（两端渐隐，不越过右侧分缝）
    n_lv = 9
    for i in range(n_lv):
        frac = i / (n_lv - 1.0)
        zz = BL_Z0 + 0.10 + (BL_Z1 - BL_Z0 - 0.20) * frac
        slot(h, ao, cav, BL_Y0 + 0.10, BL_Y1 - 0.16, zz, half_px=2.9,
             depth=54.0, fade=0.06, ao_k=0.46, cav_k=0.66)

    # 主面沉头铆钉
    for (ry, rz) in [(-13.46, 2.05), (-12.34, 2.05), (-11.06, 2.05),
                     (-10.28, -1.30), (-10.28, -1.92), (-12.90, -1.86)]:
        rivet(h, ao, cav, ry, rz, r_px=7.0, depth=9.0)

    # 底部维护口锁扣凹框
    for (ly, lz) in [(-12.20, -2.36), (-11.70, -2.36)]:
        groove(h, ao, cav, [(ly - 0.10, lz + 0.07), (ly + 0.10, lz + 0.07),
                            (ly + 0.10, lz - 0.07), (ly - 0.10, lz - 0.07),
                            (ly - 0.10, lz + 0.07)], half_px=1.8, depth=22.0,
               taper=1.8, ao_k=0.30, cav_k=0.34)

    print('[*] 特征完成 %.2fs' % (time.perf_counter() - T0))
    return h, ao, cav, col


def add_noise(col):
    rng = np.random.default_rng(20261128)
    acc = np.zeros((H, W), np.float32)
    for cells, amp in ((9, 0.55), (29, 0.30), (83, 0.15)):
        hh = max(3, int(round(cells * H / float(W))))
        small = rng.normal(0.0, 1.0, (hh, cells)).astype(np.float32)
        img = Image.fromarray(np.clip(small * 42.0 + 128.0, 0, 255).astype(np.uint8))
        img = img.resize((W, H), Image.BICUBIC)
        acc += (np.asarray(img, np.float32) / 255.0 - 0.5) * 2.0 * amp
    col *= (1.0 + acc * 0.030)[..., None]


def blur5(a):
    k = (0.0625, 0.25, 0.375, 0.25, 0.0625)
    tmp = np.empty_like(a)
    tmp[:, 2:-2] = (k[0] * a[:, :-4] + k[1] * a[:, 1:-3] + k[2] * a[:, 2:-2]
                    + k[3] * a[:, 3:-1] + k[4] * a[:, 4:])
    tmp[:, :2] = a[:, :2]
    tmp[:, -2:] = a[:, -2:]
    out = np.empty_like(a)
    out[2:-2, :] = (k[0] * tmp[:-4, :] + k[1] * tmp[1:-3, :] + k[2] * tmp[2:-2, :]
                    + k[3] * tmp[3:-1, :] + k[4] * tmp[4:, :])
    out[:2, :] = tmp[:2, :]
    out[-2:, :] = tmp[-2:, :]
    return out


def curvature(hb):
    lap = np.zeros_like(hb)
    lap[1:-1, 1:-1] = (4.0 * hb[1:-1, 1:-1] - hb[:-2, 1:-1] - hb[2:, 1:-1]
                       - hb[1:-1, :-2] - hb[1:-1, 2:])
    # 0 中性，仅在倒角外棱唇边给 0..205 亮线，绝不全局 128 漂白成冷钢！
    return np.clip(np.maximum(0.0, lap) * 4.2, 0.0, 205.0)


def write_relief(h, ao, curv):
    R = np.clip(128.0 + np.clip(h, -92.0, 82.0), 0.0, 255.0).astype(np.uint8)
    G = np.clip(ao * 255.0, 0.0, 255.0).astype(np.uint8)
    B = np.clip(curv, 0.0, 255.0).astype(np.uint8)
    rgb = np.empty((H, W, 3), np.uint8)
    rgb[..., 0] = R
    rgb[..., 1] = G
    rgb[..., 2] = B
    p = os.path.join(TEX, 'side_fwd_pod_relief.png')
    Image.fromarray(rgb, 'RGB').save(p, compress_level=3)
    return p, R, G, B


def compose_color(col, cav):
    t = np.clip(cav, 0.0, 1.0)[..., None] * 0.96
    outc = col * (1.0 - t) + STEEL * t
    return np.clip(outc, 0.0, 1.0)


def write_col(alb, col, cav):
    # Alpha 控制：中性面仅 <=20% 微色差（完整保留底层程序化烤漆、A1.A 与战损），凹槽腔内 ~85% 冷钢！
    diff = np.max(np.abs(col - BASE_ORANGE[None, None, :]), axis=-1)
    a_panel = np.clip(diff * 2.6, 0.0, 0.22)
    a_out = np.maximum(a_panel, np.clip(cav * 0.85, 0.0, 0.90))
    rgba = np.empty((H, W, 4), np.uint8)
    rgba[..., :3] = (alb * 255.0 + 0.5).astype(np.uint8)
    rgba[..., 3] = (a_out * 255.0 + 0.5).astype(np.uint8)
    p = os.path.join(TEX, 'side_fwd_pod_col.png')
    Image.fromarray(rgba, 'RGBA').save(p, compress_level=3)
    return p


def build_decal():
    dec = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(dec)
    f_main = load_font(['consola.ttf', 'arialbd.ttf'], 34)
    f_small = load_font(['consola.ttf', 'arialbd.ttf'], 24)
    f_tiny = load_font(['consola.ttf', 'arialbd.ttf'], 19)

    DARK = (20, 21, 23, 246)
    MID = (30, 31, 33, 232)
    LIGHT = (240, 238, 232, 165)

    # --- POD 主面 ---
    txt(dr, -13.52, 0.04, 'INTAKE BAY // 01', f_main, DARK, track=7.0)
    txt(dr, -13.48, -0.24, 'LAT 04   SVC ACCESS', f_tiny, MID, track=5.0)

    # 右上 ///// 已有 ship_pod_a1a_decal.png 负责，此处不重复叠画以免重影

    # 细导引线
    dr.line([(px_y(-13.68), px_z(0.66)), (px_y(-13.68), px_z(1.52)),
             (px_y(-13.50), px_z(1.70))], fill=(28, 29, 31, 175), width=3)
    dr.line([(px_y(-13.58), px_z(-0.14)), (px_y(-13.58), px_z(-0.34)),
             (px_y(-13.38), px_z(-0.54))], fill=(28, 29, 31, 175), width=3)
    dr.polygon([(px_y(-13.34), px_z(-0.51)), (px_y(-13.37), px_z(-0.61)),
                (px_y(-13.44), px_z(-0.54))], fill=(28, 29, 31, 200))

    txt(dr, -13.52, 2.36, 'POD A1a // SIDE 01', f_small, MID, track=4.5)
    txt(dr, -13.46, -2.50, 'MAINT // 01', f_small, MID, track=4.0)

    for ly in (-12.20, -11.70):
        dr.rectangle([px_y(ly - 0.078), px_z(-2.27), px_y(ly + 0.078), px_z(-2.45)],
                     outline=(30, 31, 33, 210), width=3)
        dr.ellipse([px_y(ly - 0.020), px_z(-2.33), px_y(ly + 0.020), px_z(-2.40)],
                   outline=(30, 31, 33, 220), width=2)
        dr.line([(px_y(ly - 0.078), px_z(-2.385)), (px_y(ly - 0.030), px_z(-2.385))],
                fill=(30, 31, 33, 210), width=2)

    # --- 前翼肩 ---
    txt(dr, -15.94, 3.38, 'L.SHOULDER // 02', f_small, MID, track=4.0)
    txt(dr, -9.24, 3.40, 'BLEED 04', f_tiny, MID, track=3.5)

    arr = np.asarray(dec, np.uint8).copy()
    arr[..., 3] = (arr[..., 3].astype(np.float32) * 0.97).astype(np.uint8)
    p = os.path.join(TEX, 'side_fwd_pod_decal.png')
    Image.fromarray(arr, 'RGBA').save(p, compress_level=3)
    return p


def build_preview(alb, ao, curv, p_dec):
    small = (2048, 1408)
    alb_s = np.asarray(Image.fromarray((alb * 255).astype(np.uint8), 'RGB').resize(small, Image.LANCZOS), np.float32) / 255.0
    ao_s = np.asarray(Image.fromarray((ao * 255).astype(np.uint8)).resize(small, Image.BILINEAR), np.float32) / 255.0
    cur_s = np.asarray(Image.fromarray(np.clip(curv, 0, 255).astype(np.uint8)).resize(small, Image.BILINEAR), np.float32) / 255.0

    hh = h[::2, ::2][:1408, :2048]
    hh = np.asarray(Image.fromarray(np.clip(128.0 + hh, 0, 255).astype(np.uint8)).resize(small, Image.BILINEAR), np.float32) - 128.0
    gx = np.zeros_like(hh)
    gy = np.zeros_like(hh)
    gx[:, 1:-1] = (hh[:, 2:] - hh[:, :-2]) * 0.5
    gy[1:-1, :] = (hh[2:, :] - hh[:-2, :]) * 0.5
    nx = -gx * 0.046
    ny = -gy * 0.046
    nz = np.ones_like(hh)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    lx, ly, lz = -0.55, -0.62, 0.80
    ln2 = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln2, ly / ln2, lz / ln2
    diff = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)

    shade = alb_s * ((0.34 + 0.66 * diff) * ao_s)[..., None]
    spec = np.clip((cur_s - 0.5) * 1.2, 0.0, 1.0) * 0.16
    shade = np.clip(shade + spec[..., None], 0.0, 1.0)

    dec = Image.open(p_dec).convert('RGBA').resize(small, Image.LANCZOS)
    darr = np.asarray(dec, np.float32) / 255.0
    da = darr[..., 3:4] * 0.92
    shade = shade * (1.0 - da) + darr[..., :3] * da

    g = np.asarray(Image.open(GUIDE).convert('RGB'), np.float32) / 255.0
    lum = g.max(axis=2)
    shape = sstep((lum - 0.050) / 0.070)
    line = np.clip((lum - 0.52) / 0.38, 0.0, 1.0)

    out = shade * 0.95 * (0.12 + 0.88 * shape)[..., None] + lum[..., None] * 0.22 + line[..., None] * 0.24
    out = np.clip(out, 0.0, 1.0)

    pv = Image.fromarray((out * 255).astype(np.uint8), 'RGB')
    dr = ImageDraw.Draw(pv)
    for (y0, y1, z0, z1) in [(CH_Y0, CH_Y1, CH_Z0, CH_Z1), (PD_Y0, PD_Y1, PD_Z0, PD_Z1)]:
        u0, u1 = px_y(y0) / 2.0, px_y(y1) / 2.0
        v0, v1 = px_z(z1) / 2.0, px_z(z0) / 2.0
        dr.rectangle([u0, v0, u1, v1], outline=(0, 232, 255), width=1)
    p = os.path.join(TEX, 'side_fwd_pod_preview.png')
    pv.save(p, compress_level=3)
    return p


def main():
    global h
    os.makedirs(TEX, exist_ok=True)
    h, ao, cav, col = build()
    add_noise(col)
    curv = curvature(blur5(h))
    alb = compose_color(col, cav)
    p_relief, R, G, B = write_relief(h, ao, curv)
    p_col = write_col(alb, col, cav)
    p_dec = build_decal()
    p_prev = build_preview(alb, ao, curv, p_dec)

    print('[*] 自检采样 (R/G/B):')
    def smp(y, z, label):
        u, v = int(px_y(y)), int(px_z(z))
        print('    %-20s y=%6.2f z=%5.2f -> R=%3d G=%3d B=%3d' %
              (label, y, z, R[v, u], G[v, u], B[v, u]))
    smp(-12.00, 1.00, 'POD大面留白')
    smp(-11.60, 1.97, 'POD顶部分缝')
    smp(-13.18, 3.65, '肩部百叶孔')
    smp(-9.00, 3.52, '肩部折缝')
    smp(-12.30, -0.20, '叠甲块')
    smp(-15.10, 0.90, '立柱素面')

    print('')
    for p in (p_relief, p_col, p_dec, p_prev):
        print('    %s  %.1f KB' % (p, os.path.getsize(p) / 1024.0))
    print('[*] 总耗时 %.2fs' % (time.perf_counter() - T0))


if __name__ == '__main__':
    main()