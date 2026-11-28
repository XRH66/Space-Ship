# -*- coding: utf-8 -*-
"""tools/gen_tex_top_fwd.py -- 前船体顶甲板 4K 2.5D 工程细节贴图生成器

只依赖 numpy + PIL，不启动 Blender。
输出（build/textures/）：
  1. top_fwd_relief.png   4096x2048 RGB  Non-Color  R=高度(128 中性) G=AO(255 中性) B=曲率(0 中性)
  2. top_fwd_col.png      4096x2048 RGBA sRGB      装甲微色差 / 槽底冷金属色（A=0 透出底层橙漆）
  3. top_fwd_decal.png    4096x2048 RGBA sRGB      工业丝印 / 警示斜纹 / 定位十字
  4. top_fwd_preview.png  2048x1024  RGB           叠在 guide_top_fwd 上的对齐自检图

投影盒与着色器 1:1：Y -23.0..8.4（图左 = 船头），X -6.8..6.8（图上 = +X）。
所有几何按 X=+-x 镜像；丝印在两侧各自正向绘制。
"""
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "build", "textures")
GUIDE = os.path.join(TEX_DIR, "guide_top_fwd.png")
ANCHORS = os.path.join(TEX_DIR, "ship_detail_anchors.json")

W, H = 4096, 2048
Y_MIN, Y_MAX = -23.0, 8.4
X_MIN, X_MAX = -6.8, 6.8
SCALE = 0.5 * (W / (Y_MAX - Y_MIN) + H / (X_MAX - X_MIN))   # px / m
PXM = 1.0 / SCALE

H_BASE = 0.502          # 128/255 中性基准面
PX = PXM


def xy_to_px(x, y, W=W, H=H):
    u = (y - (-23.0)) / (8.4 - (-23.0)) * W
    v = (1.0 - (x - (-6.8)) / (6.8 - (-6.8))) * H
    return u, v


def px_to_xy(u, v, W=W, H=H):
    y = -23.0 + u / W * 31.4
    x = 6.8 - v / H * 13.6
    return x, y


def w2p(y, x):
    return xy_to_px(x, y)


# ---------------------------------------------------------------- 数学工具
def sdf_segs(XX, YY, segs):
    d = None
    for (x0, y0), (x1, y1) in zip(segs[:-1], segs[1:]):
        dx, dy = x1 - x0, y1 - y0
        l2 = max(1e-9, dx * dx + dy * dy)
        t = np.clip(((XX - x0) * dx + (YY - y0) * dy) / l2, 0.0, 1.0)
        di = np.hypot(XX - (x0 + t * dx), YY - (y0 + t * dy))
        d = di if d is None else np.minimum(d, di)
    return d


def _ccw(poly):
    a = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return poly if a > 0.0 else list(reversed(poly))


def sdf_poly(XX, YY, poly):
    poly = _ccw(poly)
    n = len(poly)
    d = None
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        ln = math.hypot(ex, ey)
        if ln < 1e-9:
            continue
        nx, ny = ey / ln, -ex / ln
        di = (XX - ax) * nx + (YY - ay) * ny
        d = di if d is None else np.maximum(d, di)
    return d


def inset_poly(poly, dist):
    """凸多边形向内等距偏移（边偏移 + 相邻边求交）。poly 为 (x,y) 序列。"""
    poly = _ccw(poly)
    n = len(poly)
    lines = []
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        ln = math.hypot(ex, ey)
        nx, ny = -ey / ln, ex / ln
        lines.append(((ax + nx * dist, ay + ny * dist), (ex, ey)))
    out = []
    for i in range(n):
        (p0, d0), (p1, d1) = lines[(i - 1) % n], lines[i]
        den = d0[0] * d1[1] - d0[1] * d1[0]
        if abs(den) < 1e-9:
            out.append(p1)
            continue
        t = ((p1[0] - p0[0]) * d1[1] - (p1[1] - p0[1]) * d1[0]) / den
        out.append((p0[0] + d0[0] * t, p0[1] + d0[1] * t))
    return out


def _yx(poly_xy):
    return [(p[1], p[0]) for p in poly_xy]


def _xy(poly_yx):
    return [(p[1], p[0]) for p in poly_yx]


def mirror_poly(poly_yx, close_first=False):
    """把 +X 半边封闭轮廓镜像成完整对称多边形（(y,x) 序列）。"""
    right = [(p[0], p[1]) for p in poly_yx]
    left = [(p[0], -p[1]) for p in reversed(poly_yx)]
    return right + left


def lerp_pt(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


# ---------------------------------------------------------------- 贴图画布
def _over_col(csub, rgb, a):
    a = np.asarray(a, np.float32)
    if a.ndim == 2:
        a = a[:, :, None]
    am = a[:, :, 0]
    ca = csub[:, :, 3:4] / 255.0
    na = a + ca * (1.0 - a)
    inv = 1.0 / np.maximum(na, 1e-6)
    for ch in range(3):
        csub[:, :, ch] = (rgb[ch] * am + csub[:, :, ch] * ca[:, :, 0] * (1.0 - am)) * inv[:, :, 0]
    csub[:, :, 3:4] = na * 255.0


class Surface:
    """高度 / AO / 曲率 / 颜色 四层 4096x2048 画布。"""

    def __init__(self, orange=None):
        self.h = np.full((H, W), H_BASE, np.float32)
        self.ao = np.ones((H, W), np.float32)
        self.cu = np.zeros((H, W), np.float32)
        self.col = np.zeros((H, W, 4), np.float32)
        self.orange = orange

    def _slice(self, y0, y1, x0, x1, pad):
        u0 = max(0, int(math.floor((y0 - Y_MIN) * W / (Y_MAX - Y_MIN))) - pad)
        u1 = min(W, int(math.ceil((y1 - Y_MIN) * W / (Y_MAX - Y_MIN))) + pad + 1)
        v0 = max(0, int(math.floor((X_MAX - x1) * H / (X_MAX - X_MIN))) - pad)
        v1 = min(H, int(math.ceil((X_MAX - x0) * H / (X_MAX - X_MIN))) + pad + 1)
        if u1 - u0 < 2 or v1 - v0 < 2:
            return None
        yy = ((np.arange(u0, u1, dtype=np.float32) + 0.5) * (Y_MAX - Y_MIN) / W + Y_MIN)[None, :]
        xx = (X_MAX - (np.arange(v0, v1, dtype=np.float32) + 0.5) * (X_MAX - X_MIN) / H)[:, None]
        return u0, u1, v0, v1, yy, xx

    # ------------------------------------------------ 分缝 / 沟槽
    def groove(self, pts_yx, core_px=3.2, bevel_px=4.8, depth=0.33,
               ao_floor=0.30, lip=0.64, ink=None, ink_a=0.0):
        ys = [p[0] for p in pts_yx]
        xs = [p[1] for p in pts_yx]
        pad = int(core_px * 0.5 + bevel_px + 8)
        sl = self._slice(min(ys), max(ys), min(xs), max(xs), pad)
        if sl is None:
            return
        u0, u1, v0, v1, YY, XX = sl
        s = sdf_segs(XX, YY, _xy(pts_yx))
        cm = core_px * PX
        bm = bevel_px * PX
        ramp = np.clip((s - cm * 0.5) / bm, 0.0, 1.0)
        hl = H_BASE - depth * (1.0 - ramp)
        ao_l = ao_floor + (1.0 - ao_floor) * np.power(ramp, 0.72)
        cu_l = lip * np.exp(-np.square((s - (cm * 0.5 + bm)) / (1.9 * PX)))
        sub_h = self.h[v0:v1, u0:u1]
        np.minimum(sub_h, hl, out=sub_h)
        sub_ao = self.ao[v0:v1, u0:u1]
        np.minimum(sub_ao, ao_l, out=sub_ao)
        sub_cu = self.cu[v0:v1, u0:u1]
        np.maximum(sub_cu, cu_l, out=sub_cu)
        if ink is not None and ink_a > 0.0:
            a = (s < cm * 0.55).astype(np.float32) * ink_a
            _over_col(self.col[v0:v1, u0:u1], ink, a)

    # ------------------------------------------------ 叠层装甲板
    def plate(self, polys_yx, raise_=0.17, bevel_px=4.6, mode="raise",
              ao_edge=0.80, ridge=0.58, tint=None):
        for poly in polys_yx:
            ys = [p[0] for p in poly]
            xs = [p[1] for p in poly]
            pad = int(bevel_px + 10)
            sl = self._slice(min(ys), max(ys), min(xs), max(xs), pad)
            if sl is None:
                continue
            u0, u1, v0, v1, YY, XX = sl
            sd = sdf_poly(XX, YY, _xy(poly))
            bm = bevel_px * PX
            t = np.clip(-sd / bm, 0.0, 1.0)
            ts = t * t * (3.0 - 2.0 * t)
            hl = H_BASE + raise_ * ts
            ao_l = 1.0 - (1.0 - ao_edge) * np.exp(-np.square((sd - 0.45 * bm) / (0.62 * bm)))
            cu_l = ridge * np.exp(-np.square((sd + bm) / (1.7 * PX)))
            sub_h = self.h[v0:v1, u0:u1]
            inside = sd <= 0.0
            if mode == "raise":
                np.maximum(sub_h, hl, out=sub_h, where=inside)
            else:
                np.minimum(sub_h, hl, out=sub_h, where=inside)
            sub_ao = self.ao[v0:v1, u0:u1]
            np.minimum(sub_ao, ao_l, out=sub_ao)
            sub_cu = self.cu[v0:v1, u0:u1]
            np.maximum(sub_cu, cu_l, out=sub_cu)
            if tint is not None:
                a = (sd < 0.0).astype(np.float32) * (tint[3] / 255.0)
                if self.orange is not None:
                    a = a * (0.30 + 0.70 * self.orange[v0:v1, u0:u1])
                _over_col(self.col[v0:v1, u0:u1], tint[:3], a)

    # ------------------------------------------------ 铆钉（沉头）
    def rivet(self, y, x, r_px=2.2, rise=0.075, ao_ring=0.72):
        r = r_px * PX
        sl = self._slice(y - 2.2 * r, y + 2.2 * r, x - 2.2 * r, x + 2.2 * r, 3)
        if sl is None:
            return
        u0, u1, v0, v1, YY, XX = sl
        s = np.hypot(XX - x, YY - y)
        base = float(self.h[(v0 + v1) // 2, (u0 + u1) // 2])
        dome = np.sqrt(np.clip(1.0 - np.square(s / max(r, 1e-6)), 0.0, 1.0))
        hl = base + rise * dome
        sub_h = self.h[v0:v1, u0:u1]
        np.maximum(sub_h, hl, out=sub_h)
        ao_l = 1.0 - (1.0 - ao_ring) * np.exp(-np.square((s - r * 1.02) / (r * 0.42)))
        sub_ao = self.ao[v0:v1, u0:u1]
        np.minimum(sub_ao, ao_l, out=sub_ao)

    def rivet_line(self, p0, p1, pitch, r_px=2.2, rise=0.075):
        ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n = max(2, int(round(ln / pitch)) + 1)
        for i in range(n):
            t = i / (n - 1.0)
            q = lerp_pt(p0, p1, t)
            self.rivet(q[0], q[1], r_px, rise)

    # ------------------------------------------------ 颜色
    def col_poly(self, polys_yx, rgb, alpha):
        for poly in polys_yx:
            ys = [p[0] for p in poly]
            xs = [p[1] for p in poly]
            sl = self._slice(min(ys), max(ys), min(xs), max(xs), 6)
            if sl is None:
                continue
            u0, u1, v0, v1, YY, XX = sl
            sd = sdf_poly(XX, YY, _xy(poly))
            a = (sd < 0.0).astype(np.float32) * (alpha / 255.0)
            _over_col(self.col[v0:v1, u0:u1], rgb, a)

    def col_slot(self, y, x0, x1, half_px, rgb, alpha):
        sl = self._slice(y - 0.03, y + 0.03, min(x0, x1), max(x0, x1), 4)
        if sl is None:
            return
        u0, u1, v0, v1, YY, XX = sl
        s = np.abs(YY - y) * SCALE
        a = (s <= half_px).astype(np.float32) * (alpha / 255.0)
        _over_col(self.col[v0:v1, u0:u1], rgb, a)

    def apply_clip(self, clip):
        self.h = np.where(clip, self.h, H_BASE).astype(np.float32)
        self.ao = np.where(clip, self.ao, 1.0).astype(np.float32)
        self.cu = np.where(clip, self.cu, 0.0).astype(np.float32)
        self.col[:, :, 3] = np.where(clip, self.col[:, :, 3], 0.0)

    def compose(self):
        r = Image.fromarray(np.clip(self.h * 255.0, 0, 255).astype(np.uint8), "L")
        r = r.filter(ImageFilter.GaussianBlur(radius=0.7))
        g = Image.fromarray(np.clip(self.ao * 255.0, 0, 255).astype(np.uint8), "L")
        b = Image.fromarray(np.clip(self.cu * 255.0, 0, 255).astype(np.uint8), "L")
        relief = Image.merge("RGB", (r, g, b))
        col = Image.fromarray(np.clip(self.col, 0, 255).astype(np.uint8))
        return relief, col


# ================================================================ 掩膜（真实轮廓）
def build_masks():
    """从 guide 投影里取出真实船体轮廓 / 现有 3D 边线禁绘区 / 橙色装甲区。"""
    g = Image.open(GUIDE).convert("RGB")
    low = g.resize((W // 4, H // 4), Image.NEAREST)
    a = np.asarray(low).astype(np.int16)

    bg = np.abs(a - np.array([18, 20, 24], np.int16)).sum(2) <= 8
    grid = np.abs(a - np.array([34, 38, 46], np.int16)).sum(2) <= 10
    img = Image.fromarray(np.where(bg | grid, np.uint8(255), np.uint8(0)), "L")
    ImageDraw.floodfill(img, (0, 0), 128)
    hull_low = (np.asarray(img) != 128).astype(np.uint8) * 255
    hull = np.asarray(Image.fromarray(hull_low, "L").resize((W, H), Image.BILINEAR)) >= 128

    edge = np.abs(a - np.array([130, 145, 165], np.int16)).sum(2) <= 26
    ke = Image.fromarray((edge * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(5))
    keepout = np.asarray(ke.resize((W, H), Image.BILINEAR)) > 55

    warm = (a[:, :, 0] > a[:, :, 1] + 8) & (a[:, :, 0] > a[:, :, 2] + 6) & (a[:, :, 0] > 55)
    ow = np.asarray(Image.fromarray((warm.astype(np.uint8) * 255), "L")
                    .resize((W, H), Image.BILINEAR)).astype(np.float32) / 255.0
    orange = np.clip((ow - 0.30) / 0.35, 0.0, 1.0).astype(np.float32)
    return hull, keepout, orange


COCKPIT_HALF = [(-22.42, 1.86), (-22.10, 2.66), (-17.62, 3.52), (-17.05, 3.54)]
COCKPIT = mirror_poly(COCKPIT_HALF)


def _poly_mask(polys, default=0):
    m = Image.new("L", (W, H), default)
    d = ImageDraw.Draw(m)
    for poly in polys:
        d.polygon([w2p(p[0], p[1]) for p in poly], fill=255)
    return np.asarray(m)


def build_clip(hull, keepout):
    # 允许作画的三块区域
    r2 = [(-17.10, -5.6), (-17.10, 5.6), (-8.50, 5.6), (-8.50, -5.6)]
    r3r = [(-8.55, 2.45), (-8.55, 6.6), (7.45, 6.6), (7.45, 2.45)]
    r3l = [(p[0], -p[1]) for p in r3r]
    region = _poly_mask([COCKPIT, r2, r3r, r3l]) > 127

    # 禁绘：现有 3D 舱口 / 中轴背脊空腔
    cut = Image.new("L", (W, H), 0)
    dc = ImageDraw.Draw(cut)
    for s in (1, -1):
        hatch = [(-12.38, s * 0.42), (-12.38, s * 2.48), (-10.22, s * 2.48), (-10.22, s * 0.42)]
        dc.polygon([w2p(y, x) for y, x in hatch], fill=255)
    dc.polygon([w2p(-10.35, -2.42), w2p(8.4, -2.42), w2p(8.4, 2.42), w2p(-10.35, 2.42)], fill=255)
    cutm = np.asarray(cut) > 127
    base = hull & region & (~cutm)
    return base & (~keepout), base


# ================================================================ 区域一：驾驶舱顶
def build_cockpit(s):
    ring = inset_poly(_xy(COCKPIT), 0.35)
    s.groove(_yx(ring) + [_yx(ring)[0]], core_px=3.4, bevel_px=5.0, depth=0.33,
             ao_floor=0.29, lip=0.66, ink=(34, 37, 43), ink_a=0.72)

    # 中央横向维护分缝（Y=-19.80），中间让位铰链座
    for sgn in (1, -1):
        s.groove([(-19.80, sgn * 0.30), (-19.80, sgn * 2.66)], core_px=3.0, bevel_px=4.4,
                 depth=0.31, ao_floor=0.31, lip=0.60, ink=(34, 37, 43), ink_a=0.68)

    # 中央铰链座（跨缝）
    s.plate([ [(-20.08, -0.26), (-20.08, 0.26), (-19.52, 0.26), (-19.52, -0.26)] ],
            raise_=0.12, bevel_px=4.0, mode="raise", ao_edge=0.78, ridge=0.55)
    for x in (-0.15, 0.15):
        s.rivet(-19.96, x, 2.1, 0.06)
        s.rivet(-19.64, x, 2.1, 0.06)

    # 左右对称微凸叠层补强板
    plates = []
    for sgn in (1, -1):
        plates.append([(-21.50, sgn * 0.62), (-21.50, sgn * 1.92),
                       (-20.35, sgn * 2.36), (-20.35, sgn * 0.62)])
    s.plate(plates, raise_=0.16, bevel_px=4.8, mode="raise", ao_edge=0.80, ridge=0.60,
            tint=(235, 118, 42, 38))
    for sgn in (1, -1):
        for (yy, xx) in ((-21.36, 0.76), (-20.49, 0.76), (-20.49, 2.20), (-21.36, 1.76)):
            s.rivet(yy, sgn * xx, 2.3, 0.085)

    # 前缘细长传感器微凹槽（每侧 1 处）
    for sgn in (1, -1):
        slot = [(-21.96, sgn * 0.56), (-21.96, sgn * 1.46), (-21.84, sgn * 1.46), (-21.84, sgn * 0.56)]
        s.plate([slot], raise_=-0.055, bevel_px=3.0, mode="sink", ao_edge=0.62, ridge=0.0)
        s.groove(slot + [slot[0]], core_px=2.4, bevel_px=3.0, depth=0.26,
                 ao_floor=0.34, lip=0.50, ink=(32, 36, 42), ink_a=0.85)
        s.rivet(-21.90, sgn * 0.50, 1.9, 0.05)
        s.rivet(-21.90, sgn * 1.52, 1.9, 0.05)


# ================================================================ 区域二：前甲板主段
DECK_FWD_PLATES = [
    ([(-16.55, 0.06), (-16.55, 3.32), (-15.62, 3.32), (-15.62, 0.06)], (235, 118, 42, 34)),
    ([(-15.62, 0.06), (-15.62, 3.32), (-12.88, 3.34), (-12.88, 0.06)], (150, 56, 18, 30)),
    ([(-12.88, 0.06), (-12.88, 3.34), (-8.66, 3.36), (-8.66, 0.06)], (235, 118, 42, 26)),
]

STRIP_PLATES = [
    [(-16.55, 3.48), (-16.55, 4.14), (-12.68, 4.44), (-12.68, 3.66)],
    [(-12.56, 3.68), (-12.56, 4.50), (-8.68, 5.22), (-8.68, 3.94)],
]


def build_deck_fwd(s):
    s.groove([(-16.55, 0.0), (-8.62, 0.0)], core_px=3.2, bevel_px=4.6, depth=0.32,
             ao_floor=0.30, lip=0.62, ink=(34, 37, 43), ink_a=0.70)
    for sgn in (1, -1):
        s.groove([(-16.55, sgn * 3.36), (-8.62, sgn * 3.36)], core_px=3.2, bevel_px=4.6,
                 depth=0.32, ao_floor=0.30, lip=0.62, ink=(34, 37, 43), ink_a=0.70)
    for yy in (-15.62, -12.88):
        for sgn in (1, -1):
            s.groove([(yy, sgn * 0.06), (yy, sgn * 3.36)], core_px=3.2, bevel_px=4.6,
                     depth=0.32, ao_floor=0.30, lip=0.62, ink=(34, 37, 43), ink_a=0.70)

    for poly, tint in DECK_FWD_PLATES:
        s.plate([poly, [(p[0], -p[1]) for p in poly]], raise_=0.045, bevel_px=3.6,
                mode="raise", ao_edge=0.84, ridge=0.42, tint=tint)

    # 肩部折角长条叠层护条 + 密集铆钉排
    for i, poly in enumerate(STRIP_PLATES):
        s.plate([poly, [(p[0], -p[1]) for p in poly]], raise_=0.13, bevel_px=4.6,
                mode="raise", ao_edge=0.79, ridge=0.56,
                tint=(150, 56, 18, 42) if i == 0 else (235, 118, 42, 30))
        for sgn in (1, -1):
            p0 = (poly[0][0] + 0.10, sgn * (poly[0][1] + 0.22))
            p1 = (poly[2][0] - 0.10, sgn * (poly[2][1] + 0.22))
            s.rivet_line(p0, p1, 0.34, 2.1, 0.07)

    # 嵌入式检修盖（Y=-14.8）：盖板 + 拉手凹槽
    cy, cx, hy, hx = -14.80, 3.95, 0.42, 0.31
    lid = [(cy - hy, cx - hx), (cy - hy, cx + hx), (cy + hy, cx + hx), (cy + hy, cx - hx)]
    s.groove([(-15.24, 3.62), (-15.24, 4.26), (-14.36, 4.26), (-14.36, 3.62), (-15.24, 3.62)],
             core_px=3.0, bevel_px=4.2, depth=0.33, ao_floor=0.28, lip=0.64,
             ink=(32, 36, 42), ink_a=0.86)
    s.plate([lid], raise_=-0.045, bevel_px=3.2, mode="sink", ao_edge=0.66, ridge=0.0,
            tint=(150, 56, 18, 34))
    s.groove([(-14.98, 3.72), (-14.98, 4.16), (-14.90, 4.16), (-14.90, 3.72)],
             core_px=2.4, bevel_px=3.0, depth=0.24, ao_floor=0.32, lip=0.48,
             ink=(32, 36, 42), ink_a=0.85)
    for sgn in (1, -1):
        s.rivet(-15.14, sgn * 3.70, 1.9, 0.05)
        s.rivet(-14.46, sgn * 3.70, 1.9, 0.05)
        s.rivet(-15.14, sgn * 4.18, 1.9, 0.05)
        s.rivet(-14.46, sgn * 4.18, 1.9, 0.05)

    # 吊装点：下沉圆窝 + 凸缘
    for sgn in (1, -1):
        cy2, cx2, r = -11.55, sgn * 4.32, 0.22
        sl = s._slice(cy2 - r, cy2 + r, cx2 - r, cx2 + r, 12)
        u0, u1, v0, v1, YY, XX = sl
        d = np.hypot(XX - cx2, YY - cy2)
        hl = H_BASE + 0.05 * np.exp(-np.square((d - r * 0.94) / (r * 0.14)))
        hl = np.minimum(hl, H_BASE - 0.10 * np.exp(-np.square((d - r * 0.55) / (r * 0.30))))
        hl = np.where(d < r * 0.20, H_BASE - 0.12, hl)
        sub_h = s.h[v0:v1, u0:u1]
        np.minimum(sub_h, hl, out=sub_h)
        ao_l = 1.0 - 0.60 * np.exp(-np.square((d - r * 0.62) / (r * 0.22)))
        ao_l = np.where(d < r * 0.22, 0.42, ao_l)
        sub_ao = s.ao[v0:v1, u0:u1]
        np.minimum(sub_ao, ao_l, out=sub_ao)
        s.col_slot(cy2, cx2 - r * 0.9, cx2 + r * 0.9, r * 12, (32, 36, 42), 0)
        s.rivet(cy2 - r * 0.80, cx2, 1.8, 0.05)
        s.rivet(cy2 + r * 0.80, cx2, 1.8, 0.05)


# ================================================================ 区域三：中后橙色双翼
WING_PLATES = [
    ([(-8.60, 2.98), (-8.60, 5.42), (-5.55, 5.92), (-5.55, 2.98)], (150, 56, 18, 30)),
    ([(-5.55, 2.98), (-5.55, 5.92), (-4.35, 6.25), (-1.55, 5.72), (-1.55, 2.98)], (235, 118, 42, 28)),
    ([(-1.55, 2.98), (-1.55, 5.72), (2.05, 5.00), (2.05, 2.98)], (150, 56, 18, 26)),
    ([(2.05, 2.98), (2.05, 5.00), (4.60, 4.68), (4.60, 2.98)], (235, 118, 42, 30)),
    ([(4.60, 2.98), (4.60, 4.68), (7.20, 4.62), (7.20, 2.98)], (150, 56, 18, 26)),
]


def _frame_pad(s, cy, cx, hy, hx):
    """现有 3D 小凹口的外框倒角（凸台 + 内沉窝）。"""
    outer = [(cy - hy, cx - hx), (cy - hy, cx + hx), (cy + hy, cx + hx), (cy + hy, cx - hx)]
    s.plate([outer], raise_=0.13, bevel_px=4.2, mode="raise", ao_edge=0.80, ridge=0.55,
            tint=(235, 118, 42, 32))
    inner = [(cy - hy * 0.48, cx - hx * 0.44), (cy - hy * 0.48, cx + hx * 0.44),
             (cy + hy * 0.48, cx + hx * 0.44), (cy + hy * 0.48, cx - hx * 0.44)]
    s.groove(inner + [inner[0]], core_px=2.6, bevel_px=3.4, depth=0.28,
             ao_floor=0.30, lip=0.56, ink=(32, 36, 42), ink_a=0.80)
    s.plate([inner], raise_=-0.045, bevel_px=2.6, mode="sink", ao_edge=0.64, ridge=0.0)


def build_wings(s):
    # 内缘压边裙带
    skirt = [(-8.60, 2.58), (-8.60, 2.98), (7.20, 2.98), (7.20, 2.58)]
    s.plate([skirt, [(p[0], -p[1]) for p in skirt]], raise_=0.11, bevel_px=4.4,
            mode="raise", ao_edge=0.80, ridge=0.50)
    for sgn in (1, -1):
        s.groove([(-8.58, sgn * 2.56), (7.18, sgn * 2.56)], core_px=2.8, bevel_px=4.0,
                 depth=0.28, ao_floor=0.32, lip=0.55, ink=(34, 37, 43), ink_a=0.65)

    for poly, tint in WING_PLATES:
        s.plate([poly, [(p[0], -p[1]) for p in poly]], raise_=0.055, bevel_px=4.0,
                mode="raise", ao_edge=0.84, ridge=0.45, tint=tint)

    for yy, xout in ((-5.55, 5.92), (-1.55, 5.72), (2.05, 5.00), (4.60, 4.68)):
        for sgn in (1, -1):
            s.groove([(yy, sgn * 2.62), (yy, sgn * xout)], core_px=3.2, bevel_px=4.6,
                     depth=0.31, ao_floor=0.30, lip=0.62, ink=(34, 37, 43), ink_a=0.70)

    # 翼肩中段微凸叠层甲板块
    layer1 = [(-4.30, 3.55), (-4.30, 5.90), (-2.05, 5.52), (-2.05, 3.55)]
    layer2 = [(1.85, 3.35), (1.85, 4.44), (4.35, 4.42), (4.35, 3.35)]
    for poly in (layer1, layer2):
        s.plate([poly, [(p[0], -p[1]) for p in poly]], raise_=0.14, bevel_px=4.6,
                mode="raise", ao_edge=0.79, ridge=0.58, tint=(235, 118, 42, 34))
        s.rivet_line((poly[0][0] + 0.16, poly[0][1] + 0.16), (poly[2][0] - 0.16, poly[2][1] + 0.16),
                     0.42, 2.0, 0.065)

    # 斜向加强压筋（两道浅槽夹一条凸筋）
    ribs = [
        ((-5.15, 3.16), (-3.62, 5.52)), ((-3.05, 3.14), (-1.98, 5.05)),
        ((0.10, 3.20), (1.32, 4.72)), ((2.55, 3.22), (3.62, 4.30)),
    ]
    for sgn in (1, -1):
        for (p0, p1) in ribs:
            for off in (-0.055, 0.055):
                s.groove([(p0[0], sgn * (p0[1] + off)), (p1[0], sgn * (p1[1] + off))],
                         core_px=2.0, bevel_px=3.0, depth=0.13, ao_floor=0.52, lip=0.34)

    # 现有 3D 小凹口外框
    _frame_pad(s, -1.15, 3.05, 0.30, 0.24)
    _frame_pad(s, -1.15, -3.05, 0.30, 0.24)
    _frame_pad(s, 0.55, 3.75, 0.26, 0.21)
    _frame_pad(s, 0.55, -3.75, 0.26, 0.21)

    # 翼尾散热微缝（长排百叶）
    for sgn in (1, -1):
        pad = [(5.42, sgn * 2.92), (5.42, sgn * 4.44), (6.86, sgn * 4.40), (6.86, sgn * 2.92)]
        s.plate([pad], raise_=0.07, bevel_px=3.6, mode="raise", ao_edge=0.82, ridge=0.40)
        for i in range(5):
            yy = 5.58 + i * 0.20
            x0, x1 = sgn * 3.02, sgn * 4.32
            s.groove([(yy, min(x0, x1)), (yy, max(x0, x1))], core_px=2.6, bevel_px=2.8,
                     depth=0.24, ao_floor=0.30, lip=0.40, ink=(30, 34, 40), ink_a=0.80)



# ================================================================ 丝印贴花
INK_DARK = (24, 26, 30, 215)
INK_CREAM = (228, 224, 212, 200)
INK_SUB = (30, 33, 38, 195)


def load_font(names, size):
    base = os.environ.get("WINDIR", "C:/Windows") + "/Fonts/"
    for n in names:
        p = base + n
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def draw_tracked(d, pos, txt, font, fill, tracking=0.0):
    x, y = pos
    for ch in txt:
        d.text((x, y), ch, font=font, fill=fill, anchor="lm")
        x += d.textlength(ch, font=font) + tracking


def text_pair(d, y, x, txt, font, fill, tracking=2.0, anchor="lm"):
    signs = (1,) if abs(x) < 1e-6 else (1, -1)
    for sgn in signs:
        u, v = w2p(y, sgn * x)
        if anchor == "lm":
            draw_tracked(d, (u, v), txt, font, fill, tracking)
        else:
            d.text((u, v), txt, font=font, fill=fill, anchor=anchor)


def cross(d, y, x, r_px=8, fill=INK_DARK, w=2):
    u, v = w2p(y, x)
    d.line([(u - r_px, v), (u + r_px, v)], fill=fill, width=w)
    d.line([(u, v - r_px), (u, v + r_px)], fill=fill, width=w)


def arrow(d, ya, yb, x, fill, width=3, head=12):
    u0, v = w2p(ya, x)
    u1, _ = w2p(yb, x)
    d.line([(u0, v), (u1, v)], fill=fill, width=width)
    sgn = 1 if u1 >= u0 else -1
    d.line([(u1, v), (u1 - sgn * head, v - head * 0.62)], fill=fill, width=width)
    d.line([(u1, v), (u1 - sgn * head, v + head * 0.62)], fill=fill, width=width)


def chevrons(d, y, x, n, step, fill, width=3, size=7):
    for i in range(n):
        u, v = w2p(y + i * step, x)
        d.line([(u - size, v - size), (u, v)], fill=fill, width=width)
        d.line([(u, v), (u - size, v + size)], fill=fill, width=width)


def slash_band(d, band, n, fill, width=12, slant=0.07):
    (y0, xin0), (y0b, xout0), (y1b, xout1), (y1, xin1) = band
    for i in range(n):
        t = 0.08 + i * (0.84 / max(n, 1))
        pa = lerp_pt((y0, xin0), (y1, xin1), t)
        pb = lerp_pt((y0b, xout0), (y1b, xout1), min(1.0, t + slant))
        ua, va = w2p(*pa)
        ub, vb = w2p(*pb)
        d.line([(ua, va), (ub, vb)], fill=fill, width=width)


def build_decals(clip):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f_xl = load_font(["bahnschrift.ttf", "arialbd.ttf", "segoeuib.ttf"], 40)
    f_l = load_font(["bahnschrift.ttf", "arialbd.ttf"], 27)
    f_m = load_font(["consolab.ttf", "bahnschrift.ttf", "arialbd.ttf"], 21)
    f_s = load_font(["consolab.ttf", "bahnschrift.ttf"], 17)
    f_xs = load_font(["consolab.ttf", "bahnschrift.ttf"], 14)

    # ---- 驾驶舱顶
    text_pair(d, -21.72, 0.0, "FWD-01", f_xl, INK_DARK, tracking=7)
    text_pair(d, -21.16, 0.80, "NO STEP", f_m, INK_DARK, tracking=2.5)
    text_pair(d, -20.10, 0.34, "HINGE 01", f_xs, INK_SUB, tracking=1.2)
    for sgn in (1, -1):
        cross(d, -21.36, sgn * 0.76, 7)
        cross(d, -20.49, sgn * 2.20, 7)

    # ---- 前甲板主段
    text_pair(d, -16.22, 1.35, "FWD DECK  A-01", f_s, INK_DARK, tracking=1.6)
    text_pair(d, -13.42, 0.42, "TORQUE 140 Nm", f_xs, INK_SUB, tracking=1.0)
    text_pair(d, -15.00, 3.72, "ACCESS", f_m, INK_CREAM, tracking=1.8)
    text_pair(d, -14.12, 3.58, "PANEL 02", f_s, INK_DARK, tracking=1.4)
    for sgn in (1, -1):
        for (yy, xx) in ((-15.32, 3.55), (-15.32, 4.32), (-14.28, 3.55), (-14.28, 4.32)):
            cross(d, yy, sgn * xx, 8)
    text_pair(d, -11.02, 4.02, "HOIST PT", f_s, INK_DARK, tracking=1.4)
    text_pair(d, -10.84, 4.02, "MAX 2.5 T", f_xs, INK_SUB, tracking=1.0)
    text_pair(d, -9.62, 4.28, "NO STEP", f_l, INK_DARK, tracking=2.5)

    # 舱口导引箭头（避开舱口本体）
    arrow(d, -9.72, -10.10, 1.42, INK_DARK, width=3, head=11)
    text_pair(d, -9.86, 1.30, "FWD", f_xs, INK_SUB, tracking=2.0)

    # ---- 双翼
    text_pair(d, -6.34, 3.16, "WING W-02", f_s, INK_DARK, tracking=1.4)
    hazard1 = [(-4.26, 5.36), (-4.26, 5.70), (-2.10, 5.30), (-2.10, 4.96)]
    hazard2 = [(1.92, 3.98), (1.92, 4.26), (4.28, 4.24), (4.28, 3.96)]
    for sgn in (1, -1):
        b1 = [(p[0], sgn * p[1]) for p in hazard1]
        b2 = [(p[0], sgn * p[1]) for p in hazard2]
        slash_band(d, b1, 5, INK_DARK, width=11, slant=0.045)
        slash_band(d, b2, 5, INK_DARK, width=11, slant=0.045)
    text_pair(d, -3.78, 4.55, "NO STEP", f_l, INK_CREAM, tracking=2.2)
    text_pair(d, 2.62, 3.92, "NO STEP", f_l, INK_CREAM, tracking=2.2)

    for (fy, fx) in ((-1.15, 3.05), (0.55, 3.75)):
        for sgn in (1, -1):
            for (dy, dx) in ((-0.34, -0.29), (-0.34, 0.29), (0.34, -0.29), (0.34, 0.29)):
                cross(d, fy + dy, sgn * (fx + dx), 7)

    # 百叶排方向提示
    for sgn in (1, -1):
        chevrons(d, 5.30, sgn * 3.62, 3, 0.13, INK_SUB, width=3, size=7)
    text_pair(d, 6.98, 3.10, "VENT / DRAIN", f_xs, INK_SUB, tracking=1.2)

    arr = np.asarray(img).astype(np.float32)
    arr[:, :, 3] *= clip

    # 丝印自然磨损
    rng = np.random.default_rng(20261128)
    n_lo = rng.random((H // 24, W // 24), dtype=np.float32)
    n_hi = rng.random((H // 6, W // 6), dtype=np.float32)
    lo = np.asarray(Image.fromarray((n_lo * 255).astype(np.uint8), "L").resize((W, H), Image.BILINEAR),
                    np.float32) / 255.0
    hi = np.asarray(Image.fromarray((n_hi * 255).astype(np.uint8), "L").resize((W, H), Image.BILINEAR),
                    np.float32) / 255.0
    keep = np.clip((lo * 0.60 + hi * 0.40 - 0.12) / 0.34, 0.55, 1.0)
    arr[:, :, 3] = arr[:, :, 3] * keep
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ================================================================ 对齐自检预览
def _resize_rgba_premul(arr, size):
    a = arr[:, :, 3].astype(np.float32) / 255.0
    rgb = arr[:, :, :3].astype(np.float32) * a[:, :, None]
    out = np.zeros((size[1], size[0], 4), np.float32)
    for c in range(3):
        out[:, :, c] = np.asarray(Image.fromarray(np.clip(rgb[:, :, c], 0, 255).astype(np.uint8), "L")
                                  .resize(size, Image.LANCZOS), np.float32)
    out[:, :, 3] = np.asarray(Image.fromarray((a * 255).astype(np.uint8), "L")
                              .resize(size, Image.LANCZOS), np.float32)
    aa = np.maximum(out[:, :, 3:4], 1e-6)
    out[:, :, :3] = np.clip(out[:, :, :3] * 255.0 / aa, 0, 255)
    return out


def build_preview(relief, col, decal):
    size = (W // 2, H // 2)
    g = Image.open(GUIDE).convert("RGB")
    if g.size != size:
        g = g.resize(size, Image.LANCZOS)
    base = np.asarray(g).astype(np.float32) / 255.0

    rf = np.asarray(relief.resize(size, Image.LANCZOS), np.float32) / 255.0
    base *= (0.70 + 0.60 * rf[:, :, 0])[:, :, None]
    base *= (0.50 + 0.50 * rf[:, :, 1])[:, :, None]
    w = np.clip(rf[:, :, 2] * 0.55, 0.0, 0.55)[:, :, None]
    base = base * (1.0 - w) + np.array([0.86, 0.90, 0.95], np.float32) * w

    c = _resize_rgba_premul(np.asarray(col, np.float32), size) / 255.0
    a = np.clip(c[:, :, 3] * 0.92, 0.0, 1.0)[:, :, None]
    base = base * (1.0 - a) + c[:, :, :3] * a

    dd = _resize_rgba_premul(np.asarray(decal, np.float32), size) / 255.0
    a = dd[:, :, 3:4]
    base = base * (1.0 - a) + dd[:, :, :3] * a
    return Image.fromarray(np.clip(base * 255.0, 0, 255).astype(np.uint8))


# ================================================================ 主流程
def check_anchors():
    with open(ANCHORS, encoding="utf-8") as f:
        a = json.load(f)["top_fwd"]
    p = a["proj"]
    got = (p["y_min"], p["y_max"], p["x_min"], p["x_max"], p["tex_w"], p["tex_h"])
    if got != (Y_MIN, Y_MAX, X_MIN, X_MAX, W, H):
        raise SystemExit("投影盒与 ship_detail_anchors.json 不一致: %r" % (got,))
    return a


def main():
    t0 = time.time()
    anchors = check_anchors()
    if not os.path.isfile(GUIDE):
        raise SystemExit("缺少底图: " + GUIDE)

    hull, keepout, orange = build_masks()
    clip, clip_dec = build_clip(hull, keepout)

    s = Surface(orange)
    build_cockpit(s)
    build_deck_fwd(s)
    build_wings(s)
    s.apply_clip(clip)
    decal = build_decals(clip_dec)
    relief, col = s.compose()

    outs = [
        (os.path.join(TEX_DIR, "top_fwd_relief.png"), relief),
        (os.path.join(TEX_DIR, "top_fwd_col.png"), col),
        (os.path.join(TEX_DIR, "top_fwd_decal.png"), decal),
        (os.path.join(TEX_DIR, "top_fwd_preview.png"), build_preview(relief, col, decal)),
    ]
    for path, im in outs:
        im.save(path)

    print("TOP_FWD_TEX_OK  objects=%d  bbox_x=[%.2f, %.2f] bbox_y=[%.2f, %.2f]  %.1fs"
          % (anchors["count"], anchors["bbox"]["x"][0], anchors["bbox"]["x"][1],
             anchors["bbox"]["y"][0], anchors["bbox"]["y"][1], time.time() - t0))
    for path, im in outs:
        kb = os.path.getsize(path) / 1024.0
        print("  %s  %dx%d  %.1f KB" % (path, im.size[0], im.size[1], kb))


if __name__ == "__main__":
    main()

