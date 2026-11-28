# -*- coding: utf-8 -*-
"""tools/gen_tex_top_spd.py -- SPD 中轴背脊顶面 4K 2.5D 工程细节贴图生成器

仅使用 numpy + PIL，不调用 Blender。

输出（build/textures/）：
  1. top_spd_relief.png  (4096x1024 RGB, Non-Color)  R=Height  G=AO  B=Curvature
  2. top_spd_col.png     (4096x1024 RGBA, sRGB)      逐块冷钛灰/炭灰微色差 + 对接环橙环 + 尾部排热暗化
  3. top_spd_decal.png   (4096x1024 RGBA, sRGB)      白/警示黄工业丝印
  4. top_spd_preview.png (2048x512 RGB)              guide_top_spd 对齐自检预览

投影盒（与 modules/mat_ship_core.py 的 TOP_XY 着色器 1:1）：
  Y -11.5..22.0  -> u 0..W（前接对接环在左，尾部在右）
  X  -4.2..4.2   -> v H..0（+X 在上，-X 在下，中轴 X=0 在 H/2）
"""
import json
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
PX_Y = W / (Y_MAX - Y_MIN)
PX_X = H / (X_MAX - X_MIN)
PX_AVG = 0.5 * (PX_X + PX_Y)

# 设计区（严格按任务单，真实几何边界从 anchors 读取后再夹取）
Z1 = (-10.2, -4.8, -2.9, 2.9)
Z2 = (-4.6, 0.8, -2.55, 2.55)
Z3 = (0.8, 4.4, -2.55, 2.55)
Z4 = (4.4, 11.8, -2.4, 2.4)
Z5 = (11.8, 16.6, -3.4, 3.4)
Z6 = (16.6, 20.2, -3.4, 3.4)

TITAN = (76, 82, 92)
CARBON = (24, 26, 30)
ORANGE = (185, 76, 22)
HEAT = (16, 16, 18)


def xy_to_px(x, y, w=W, h=H):
    u = (y - (-11.5)) / (22.0 - (-11.5)) * w
    v = (1.0 - (x - (-4.2)) / (4.2 - (-4.2))) * h
    return u, v


def load_anchors():
    path = os.path.join(TEX_DIR, "ship_detail_anchors.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f).get("top_spd", {}).get("objects", {})
    except Exception as exc:
        print("WARN anchors unavailable:", exc)
        return {}


ANCHORS = load_anchors()


def anchor_box(name, fallback):
    ob = ANCHORS.get(name)
    if not ob:
        return fallback
    try:
        return (float(ob["y"][0]), float(ob["y"][1]), float(ob["x"][0]), float(ob["x"][1]))
    except Exception:
        return fallback


def rect_px(x0, y0, x1, y1):
    us, vs = [], []
    for xx in (x0, x1):
        for yy in (y0, y1):
            u, v = xy_to_px(xx, yy)
            us.append(u)
            vs.append(v)
    return min(us), min(vs), max(us), max(vs)


def load_font(names, size):
    for name in names:
        p = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def sdf_chamfer_box(xx, yy, cx, cy, hx, hy, ch):
    ax = np.abs(xx - cx)
    ay = np.abs(yy - cy)
    d_box = np.maximum(ax - hx, ay - hy)
    d_ch = ((ax - (hx - ch)) + (ay - (hy - ch)) - ch) * 0.70710678
    return np.maximum(d_box, d_ch)


def sdf_segment(xx, yy, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    l2 = max(1e-6, dx * dx + dy * dy)
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / l2, 0.0, 1.0)
    return np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy))


class ReliefCanvas:
    """精确 45 度梯形倒角高度/AO/曲率工程贴图画布。"""

    def __init__(self):
        self.height = np.full((H, W), 0.50, dtype=np.float32)
        self.ao = np.ones((H, W), dtype=np.float32)
        self.curv = np.zeros((H, W), dtype=np.float32)

    def _roi(self, u0, v0, u1, v1, pad):
        x0 = max(0, int(math.floor(min(u0, u1) - pad)))
        x1 = min(W, int(math.ceil(max(u0, u1) + pad)))
        y0 = max(0, int(math.floor(min(v0, v1) - pad)))
        y1 = min(H, int(math.ceil(max(v0, v1) + pad)))
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        return x0, x1, y0, y1, xx, yy

    def _apply_groove_field(self, x0, x1, y0, y1, sd, core, bevel, floor, ao_floor, curv_amp):
        d = np.abs(sd)
        subh = self.height[y0:y1, x0:x1]
        suba = self.ao[y0:y1, x0:x1]
        subc = self.curv[y0:y1, x0:x1]
        t = np.clip((d - core) / max(0.5, bevel), 0.0, 1.0)
        hprof = floor + (subh - floor) * t
        aprof = ao_floor + (suba - ao_floor) * t
        m = d <= (core + bevel)
        self.height[y0:y1, x0:x1] = np.where(m, np.minimum(subh, hprof), subh)
        self.ao[y0:y1, x0:x1] = np.where(m, np.minimum(suba, aprof), suba)
        edge = (np.exp(-((d - (core + bevel)) / 1.35) ** 2) * curv_amp
                + np.exp(-((d - core) / 1.0) ** 2) * curv_amp * 0.30)
        self.curv[y0:y1, x0:x1] = np.maximum(subc, edge)

    def add_plate(self, x0, y0, x1, y1, top_h, base_h=0.5, ch_m=0.10, bevel=4.0):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        u0, v0, u1, v1 = rect_px(x0, y0, x1, y1)
        cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        hx, hy = 0.5 * (u1 - u0), 0.5 * (v1 - v0)
        ch = min(ch_m * PX_AVG, hx * 0.45, hy * 0.45)
        bx0, bx1, by0, by1, xx, yy = self._roi(u0, v0, u1, v1, bevel + 6)
        sd = sdf_chamfer_box(xx, yy, cu, cv, hx, hy, ch)
        r = -sd
        inside = r >= 0.0
        t = np.clip(r / max(0.8, bevel), 0.0, 1.0)
        hprof = base_h + (top_h - base_h) * t
        subh = self.height[by0:by1, bx0:bx1]
        self.height[by0:by1, bx0:bx1] = np.where(inside, np.maximum(subh, hprof), subh)
        suba = self.ao[by0:by1, bx0:bx1]
        aprof = 0.80 + 0.20 * t
        self.ao[by0:by1, bx0:bx1] = np.where(inside, np.minimum(suba, aprof), suba)
        edge = 0.62 * np.exp(-((r - bevel) / 1.25) ** 2) + 0.34 * np.exp(-((r - 0.5) / 1.0) ** 2)
        edge = np.where(inside, edge, 0.0)
        subc = self.curv[by0:by1, bx0:bx1]
        self.curv[by0:by1, bx0:bx1] = np.maximum(subc, edge)

    def add_rect_groove(self, x0, y0, x1, y1, ch_m=0.10, core=1.8, bevel=4.0,
                        floor=0.20, ao_floor=0.30, curv_amp=0.80):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        u0, v0, u1, v1 = rect_px(x0, y0, x1, y1)
        cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        hx, hy = 0.5 * (u1 - u0), 0.5 * (v1 - v0)
        ch = min(ch_m * PX_AVG, hx * 0.45, hy * 0.45)
        bx0, bx1, by0, by1, xx, yy = self._roi(u0, v0, u1, v1, core + bevel + 6)
        sd = sdf_chamfer_box(xx, yy, cu, cv, hx, hy, ch)
        self._apply_groove_field(bx0, bx1, by0, by1, sd, core, bevel, floor, ao_floor, curv_amp)

    def add_groove_pts(self, pts, core=1.8, bevel=4.0, floor=0.20, ao_floor=0.30, curv_amp=0.80):
        if len(pts) < 2:
            return
        pxy = [xy_to_px(x, y) for x, y in pts]
        us = [p[0] for p in pxy]
        vs = [p[1] for p in pxy]
        bx0, bx1, by0, by1, xx, yy = self._roi(min(us), min(vs), max(us), max(vs), core + bevel + 6)
        d = np.full_like(xx, 1e6)
        for p0, p1 in zip(pxy[:-1], pxy[1:]):
            d = np.minimum(d, sdf_segment(xx, yy, p0[0], p0[1], p1[0], p1[1]))
        self._apply_groove_field(bx0, bx1, by0, by1, d, core, bevel, floor, ao_floor, curv_amp)

    def add_circle_groove(self, cx, cy, r, core=1.6, bevel=3.5, floor=0.22,
                          ao_floor=0.30, curv_amp=0.78):
        cu, cv = xy_to_px(cx, cy)
        rp = r * PX_AVG
        bx0, bx1, by0, by1, xx, yy = self._roi(cu - rp, cv - rp, cu + rp, cv + rp, core + bevel + 6)
        dm = np.hypot((xx - cu) / PX_X, (yy - cv) / PX_Y)
        sd = (dm - r) * PX_AVG
        self._apply_groove_field(bx0, bx1, by0, by1, sd, core, bevel, floor, ao_floor, curv_amp)

    def add_ring_plate(self, cx, cy, r_in, r_out, top_h, base_h=0.5, bevel=4.0):
        cu, cv = xy_to_px(cx, cy)
        ro = r_out * PX_AVG
        bx0, bx1, by0, by1, xx, yy = self._roi(cu - ro, cv - ro, cu + ro, cv + ro, bevel + 6)
        dm = np.hypot((xx - cu) / PX_X, (yy - cv) / PX_Y)
        rmid = 0.5 * (r_in + r_out)
        half = 0.5 * (r_out - r_in)
        sd = (np.abs(dm - rmid) - half) * PX_AVG
        r = -sd
        inside = r >= 0.0
        t = np.clip(r / max(0.8, bevel), 0.0, 1.0)
        hprof = base_h + (top_h - base_h) * t
        subh = self.height[by0:by1, bx0:bx1]
        self.height[by0:by1, bx0:bx1] = np.where(inside, np.maximum(subh, hprof), subh)
        suba = self.ao[by0:by1, bx0:bx1]
        self.ao[by0:by1, bx0:bx1] = np.where(inside, np.minimum(suba, 0.80 + 0.20 * t), suba)
        edge = 0.62 * np.exp(-((r - bevel) / 1.25) ** 2) + 0.30 * np.exp(-((r - 0.5) / 1.0) ** 2)
        subc = self.curv[by0:by1, bx0:bx1]
        self.curv[by0:by1, bx0:bx1] = np.maximum(subc, np.where(inside, edge, 0.0))

    def add_recess_rect(self, x0, y0, x1, y1, base_h, depth, ch_m=0.08, bevel=3.5, ao_bottom=0.42):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        u0, v0, u1, v1 = rect_px(x0, y0, x1, y1)
        cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        hx, hy = 0.5 * (u1 - u0), 0.5 * (v1 - v0)
        ch = min(ch_m * PX_AVG, hx * 0.45, hy * 0.45)
        bx0, bx1, by0, by1, xx, yy = self._roi(u0, v0, u1, v1, bevel + 6)
        sd = sdf_chamfer_box(xx, yy, cu, cv, hx, hy, ch)
        r = -sd
        inside = r >= 0.0
        t = np.clip(r / max(0.8, bevel), 0.0, 1.0)
        hprof = base_h - depth * t
        subh = self.height[by0:by1, bx0:bx1]
        self.height[by0:by1, bx0:bx1] = np.where(inside, np.minimum(subh, hprof), subh)
        suba = self.ao[by0:by1, bx0:bx1]
        aprof = 0.86 - (0.86 - ao_bottom) * t
        self.ao[by0:by1, bx0:bx1] = np.where(inside, np.minimum(suba, aprof), suba)
        edge = 0.58 * np.exp(-((r - 0.5) / 1.0) ** 2) + 0.48 * np.exp(-((r - bevel) / 1.3) ** 2)
        subc = self.curv[by0:by1, bx0:bx1]
        self.curv[by0:by1, bx0:bx1] = np.maximum(subc, np.where(inside, edge, 0.0))

    def add_bolt(self, cx, cy, r=7.0):
        cu, cv = xy_to_px(cx, cy)
        bx0, bx1, by0, by1, xx, yy = self._roi(cu - r * 1.6, cv - r * 1.6,
                                                cu + r * 1.6, cv + r * 1.6, 6)
        dx, dy = xx - cu, yy - cv
        d = np.hypot(dx, dy)
        h0 = float(self.height[min(H - 1, max(0, int(round(cv)))), min(W - 1, max(0, int(round(cu))))])
        head_h = min(0.88, max(0.58, h0 + 0.03))
        floor_h = 0.29
        hprof = np.select(
            [d <= 0.55 * r, d <= 0.78 * r, d <= 1.02 * r, d <= 1.27 * r],
            [head_h,
             head_h + (floor_h - head_h) * np.clip((d - 0.55 * r) / (0.23 * r), 0, 1),
             floor_h,
             floor_h + (h0 - floor_h) * np.clip((d - 1.02 * r) / (0.25 * r), 0, 1)],
            default=h0,
        )
        aprof = np.select(
            [d <= 0.55 * r, d <= 0.78 * r, d <= 1.02 * r, d <= 1.27 * r],
            [0.96, 0.44, 0.33, 0.72],
            default=1.0,
        )
        m = d <= 1.30 * r
        subh = self.height[by0:by1, bx0:bx1]
        suba = self.ao[by0:by1, bx0:bx1]
        self.height[by0:by1, bx0:bx1] = np.where(m, hprof, subh)
        self.ao[by0:by1, bx0:bx1] = np.where(m, aprof, suba)
        # 一字/十字拧槽
        slot = (d <= 0.58 * r) & ((np.abs(dx) <= 0.85) | (np.abs(dy) <= 0.85))
        subh = self.height[by0:by1, bx0:bx1]
        suba = self.ao[by0:by1, bx0:bx1]
        subh = np.where(slot, 0.18, subh)
        suba = np.where(slot, 0.18, suba)
        # 头顶外棱与沉孔唇口冷钢曲率
        edge = (0.70 * np.exp(-((d - 0.57 * r) / 1.25) ** 2)
                + 0.55 * np.exp(-((d - 1.04 * r) / 1.30) ** 2))
        subc = self.curv[by0:by1, bx0:bx1]
        self.curv[by0:by1, bx0:bx1] = np.maximum(subc, np.where(m, edge, 0.0))

    def add_rib(self, x0, y0, x1, y1, top_h, base_h=0.5, bevel=2.8):
        self.add_plate(x0, y0, x1, y1, top_h=top_h, base_h=base_h, ch_m=0.02, bevel=bevel)

    def images(self):
        h8 = np.clip(self.height * 255.0, 0, 255).astype(np.uint8)
        a8 = np.clip(self.ao * 255.0, 0, 255).astype(np.uint8)
        c8 = np.clip(self.curv * 255.0, 0, 255).astype(np.uint8)
        h_img = Image.fromarray(h8, "L").filter(ImageFilter.GaussianBlur(radius=0.55))
        a_img = Image.fromarray(a8, "L").filter(ImageFilter.GaussianBlur(radius=0.70))
        c_img = Image.fromarray(c8, "L").filter(ImageFilter.GaussianBlur(radius=0.40))
        return Image.merge("RGB", (h_img, a_img, c_img))


class ColCanvas:
    """RGBA 逐块微色差 / 橙色机械环 / 高温暗化带。"""

    def __init__(self):
        self.rgba = np.zeros((H, W, 4), dtype=np.float32)

    def rect(self, x0, y0, x1, y1, rgb, alpha):
        u0, v0, u1, v1 = rect_px(x0, y0, x1, y1)
        x0i, x1i = max(0, int(round(u0))), min(W, int(round(u1)))
        y0i, y1i = max(0, int(round(v0))), min(H, int(round(v1)))
        if x1i <= x0i or y1i <= y0i:
            return
        self.rgba[y0i:y1i, x0i:x1i, 0] = float(rgb[0])
        self.rgba[y0i:y1i, x0i:x1i, 1] = float(rgb[1])
        self.rgba[y0i:y1i, x0i:x1i, 2] = float(rgb[2])
        self.rgba[y0i:y1i, x0i:x1i, 3] = float(alpha)

    def rect_sym(self, x0, y0, x1, y1, rgb, alpha):
        self.rect(x0, y0, x1, y1, rgb, alpha)
        self.rect(-x1, y0, -x0, y1, rgb, alpha)

    def ring(self, cx, cy, r_in, r_out, rgb, alpha):
        cu, cv = xy_to_px(cx, cy)
        ro = r_out * PX_AVG
        bx0, bx1, by0, by1, xx, yy = ReliefCanvas._roi(self, cu - ro, cv - ro, cu + ro, cv + ro, 4)
        dm = np.hypot((xx - cu) / PX_X, (yy - cv) / PX_Y)
        m = (dm >= r_in) & (dm <= r_out)
        self.rgba[by0:by1, bx0:bx1, 0] = np.where(m, rgb[0], self.rgba[by0:by1, bx0:bx1, 0])
        self.rgba[by0:by1, bx0:bx1, 1] = np.where(m, rgb[1], self.rgba[by0:by1, bx0:bx1, 1])
        self.rgba[by0:by1, bx0:bx1, 2] = np.where(m, rgb[2], self.rgba[by0:by1, bx0:bx1, 2])
        self.rgba[by0:by1, bx0:bx1, 3] = np.where(m, alpha, self.rgba[by0:by1, bx0:bx1, 3])

    def heat_bands(self):
        yw = Y_MIN + (np.arange(W, dtype=np.float32) + 0.5) / W * (Y_MAX - Y_MIN)
        xw = X_MAX - (np.arange(H, dtype=np.float32) + 0.5) / H * (X_MAX - X_MIN)
        xe = xw[:, None]
        ye = yw[None, :]
        # 中段散热格栅周边
        gr = np.sqrt((xe / 1.75) ** 2 + ((ye - 2.18) / 2.05) ** 2)
        grill = np.clip((1.35 - gr) / 0.72, 0.0, 1.0)
        grill *= np.clip((ye - 0.65) / 0.30, 0.0, 1.0) * np.clip((4.55 - ye) / 0.30, 0.0, 1.0)
        # 后段三管歧管 + 尾部平台
        ty = np.clip((ye - 10.7) / 1.25, 0.0, 1.0) * np.clip((21.2 - ye) / 1.15, 0.0, 1.0)
        tx = np.clip((3.55 - np.abs(xe)) / 0.55, 0.0, 1.0)
        manifold = np.exp(-(xe / 1.45) ** 2) * np.clip((ye - 11.4) / 0.5, 0, 1) * np.clip((16.9 - ye) / 0.6, 0, 1)
        tail = ty * tx * (0.72 + 0.28 * manifold)
        ripple = 0.88 + 0.12 * (0.5 + 0.5 * np.sin(ye * 1.7 + np.sin(xe * 2.1)))
        strength = np.clip(0.62 * grill + 1.0 * tail, 0.0, 1.0) * ripple
        alpha = 70.0 + 40.0 * strength
        m = strength > 0.015
        alpha = np.where(m, alpha, 0.0)
        self.rgba[:, :, 0] = np.where(m, float(HEAT[0]), self.rgba[:, :, 0])
        self.rgba[:, :, 1] = np.where(m, float(HEAT[1]), self.rgba[:, :, 1])
        self.rgba[:, :, 2] = np.where(m, float(HEAT[2]), self.rgba[:, :, 2])
        self.rgba[:, :, 3] = np.maximum(self.rgba[:, :, 3], alpha)

    def image(self):
        return Image.fromarray(np.clip(self.rgba, 0, 255).astype(np.uint8), "RGBA")


def build_relief():
    rc = ReliefCanvas()

    # ============================ Z1 对接环 ============================
    rc.add_plate(-2.90, -10.12, 2.90, -4.86, top_h=0.66, ch_m=0.20, bevel=4.5)
    rc.add_rect_groove(-2.90, -10.12, 2.90, -4.86, ch_m=0.20, core=1.8, bevel=4.0, floor=0.20)
    rc.add_ring_plate(0.0, -7.5, 1.62, 2.44, top_h=0.74, base_h=0.66, bevel=4.0)
    rc.add_circle_groove(0.0, -7.5, 1.60, core=1.5, bevel=3.4, floor=0.22)
    rc.add_circle_groove(0.0, -7.5, 2.46, core=1.5, bevel=3.4, floor=0.22)
    # 12 等分扇形压板分缝
    for k in range(12):
        a = math.radians(15.0 + 30.0 * k)
        p0 = (1.64 * math.cos(a), -7.5 + 1.64 * math.sin(a))
        p1 = (2.42 * math.cos(a), -7.5 + 2.42 * math.sin(a))
        rc.add_groove_pts([p0, p1], core=1.35, bevel=3.0, floor=0.22, ao_floor=0.31, curv_amp=0.72)
    # 外圈径向螺栓孔阵 + 内圈
    for k in range(24):
        a = math.radians(15.0 + 15.0 * k)
        rc.add_bolt(2.22 * math.cos(a), -7.5 + 2.22 * math.sin(a), r=6.6)
    for k in range(12):
        a = math.radians(15.0 + 30.0 * k)
        rc.add_bolt(1.82 * math.cos(a), -7.5 + 1.82 * math.sin(a), r=5.2)
    # 环座四角切角加强板 + 斜向加强筋
    for sx in (1.0, -1.0):
        for cy in (-9.73, -5.27):
            rc.add_plate(sx * 2.28, cy - 0.28, sx * 2.82, cy + 0.28,
                         top_h=0.80, base_h=0.66, ch_m=0.10, bevel=3.6)
            rc.add_rect_groove(sx * 2.28, cy - 0.28, sx * 2.82, cy + 0.28,
                               ch_m=0.10, core=1.5, bevel=3.2, floor=0.24)
            rc.add_bolt(sx * 2.55, cy - 0.12, r=5.2)
            rc.add_bolt(sx * 2.55, cy + 0.12, r=5.2)
            # 环外缘 45 度点 -> 四角切角板
            a = math.atan2(cy - (-7.5), sx * 2.2)
            rc.add_groove_pts([(2.46 * math.cos(a), -7.5 + 2.46 * math.sin(a)),
                               (sx * 2.52, -7.5 + (cy - (-7.5)) * 0.58)],
                              core=2.2, bevel=4.0, floor=0.23)
    # 中央横向桥盖
    rc.add_plate(-2.80, -7.84, 2.80, -7.16, top_h=0.80, base_h=0.74, ch_m=0.08, bevel=3.4)
    rc.add_rect_groove(-2.80, -7.84, 2.80, -7.16, ch_m=0.08, core=1.6, bevel=3.2, floor=0.22)
    rc.add_rect_groove(-2.68, -7.77, 2.68, -7.23, ch_m=0.05, core=1.0, bevel=2.2, floor=0.34, curv_amp=0.55)
    for xx in (-2.42, -1.46, -0.50, 0.50, 1.46, 2.42):
        rc.add_bolt(xx, -7.5, r=6.0)
    for sx in (1.0, -1.0):
        rc.add_plate(sx * 2.55, -7.92, sx * 2.80, -7.08,
                     top_h=0.82, base_h=0.80, ch_m=0.04, bevel=2.8)
    # 对接环外框角部螺栓
    for sx in (1.0, -1.0):
        for yy in (-9.62, -8.35, -6.65, -5.38):
            rc.add_bolt(sx * 2.72, yy, r=5.4)

    # ============================ Z2 前背脊平甲板 ============================
    rc.add_plate(-2.44, -4.57, 2.44, 0.77, top_h=0.68, ch_m=0.18, bevel=4.2)
    rc.add_rect_groove(-2.44, -4.57, 2.44, 0.77, ch_m=0.18, core=1.8, bevel=4.0, floor=0.20)
    rc.add_plate(-2.17, -4.30, 2.17, 0.50, top_h=0.76, base_h=0.68, ch_m=0.15, bevel=4.0)
    rc.add_rect_groove(-2.17, -4.30, 2.17, 0.50, ch_m=0.15, core=1.8, bevel=4.0, floor=0.21)
    # 中央内凹维护槽
    rc.add_recess_rect(-0.31, -3.96, 0.31, 0.11, base_h=0.76, depth=0.33,
                       ch_m=0.06, bevel=4.0, ao_bottom=0.44)
    rc.add_rect_groove(-0.31, -3.96, 0.31, 0.11, ch_m=0.06, core=1.2, bevel=2.8, floor=0.28)
    # 纵向双道加强筋 + 顶面机加工槽
    for sx in (1.0, -1.0):
        rc.add_rib(sx * 0.77, -4.22, sx * 0.88, 0.36, top_h=0.85, base_h=0.76, bevel=2.8)
        rc.add_groove_pts([(sx * 0.825, -4.15), (sx * 0.825, 0.28)],
                          core=1.0, bevel=2.0, floor=0.34, ao_floor=0.46, curv_amp=0.60)
    # 两道横向分缝（避开中央槽）
    for yy in (-2.06, 0.16):
        for sx in (1.0, -1.0):
            rc.add_groove_pts([(sx * 0.38, yy), (sx * 2.14, yy)],
                              core=1.6, bevel=3.2, floor=0.24, ao_floor=0.32)
    # 两侧嵌入式快拆检修盖
    for sx in (1.0, -1.0):
        rc.add_plate(sx * 1.10, -3.56, sx * 1.98, -2.30,
                     top_h=0.79, base_h=0.76, ch_m=0.11, bevel=3.6)
        rc.add_rect_groove(sx * 1.10, -3.56, sx * 1.98, -2.30,
                           ch_m=0.11, core=2.2, bevel=4.0, floor=0.20, curv_amp=0.85)
        rc.add_recess_rect(sx * 1.43, -3.02, sx * 1.65, -2.88,
                           base_h=0.79, depth=0.16, ch_m=0.04, bevel=2.2, ao_bottom=0.46)
        for yy in (-3.42, -2.93, -2.44):
            rc.add_bolt(sx * 1.20, yy, r=4.8)
            rc.add_bolt(sx * 1.88, yy, r=4.8)
    # 外缘铆钉排
    for sx in (1.0, -1.0):
        for i in range(14):
            rc.add_bolt(sx * 2.33, -4.18 + i * 0.325, r=5.2)
    # 端部小压板
    for sx in (1.0, -1.0):
        rc.add_plate(sx * 1.68, -4.52, sx * 2.12, -4.36,
                     top_h=0.79, base_h=0.68, ch_m=0.03, bevel=2.4)
        rc.add_plate(sx * 1.68, 0.56, sx * 2.12, 0.72,
                     top_h=0.79, base_h=0.68, ch_m=0.03, bevel=2.4)

    # ============================ Z3 散热格栅周边 ============================
    rc.add_plate(-2.38, 0.92, 2.38, 4.32, top_h=0.66, ch_m=0.18, bevel=4.2)
    rc.add_rect_groove(-2.38, 0.92, 2.38, 4.32, ch_m=0.18, core=1.8, bevel=4.0, floor=0.20)
    rc.add_plate(-1.31, 1.02, 1.31, 3.28, top_h=0.75, base_h=0.66, ch_m=0.14, bevel=4.0)
    rc.add_rect_groove(-1.31, 1.02, 1.31, 3.28, ch_m=0.14, core=1.8, bevel=4.0, floor=0.21)
    rc.add_recess_rect(-1.13, 1.14, 1.13, 3.16, base_h=0.75, depth=0.27,
                       ch_m=0.08, bevel=3.6, ao_bottom=0.42)
    rc.add_rect_groove(-1.13, 1.14, 1.13, 3.16, ch_m=0.08, core=1.2, bevel=2.6, floor=0.28)
    # 左右纵向导流凹槽
    for sx in (1.0, -1.0):
        for xx in (1.53, 1.75, 1.97):
            rc.add_groove_pts([(sx * xx, 1.08), (sx * xx, 3.98)],
                              core=1.7, bevel=3.0, floor=0.28, ao_floor=0.38, curv_amp=0.62)
    # 小型辅助散热微缝
    for sx in (1.0, -1.0):
        for yy in (1.44, 1.94, 2.44, 2.94):
            rc.add_groove_pts([(sx * 2.10, yy), (sx * 2.34, yy)],
                              core=1.0, bevel=1.9, floor=0.32, ao_floor=0.42, curv_amp=0.50)
    # 格栅压框螺栓排
    for sx in (1.0, -1.0):
        for i in range(7):
            rc.add_bolt(sx * 1.22, 1.24 + i * 0.29, r=4.8)
    for yy in (1.07, 3.23):
        for i in range(6):
            rc.add_bolt(-0.85 + i * 0.34, yy, r=4.8)
    # 外缘螺栓
    for sx in (1.0, -1.0):
        for i in range(8):
            rc.add_bolt(sx * 2.30, 1.18 + i * 0.41, r=5.0)
    # 前后横向端压板
    for yy in (0.94, 4.28):
        rc.add_plate(-2.35, yy - 0.05, 2.35, yy + 0.05,
                     top_h=0.74, base_h=0.66, ch_m=0.03, bevel=2.6)
        rc.add_groove_pts([(-2.32, yy - 0.07), (2.32, yy - 0.07)],
                          core=1.1, bevel=2.2, floor=0.28, ao_floor=0.40)
        rc.add_groove_pts([(-2.32, yy + 0.07), (2.32, yy + 0.07)],
                          core=1.1, bevel=2.2, floor=0.28, ao_floor=0.40)

    # ============================ Z4 中后背脊隆起甲板 ============================
    rc.add_plate(-2.30, 4.52, 2.30, 11.70, top_h=0.67, ch_m=0.16, bevel=4.2)
    rc.add_rect_groove(-2.30, 4.52, 2.30, 11.70, ch_m=0.16, core=1.8, bevel=4.0, floor=0.20)
    # 中央脊线 + 两侧分缝
    rc.add_plate(-0.27, 4.63, 0.27, 11.58, top_h=0.81, base_h=0.67, ch_m=0.05, bevel=3.4)
    rc.add_rect_groove(-0.27, 4.63, 0.27, 11.58, ch_m=0.05, core=1.4, bevel=3.0, floor=0.24)
    for sx in (1.0, -1.0):
        rc.add_groove_pts([(sx * 0.31, 4.65), (sx * 0.31, 11.56)],
                          core=1.3, bevel=2.8, floor=0.24, ao_floor=0.32, curv_amp=0.80)
    rc.add_groove_pts([(0.0, 4.74), (0.0, 11.48)],
                      core=1.0, bevel=2.0, floor=0.40, ao_floor=0.50, curv_amp=0.55)
    # 两侧 4 段长条叠甲护板 + 3 道横向热膨胀缝
    segments = ((4.64, 6.04, 0.720), (6.20, 7.82, 0.744),
                (7.98, 9.60, 0.722), (9.78, 11.56, 0.748))
    for idx, (ya, yb, th) in enumerate(segments):
        for sx in (1.0, -1.0):
            rc.add_plate(sx * 0.40, ya, sx * 2.10, yb, top_h=th, base_h=0.67,
                         ch_m=0.10, bevel=3.6)
            rc.add_rect_groove(sx * 0.40, ya, sx * 2.10, yb, ch_m=0.10,
                               core=1.6, bevel=3.4, floor=0.22)
    for yc in (6.12, 7.90, 9.69):
        for sx in (1.0, -1.0):
            for dy in (-0.055, 0.055):
                rc.add_groove_pts([(sx * 0.30, yc + dy), (sx * 2.14, yc + dy)],
                                  core=1.15, bevel=2.4, floor=0.20, ao_floor=0.29, curv_amp=0.86)
    # 左右斜肩细长维护口盖
    for sx in (1.0, -1.0):
        rc.add_plate(sx * 1.62, 6.45, sx * 2.06, 7.55,
                     top_h=0.78, base_h=0.744, ch_m=0.09, bevel=3.2)
        rc.add_rect_groove(sx * 1.62, 6.45, sx * 2.06, 7.55,
                           ch_m=0.09, core=1.9, bevel=3.6, floor=0.22)
        rc.add_recess_rect(sx * 1.79, 6.93, sx * 1.89, 7.07,
                           base_h=0.78, depth=0.15, ch_m=0.03, bevel=2.0, ao_bottom=0.48)
        for i in range(5):
            rc.add_bolt(sx * 1.84, 6.54 + i * 0.225, r=4.6)
    # 外缘小加强肘板
    for sx in (1.0, -1.0):
        for yy in (5.18, 8.38, 10.86):
            rc.add_plate(sx * 2.08, yy - 0.24, sx * 2.26, yy + 0.24,
                         top_h=0.76, base_h=0.67, ch_m=0.05, bevel=2.8)
            rc.add_bolt(sx * 2.18, yy, r=4.8)
    # 外缘螺栓排
    for sx in (1.0, -1.0):
        for i in range(14):
            rc.add_bolt(sx * 2.24, 4.78 + i * 0.48, r=5.0)

    # ============================ Z5 尾管槽 / 左右护翼 ============================
    for sx in (1.0, -1.0):
        rc.add_plate(sx * 1.12, 11.95, sx * 3.32, 16.50,
                     top_h=0.66, ch_m=0.18, bevel=4.2)
        rc.add_rect_groove(sx * 1.12, 11.95, sx * 3.32, 16.50,
                           ch_m=0.18, core=1.8, bevel=4.0, floor=0.20)
    # 中央三管区沉床框
    rc.add_plate(-1.06, 11.82, 1.06, 16.48, top_h=0.72, base_h=0.66, ch_m=0.12, bevel=3.8)
    rc.add_rect_groove(-1.06, 11.82, 1.06, 16.48, ch_m=0.12, core=1.7, bevel=3.6, floor=0.21)
    rc.add_recess_rect(-0.96, 11.94, 0.96, 16.36, base_h=0.72, depth=0.20,
                       ch_m=0.08, bevel=3.5, ao_bottom=0.42)
    rc.add_rect_groove(-0.96, 11.94, 0.96, 16.36, ch_m=0.08, core=1.3, bevel=2.8, floor=0.26)
    # 高温隔热瓦（3 列 x 4 行，严格镜像）
    xcols = ((1.30, 1.70), (1.74, 2.14), (2.18, 2.58))
    yrows = ((12.14, 13.08), (13.13, 14.07), (14.12, 15.06), (15.11, 16.05))
    for sx in (1.0, -1.0):
        for r, (ya, yb) in enumerate(yrows):
            for c, (xa, xb) in enumerate(xcols):
                th = 0.700 if (r + c) % 2 == 0 else 0.715
                rc.add_plate(sx * xa, ya, sx * xb, yb, top_h=th, base_h=0.66,
                             ch_m=0.015, bevel=2.5)
        for yb in (13.105, 14.105, 15.105):
            rc.add_groove_pts([(sx * 1.29, yb), (sx * 2.59, yb)],
                              core=1.0, bevel=2.0, floor=0.25, ao_floor=0.34)
        for xb in (1.72, 2.16):
            rc.add_groove_pts([(sx * xb, 12.13), (sx * xb, 16.06)],
                              core=1.0, bevel=2.0, floor=0.25, ao_floor=0.34)
        for yy in (12.75, 14.35, 15.75):
            rc.add_bolt(sx * 2.00, yy, r=4.8)
    # 外侧百叶微凹槽两道
    for sx in (1.0, -1.0):
        for i in range(10):
            yy = 12.42 + i * 0.22
            rc.add_groove_pts([(sx * 2.70, yy), (sx * 3.22, yy)],
                              core=1.25, bevel=2.1, floor=0.25, ao_floor=0.35, curv_amp=0.55)
        rc.add_rect_groove(sx * 2.66, 12.32, sx * 3.26, 14.62, ch_m=0.05,
                           core=1.2, bevel=2.4, floor=0.30)
        for i in range(6):
            yy = 15.12 + i * 0.19
            rc.add_groove_pts([(sx * 2.70, yy), (sx * 3.22, yy)],
                              core=1.15, bevel=2.0, floor=0.26, ao_floor=0.36)
        rc.add_rect_groove(sx * 2.66, 15.03, sx * 3.26, 16.28, ch_m=0.05,
                           core=1.2, bevel=2.4, floor=0.30)
        # 外缘护轨 + 螺栓
        rc.add_plate(sx * 3.26, 11.98, sx * 3.34, 16.48,
                     top_h=0.73, base_h=0.66, ch_m=0.02, bevel=2.2)
        for i in range(9):
            rc.add_bolt(sx * 3.17, 12.20 + i * 0.52, r=4.8)

    # ============================ Z6 尾部平台 ============================
    for sx in (1.0, -1.0):
        rc.add_plate(sx * 1.72, 16.70, sx * 3.24, 20.12,
                     top_h=0.66, ch_m=0.18, bevel=4.2)
        rc.add_rect_groove(sx * 1.72, 16.70, sx * 3.24, 20.12,
                           ch_m=0.18, core=1.8, bevel=4.0, floor=0.20)
    rc.add_plate(-1.68, 16.72, 1.68, 20.12, top_h=0.73, base_h=0.66, ch_m=0.12, bevel=3.8)
    rc.add_rect_groove(-1.68, 16.72, 1.68, 20.12, ch_m=0.12, core=1.7, bevel=3.6, floor=0.21)
    rc.add_recess_rect(-1.55, 16.86, 1.55, 19.98, base_h=0.73, depth=0.19,
                       ch_m=0.08, bevel=3.4, ao_bottom=0.44)
    rc.add_rect_groove(-1.55, 16.86, 1.55, 19.98, ch_m=0.08, core=1.2, bevel=2.8, floor=0.27)
    # 尾部隔热瓦
    tcols = ((1.86, 2.22), (2.27, 2.63))
    trows = ((16.98, 17.82), (17.87, 18.71), (18.76, 19.60))
    for sx in (1.0, -1.0):
        for r, (ya, yb) in enumerate(trows):
            for c, (xa, xb) in enumerate(tcols):
                th = 0.700 if (r + c) % 2 == 0 else 0.718
                rc.add_plate(sx * xa, ya, sx * xb, yb, top_h=th, base_h=0.66,
                             ch_m=0.015, bevel=2.5)
        for yb in (17.845, 18.735, 19.625):
            rc.add_groove_pts([(sx * 1.85, yb), (sx * 2.64, yb)],
                              core=1.0, bevel=2.0, floor=0.25, ao_floor=0.34)
        rc.add_groove_pts([(sx * 2.245, 16.97), (sx * 2.245, 19.62)],
                          core=1.0, bevel=2.0, floor=0.25, ao_floor=0.34)
        # 外侧排热百叶 / HOT 标牌留白 / 护轨
        for i in range(6):
            yy = 17.00 + i * 0.18
            rc.add_groove_pts([(sx * 2.74, yy), (sx * 3.18, yy)],
                              core=1.15, bevel=2.0, floor=0.26, ao_floor=0.36)
        rc.add_rect_groove(sx * 2.70, 16.94, sx * 3.22, 18.16, ch_m=0.04,
                           core=1.2, bevel=2.3, floor=0.30)
        rc.add_plate(sx * 3.18, 16.74, sx * 3.28, 20.08,
                     top_h=0.72, base_h=0.66, ch_m=0.02, bevel=2.2)
        for yy in (17.20, 18.10, 19.00, 19.80):
            rc.add_bolt(sx * 3.13, yy, r=4.6)
        # 尾端压板
        rc.add_plate(sx * 1.76, 20.02, sx * 3.22, 20.12,
                     top_h=0.76, base_h=0.66, ch_m=0.03, bevel=2.4)
    # Z5/Z6 分段横缝
    for sx in (1.0, -1.0):
        rc.add_groove_pts([(sx * 1.02, 16.58), (sx * 3.26, 16.58)],
                          core=1.7, bevel=3.4, floor=0.21, ao_floor=0.30, curv_amp=0.82)
    rc.add_groove_pts([(-1.02, 16.58), (1.02, 16.58)],
                      core=1.5, bevel=3.0, floor=0.25, ao_floor=0.34)

    return rc.images()


def build_col():
    cc = ColCanvas()

    # Z1 对接环平台
    cc.rect(-2.90, -10.12, 2.90, -4.86, CARBON, 52)
    cc.ring(0.0, -7.5, 1.62, 2.44, TITAN, 40)
    cc.rect(-2.80, -7.84, 2.80, -7.16, TITAN, 46)
    for sx in (1.0, -1.0):
        for cy in (-9.73, -5.27):
            cc.rect(sx * 2.28, cy - 0.28, sx * 2.82, cy + 0.28, TITAN, 38)
    # 工业橙机械警示环（A=150）
    cc.ring(0.0, -7.5, 1.585, 1.675, ORANGE, 150)
    for k in range(24):
        a = math.radians(15.0 + 15.0 * k)
        if k % 2 == 0:
            cc.ring(2.52 * math.cos(a), -7.5 + 2.52 * math.sin(a), 0.0, 0.075, ORANGE, 150)

    # Z2 前背脊
    cc.rect(-2.44, -4.57, 2.44, 0.77, CARBON, 54)
    cc.rect(-2.17, -4.30, 2.17, 0.50, TITAN, 38)
    cc.rect(-0.31, -3.96, 0.31, 0.11, CARBON, 62)
    for sx in (1.0, -1.0):
        cc.rect(sx * 0.77, -4.22, sx * 0.88, 0.36, TITAN, 56)
        cc.rect(sx * 1.10, -3.56, sx * 1.98, -2.30, TITAN, 50)
    # Z3 散热格栅
    cc.rect(-2.38, 0.92, 2.38, 4.32, CARBON, 54)
    for sx in (1.0, -1.0):
        cc.rect(sx * 1.31, 1.02, sx * 2.31, 4.25, TITAN, 37)
        cc.rect(sx * 1.53, 1.10, sx * 1.97, 3.96, CARBON, 46)
    cc.rect(-1.31, 1.02, 1.31, 3.28, CARBON, 58)
    cc.rect(-1.13, 1.14, 1.13, 3.16, CARBON, 63)
    # Z4 中后背脊：4 段交替
    cc.rect(-2.30, 4.52, 2.30, 11.70, CARBON, 52)
    segs = ((4.64, 6.04, TITAN, 36), (6.20, 7.82, CARBON, 58),
            (7.98, 9.60, TITAN, 36), (9.78, 11.56, CARBON, 58))
    for ya, yb, rgb, alpha in segs:
        cc.rect_sym(0.40, ya, 2.10, yb, rgb, alpha)
    cc.rect(-0.27, 4.63, 0.27, 11.58, TITAN, 44)
    for sx in (1.0, -1.0):
        cc.rect(sx * 1.62, 6.45, sx * 2.06, 7.55, TITAN, 52)

    # Z5 尾部歧管护翼 + 隔热瓦色差
    for sx in (1.0, -1.0):
        cc.rect(sx * 1.12, 11.95, sx * 3.32, 16.50, TITAN, 38)
        for r, (ya, yb) in enumerate(((12.14, 13.08), (13.13, 14.07),
                                      (14.12, 15.06), (15.11, 16.05))):
            for c, (xa, xb) in enumerate(((1.30, 1.70), (1.74, 2.14), (2.18, 2.58))):
                cc.rect(sx * xa, ya, sx * xb, yb,
                        TITAN if (r + c) % 2 == 0 else CARBON, 34 if (r + c) % 2 == 0 else 48)
        cc.rect(sx * 2.70, 12.35, sx * 3.24, 16.28, CARBON, 52)
    cc.rect(-1.06, 11.82, 1.06, 16.48, CARBON, 57)
    # Z6 尾部平台
    for sx in (1.0, -1.0):
        cc.rect(sx * 1.72, 16.70, sx * 3.24, 20.12, CARBON, 50)
        cc.rect(sx * 1.86, 16.98, sx * 2.63, 19.60, TITAN, 35)
        for r, (ya, yb) in enumerate(((16.98, 17.82), (17.87, 18.71), (18.76, 19.60))):
            for c, (xa, xb) in enumerate(((1.86, 2.22), (2.27, 2.63))):
                cc.rect(sx * xa, ya, sx * xb, yb,
                        TITAN if (r + c) % 2 == 0 else CARBON, 36 if (r + c) % 2 == 0 else 49)
    cc.rect(-1.68, 16.72, 1.68, 20.12, CARBON, 55)
    cc.rect(-1.55, 16.86, 1.55, 19.98, CARBON, 61)

    cc.heat_bands()
    return cc.image()


def build_decal():
    dec = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(dec)
    WHITE = (220, 222, 226, 210)
    YELLOW = (232, 182, 40, 215)
    FAINT = (220, 222, 226, 150)

    f_big = load_font(["bahnschrift.ttf", "arialbd.ttf"], 86)
    f_num = load_font(["bahnschrift.ttf", "arialbd.ttf"], 60)
    f_lbl = load_font(["consolab.ttf", "arial.ttf"], 24)
    f_sm = load_font(["consolab.ttf", "arial.ttf"], 19)
    f_xs = load_font(["consolab.ttf", "arial.ttf"], 15)

    def slashes(u, v_top, count=7, step=13, length=21, width=5, color=WHITE):
        for i in range(count):
            uu = u + i * step
            d.line([(uu, v_top + length), (uu + length, v_top)], fill=color, width=width)

    def chevrons(u, v, count=3, step=15, size=9, color=WHITE):
        for i in range(count):
            uu = u + i * step
            d.line([(uu - size, v - size), (uu, v), (uu - size, v + size)],
                   fill=color, width=3, joint="curve")

    def box(u0, v0, u1, v1, color=YELLOW, width=3):
        d.rectangle([u0, v0, u1, v1], outline=color, width=width)
        d.line([(u0 + 5, v0 + 5), (u0 + 18, v0 + 5)], fill=color, width=width)
        d.line([(u0 + 5, v0 + 5), (u0 + 5, v0 + 18)], fill=color, width=width)
        d.line([(u1 - 18, v1 - 5), (u1 - 5, v1 - 5)], fill=color, width=width)
        d.line([(u1 - 5, v1 - 18), (u1 - 5, v1 - 5)], fill=color, width=width)

    def mirror_v(v):
        return H - v

    # ---------------- Z1 对接环：细圆弧 + 侧边微标 ----------------
    for r in (2.56, 2.60):
        for a0, a1 in ((-62, 62), (118, 242)):
            pts = []
            for i in range(49):
                a = math.radians(a0 + (a1 - a0) * i / 48.0)
                pts.append(xy_to_px(r * math.cos(a), -7.5 + r * math.sin(a)))
            d.line(pts, fill=(220, 222, 226, 165), width=2, joint="curve")
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 2.68, -8.55)
        d.text((u, v), "DOCKING RING // LOCK", font=f_xs, fill=WHITE)
        u, v = xy_to_px(sx * 2.68, -6.35)
        d.text((u, v), "RING SEAL // 24 BOLT", font=f_xs, fill=FAINT)
    # 环周边黄色小刻度
    for k in range(6):
        a = math.radians(-52 + 21 * k)
        p0 = xy_to_px(2.48 * math.cos(a), -7.5 + 2.48 * math.sin(a))
        p1 = xy_to_px(2.62 * math.cos(a), -7.5 + 2.62 * math.sin(a))
        d.line([p0, p1], fill=YELLOW, width=3)

    # ---------------- Z2 前背脊丝印 ----------------
    # 两侧 ////（两侧同向，不翻转）
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 2.34, -4.36)
        slashes(u, v, count=7, step=12, length=20, width=4, color=WHITE)
        u, v2 = xy_to_px(sx * 2.34, -3.44)
        # 第二组位于镜像侧
        uu, vv = xy_to_px(sx * 2.34, -4.36)
        slashes(uu, mirror_v(vv + 20), count=7, step=12, length=20, width=4, color=WHITE)
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 1.54, -2.93)
        d.text((u, v), "04", font=f_big, fill=WHITE, anchor="mm")
        u2, v2 = xy_to_px(sx * 1.54, -2.54)
        d.text((u2, v2), "QD-04 // LATCH", font=f_xs, fill=FAINT, anchor="mt")
        u3, v3 = xy_to_px(sx * 1.54, -3.38)
        d.text((u3, v3), "TORQUE 120 N.m", font=f_xs, fill=FAINT, anchor="ms")
    # 中央 SPINE-02 + 流向箭头
    u, v = xy_to_px(0.0, -1.62)
    d.text((u, v), "SPINE-02", font=f_lbl, fill=WHITE, anchor="lm")
    d.line([(u + 132, v - 11), (u + 168, v - 11), (u + 168, v + 11), (u + 132, v + 11)],
           fill=WHITE, width=2)
    for sx in (1.0, -1.0):
        ua, va = xy_to_px(sx * 0.0, -3.36)
        chevrons(ua + 4, va, count=3, step=18, size=9, color=WHITE)
        ub, vb = xy_to_px(sx * 0.0, 0.38)
        chevrons(ub + 4, vb, count=3, step=18, size=9, color=FAINT)
    # 小方位标
    u, v = xy_to_px(0.0, -4.47)
    d.text((u, v), "Z2 // FRONT SPINE", font=f_xs, fill=FAINT, anchor="mm")

    # ---------------- Z3 格栅区微标 ----------------
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 1.72, 3.72)
        d.text((u, v), "AUX VENT", font=f_xs, fill=FAINT)
        u2, v2 = xy_to_px(sx * 1.72, 3.94)
        chevrons(u2 + 4, v2, count=3, step=15, size=7, color=FAINT)
    u, v = xy_to_px(0.0, 4.45)
    d.text((u, v), "THERMAL PLATE", font=f_xs, fill=FAINT, anchor="mm")

    # ---------------- Z4 背脊中段 ----------------
    u, v = xy_to_px(0.0, 8.45)
    d.text((u, v), "NO STEP", font=f_sm, fill=WHITE, anchor="mm")
    u2, v2 = xy_to_px(0.0, 8.78)
    d.text((u2, v2), "SPINE ACCESS", font=f_xs, fill=FAINT, anchor="mt")
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 1.84, 7.00)
        d.text((u, v), "04-A", font=f_sm, fill=WHITE, anchor="mm")
        u2, v2 = xy_to_px(sx * 2.18, 11.32)
        d.text((u2, v2), "SN 4-118", font=f_xs, fill=FAINT)
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 0.0, 5.20)
        chevrons(u + 4, v, count=3, step=17, size=8, color=FAINT)

    # ---------------- Z5/Z6 尾部热区警示 ----------------
    for sx in (1.0, -1.0):
        # HOT 黄框（A 通道在 col 之外，纯丝印）
        u0, v0 = xy_to_px(sx * 3.20, 18.40)
        u1, v1 = xy_to_px(sx * 2.72, 19.82)
        xa, xb = sorted((u0, u1))
        ya, yb = sorted((v0, v1))
        box(xa, ya, xb, yb, YELLOW, 3)
        d.text((xa + 9, ya + 8), "HOT //", font=f_sm, fill=YELLOW)
        d.text((xa + 9, ya + 34), "THERMAL VENT", font=f_xs, fill=YELLOW)
        for i in range(4):
            d.line([(xa + 10 + i * 13, yb - 11), (xa + 20 + i * 13, yb - 21)],
                   fill=YELLOW, width=3)
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 2.45, 12.05)
        d.text((u, v), "MANIFOLD C0-C2", font=f_xs, fill=FAINT)
        u2, v2 = xy_to_px(sx * 2.45, 16.86)
        d.text((u2, v2), "HEAT SHIELD // TILE", font=f_xs, fill=FAINT)
    u, v = xy_to_px(0.0, 20.16)
    d.text((u, v), "TAIL DECK // Z6", font=f_xs, fill=FAINT, anchor="mm")

    # ---------------- 细部工序小标记 ----------------
    for sx in (1.0, -1.0):
        u, v = xy_to_px(sx * 3.30, 11.70)
        d.text((u, v), "SPD", font=f_xs, fill=FAINT)
    return dec


def build_preview(relief_img, col_img, decal_img):
    size = (2048, 512)
    rel = np.asarray(relief_img.resize(size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    col = np.asarray(col_img.resize(size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    dec = np.asarray(decal_img.resize(size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    guide = Image.open(os.path.join(TEX_DIR, "guide_top_spd.png")).convert("RGB").resize(size, Image.Resampling.LANCZOS)
    ga = np.asarray(guide, dtype=np.float32)

    hgt, ao, cur = rel[:, :, 0], rel[:, :, 1], rel[:, :, 2]
    base = np.full((size[1], size[0], 3), (54.0, 58.0, 66.0), dtype=np.float32)
    ca = col[:, :, 3:4]
    base = base * (1.0 - ca) + col[:, :, :3] * 255.0 * ca

    # 高度梯度山体阴影（左上冷光）
    gy, gx = np.gradient(hgt)
    shade = np.clip(0.92 - 8.5 * (gx * 0.72 + gy * 0.62), 0.35, 1.36)
    base *= (0.56 + 0.44 * ao)[:, :, None]
    base *= np.clip(0.62 + 0.58 * shade, 0.35, 1.55)[:, :, None]
    base = np.clip(base * (0.85 + 0.30 * hgt[:, :, None]), 0, 255)

    # 曲率冷钢高光
    curv = np.clip(cur * 1.25, 0, 1)[:, :, None]
    base = base * (1.0 - 0.55 * curv) + np.array((188.0, 196.0, 210.0))[None, None, :] * (0.55 * curv)

    # 丝印
    da = dec[:, :, 3:4]
    base = base * (1.0 - da) + dec[:, :, :3] * 255.0 * da

    # guide 结构以加法叠回，保证对齐肉眼可查
    base = np.clip(base * 0.94 + ga * 0.34, 0, 255)
    out = Image.fromarray(base.astype(np.uint8), "RGB").filter(ImageFilter.UnsharpMask(radius=1.1, percent=95, threshold=2))

    dr = ImageDraw.Draw(out)
    f_title = load_font(["consolab.ttf", "arialbd.ttf"], 20)
    f_zone = load_font(["consolab.ttf", "arialbd.ttf"], 14)
    dr.rectangle([8, 8, 402, 36], fill=(8, 10, 13))
    dr.text((16, 11), "TOP_SPD // RELIEF + COL + DECAL", font=f_title,
            fill=(218, 224, 232))
    zones = ((244, "Z1 DOCK"), (587, "Z2 FRONT"), (862, "Z3 VENT"),
             (1198, "Z4 MID"), (1571, "Z5 MANIFOLD"), (1828, "Z6 TAIL"))
    for uu, name in zones:
        dr.text((uu, 498), name, font=f_zone, fill=(128, 158, 188), anchor="mb")
    dr.rectangle([8, 462, 222, 504], fill=(8, 10, 13))
    dr.text((14, 468), "GUIDE + MAPS ALIGN", font=f_zone, fill=(180, 190, 202))
    dr.text((14, 486), "4096x1024 -> 2048x512", font=f_zone, fill=(140, 150, 164))
    return out


def main():
    t0 = time.time()
    # 从 anchors 取得真实边界，用于核对/夹取并打印
    ring = anchor_box("SPD_ring", (-9.98, -5.02, -2.48, 2.48))
    z2b = anchor_box("SPD_body_z2", (-4.675, 0.815, -2.30, 2.30))
    z6b = anchor_box("SPD_body_z6", (16.615, 20.35, -2.095, 2.095))
    print("anchors top_spd: ring y[%.2f,%.2f] x[%.2f,%.2f] | z2 w=%.2f | z6 w=%.2f"
          % (ring[0], ring[1], ring[2], ring[3], z2b[3] - z2b[2], z6b[3] - z6b[2]))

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
    relief_img.save(paths["relief"])
    col_img.save(paths["col"])
    decal_img.save(paths["decal"])
    preview_img.save(paths["preview"])

    print("TOP_SPD_TEXTURES_OK")
    for key in ("relief", "col", "decal", "preview"):
        p = paths[key]
        print("%-8s %s  %.1f KB" % (key, p, os.path.getsize(p) / 1024.0))
    print("elapsed %.2f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
