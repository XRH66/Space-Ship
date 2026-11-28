#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中段重工集装箱 / 腰箱  —— 4K 2.5D 硬表面工程细节纹理
右侧舷 SIDE_YZ 投影，与着色器 1:1 对齐。

输出（build/textures/）:
  side_cargo_relief.png   R=Height(128中性) / G=AO / B=Curvature
  side_cargo_col.png      RGBA sRGB 反照率（3 箱微色差 + 金属角件）
  side_cargo_decal.png    RGBA sRGB 丝印 / 警示 / 条码
  side_cargo_preview.png  2048x1408 叠在 guide 上的对齐自检
"""

import math
import sys
import time

T0 = time.time()
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ----------------------------------------------------------------------------
# 0. 坐标系
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "build" / "textures"
GUIDE = TEX / "guide_side_cargo.png"
TEX.mkdir(parents=True, exist_ok=True)

W, H = 4096, 2816
Y_MIN, Y_MAX = -10.0, 1.6
Z_MIN, Z_MAX = -4.5, 3.4
SX = W / (Y_MAX - Y_MIN)          # 353.10 px/m
SZ = H / (Z_MAX - Z_MIN)          # 356.46 px/m
PX = 0.5 * (SX + SZ)


def uy(y):
    return (y - Y_MIN) * SX


def vz(z):
    return (Z_MAX - z) * SZ


# ----------------------------------------------------------------------------
# 1. 箱体坐标（严格按任务单）
# ----------------------------------------------------------------------------
UP_Y0, UP_Y1 = -9.65, -4.40
UP_TOP_Z = (1.78, 2.95)
UP_BOT_Z = (0.46, 1.62)
STRAPS = (-8.65, -7.02, -5.40)

CARGO_Y = ((-9.65, -6.55), (-5.75, -2.65), (-1.95, 1.15))
CARGO_Z = (-4.22, 0.35)
BELT_Z = (-1.72, -1.28)
UZONE = (-1.18, -0.08)
LZONE = (-3.58, -1.80)
HATCH = (-2.715, 0.375, 0.535)     # cz, half_y, half_z（已有 3D 检修门）

# ----------------------------------------------------------------------------
# 2. 缓冲
# ----------------------------------------------------------------------------
PID = np.zeros((H, W), np.uint8)          # 0 背景 1..3 货箱 4/5 腰箱
CH = np.zeros((H, W), np.float32)         # 高度 -1..1
MT = np.zeros((H, W), np.float32)         # 金属权重
TN = np.ones((H, W), np.float32)          # 颜色调制

TEXTS = []      # (text, y, z_baseline, cap_m, align, rgb, alpha, tracking)
BARS = []       # (y0, y1, z0, z1, color, alpha)  实心条
HAZ = []        # (cy, cz, hy, hz, stripe_m)      45° 黄黑警示
TRIS = []       # (cy, cz, half_w, height)        向下三角
CODES = []      # (y0, y1, z0, z1)                条形码

STENCIL = (214, 219, 212)
YELLOW = (172, 140, 44)
BLACK = (26, 27, 25)
DARKINK = (34, 36, 33)

# ----------------------------------------------------------------------------
# 3. 基础工具
# ----------------------------------------------------------------------------


def bbx(y0, y1, z0, z1, pad=32):
    u0 = max(0, int(math.floor(uy(min(y0, y1)))) - pad)
    u1 = min(W, int(math.ceil(uy(max(y0, y1)))) + pad)
    v0 = max(0, int(math.floor(vz(max(z0, z1)))) - pad)
    v1 = min(H, int(math.ceil(vz(min(z0, z1)))) + pad)
    if u1 <= u0 or v1 <= v0:
        return 0, 0, 0, 0
    return u0, u1, v0, v1


def mesh(u0, u1, v0, v1):
    Y = ((np.arange(u0, u1, dtype=np.float32) + 0.5) / SX + Y_MIN)[None, :]
    Z = (Z_MAX - (np.arange(v0, v1, dtype=np.float32) + 0.5) / SZ)[:, None]
    return Y, Z


def sdfc(Y, Z, cy, cz, hy, hz, ch=0.0):
    """45° 切角矩形有向距离（米，负=内部）"""
    ch = min(ch, hy * 0.90, hz * 0.90)
    ay = np.abs(Y - cy)
    az = np.abs(Z - cz)
    d1 = np.maximum(ay - hy, az - hz)
    d2 = (ay + az - (hy + hz - ch)) * 0.70710678
    return np.maximum(d1, d2)


def put(u0, u1, v0, v1, d, amp, bev, op="set", metal=0.0):
    m = np.clip(-d * PX / bev, 0.0, 1.0)
    m = m * m * (3.0 - 2.0 * m)
    vv, uu = slice(v0, v1), slice(u0, u1)
    if op == "add":
        CH[vv, uu] = CH[vv, uu] + amp * m
    else:
        CH[vv, uu] = CH[vv, uu] * (1.0 - m) + amp * m
    if metal > 0.0:
        mm = np.clip((m - 0.45) * 4.0, 0.0, 1.0) * metal
        MT[vv, uu] = np.maximum(MT[vv, uu], mm)


def shape(cy, cz, hy, hz, amp, ch=0.0, bev=6.0, op="set", metal=0.0):
    pad = int(bev) + 10
    u0, u1, v0, v1 = bbx(cy - hy, cy + hy, cz - hz, cz + hz, pad)
    if u1 <= u0:
        return
    Y, Z = mesh(u0, u1, v0, v1)
    put(u0, u1, v0, v1, sdfc(Y, Z, cy, cz, hy, hz, ch), amp, bev, op, metal)


def ring(cy, cz, hy, hz, ch, w, amp, bev=3.0, metal=0.0):
    pad = int(bev) + 10
    u0, u1, v0, v1 = bbx(cy - hy, cy + hy, cz - hz, cz + hz, pad)
    if u1 <= u0:
        return
    Y, Z = mesh(u0, u1, v0, v1)
    d = np.abs(sdfc(Y, Z, cy, cz, hy, hz, ch)) - w * 0.5
    put(u0, u1, v0, v1, d, amp, bev, "set", metal)


def rivet(cy, cz, r=0.019, amp=0.32, metal=1.0):
    pad = int(r * PX) + 10
    u0, u1, v0, v1 = bbx(cy - r, cy + r, cz - r, cz + r, pad)
    if u1 <= u0:
        return
    Y, Z = mesh(u0, u1, v0, v1)
    d = np.hypot(Y - cy, Z - cz) - r
    m = np.clip(-d * PX / (r * PX * 0.95), 0.0, 1.0)
    m = m * m * (3.0 - 2.0 * m)
    CH[v0:v1, u0:u1] += amp * m
    if metal > 0.0:
        MT[v0:v1, u0:u1] = np.maximum(MT[v0:v1, u0:u1], np.clip(m * 1.7, 0.0, 1.0) * metal)


def fill_pid(y0, y1, z0, z1, pid):
    u0, u1, v0, v1 = bbx(y0, y1, z0, z1, 0)
    PID[v0:v1, u0:u1] = pid


def tint_rect(y0, y1, z0, z1, mult):
    u0, u1, v0, v1 = bbx(y0, y1, z0, z1, 0)
    TN[v0:v1, u0:u1] *= mult


# ----------------------------------------------------------------------------
# 4. 腰箱（上方双层横置设备箱）
# ----------------------------------------------------------------------------
def build_upper(z0, z1, pid, tag):
    fill_pid(UP_Y0, UP_Y1, z0, z1, pid)
    cy = 0.5 * (UP_Y0 + UP_Y1)
    hw = 0.5 * (UP_Y1 - UP_Y0)
    cz = 0.5 * (z0 + z1)
    hh = 0.5 * (z1 - z0)

    # 外缘一圈 45° 切角压线
    ring(cy, cz, hw - 0.055, hh - 0.055, 0.06, 0.024, -0.55, bev=2.5)

    # 四角金属包角压板 + 沉头铆钉
    for sy in (1, -1):
        ey = (UP_Y1 - 0.045) if sy > 0 else (UP_Y0 + 0.045)
        for sz in (1, -1):
            ez = (z1 - 0.045) if sz > 0 else (z0 + 0.045)
            shape(ey - sy * 0.205, ez - sz * 0.072, 0.205, 0.072, 0.52, ch=0.04, bev=3.5, metal=1.0)
            shape(ey - sy * 0.072, ez - sz * 0.205, 0.072, 0.205, 0.52, ch=0.04, bev=3.5, metal=1.0)
            for k in range(3):
                rivet(ey - sy * (0.075 + 0.105 * k), ez - sz * 0.072)
            for k in range(2):
                rivet(ey - sy * 0.072, ez - sz * (0.165 + 0.105 * k))

    # 3 条 3D 束带之间的 4 个空档
    edges = [UP_Y0] + list(STRAPS) + [UP_Y1]
    for i in range(4):
        ca, cb = edges[i], edges[i + 1]
        p0 = ca + (0.075 if i == 0 else 0.09)
        p1 = cb - (0.075 if i == 3 else 0.09)
        if p1 - p0 < 0.25:
            continue
        py = 0.5 * (p0 + p1)
        phy = 0.5 * (p1 - p0)
        pz0 = z0 + 0.125
        pz1 = z1 - 0.125
        pz = 0.5 * (pz0 + pz1)
        phz = 0.5 * (pz1 - pz0)
        # 内凹箱板
        shape(py, pz, phy, phz, -0.16, ch=0.085, bev=7.0)
        # 冲压边框线
        ring(py, pz, phy - 0.010, phz - 0.010, 0.085, 0.030, -0.60, bev=2.4)
        # 2 条横向冲压加强筋（45° 斜切收头，双台阶）
        for f in (0.31, 0.69):
            zc = pz0 + (pz1 - pz0) * f
            shape(py, zc, phy - 0.048, 0.054, 0.70, ch=0.020, bev=6.5)
            shape(py, zc, phy - 0.070, 0.032, 0.90, ch=0.014, bev=3.0)

    if tag:
        xr = UP_Y1 - 0.285
        TEXTS.append((tag[0], xr, z1 - 0.205, 0.064, "right", STENCIL, 240))
        TEXTS.append((tag[1], xr, z1 - 0.318, 0.060, "right", STENCIL, 240))
        # 极细警示黄短条
        BARS.append((UP_Y1 - 0.66, UP_Y1 - 0.32, z0 + 0.205, z0 + 0.219, YELLOW, 230))
        BARS.append((UP_Y1 - 0.60, UP_Y1 - 0.38, z0 + 0.235, z0 + 0.245, YELLOW, 200))


# ----------------------------------------------------------------------------
# 5. 重工货箱
# ----------------------------------------------------------------------------
def build_cargo(ya, yb, pid, idx):
    fill_pid(ya, yb, CARGO_Z[0], CARGO_Z[1], pid)
    cy = 0.5 * (ya + yb)
    hw = 0.5 * (yb - ya)
    czc = 0.5 * (CARGO_Z[0] + CARGO_Z[1])
    hzc = 0.5 * (CARGO_Z[1] - CARGO_Z[0])

    # 外缘压线 / 暗腰带色调
    ring(cy, czc, hw - 0.075, hzc - 0.075, 0.12, 0.026, -0.50, bev=2.6)
    tint_rect(ya, yb, BELT_Z[0], BELT_Z[1], 0.87)

    # ---------------- 上箱区 ----------------
    zt, zb = UZONE[1], UZONE[0]
    zcz = 0.5 * (zt + zb)
    zhz = 0.5 * (zt - zb)
    # 0.22m 粗壮外框
    shape(cy, zcz, hw - 0.035, zhz - 0.02, 0.58, ch=0.06, bev=6.0)
    # 框内凹窗
    whz = zhz - 0.24
    shape(cy, zcz, hw - 0.24, whz, -0.40, ch=0.05, bev=7.0)
    # 6 条梯形倒角竖向波纹肋（宽 0.22 间隔 0.16，45° 斜切收头 + 台面）
    for i in range(6):
        ry = cy - 1.06 + 0.11 + i * 0.38
        shape(ry, zcz, 0.110, whz - 0.020, 0.70, ch=0.050, bev=4.6)
        shape(ry, zcz, 0.082, whz - 0.052, 0.94, ch=0.032, bev=2.2)

    # 顶部带：面板固定铆钉（避开铭牌区）
    yy = ya + 0.40
    while yy < yb - 0.26:
        if not (yb - 1.46 <= yy <= yb - 0.44):
            rivet(yy, 0.095, r=0.016, amp=0.24)
            rivet(yy, 0.235, r=0.016, amp=0.24)
        yy += 0.34

    # 铭牌区（右上平整区）
    pyc = yb - 0.95
    pzc = 0.12
    shape(pyc, pzc, 0.42, 0.20, 0.55, ch=0.05, bev=4.5)
    ring(pyc, pzc, 0.375, 0.162, 0.03, 0.016, -0.30, bev=2.0)
    for dx in (-0.34, 0.34):
        for dz in (-0.135, 0.135):
            rivet(pyc + dx, pzc + dz, r=0.016, amp=0.22)

    # ---------------- 中央锁紧带 ----------------
    bcz = 0.5 * (BELT_Z[0] + BELT_Z[1])
    for yy in (ya + 0.36, yb - 0.36):
        # 45° 切角防撞角标
        shape(yy, bcz, 0.185, 0.150, 0.42, ch=0.075, bev=3.5)
        HAZ.append((yy, bcz, 0.128, 0.098, 0.040))
    for yy in (ya + 0.80, yb - 0.80):
        # 高金属度锁扣
        shape(yy, bcz, 0.075, 0.115, 0.62, ch=0.03, bev=3.5, metal=1.0)
        shape(yy, bcz, 0.042, 0.022, -0.30, ch=0.012, bev=2.0)
        rivet(yy, bcz + 0.085, r=0.014, amp=0.20)
        rivet(yy, bcz - 0.085, r=0.014, amp=0.20)

    # ---------------- 下箱区 ----------------
    hcz, hhy, hhz = HATCH
    # 检修门密封框（避开已有 3D 门体）
    shape(cy, hcz, hhy + 0.075, hhz + 0.075, 0.50, ch=0.05, bev=4.0)
    shape(cy, hcz, hhy + 0.005, hhz + 0.005, 0.0, ch=0.03, bev=3.0)

    # 左右各 1 组竖向双锁杆凹槽 + 45° 切角加强护板
    for s in (-1, 1):
        yc0 = cy + s * 0.875
        shape(yc0, -2.69, 0.260, 0.820, 0.30, ch=0.08, bev=6.0)
        for dy in (-0.082, 0.082):
            shape(yc0 + dy, -2.69, 0.034, 0.780, -0.74, ch=0.012, bev=2.6)
            shape(yc0 + dy, -2.69, 0.011, 0.760, 0.60, ch=0.005, bev=1.5, op="add", metal=1.0)
        shape(yc0, -2.69, 0.050, 0.800, 0.50, ch=0.018, bev=2.5)
        for dx in (-0.185, 0.185):
            for dz in (-0.700, 0.700):
                rivet(yc0 + dx, -2.69 + dz, r=0.017, amp=0.24)

    # 底部左右角吊装 / 叉车挂点强化框
    for yy in (ya + 0.44, yb - 0.44):
        shape(yy, -3.93, 0.225, 0.155, 0.45, ch=0.055, bev=3.5, metal=0.85)
        shape(yy, -3.93, 0.145, 0.085, -0.45, ch=0.030, bev=2.5)
        rivet(yy - 0.185, -3.93, r=0.014, amp=0.20)
        rivet(yy + 0.185, -3.93, r=0.014, amp=0.20)
        TRIS.append((yy, -3.885, 0.050, 0.075))
        TEXTS.append(("LIFT PT", yy, -4.132, 0.038, "center", STENCIL, 225))

    # 顶部角件
    for yy in (ya + 0.17, yb - 0.17):
        shape(yy, 0.220, 0.160, 0.125, 0.55, ch=0.045, bev=4.0, metal=1.0)
        for dx in (-0.095, 0.095):
            for dz in (-0.072, 0.072):
                rivet(yy + dx, 0.220 + dz, r=0.014, amp=0.20)

    # 铭牌丝印
    px0 = yb - 1.37
    tag = "C-0%d" % (idx + 1)
    TEXTS.append((tag, px0 + 0.030, 0.200, 0.105, "left", STENCIL, 245))
    TEXTS.append(("MAX GROSS 40T", px0 + 0.030, 0.028, 0.042, "left", STENCIL, 235))
    CODES.append((yb - 0.98, yb - 0.63, 0.112, 0.196))


# ----------------------------------------------------------------------------
# 6. 生成几何
# ----------------------------------------------------------------------------
build_upper(UP_TOP_Z[0], UP_TOP_Z[1], 4, ("BAY-U1 //", "PRESSURIZED"))
build_upper(UP_BOT_Z[0], UP_BOT_Z[1], 5, ("BAY-U2 //", "AUX CELL"))
# 上下腰箱之间的结构横梁（避免投影留黑缝）
fill_pid(UP_Y0, UP_Y1, 1.62, 1.78, 4)
shape(0.5 * (UP_Y0 + UP_Y1), 1.700, 0.5 * (UP_Y1 - UP_Y0) - 0.02, 0.046,
      0.40, ch=0.018, bev=5.5, metal=0.55)
ring(0.5 * (UP_Y0 + UP_Y1), 1.700, 0.5 * (UP_Y1 - UP_Y0) - 0.06, 0.034,
     0.012, 0.014, -0.32, bev=1.8)

for i, (ya, yb) in enumerate(CARGO_Y):
    build_cargo(ya, yb, 1 + i, i)

# ----------------------------------------------------------------------------
# 7. 通道计算
# ----------------------------------------------------------------------------


def gblur(a, sigma, iters=2):
    """可分离箱式近似高斯（快速、无 scipy 依赖）"""
    r = max(1, int(round(sigma * 0.85)))
    out = a
    for _ in range(iters):
        for axis in (0, 1):
            if axis == 0:
                p = np.pad(out, ((r + 1, r), (0, 0)), mode="edge")
                cs = np.cumsum(p, axis=0, dtype=np.float32)
                n = out.shape[0]
                out = (cs[2 * r + 1:2 * r + 1 + n] - cs[:n]) / (2 * r + 1)
            else:
                p = np.pad(out, ((0, 0), (r + 1, r)), mode="edge")
                cs = np.cumsum(p, axis=1, dtype=np.float32)
                n = out.shape[1]
                out = (cs[:, 2 * r + 1:2 * r + 1 + n] - cs[:, :n]) / (2 * r + 1)
    return out.astype(np.float32)


print("[1/4] height / ao / curvature ...")
hg = gblur(CH, 3.0)
occ = np.clip((hg - CH) * 0.95, 0.0, 1.0) * 0.45
hg = gblur(CH, 11.0)
occ += np.clip((hg - CH) * 0.70, 0.0, 1.0) * 0.33
hg = gblur(CH, 27.0)
occ += np.clip((hg - CH) * 0.55, 0.0, 1.0) * 0.22
ao = np.clip(1.0 - 1.00 * occ, 0.28, 1.0)

hs = gblur(CH, 1.4)
lap = np.gradient(np.gradient(hs, axis=0), axis=0) + np.gradient(np.gradient(hs, axis=1), axis=1)
conv = np.clip(-lap, 0.0, None)
sc = float(np.percentile(conv[::5, ::5], 99.6)) + 1e-7
edge = np.clip(conv / sc, 0.0, 1.0)

# 光照方向（左上，极轻烘焙）
gy, gx = np.gradient(CH)
s = 2.6
den = np.sqrt((gx * s) ** 2 + (gy * s) ** 2 + 1.0)
nl = (0.45 * gx * s + 0.60 * gy * s + 0.66) / den
shade = np.clip(1.0 + 0.28 * (nl - 0.66), 0.70, 1.24)

# ----------------------------------------------------------------------------
# 8. 反照率
# ----------------------------------------------------------------------------
print("[2/4] albedo ...")
PAL = np.array([
    [0.106, 0.116, 0.120],     # 0 背景船体
    [0.262, 0.310, 0.316],     # 1 C-01
    [0.232, 0.292, 0.324],     # 2 C-02 冷 / 暗 6%
    [0.292, 0.332, 0.330],     # 3 C-03 暖 / 亮 7%
    [0.272, 0.304, 0.312],     # 4 BAY-U1
    [0.248, 0.284, 0.296],     # 5 BAY-U2
], dtype=np.float32)
METAL = np.array([0.365, 0.382, 0.380], np.float32)

rg = np.random.default_rng(20261128)
n1 = np.asarray(Image.fromarray(rg.random((34, 24)).astype(np.float32)).resize((W, H), Image.BICUBIC),
                dtype=np.float32)
n1 = n1 - n1.mean()
n2 = np.asarray(Image.fromarray(rg.random((160, 110)).astype(np.float32)).resize((W, H), Image.BICUBIC),
                dtype=np.float32)
n2 = n2 - n2.mean()

col = PAL[PID].astype(np.float32)
col *= (1.0 + 0.055 * n1 + 0.030 * n2)[..., None]
col *= TN[..., None]

# 底部积灰
vg = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
grime = np.clip((vg - 0.66) / 0.30, 0.0, 1.0) ** 1.5
grime = grime * (0.55 + 0.45 * (n2 * 0.5 + 0.5))
col *= (1.0 - 0.22 * grime)[..., None]

col *= shade[..., None]
col *= (1.0 - 0.34 * np.clip(-CH, 0.0, 1.0) + 0.10 * np.clip(CH, 0.0, 1.0))[..., None]
col *= (0.58 + 0.42 * ao)[..., None]

# 金属角件（带被磨亮的高光灰）
mc = METAL[None, None, :] * (0.90 + 1.05 * edge[..., None])
mm = MT
col = col * (1.0 - mm)[..., None] + mc * mm[..., None]

# 外棱漆面磨穿
wear = np.clip((edge - 0.30) * 1.35, 0.0, 1.0) * 0.14 * (1.0 - mm)
col = col * (1.0 - wear)[..., None] + (METAL * 1.15)[None, None, :] * wear[..., None]

dith = (rg.random((H, W, 1), dtype=np.float32) - 0.5) * (0.9 / 255.0)
col8 = np.clip((col + dith) * 255.0, 0.0, 255.0).astype(np.uint8)

# ----------------------------------------------------------------------------
# 9. 丝印贴花
# ----------------------------------------------------------------------------
print("[3/4] decal ...")


def decal_strip(cy, cz, hy, hz, stripe_m):
    u0, u1, v0, v1 = bbx(cy - hy, cy + hy, cz - hz, cz + hz, 4)
    if u1 <= u0:
        return
    Y, Z = mesh(u0, u1, v0, v1)
    m = np.clip(-sdfc(Y, Z, cy, cz, hy, hz, min(hy, hz) * 0.45) * PX / 1.4, 0.0, 1.0)
    uu = np.arange(u0, u1, dtype=np.float32)[None, :]
    vv = np.arange(v0, v1, dtype=np.float32)[:, None]
    t = ((uu + vv) / (stripe_m * PX)).astype(np.int32) % 2
    rgb = np.where(t[..., None] == 0, np.array(YELLOW, np.uint8), np.array(BLACK, np.uint8))
    DEC[v0:v1, u0:u1, :3] = rgb
    DEC[v0:v1, u0:u1, 3] = (m * 255.0).astype(np.uint8)


DEC = np.zeros((H, W, 4), np.uint8)
for (cy, cz, hy, hz, sw) in HAZ:
    decal_strip(cy, cz, hy, hz, sw)

DEC_IMG = Image.fromarray(DEC, "RGBA")
OV = Image.new("RGBA", (W, H), (0, 0, 0, 0))
DR = ImageDraw.Draw(OV)

FONT_PATH = None
for cand in (r"C:\Windows\Fonts\bahnschrift.ttf",
             r"C:\Windows\Fonts\arialbd.ttf",
             r"C:\Windows\Fonts\ariblk.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
    if Path(cand).exists():
        try:
            ImageFont.truetype(cand, 40)
            FONT_PATH = cand
            break
        except Exception:
            pass
if FONT_PATH is None:
    raise SystemExit("no usable TTF font")
print("      font:", FONT_PATH)


def draw_line(s, x, zbase, cap_m, align, rgb, alpha):
    size = max(6, int(round(cap_m * SZ / 0.72)))
    font = ImageFont.truetype(FONT_PATH, size)
    tr = size * 0.055
    ws = [font.getlength(ch) for ch in s]
    total = sum(ws) + tr * (len(s) - 1)
    if align == "center":
        x -= total * 0.5
    elif align == "right":
        x -= total
    yb = vz(zbase)
    fill = (rgb[0], rgb[1], rgb[2], alpha)
    for ch, w in zip(s, ws):
        DR.text((x, yb), ch, font=font, fill=fill, anchor="ls")
        x += w + tr
    return total


for (s, y, zb, cap, align, rgb, alpha) in TEXTS:
    draw_line(s, uy(y), zb, cap, align, rgb, alpha)

for (y0, y1, z0, z1, rgb, alpha) in BARS:
    u0, u1, v0, v1 = bbx(y0, y1, z0, z1, 0)
    DR.rectangle([u0, v0, u1, v1], fill=(rgb[0], rgb[1], rgb[2], alpha))

for (cy, cz, hw_, ht) in TRIS:
    cx = uy(cy)
    v_t = vz(cz + ht * 0.5)
    v_b = vz(cz - ht * 0.5)
    DR.polygon([(cx - hw_ * PX, v_t), (cx + hw_ * PX, v_t), (cx, v_b)],
               fill=(STENCIL[0], STENCIL[1], STENCIL[2], 225))

for (y0, y1, z0, z1) in CODES:
    u0, u1, v0, v1 = bbx(y0, y1, z0, z1, 0)
    x = u0 + 2
    bar_rng = np.random.default_rng(int(u0) * 7 + 13)
    while x < u1 - 3:
        bw = int(bar_rng.integers(1, 4))
        gap = int(bar_rng.integers(1, 3))
        DR.rectangle([x, v0, x + bw - 1, v1], fill=(DARKINK[0], DARKINK[1], DARKINK[2], 235))
        x += bw + gap

DEC_FINAL = Image.alpha_composite(DEC_IMG, OV)
DEC = np.asarray(DEC_FINAL, dtype=np.uint8).copy()

# ----------------------------------------------------------------------------
# 10. 输出
# ----------------------------------------------------------------------------
print("[4/4] write png ...")
rel = np.stack([
    np.clip(128.0 + 95.0 * CH + (rg.random((H, W), dtype=np.float32) - 0.5) * 1.2, 40, 215),
    np.clip(255.0 * ao + (rg.random((H, W), dtype=np.float32) - 0.5) * 1.0, 0, 255),
    np.clip(215.0 * np.clip(edge, 0.0, 1.0), 0, 255),
], axis=2).astype(np.uint8)

# Alpha 控制：大面 ~32% 逐箱微色差（透出底层烤漆合金钢金属质感），凹槽/金属角件 ~82%
col_a = np.full((H, W), 82.0, dtype=np.float32)
col_a = np.maximum(col_a, np.clip((1.0 - ao) * 260.0 + edge * 140.0, 0.0, 218.0))
col_rgba = np.dstack([col8, col_a.astype(np.uint8)])

p_rel = TEX / "side_cargo_relief.png"
p_col = TEX / "side_cargo_col.png"
p_dec = TEX / "side_cargo_decal.png"
p_prev = TEX / "side_cargo_preview.png"

Image.fromarray(rel, "RGB").save(p_rel, compress_level=2)
Image.fromarray(col_rgba, "RGBA").save(p_col, compress_level=2)
Image.fromarray(DEC, "RGBA").save(p_dec, compress_level=2)

# 预览：叠在 guide 上自检对齐
if GUIDE.exists():
    g = Image.open(GUIDE).convert("RGB").resize((2048, 1408), Image.LANCZOS)
else:
    g = Image.new("RGB", (2048, 1408), (8, 10, 12))
da = DEC[:, :, 3:4].astype(np.float32) / 255.0
comp8 = (col8.astype(np.float32) * (1.0 - da) + DEC[:, :, :3].astype(np.float32) * da)
comp8 = np.clip(comp8, 0, 255).astype(np.uint8)
ours = Image.fromarray(comp8, "RGB").resize((2048, 1408), Image.LANCZOS)
ga = np.asarray(g, dtype=np.float32) / 255.0
gl = ga.mean(axis=2)
gb = gblur(gl, 1.6)
lines = np.clip((gl - gb - 0.035) * 3.2, 0.0, 1.0)
lines *= np.clip((gl - 0.14) * 5.0, 0.0, 1.0)
oa = np.asarray(ours, dtype=np.float32) / 255.0
mix = oa * 0.66 + gl[..., None] * 0.34
mix = mix * (1.0 - 0.62 * lines[..., None]) + lines[..., None] * 0.62 * np.array([0.93, 0.94, 0.91], np.float32)
prev = Image.fromarray((np.clip(mix, 0, 1) * 255).astype(np.uint8), "RGB")
prev.save(p_prev, compress_level=3)

# ----------------------------------------------------------------------------
# 11. 报告 + 关键点实测
# ----------------------------------------------------------------------------
def sample(y, z, r=6):
    u, v = int(round(uy(y))), int(round(vz(z)))
    return rel[v - r:v + r, u - r:u + r].reshape(-1, 3).mean(axis=0)


c1 = CARGO_Y[0]
cy1 = 0.5 * (c1[0] + c1[1])
print("")
print("== 采样 (R,G,B) ==")
print("  背景基材     ", np.round(sample(-6.15, -2.0), 0))
print("  波纹肋顶     ", np.round(sample(cy1 - 0.95, -0.63), 0))
print("  锁杆凹槽     ", np.round(sample(cy1 - 0.875 - 0.088, -2.69), 0))
print("  腰带平面     ", np.round(sample(cy1, -1.50), 0))
print("")
total = 0
for p in (p_rel, p_col, p_dec, p_prev):
    sz = p.stat().st_size
    total += sz
    im = Image.open(p)
    print("%-46s %sx%s  %6.2f MB" % (p, im.size[0], im.size[1], sz / 1048576.0))
print("TOTAL %.2f MB   %.1fs" % (total / 1048576.0, time.time() - T0))
