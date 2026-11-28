# -*- coding: utf-8 -*-
"""tools/gen_tex_top_spd.py -- SPD 中轴背脊顶面 4K 2.5D 工程细节贴图生成器（v2）

仅使用 numpy + PIL，不调用 Blender。

输出（build/textures/）：
  1. top_spd_relief.png  (4096x1024 RGB, Non-Color)  R=Height  G=AO  B=Curvature
  2. top_spd_col.png     (4096x1024 RGBA, sRGB)      冷钛灰/炭灰微色差 + 对接环橙环 + 热区暗化
  3. top_spd_decal.png   (4096x1024 RGBA, sRGB)      白/警示黄工业丝印 + 右舷单侧 CORE-04 徽标
  4. top_spd_preview.png (2048x512 RGB)              guide_top_spd 对齐自检预览

投影盒（与 modules/mat_ship_core.py 的 TOP_XY 着色器 1:1）：
  Y -11.5..22.0  -> u 0..W（前接对接环在左，尾部在右）
  X  -4.2..4.2   -> v 0..H（-X 在上，+X 在下，中轴 X=0 在 H/2）
"""
import math
import os
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "build", "textures")
os.makedirs(TEX_DIR, exist_ok=True)

W, H = 4096, 1024
Y_MIN, Y_MAX = -11.5, 22.0
X_MIN, X_MAX = -4.2, 4.2
S_U = W / (Y_MAX - Y_MIN)
S_V = H / (X_MAX - X_MIN)
S_AVG = 0.5 * (S_U + S_V)

TITAN = (76, 82, 92)
TITAN_HI = (96, 103, 114)
CARBON = (24, 26, 30)
CARBON_SOFT = (38, 41, 47)
WARM = (52, 48, 46)
WARM_HI = (68, 62, 58)
ORANGE = (185, 76, 22)
HEAT = (16, 16, 18)


def xy_to_px(x, y):
    """与着色器 TOP_XY 完全一致：-X 在图像上方（v=0），+X 在下方。"""
    return (y - Y_MIN) * S_U, (x - X_MIN) * S_V


def mirror_x(pts):
    return [(-x, y) for x, y in pts]


def poly_sdf(xx, yy, pts_px):
    """任意简单多边形的有符号距离（内部为正）。"""
    n = len(pts_px)
    d2 = np.full(xx.shape, 1e18, np.float32)
    inside = np.zeros(xx.shape, bool)
    for i in range(n):
        x0, y0 = pts_px[i]
        x1, y1 = pts_px[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        inv = 1.0 / max(dx * dx + dy * dy, 1e-12)
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) * inv, 0.0, 1.0)
        px = x0 + t * dx
        py = y0 + t * dy
        d2 = np.minimum(d2, (xx - px) ** 2 + (yy - py) ** 2)
        if abs(dy) > 1e-9:
            cross = ((y0 > yy) != (y1 > yy)) & (xx < (x1 - x0) * (yy - y0) / dy + x0)
            inside ^= cross
    d = np.sqrt(d2)
    return np.where(inside, d, -d).astype(np.float32)


def seg_distance(xx, yy, pts_px):
    d = np.full(xx.shape, 1e18, np.float32)
    for p0, p1 in zip(pts_px[:-1], pts_px[1:]):
        x0, y0 = p0
        x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        inv = 1.0 / max(dx * dx + dy * dy, 1e-12)
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) * inv, 0.0, 1.0)
        d = np.minimum(d, np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy)))
    return d


class CanvasBase:
    def _roi_pts(self, pts_px, pad):
        us = [p[0] for p in pts_px]
        vs = [p[1] for p in pts_px]
        x0 = max(0, int(math.floor(min(us) - pad)))
        x1 = min(W, int(math.ceil(max(us) + pad)) + 1)
        y0 = max(0, int(math.floor(min(vs) - pad)))
        y1 = min(H, int(math.ceil(max(vs) + pad)) + 1)
        yy, xx = np.meshgrid(
            np.arange(y0, y1, dtype=np.float32) + 0.5,
            np.arange(x0, x1, dtype=np.float32) + 0.5,
            indexing="ij",
        )
        return x0, x1, y0, y1, xx, yy

    def _roi_circle(self, cx, cy, r_px, pad):
        us = [cx - r_px, cx + r_px]
        vs = [cy - r_px, cy + r_px]
        x0 = max(0, int(math.floor(min(us) - pad)))
        x1 = min(W, int(math.ceil(max(us) + pad)) + 1)
        y0 = max(0, int(math.floor(min(vs) - pad)))
        y1 = min(H, int(math.ceil(max(vs) + pad)) + 1)
        yy, xx = np.meshgrid(
            np.arange(y0, y1, dtype=np.float32) + 0.5,
            np.arange(x0, x1, dtype=np.float32) + 0.5,
            indexing="ij",
        )
        return x0, x1, y0, y1, xx, yy


class ReliefCanvas(CanvasBase):
    """精确 45 度硬转折的高度 / AO / 曲率工程贴图画布。"""

    def __init__(self):
        self.height = np.full((H, W), 0.50, dtype=np.float32)
        self.ao = np.ones((H, W), dtype=np.float32)
        self.curv = np.zeros((H, W), dtype=np.float32)

    def plate(self, pts, top, base, bevel=3.5):
        pp = [xy_to_px(x, y) for x, y in pts]
        x0, x1, y0, y1, xx, yy = self._roi_pts(pp, bevel + 8)
        sd = poly_sdf(xx, yy, pp)
        inside = sd >= 0.0
        t = np.clip(sd / max(0.8, bevel), 0.0, 1.0)
        hp = base + (top - base) * t
        sh = self.height[y0:y1, x0:x1]
        self.height[y0:y1, x0:x1] = np.where(inside, np.maximum(sh, hp), sh)
        sa = self.ao[y0:y1, x0:x1]
        self.ao[y0:y1, x0:x1] = np.where(inside, np.minimum(sa, 0.78 + 0.22 * t), sa)
        edge = np.where(
            inside,
            0.50 * np.exp(-((sd - bevel) / 1.05) ** 2) + 0.34 * np.exp(-(sd / 0.85) ** 2),
            0.0,
        )
        sc = self.curv[y0:y1, x0:x1]
        self.curv[y0:y1, x0:x1] = np.maximum(sc, edge)

    def groove(self, pts, core=1.3, bevel=3.0, floor=0.24, ao_floor=0.33, amp=0.78):
        """沿闭合轮廓切一周细槽。"""
        pp = [xy_to_px(x, y) for x, y in pts]
        x0, x1, y0, y1, xx, yy = self._roi_pts(pp, core + bevel + 8)
        sd = poly_sdf(xx, yy, pp)
        self._apply_open_groove(x0, x1, y0, y1, np.abs(sd), core, bevel, floor, ao_floor, amp)

    def groove_line(self, pts, core=1.3, bevel=3.0, floor=0.24, ao_floor=0.33, amp=0.78):
        if len(pts) < 2:
            return
        pp = [xy_to_px(x, y) for x, y in pts]
        x0, x1, y0, y1, xx, yy = self._roi_pts(pp, core + bevel + 8)
        self._apply_open_groove(x0, x1, y0, y1, seg_distance(xx, yy, pp), core, bevel, floor, ao_floor, amp)

    def _apply_open_groove(self, x0, x1, y0, y1, d, core, bevel, floor, ao_floor, amp):
        sh = self.height[y0:y1, x0:x1]
        t = np.clip((d - core) / max(0.6, bevel), 0.0, 1.0)
        hp = floor + (sh - floor) * t
        m = d <= (core + bevel)
        self.height[y0:y1, x0:x1] = np.where(m, np.minimum(sh, hp), sh)
        sa = self.ao[y0:y1, x0:x1]
        self.ao[y0:y1, x0:x1] = np.where(m, np.minimum(sa, ao_floor + (1.0 - ao_floor) * t), sa)
        edge = np.where(
            m,
            amp * np.exp(-((d - core) / 0.95) ** 2)
            + amp * 0.55 * np.exp(-((d - core - bevel) / 1.10) ** 2),
            0.0,
        )
        sc = self.curv[y0:y1, x0:x1]
        self.curv[y0:y1, x0:x1] = np.maximum(sc, edge)

    def recess(self, pts, top, depth, bevel=3.5, ao_in=0.86):
        pp = [xy_to_px(x, y) for x, y in pts]
        x0, x1, y0, y1, xx, yy = self._roi_pts(pp, bevel + 8)
        sd = poly_sdf(xx, yy, pp)
        inside = sd >= 0.0
        t = np.clip(sd / max(0.8, bevel), 0.0, 1.0)
        hp = (top - depth) + depth * t
        sh = self.height[y0:y1, x0:x1]
        self.height[y0:y1, x0:x1] = np.where(inside, np.minimum(sh, hp), sh)
        sa = self.ao[y0:y1, x0:x1]
        self.ao[y0:y1, x0:x1] = np.where(inside, np.minimum(sa, ao_in - 0.42 * t), sa)
        edge = np.where(
            inside,
            0.46 * np.exp(-((sd - 0.6) / 0.80) ** 2) + 0.40 * np.exp(-((sd - bevel) / 1.05) ** 2),
            0.0,
        )
        sc = self.curv[y0:y1, x0:x1]
        self.curv[y0:y1, x0:x1] = np.maximum(sc, edge)

    def ring(self, cx, cy, r_in, r_out, top, base, bevel=3.5):
        cu, cv = xy_to_px(cx, cy)
        ro = r_out * S_AVG
        x0, x1, y0, y1, xx, yy = self._roi_circle(cu, cv, ro, bevel + 8)
        dm = np.hypot(xx - cu, yy - cv) / S_AVG
        sd = (np.abs(dm - 0.5 * (r_in + r_out)) - 0.5 * (r_out - r_in)) * S_AVG
        inside = sd >= 0.0
        t = np.clip(sd / max(0.8, bevel), 0.0, 1.0)
        hp = base + (top - base) * t
        sh = self.height[y0:y1, x0:x1]
        self.height[y0:y1, x0:x1] = np.where(inside, np.maximum(sh, hp), sh)
        sa = self.ao[y0:y1, x0:x1]
        self.ao[y0:y1, x0:x1] = np.where(inside, np.minimum(sa, 0.78 + 0.22 * t), sa)
        edge = np.where(
            inside,
            0.50 * np.exp(-((sd - bevel) / 1.05) ** 2) + 0.32 * np.exp(-(sd / 0.85) ** 2),
            0.0,
        )
        sc = self.curv[y0:y1, x0:x1]
        self.curv[y0:y1, x0:x1] = np.maximum(sc, edge)

    def circle_groove(self, cx, cy, r, core=1.2, bevel=3.0, floor=0.24, ao_floor=0.33, amp=0.78):
        cu, cv = xy_to_px(cx, cy)
        rp = r * S_AVG
        x0, x1, y0, y1, xx, yy = self._roi_circle(cu, cv, rp, core + bevel + 8)
        d = np.abs(np.hypot(xx - cu, yy - cv) - rp)
        self._apply_open_groove(x0, x1, y0, y1, d, core, bevel, floor, ao_floor, amp)

    def bolt(self, cx, cy, r=5.2):
        cu, cv = xy_to_px(cx, cy)
        x0, x1, y0, y1, xx, yy = self._roi_circle(cu, cv, r * 1.6, 8)
        dx, dy = xx - cu, yy - cv
        d = np.hypot(dx, dy)
        row = min(H - 1, max(0, int(round(cv))))
        col = min(W - 1, max(0, int(round(cu))))
        h0 = float(self.height[row, col])
        head = min(0.90, max(0.60, h0 + 0.025))
        floor = 0.30
        hprof = np.select(
            [d <= 0.55 * r, d <= 0.78 * r, d <= 1.02 * r, d <= 1.27 * r],
            [head,
             head + (floor - head) * np.clip((d - 0.55 * r) / (0.23 * r), 0, 1),
             floor,
             floor + (h0 - floor) * np.clip((d - 1.02 * r) / (0.25 * r), 0, 1)],
            default=h0,
        )
        aprof = np.select(
            [d <= 0.55 * r, d <= 0.78 * r, d <= 1.02 * r, d <= 1.27 * r],
            [0.96, 0.46, 0.34, 0.74],
            default=1.0,
        )
        m = d <= 1.30 * r
        sh = self.height[y0:y1, x0:x1]
        sa = self.ao[y0:y1, x0:x1]
        self.height[y0:y1, x0:x1] = np.where(m, hprof, sh)
        self.ao[y0:y1, x0:x1] = np.where(m, aprof, sa)
        slot = (d <= 0.58 * r) & ((np.abs(dx) <= 0.9) | (np.abs(dy) <= 0.9))
        sh = self.height[y0:y1, x0:x1]
        sa = self.ao[y0:y1, x0:x1]
        self.height[y0:y1, x0:x1] = np.where(slot, 0.18, sh)
        self.ao[y0:y1, x0:x1] = np.where(slot, 0.18, sa)
        edge = np.where(
            m,
            0.66 * np.exp(-((d - 0.57 * r) / 1.05) ** 2)
            + 0.52 * np.exp(-((d - 1.04 * r) / 1.10) ** 2),
            0.0,
        )
        sc = self.curv[y0:y1, x0:x1]
        self.curv[y0:y1, x0:x1] = np.maximum(sc, edge)

    def images(self):
        h8 = np.rint(np.clip(self.height * 255.0, 0, 255)).astype(np.uint8)
        a8 = np.rint(np.clip(self.ao * 255.0, 0, 255)).astype(np.uint8)
        c = np.where(self.curv >= 0.30, np.clip(self.curv, 0.38, 0.84), 0.0)
        c8 = np.rint(np.clip(c * 255.0, 0, 255)).astype(np.uint8)
        h_img = Image.fromarray(h8, "L").filter(ImageFilter.GaussianBlur(radius=0.55))
        a_img = Image.fromarray(a8, "L").filter(ImageFilter.GaussianBlur(radius=0.70))
        c_img = Image.fromarray(c8, "L").filter(ImageFilter.GaussianBlur(radius=0.40))
        c_arr = np.asarray(c_img, dtype=np.uint8)
        c_img = Image.fromarray(np.where(c_arr >= 95, c_arr, 0).astype(np.uint8), "L")
        return Image.merge("RGB", (h_img, a_img, c_img))


class ColCanvas(CanvasBase):
    """RGBA 逐块微色差 / 橙色机械环 / 高温暗化带。"""

    def __init__(self):
        self.rgba = np.zeros((H, W, 4), dtype=np.float32)

    def poly(self, pts, rgb, alpha):
        pp = [xy_to_px(x, y) for x, y in pts]
        x0, x1, y0, y1, xx, yy = self._roi_pts(pp, 3)
        m = poly_sdf(xx, yy, pp) >= 0.0
        sub = self.rgba[y0:y1, x0:x1]
        for c in range(3):
            sub[:, :, c] = np.where(m, float(rgb[c]), sub[:, :, c])
        sub[:, :, 3] = np.where(m, float(alpha), sub[:, :, 3])

    def poly_sym(self, pts, rgb, alpha):
        self.poly(pts, rgb, alpha)
        self.poly(mirror_x(pts), rgb, alpha)

    def ring(self, cx, cy, r_in, r_out, rgb, alpha):
        cu, cv = xy_to_px(cx, cy)
        ro = r_out * S_AVG
        x0, x1, y0, y1, xx, yy = self._roi_circle(cu, cv, ro, 4)
        dm = np.hypot(xx - cu, yy - cv) / S_AVG
        m = (dm >= r_in) & (dm <= r_out)
        sub = self.rgba[y0:y1, x0:x1]
        for c in range(3):
            sub[:, :, c] = np.where(m, float(rgb[c]), sub[:, :, c])
        sub[:, :, 3] = np.where(m, float(alpha), sub[:, :, 3])

    def heat_bands(self):
        xw = X_MIN + (np.arange(H, dtype=np.float32) + 0.5) / H * (X_MAX - X_MIN)
        yw = Y_MIN + (np.arange(W, dtype=np.float32) + 0.5) / W * (Y_MAX - Y_MIN)
        xe = xw[:, None]
        ye = yw[None, :]
        # 中央格栅周边热晕
        gd = np.hypot(np.maximum(np.abs(xe) - 1.42, 0.0), np.maximum(np.abs(ye - 2.15) - 1.20, 0.0))
        grill = np.exp(-(gd / 0.52) ** 2)
        grill *= (np.clip((2.46 - np.abs(xe)) / 0.40, 0.0, 1.0)
                  * np.clip((ye - 0.72) / 0.30, 0.0, 1.0)
                  * np.clip((4.50 - ye) / 0.30, 0.0, 1.0))
        # 三管歧管热区
        md = np.hypot(np.maximum(np.abs(xe) - 1.20, 0.0), np.maximum(np.abs(ye - 14.20) - 2.48, 0.0))
        manifold = np.exp(-(md / 0.62) ** 2)
        manifold *= (np.clip((3.30 - np.abs(xe)) / 0.40, 0.0, 1.0)
                     * np.clip((ye - 11.60) / 0.40, 0.0, 1.0)
                     * np.clip((16.80 - ye) / 0.40, 0.0, 1.0))
        # 尾部高温熏黑
        aft = (np.clip((ye - 18.10) / 1.40, 0.0, 1.0)
               * np.clip((20.50 - ye) / 0.30, 0.0, 1.0)
               * np.clip((3.36 - np.abs(xe)) / 0.40, 0.0, 1.0))
        aft *= 0.55 + 0.45 * np.exp(-(((np.abs(xe) - 2.90) / 0.70) ** 2))
        ripple = 0.90 + 0.10 * (0.5 + 0.5 * np.sin(ye * 1.6 + np.sin(xe * 2.0)))
        strength = np.clip(0.90 * grill + 0.92 * manifold + 0.80 * aft, 0.0, 1.0) * ripple
        m = strength > 0.34
        alpha = np.where(m, 62.0 + 42.0 * strength, 0.0)
        for c in range(3):
            self.rgba[:, :, c] = np.where(m, float(HEAT[c]), self.rgba[:, :, c])
        self.rgba[:, :, 3] = np.maximum(self.rgba[:, :, 3], alpha)

    def image(self):
        return Image.fromarray(np.clip(self.rgba, 0, 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------------------
# 几何（全部为世界米制坐标；对称件只写 +X 或 -X 一侧）
# ---------------------------------------------------------------------------

Z1_BASE = [(-2.52, -10.12), (2.52, -10.12), (2.92, -9.72), (2.92, -5.28),
           (2.52, -4.88), (-2.52, -4.88), (-2.92, -5.28), (-2.92, -9.72)]
Z1_BRIDGE = [(-2.84, -7.78), (2.84, -7.78), (2.84, -7.22), (-2.84, -7.22)]
Z1_GUSSET = [(-2.88, -9.60), (-2.56, -9.60), (-2.88, -9.28)]

Z2_BASE = [(-2.22, -4.56), (2.22, -4.56), (2.50, -4.28), (2.50, 0.50),
           (2.22, 0.78), (-2.22, 0.78), (-2.50, 0.50), (-2.50, -4.28)]
Z2_DECK = [(-0.50, -4.16), (0.50, -4.16), (0.62, -4.04), (0.62, -3.66),
           (0.52, -3.56), (0.52, -0.54), (0.64, -0.42), (0.64, -0.14),
           (0.46, 0.04), (-0.46, 0.04), (-0.64, -0.14), (-0.64, -0.42),
           (-0.52, -0.54), (-0.52, -3.56), (-0.62, -3.66), (-0.62, -4.04)]
Z2_SEAM = [(2.38, -4.30), (2.02, -3.94), (2.02, -0.72), (2.36, -0.38), (2.36, 0.22)]

Z3_BASE = [(-2.20, 0.84), (2.20, 0.84), (2.48, 1.12), (2.48, 4.08),
           (2.20, 4.36), (-2.20, 4.36), (-2.48, 4.08), (-2.48, 1.12)]
Z3_FRAME = [(-1.10, 1.02), (1.10, 1.02), (1.38, 1.30), (1.38, 3.08),
            (1.10, 3.36), (-1.10, 3.36), (-1.38, 3.08), (-1.38, 1.30)]
Z3_WELL = [(-1.08, 1.20), (1.08, 1.20), (1.24, 1.36), (1.24, 3.02),
           (1.08, 3.18), (-1.08, 3.18), (-1.24, 3.02), (-1.24, 1.36)]
Z3_DIAG = [(1.40, 3.06), (2.36, 4.02)]

Z4_BASE = [(-2.08, 4.50), (2.08, 4.50), (2.38, 4.80), (2.38, 11.42),
           (2.08, 11.72), (-2.08, 11.72), (-2.38, 11.42), (-2.38, 4.80)]
Z4_A = [(-1.94, 4.74), (1.94, 4.74), (1.94, 6.18), (1.64, 6.48), (1.64, 7.42),
        (1.94, 7.72), (1.94, 8.92), (-1.80, 8.92), (-1.80, 7.20), (-2.08, 6.92),
        (-2.08, 5.92), (-1.80, 5.64)]
Z4_A2 = [(-1.70, 5.60), (1.46, 5.60), (1.62, 5.82), (1.62, 7.05),
         (1.24, 7.43), (1.24, 8.17), (1.62, 8.55), (1.62, 8.62),
         (1.42, 8.72), (-1.45, 8.72), (-1.70, 8.47)]
Z4_B = [(-1.84, 9.22), (1.72, 9.22), (1.72, 10.02), (2.00, 10.30), (2.00, 11.10),
        (1.72, 11.38), (1.72, 11.56), (-1.84, 11.56), (-1.84, 10.86), (-2.08, 10.58),
        (-2.08, 9.72), (-1.84, 9.44)]
Z4_B2 = [(-1.46, 9.50), (1.40, 9.50), (1.62, 9.72), (1.62, 10.90),
         (1.40, 11.12), (1.40, 11.34), (-1.30, 11.34), (-1.46, 11.16)]

Z5_WING = [(1.15, 11.94), (3.10, 11.94), (3.38, 12.22), (3.38, 16.24),
           (3.10, 16.52), (1.15, 16.52)]
Z5_RAIL = [(1.02, 11.90), (1.14, 11.90), (1.14, 16.50), (1.02, 16.50)]
Z5_CHANNEL = [(-1.00, 11.96), (1.00, 11.96), (1.00, 16.44), (-1.00, 16.44)]

Z6_WING = [(1.70, 16.74), (3.00, 16.74), (3.32, 17.06), (3.32, 19.80),
           (3.00, 20.12), (1.70, 20.12)]
Z6_DECK = [(-1.48, 16.78), (1.48, 16.78), (1.66, 16.96), (1.66, 19.92),
           (1.48, 20.10), (-1.48, 20.10), (-1.66, 19.92), (-1.66, 16.96)]
Z6_DECK_IN = [(-1.34, 16.94), (1.34, 16.94), (1.50, 17.10), (1.50, 19.78),
              (1.34, 19.94), (-1.34, 19.94), (-1.50, 19.78), (-1.50, 17.10)]

Z4_HATCH_R = [(1.28, 6.30), (1.58, 6.30), (1.58, 6.95), (1.28, 6.95)]
Z4_HATCH_L = [(-1.82, 9.86), (-1.54, 9.86), (-1.54, 10.52), (-1.82, 10.52)]


def sector_plate(k, r0=1.72, r1=2.40, gap=1.2, cy=-7.5):
    a0 = math.radians(k * 30.0 + gap)
    a1 = math.radians((k + 1) * 30.0 - gap)
    am = 0.5 * (a0 + a1)
    outer = [(r1 * math.cos(a), cy + r1 * math.sin(a)) for a in (a0, am, a1)]
    inner = [(r0 * math.cos(a), cy + r0 * math.sin(a)) for a in (a1, am, a0)]
    return outer + inner


# ---------------------------------------------------------------------------
# 三张图
# ---------------------------------------------------------------------------

def build_relief():
    rc = ReliefCanvas()

    # ============================ Z1 对接环 ============================
    rc.plate(Z1_BASE, top=0.62, base=0.50, bevel=4.2)
    rc.groove(Z1_BASE, core=1.6, bevel=3.6, floor=0.26, amp=0.78)
    # 12 等分扇形压板（整圈连续，不留 X=0 中分）
    for k in range(12):
        spt = sector_plate(k)
        rc.plate(spt, top=0.76, base=0.62, bevel=3.0)
        rc.groove(spt, core=0.9, bevel=2.2, floor=0.30, amp=0.62)
    rc.circle_groove(0.0, -7.5, 1.68, core=1.1, bevel=2.6, floor=0.26)
    rc.circle_groove(0.0, -7.5, 2.44, core=1.1, bevel=2.6, floor=0.26)
    # 径向螺栓：12 外 + 12 内，均落在扇形中心
    for k in range(12):
        a = math.radians(15.0 + 30.0 * k)
        rc.bolt(2.23 * math.cos(a), -7.5 + 2.23 * math.sin(a), r=5.4)
        rc.bolt(1.84 * math.cos(a), -7.5 + 1.84 * math.sin(a), r=4.4)
    # 四角切角加固板
    for sx in (1.0, -1.0):
        for cy in (-9.60, -5.40):
            g = [(sx * x, cy + y) for x, y in ((-2.88, 0.0), (-2.56, 0.0), (-2.88, 0.32))]
            rc.plate(g, top=0.78, base=0.62, bevel=3.0)
            rc.groove(g, core=0.8, bevel=2.0, floor=0.30, amp=0.55)
            rc.bolt(sx * 2.70, cy + 0.10, r=4.0)
    # 中央横向桥盖（跨过 X=0，属于对接环机构，不是背脊分缝）
    rc.plate(Z1_BRIDGE, top=0.82, base=0.76, bevel=3.2)
    rc.groove(Z1_BRIDGE, core=1.1, bevel=2.4, floor=0.30, amp=0.65)
    for xx in (-2.30, -1.38, -0.46, 0.46, 1.38, 2.30):
        rc.bolt(xx, -7.5, r=4.8)

    # ============================ Z2 前背脊 ============================
    rc.plate(Z2_BASE, top=0.64, base=0.50, bevel=4.0)
    rc.groove(Z2_BASE, core=1.4, bevel=3.2, floor=0.26, amp=0.78)
    # 中央整条阶梯检修甲板：窄长条、完整跨过 X=0、阶梯端头
    rc.plate(Z2_DECK, top=0.77, base=0.64, bevel=2.8)
    rc.groove(Z2_DECK, core=1.1, bevel=2.4, floor=0.32, ao_floor=0.42, amp=0.66)
    for yy in (-3.44, -0.78):
        rc.groove_line([(-0.45, yy), (0.45, yy)], core=0.8, bevel=1.8, floor=0.40, ao_floor=0.50, amp=0.50)
    for xx in (-0.36, 0.36):
        for yy in (-3.92, -0.30):
            rc.bolt(xx, yy, r=3.2)
    # 45° 斜切引入 -> 04 外侧平直 -> 45° 阶梯转折接后缘
    for sx in (1.0, -1.0):
        s = [(sx * x, y) for x, y in Z2_SEAM]
        rc.groove_line(s, core=1.3, bevel=2.8, floor=0.26, ao_floor=0.35, amp=0.80)
        # 外缘低密紧固件
        for i in range(8):
            rc.bolt(sx * 2.36, -4.14 + i * 0.53, r=4.4)

    # ============================ Z3 散热格栅周边 ============================
    rc.plate(Z3_BASE, top=0.58, base=0.50, bevel=4.0)
    rc.groove(Z3_BASE, core=1.4, bevel=3.2, floor=0.26, amp=0.76)
    rc.plate(Z3_FRAME, top=0.74, base=0.58, bevel=3.2)
    rc.groove(Z3_FRAME, core=1.1, bevel=2.6, floor=0.30, amp=0.68)
    rc.recess(Z3_WELL, top=0.74, depth=0.26, bevel=3.4, ao_in=0.84)
    # 两侧 2 条平行导流凹槽
    for sx in (1.0, -1.0):
        for xx in (1.56, 1.84):
            rc.groove_line([(sx * xx, 1.10), (sx * xx, 4.12)],
                           core=1.2, bevel=2.4, floor=0.28, ao_floor=0.38, amp=0.60)
        rc.groove_line([(sx * x, y) for x, y in Z3_DIAG],
                       core=1.2, bevel=2.4, floor=0.28, ao_floor=0.38, amp=0.62)
        # 框角紧固件 + 外缘 3 颗
        for yy in (1.28, 2.16, 3.04):
            rc.bolt(sx * 1.30, yy, r=3.8)
        for yy in (1.60, 2.20, 2.80):
            rc.bolt(sx * 2.38, yy, r=4.2)

    # ============================ Z4 中后背脊 ============================
    rc.plate(Z4_BASE, top=0.56, base=0.50, bevel=4.0)
    rc.groove(Z4_BASE, core=1.4, bevel=3.2, floor=0.26, amp=0.78)
    # 甲板 A（约 60%），整板跨过 X=0，左右 45° Z 字边
    rc.plate(Z4_A, top=0.68, base=0.56, bevel=3.8)
    # 叠甲层：错位梯形，右缘 45° Z 字凹口让出 Logo 垫面，不是贴边复制
    rc.plate(Z4_A2, top=0.76, base=0.68, bevel=3.2)
    rc.groove(Z4_A2, core=1.1, bevel=2.6, floor=0.36, ao_floor=0.44, amp=0.66)
    # 甲板 B（约 40%），前后错落、略高
    rc.plate(Z4_B, top=0.74, base=0.56, bevel=3.8)
    rc.plate(Z4_B2, top=0.82, base=0.74, bevel=3.2)
    rc.groove(Z4_B2, core=1.1, bevel=2.6, floor=0.38, ao_floor=0.46, amp=0.66)
    # 各层 45° 斜向防热板缝，避开 Logo 垫面与 NO STEP
    rc.groove_line([(-1.24, 5.90), (1.02, 8.16)],
                   core=1.0, bevel=2.2, floor=0.36, ao_floor=0.45, amp=0.60)
    rc.groove_line([(-0.92, 9.62), (0.62, 11.16)],
                   core=1.0, bevel=2.2, floor=0.38, ao_floor=0.47, amp=0.60)
    # 两块甲板之间的错台（横缝但不是 X=0 中分）
    rc.groove_line([(-2.02, 9.07), (2.02, 9.07)],
                   core=1.4, bevel=3.0, floor=0.24, ao_floor=0.33, amp=0.75)
    # 两处 45° Z 字折边内嵌快拆检修口
    for hp, base_h, bx in ((Z4_HATCH_R, 0.76, 1.43), (Z4_HATCH_L, 0.74, -1.68)):
        rc.plate(hp, top=0.88, base=base_h, bevel=2.8)
        rc.groove(hp, core=0.9, bevel=2.2, floor=0.38, amp=0.60)
        rc.recess([(bx - 0.05, (hp[1][1] + hp[2][1]) * 0.5 - 0.05),
                   (bx + 0.05, (hp[1][1] + hp[2][1]) * 0.5 - 0.05),
                   (bx + 0.05, (hp[1][1] + hp[2][1]) * 0.5 + 0.05),
                   (bx - 0.05, (hp[1][1] + hp[2][1]) * 0.5 + 0.05)],
                  top=0.88, depth=0.12, bevel=2.0, ao_in=0.80)
        hx0, hy0 = hp[0]
        hx1, hy1 = hp[2]
        for yy in (hy0 + 0.10, hy1 - 0.10):
            rc.bolt(hx0 + 0.08, yy, r=3.2)
            rc.bolt(hx1 - 0.08, yy, r=3.2)
    # 甲板边缘低密紧固件（沿 Z 字折边）
    for sx in (1.0, -1.0):
        for yy in (5.05, 6.00, 6.95, 7.95, 8.55):
            rc.bolt(sx * 1.80, yy, r=3.8)
        for yy in (9.55, 10.40, 11.25):
            rc.bolt(sx * 1.92, yy, r=3.8)

    # ============================ Z5 尾管护翼 ============================
    for sx in (1.0, -1.0):
        wing = [(sx * x, y) for x, y in Z5_WING]
        rc.plate(wing, top=0.64, base=0.50, bevel=3.8)
        rc.groove(wing, core=1.3, bevel=3.0, floor=0.26, amp=0.76)
        # 斜向 45° 隔热板缝
        for a, b in (((1.18, 12.35), (3.30, 14.47)),
                     ((1.18, 14.25), (2.65, 15.72)),
                     ((2.35, 12.02), (3.30, 12.97))):
            rc.groove_line([(sx * a[0], a[1]), (sx * b[0], b[1])],
                           core=1.3, bevel=2.8, floor=0.26, ao_floor=0.35, amp=0.80)
        for yy in (12.35, 13.35, 14.35, 15.35):
            rc.bolt(sx * 3.24, yy, r=4.2)
        # 翼根压条
        rc.plate([(sx * 1.15, 12.10), (sx * 1.30, 12.10), (sx * 1.30, 16.36), (sx * 1.15, 16.36)],
                 top=0.70, base=0.64, bevel=2.4)
    # 中央三管槽沉床 + 侧轨（绕开管件，不画中轴分缝）
    rc.plate([(-1.02, 11.92), (1.02, 11.92), (1.02, 16.48), (-1.02, 16.48)],
             top=0.60, base=0.50, bevel=2.6)
    rc.recess(Z5_CHANNEL, top=0.60, depth=0.14, bevel=3.0, ao_in=0.88)
    for sx in (1.0, -1.0):
        rail = [(sx * x, y) for x, y in Z5_RAIL]
        rc.plate(rail, top=0.70, base=0.60, bevel=2.2)
        rc.groove(rail, core=0.8, bevel=2.0, floor=0.34, amp=0.56)
    for yy in (12.55, 13.55, 14.55, 15.55):
        rc.plate([(-0.94, yy - 0.025), (0.94, yy - 0.025), (0.94, yy + 0.025), (-0.94, yy + 0.025)],
                 top=0.55, base=0.46, bevel=1.6)

    # ============================ Z6 尾甲 ============================
    for sx in (1.0, -1.0):
        wing = [(sx * x, y) for x, y in Z6_WING]
        rc.plate(wing, top=0.64, base=0.50, bevel=3.8)
        rc.groove(wing, core=1.3, bevel=3.0, floor=0.26, amp=0.76)
        # 45° 斜隔热板缝
        for a, b in (((1.74, 18.20), (2.98, 19.44)), ((2.06, 16.96), (3.18, 18.08))):
            rc.groove_line([(sx * a[0], a[1]), (sx * b[0], b[1])],
                           core=1.2, bevel=2.6, floor=0.27, ao_floor=0.36, amp=0.74)
        # 尾端 2 组短散热百叶（左右共 4 组）
        for y0 in (17.66, 18.72):
            rc.recess([(sx * 1.86, y0), (sx * 2.94, y0), (sx * 2.94, y0 + 0.62), (sx * 1.86, y0 + 0.62)],
                      top=0.64, depth=0.07, bevel=2.2, ao_in=0.84)
            for i in range(6):
                yy = y0 + 0.07 + i * 0.096
                rc.groove_line([(sx * 1.92, yy), (sx * 2.88, yy)],
                               core=1.1, bevel=2.0, floor=0.30, ao_floor=0.38, amp=0.58)
        for yy in (17.10, 18.35, 19.55):
            rc.bolt(sx * 3.18, yy, r=4.2)
    # 中央尾甲：整板跨中轴
    rc.plate(Z6_DECK, top=0.68, base=0.50, bevel=3.6)
    rc.plate(Z6_DECK_IN, top=0.74, base=0.68, bevel=3.0)
    rc.groove(Z6_DECK_IN, core=1.0, bevel=2.4, floor=0.36, ao_floor=0.44, amp=0.62)
    for yy in (17.70, 19.20):
        rc.groove_line([(-1.28, yy), (1.28, yy)], core=0.9, bevel=2.0, floor=0.48, ao_floor=0.56, amp=0.46)

    return rc.images()


def build_col():
    cc = ColCanvas()

    # ---------------------------- Z1 ----------------------------
    cc.poly(Z1_BASE, CARBON, 56)
    cc.ring(0.0, -7.5, 1.70, 2.42, TITAN, 42)
    for k in range(12):
        spt = sector_plate(k)
        cc.poly(spt, TITAN_HI if k % 2 == 0 else TITAN, 44 if k % 2 == 0 else 54)
    cc.ring(0.0, -7.5, 1.585, 1.650, (168, 66, 20), 150)
    for sx in (1.0, -1.0):
        for cy in (-9.60, -5.40):
            g = [(sx * x, cy + y) for x, y in ((-2.88, 0.0), (-2.56, 0.0), (-2.88, 0.32))]
            cc.poly(g, TITAN_HI, 50)
    cc.poly(Z1_BRIDGE, TITAN, 62)

    # ---------------------------- Z2 ----------------------------
    cc.poly(Z2_BASE, CARBON, 58)
    # 只给缝线外侧的窄边条上色，避免无对应凹缝的大色块
    cc.poly([(2.06, -4.24), (2.42, -4.24), (2.42, 0.10), (2.06, 0.10)], TITAN, 30)
    cc.poly([(-2.42, -4.24), (-2.06, -4.24), (-2.06, 0.10), (-2.42, 0.10)], TITAN, 30)
    cc.poly(Z2_DECK, TITAN_HI, 54)

    # ---------------------------- Z3 ----------------------------
    cc.poly(Z3_BASE, CARBON, 56)
    cc.poly(Z3_FRAME, TITAN, 48)
    cc.poly(Z3_WELL, CARBON, 82)

    # ---------------------------- Z4 ----------------------------
    cc.poly(Z4_BASE, CARBON, 56)
    cc.poly(Z4_A, WARM, 62)
    cc.poly(Z4_A2, WARM_HI, 58)
    cc.poly(Z4_B, (58, 51, 46), 64)
    cc.poly(Z4_B2, (74, 66, 60), 58)
    cc.poly([(-1.84, 8.92), (1.94, 8.92), (1.94, 9.22), (-1.84, 9.22)], CARBON, 72)
    cc.poly(Z4_HATCH_R, TITAN, 60)
    cc.poly(Z4_HATCH_L, TITAN, 60)

    # ---------------------------- Z5 ----------------------------
    for sx in (1.0, -1.0):
        cc.poly([(sx * x, y) for x, y in Z5_WING], TITAN, 36)
        cc.poly([(sx * 1.18, 12.35), (sx * 3.30, 14.47), (sx * 3.30, 16.30), (sx * 1.18, 16.30)], CARBON_SOFT, 26)
        cc.poly([(sx * x, y) for x, y in Z5_RAIL], TITAN_HI, 48)
    cc.recess_color = None
    cc.poly([(-1.00, 11.96), (1.00, 11.96), (1.00, 16.44), (-1.00, 16.44)], CARBON, 86)

    # ---------------------------- Z6 ----------------------------
    for sx in (1.0, -1.0):
        cc.poly([(sx * x, y) for x, y in Z6_WING], TITAN, 38)
        for y0 in (17.66, 18.72):
            cc.poly([(sx * 1.86, y0), (sx * 2.94, y0), (sx * 2.94, y0 + 0.62), (sx * 1.86, y0 + 0.62)],
                    CARBON, 76)
    cc.poly(Z6_DECK, CARBON_SOFT, 58)
    cc.poly(Z6_DECK_IN, TITAN, 40)

    cc.heat_bands()
    return cc.image()


def load_font(names, size):
    for name in names:
        p = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_decal():
    dec = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(dec)
    WHITE = (222, 225, 230, 215)
    FAINT = (214, 217, 223, 150)
    YELLOW = (236, 186, 42, 225)

    f_big = load_font(["bahnschrift.ttf", "arialbd.ttf"], 56)
    f_lbl = load_font(["consolab.ttf", "arial.ttf"], 24)
    f_med = load_font(["consolab.ttf", "arial.ttf"], 17)
    f_sm = load_font(["consolab.ttf", "arial.ttf"], 14)
    f_xs = load_font(["consolab.ttf", "arial.ttf"], 12)
    f_hot = load_font(["consolab.ttf", "arialbd.ttf"], 15)

    def at(x, y):
        return xy_to_px(x, y)

    def slashes(x, y, count=5, step=12, length=18, width=4, color=WHITE):
        u, v = at(x, y)
        for i in range(count):
            uu = u + i * step
            d.line([(uu, v + length), (uu + length, v)], fill=color, width=width)

    def chevrons(x, y, count=3, step=18, size=9, color=WHITE):
        u, v = at(x, y)
        for i in range(count):
            uu = u + i * step
            d.line([(uu - size, v - size), (uu, v), (uu - size, v + size)],
                   fill=color, width=3, joint="curve")

    def hot_frame(x0, y0, x1, y1):
        u0, v0 = at(x0, y0)
        u1, v1 = at(x1, y1)
        xa, xb = sorted((u0, u1))
        ya, yb = sorted((v0, v1))
        d.rectangle([xa, ya, xb, yb], outline=YELLOW, width=3)
        # 角部开口，避免死板方框
        d.rectangle([xa - 1, ya - 1, xa + 10, ya + 3], fill=(0, 0, 0, 0))
        d.rectangle([xb - 10, yb - 3, xb + 1, yb + 1], fill=(0, 0, 0, 0))
        d.text((xa + 7, ya + 6), "HOT //", font=f_hot, fill=YELLOW)
        d.text((xa + 7, ya + 27), "EXHAUST", font=f_xs, fill=YELLOW)

    # ------------------- Z1：只保留清晰外圈微标 -------------------
    u, v = at(-2.66, -9.18)
    d.text((u, v), "DOCKING PORT", font=f_sm, fill=WHITE, anchor="lm")
    d.line([(u, v + 10), (u + 104, v + 10)], fill=FAINT, width=2)
    # 环外 4 处黄色 45° 对位刻度
    for a in (-45, -135, 45, 135):
        r0, r1 = 2.50, 2.72
        p0 = at(r0 * math.cos(math.radians(a)), -7.5 + r0 * math.sin(math.radians(a)))
        p1 = at(r1 * math.cos(math.radians(a)), -7.5 + r1 * math.sin(math.radians(a)))
        d.line([p0, p1], fill=YELLOW, width=3)

    # ------------------- Z2：无框 04 + 中央 SPINE-02 -------------------
    for sx in (1.0, -1.0):
        u, v = at(sx * 1.62, -2.55)
        d.text((u, v), "04", font=f_big, fill=WHITE, anchor="mm")
        slashes(sx * 2.30, -4.48, count=5, step=12, length=18, width=4)
    u, v = at(0.0, -2.02)
    d.text((u, v), "SPINE-02", font=f_lbl, fill=WHITE, anchor="lm")
    d.line([(u + 118, v - 10), (u + 152, v - 10), (u + 152, v + 10), (u + 118, v + 10)],
           fill=WHITE, width=2)
    chevrons(0.0, -3.32, count=3, step=19, size=9, color=WHITE)
    chevrons(0.0, -0.72, count=3, step=19, size=8, color=FAINT)

    # ------------------- Z3：两侧 AUX VENT -------------------
    for sx in (1.0, -1.0):
        u, v = at(sx * 2.16, 1.24)
        d.text((u, v), "AUX VENT", font=f_xs, fill=FAINT, anchor="lm")
        chevrons(sx * 2.16, 1.62, count=3, step=14, size=6, color=FAINT)

    # ------------------- Z4：右舷单侧 CORE-04 徽标 -------------------
    u, v = at(1.55, 7.80)
    # 浅灰白几何三角核能/重工徽标（仅 +X 侧，落在 A2 让出的 Logo 垫面）
    tri = [(u, v - 26), (u - 22, v + 15), (u + 22, v + 15)]
    d.polygon(tri, outline=WHITE, width=3)
    inner = [(u, v - 11), (u - 10, v + 6), (u + 10, v + 6)]
    d.polygon(inner, outline=WHITE, width=2)
    d.line([(u, v - 34), (u, v - 28)], fill=WHITE, width=3)
    d.line([(u - 29, v + 18), (u - 22, v + 15)], fill=WHITE, width=3)
    d.line([(u + 29, v + 18), (u + 22, v + 15)], fill=WHITE, width=3)
    u2, v2 = at(1.80, 7.80)
    d.text((u2, v2), "CORE-04", font=f_med, fill=WHITE, anchor="lm")
    # 左舷只有极简 NO STEP，不镜像 Logo
    u3, v3 = at(-1.24, 10.42)
    d.text((u3, v3), "NO STEP", font=f_sm, fill=FAINT, anchor="lm")

    # ------------------- Z5：歧管微标 -------------------
    for sx in (1.0, -1.0):
        u, v = at(sx * 2.62, 15.94)
        d.text((u, v), "C0-C2", font=f_xs, fill=FAINT, anchor="lm")

    # ------------------- Z6：HOT // EXHAUST 黄色微框 -------------------
    for sx in (1.0, -1.0):
        hot_frame(sx * 2.98, 16.94, sx * 2.44, 17.58)
    u, v = at(-1.34, 16.90)
    d.text((u, v), "TAIL DECK", font=f_xs, fill=FAINT, anchor="lm")

    return dec


def build_preview(relief_img, col_img, decal_img):
    size = (2048, 512)
    rel = np.asarray(relief_img.resize(size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    col = np.asarray(col_img.resize(size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    dec = np.asarray(decal_img.resize(size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    guide_path = os.path.join(TEX_DIR, "guide_top_spd.png")
    if os.path.exists(guide_path):
        guide = Image.open(guide_path).convert("RGB").resize(size, Image.Resampling.LANCZOS)
    else:
        guide = Image.new("RGB", size, (20, 22, 26))
        print("WARN guide_top_spd.png missing; preview uses flat backdrop")
    ga = np.asarray(guide, dtype=np.float32)

    hgt, ao, cur = rel[:, :, 0], rel[:, :, 1], rel[:, :, 2]
    base = np.full((size[1], size[0], 3), (54.0, 58.0, 66.0), dtype=np.float32)
    ca = col[:, :, 3:4]
    base = base * (1.0 - ca) + col[:, :, :3] * 255.0 * ca

    gy, gx = np.gradient(hgt)
    shade = np.clip(0.95 - 10.5 * (gx * 0.72 + gy * 0.62), 0.30, 1.45)
    base *= (0.52 + 0.48 * ao)[:, :, None]
    base *= np.clip(0.62 + 0.58 * shade, 0.35, 1.60)[:, :, None]
    base = np.clip(base * (0.82 + 0.34 * hgt[:, :, None]), 0, 255)

    curv = np.clip(cur * 1.30, 0, 1)[:, :, None]
    base = base * (1.0 - 0.60 * curv) + np.array((188.0, 196.0, 210.0))[None, None, :] * (0.60 * curv)

    da = dec[:, :, 3:4]
    base = base * (1.0 - da) + dec[:, :, :3] * 255.0 * da

    base = np.clip(base * 0.96 + ga * 0.22, 0, 255)
    out = Image.fromarray(base.astype(np.uint8), "RGB").filter(
        ImageFilter.UnsharpMask(radius=1.1, percent=95, threshold=2))

    dr = ImageDraw.Draw(out)
    f_title = load_font(["consolab.ttf", "arialbd.ttf"], 19)
    f_zone = load_font(["consolab.ttf", "arialbd.ttf"], 13)
    dr.rectangle([8, 8, 448, 34], fill=(8, 10, 13))
    dr.text((16, 11), "TOP_SPD v2 // 2.5D RELIEF + COL + DECAL", font=f_title,
            fill=(218, 224, 232))
    zones = ((244, "Z1 DOCK"), (582, "Z2 FRONT"), (862, "Z3 VENT"),
             (1198, "Z4 MID"), (1565, "Z5 MANIFOLD"), (1828, "Z6 TAIL"))
    for uu, name in zones:
        dr.text((uu, 498), name, font=f_zone, fill=(128, 158, 188), anchor="mb")
    dr.rectangle([8, 462, 238, 504], fill=(8, 10, 13))
    dr.text((14, 468), "GUIDE + MAPS ALIGN", font=f_zone, fill=(180, 190, 202))
    dr.text((14, 486), "PORT -X up / STBD +X down", font=f_zone, fill=(140, 150, 164))
    # 方向与单侧 Logo 定位标
    dr.rectangle([1732, 10, 2038, 32], fill=(8, 10, 13))
    dr.text((1740, 13), "BOTTOM = STBD +X // CORE-04", font=f_zone, fill=(206, 170, 120))
    return out


def main():
    t0 = time.time()
    relief_img = build_relief()
    col_img = build_col()
    decal_img = build_decal()
    preview_img = build_preview(relief_img, col_img, decal_img)

    paths = {
        "relief": os.path.join(TEX_DIR, "top_spd_relief.png"),
        "col": os.path.join(TEX_DIR, "top_spd_col.png"),
        "decal": os.path.join(TEX_DIR, "top_spd_decal.png"),
        "preview": os.path.join(TEX_DIR, "top_spd_preview.png"),
    }
    relief_img.save(paths["relief"], compress_level=6)
    col_img.save(paths["col"], compress_level=6)
    decal_img.save(paths["decal"], compress_level=6)
    preview_img.save(paths["preview"], compress_level=6)

    print("TOP_SPD_TEXTURES_OK")
    for key in ("relief", "col", "decal", "preview"):
        p = paths[key]
        print("%-8s %s  %.1f KB" % (key, p, os.path.getsize(p) / 1024.0))
    print("elapsed %.2f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
