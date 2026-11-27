# -*- coding: utf-8 -*-
"""tools/gen_mid08_maps.py —— 08 模块 4K 几何对齐科幻贴图与强立体浮雕生成器（m6 标准服役标杆）

输出（build/textures/）：
  1. mid08_tech_decal.png       (4096x2048 RGBA, sRGB)      科幻工业微标、角标、螺栓垫片/扭矩线、铭牌蚀刻、第三色点缀
  2. mid08_wear_grime.png       (4096x2048 RGB,  Non-Color) R=定向油渍+百叶尾流熏痕 G=沿走势渐细微划痕 B=细刻槽+螺栓沉孔
  3. mid08_neck_conduit.png     (4096x2048 RGBA, sRGB)      连接颈 N1-N8 重工管线束、波纹软管、液压硬管、卡箍与色环
  4. mid08_neck_height.png      (4096x2048 RGB,  Non-Color) R=连接颈半圆管柱/波纹/卡箍高度图 G=管间深槽AO B=粗糙度分化
  5. mid08_armor_relief.png     (4096x2048 RGB,  Non-Color) R=装甲45°梯形倒角深缝/嵌入式盖板/压筋槽/微管线槽高度图 G=沟槽AO B=倒角外棱冷钢高光
  6. mid08_armor_relief_col.png (4096x2048 RGBA, sRGB)      装甲微管线深槽内管路与沉头快拆锁扣冷金属色（同色盖板Alpha=0）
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


def _load_bolts():
    anchors_path = os.path.join(OUT_DIR, "mid08_geom_anchors.json")
    if os.path.exists(anchors_path):
        return json.load(open(anchors_path, encoding="utf-8")).get("bolts", [])
    return []


# ==============================================================================
# 0. 高精度 SDF 45° 梯形倒角立体装甲浮雕引擎（DECALmachine / Trim Sheet 原理）
# ==============================================================================
def _sdf_chamfer_box(xx, yy, cx, cy, hx, hy, ch):
    """带 45° 切角的矩形精确有向距离场（内部 < 0，边缘 = 0，外部 > 0）。"""
    ax = np.abs(xx - cx)
    ay = np.abs(yy - cy)
    d_box = np.maximum(ax - hx, ay - hy)
    # 45° 切角斜边距离： (ax - (hx - ch)) + (ay - (hy - ch)) <= ch
    d_ch = ((ax - (hx - ch)) + (ay - (hy - ch)) - ch) * 0.70710678
    return np.maximum(d_box, d_ch)


def _sdf_segment(xx, yy, x0, y0, x1, y1):
    """点到线段的精确距离场。"""
    dx, dy = x1 - x0, y1 - y0
    l2 = max(1e-6, dx * dx + dy * dy)
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / l2, 0.0, 1.0)
    return np.hypot(xx - (x0 + t * dx), yy - (y0 + t * dy))


class ArmorReliefCanvas:
    """用精确数学倒角剖面生成装甲板立体科幻缝隙、嵌入式盖板、压筋槽与深凹微管线槽。"""

    def __init__(self):
        self.height = np.full((H, W), 0.50, dtype=np.float32)   # 0.50 = 原装甲板面
        self.ao = np.ones((H, W), dtype=np.float32)             # 1.0 = 开放板面, 低 = 沟底暗影
        self.curv = np.zeros((H, W), dtype=np.float32)          # 0..1 倒角外棱冷钢微亮
        self.col = np.zeros((H, W, 4), dtype=np.float32)        # RGBA (仅管线槽底/快拆锁内填金属色)

    def _roi(self, x0, y0, x1, y1, pad=24):
        bx0 = max(0, int(math.floor(min(x0, x1) - pad)))
        bx1 = min(W, int(math.ceil(max(x0, x1) + pad)))
        by0 = max(0, int(math.floor(min(y0, y1) - pad)))
        by1 = min(H, int(math.ceil(max(y0, y1) + pad)))
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        return bx0, bx1, by0, by1, xx, yy

    def add_bevel_groove_polyline(self, pts, half_core=2.2, bevel_w=5.5, depth=0.38):
        """画一条带精确 45° 梯形倒角斜坡的立体深切缝隙（一侧吃高光、一侧落深影）。"""
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        bx0, bx1, by0, by1, xx, yy = self._roi(min(xs), min(ys), max(xs), max(ys), pad=int(half_core + bevel_w + 8))
        d = np.full_like(xx, 1e6)
        for p0, p1 in zip(pts[:-1], pts[1:]):
            d = np.minimum(d, _sdf_segment(xx, yy, p0[0], p0[1], p1[0], p1[1]))

        # 梯形剖面：d <= half_core 沟底；half_core..half_core+bevel_w 线性斜坡
        ramp = np.clip((d - half_core) / max(1.0, bevel_w), 0.0, 1.0)
        h_local = 0.50 - depth * (1.0 - ramp)
        ao_local = 0.16 + 0.84 * (ramp ** 0.7)
        # 倒角外棱（刚好在 d ≈ half_core + bevel_w 附近 2px 极细冷钢高光边）
        edge = np.exp(-((d - (half_core + bevel_w)) / 1.8) ** 2) * 0.75

        self.height[by0:by1, bx0:bx1] = np.minimum(self.height[by0:by1, bx0:bx1], h_local)
        self.ao[by0:by1, bx0:bx1] = np.minimum(self.ao[by0:by1, bx0:bx1], ao_local)
        self.curv[by0:by1, bx0:bx1] = np.maximum(self.curv[by0:by1, bx0:bx1], edge)

    def add_dzus_fastener(self, cx, cy, r=7.0):
        """画一颗沉头快拆锁扣（带 45° 沉孔倒角 + 冷钢旋钮 + 一字/十字拧槽）。"""
        bx0, bx1, by0, by1, xx, yy = self._roi(cx - r, cy - r, cx + r, cy + r, pad=10)
        dx = xx - cx
        dy = yy - cy
        dist = np.hypot(dx, dy)
        # 沉孔斜坡环
        in_hole = dist <= r
        ramp = np.clip((dist - (r * 0.65)) / max(1.0, r * 0.45), 0.0, 1.0)
        h_hole = 0.24 + 0.26 * ramp
        # 中心略凸金属旋钮 + 一字槽
        knob = dist <= (r * 0.62)
        slot = knob & (np.abs(dx * 0.707 + dy * 0.707) <= 1.3) & (dist <= r * 0.48)
        h_local = np.where(knob, 0.42, h_hole)
        h_local = np.where(slot, 0.16, h_local)
        ao_local = np.where(slot, 0.15, np.where(knob, 0.82, 0.28 + 0.72 * ramp))

        mask_all = dist <= (r + 2.0)
        sub_h = self.height[by0:by1, bx0:bx1]
        self.height[by0:by1, bx0:bx1] = np.where(mask_all, np.minimum(sub_h, h_local), sub_h)
        sub_ao = self.ao[by0:by1, bx0:bx1]
        self.ao[by0:by1, bx0:bx1] = np.where(mask_all, np.minimum(sub_ao, ao_local), sub_ao)
        edge = np.exp(-((dist - (r + 1.0)) / 1.4) ** 2) * 0.65
        self.curv[by0:by1, bx0:bx1] = np.maximum(self.curv[by0:by1, bx0:bx1], edge)
        # 金属旋钮本体着色
        csub = self.col[by0:by1, bx0:bx1]
        for ch, val in enumerate((76.0, 80.0, 88.0)):
            csub[:, :, ch] = np.where(knob, val, csub[:, :, ch])
        csub[:, :, 3] = np.where(knob, 230.0, csub[:, :, 3])

    def add_inset_panel(self, p0, p1, ch=18.0, seam_core=2.5, bevel_w=6.0, depth=0.40,
                        panel_delta=-0.03, fasteners=True):
        """画一块带 45° 切角立体深倒角沟槽 + 略微下沉/隆起板面 + 四角快拆锁扣的嵌入式科幻检修盖板。"""
        x0, y0 = min(p0[0], p1[0]), min(p0[1], p1[1])
        x1, y1 = max(p0[0], p1[0]), max(p0[1], p1[1])
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
        bx0, bx1, by0, by1, xx, yy = self._roi(x0, y0, x1, y1, pad=int(seam_core + bevel_w + 10))

        sd = _sdf_chamfer_box(xx, yy, cx, cy, hx, hy, ch)
        ad = np.abs(sd)
        # 周边 45° 梯形深沟
        ramp = np.clip((ad - seam_core) / max(1.0, bevel_w), 0.0, 1.0)
        base_plate = np.where(sd < 0.0, 0.50 + panel_delta, 0.50)
        h_groove = base_plate - depth * (1.0 - ramp)
        ao_groove = 0.14 + 0.86 * (ramp ** 0.72)
        # 内外两道 45° 倒角外棱各吃一丝锐利高光！
        edge = np.exp(-((ad - (seam_core + bevel_w)) / 1.8) ** 2) * 0.72

        self.height[by0:by1, bx0:bx1] = np.minimum(self.height[by0:by1, bx0:bx1], h_groove)
        self.ao[by0:by1, bx0:bx1] = np.minimum(self.ao[by0:by1, bx0:bx1], ao_groove)
        self.curv[by0:by1, bx0:bx1] = np.maximum(self.curv[by0:by1, bx0:bx1], edge)

        if fasteners:
            inset = max(ch * 0.85, 18.0)
            corners = [
                (x0 + inset, y0 + inset), (x1 - inset, y0 + inset),
                (x0 + inset, y1 - inset), (x1 - inset, y1 - inset),
            ]
            if (x1 - x0) > 260:
                corners += [(cx, y0 + inset), (cx, y1 - inset)]
            for fx, fy in corners:
                self.add_dzus_fastener(fx, fy, r=6.5)

    def add_stiffener_slot(self, p0, p1, ch=8.0, bevel_w=6.5, depth=0.32):
        """画一条冲压梯形加强压筋凹槽（整块下凹 + 清晰 45° 内倒角斜坡）。"""
        x0, y0 = min(p0[0], p1[0]), min(p0[1], p1[1])
        x1, y1 = max(p0[0], p1[0]), max(p0[1], p1[1])
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
        bx0, bx1, by0, by1, xx, yy = self._roi(x0, y0, x1, y1, pad=int(bevel_w + 8))

        sd = _sdf_chamfer_box(xx, yy, cx, cy, hx, hy, min(ch, hx * 0.45, hy * 0.45))
        # sd <= -bevel_w 为槽底；-bevel_w .. 0 为 45° 斜坡爬升到 0.50
        t = np.clip((sd + bevel_w) / max(1.0, bevel_w), 0.0, 1.0)
        h_local = (0.50 - depth) + depth * t
        ao_local = 0.30 + 0.70 * (t ** 0.65)
        edge = np.exp(-((sd - 0.5) / 1.8) ** 2) * 0.68

        self.height[by0:by1, bx0:bx1] = np.minimum(self.height[by0:by1, bx0:bx1], h_local)
        self.ao[by0:by1, bx0:bx1] = np.minimum(self.ao[by0:by1, bx0:bx1], ao_local)
        self.curv[by0:by1, bx0:bx1] = np.maximum(self.curv[by0:by1, bx0:bx1], edge)

    def add_recessed_conduit_bay(self, p0, p1, ch=16.0):
        """核心亮点：在装甲板留白区开一个带厚重 45° 倒角框的深凹检修槽，槽底嵌连接颈同款立体金属管线与卡箍！"""
        x0, y0 = min(p0[0], p1[0]), min(p0[1], p1[1])
        x1, y1 = max(p0[0], p1[0]), max(p0[1], p1[1])
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
        bevel_w = 10.0
        bx0, bx1, by0, by1, xx, yy = self._roi(x0, y0, x1, y1, pad=18)

        sd = _sdf_chamfer_box(xx, yy, cx, cy, hx, hy, ch)
        t_wall = np.clip((sd + bevel_w) / bevel_w, 0.0, 1.0)
        in_bay = sd <= -bevel_w * 0.75
        in_wall = (sd <= 0.0) & (~in_bay)

        # 1) 外围 45° 深倒角框壁（保持装甲橙色，但大幅压暗+强斜坡法线+外棱亮边）
        h_bay = 0.08 + 0.42 * t_wall
        ao_bay = 0.16 + 0.84 * (t_wall ** 0.7)
        edge = np.exp(-((sd - 0.8) / 2.2) ** 2) * 0.85

        # 2) 槽底内部嵌入 3 根连接颈同款高精度立体水平管路（2 根冷钢硬管 + 1 根波纹软管）+ 2 道亮钢卡箍！
        u_x = (xx - (x0 + bevel_w)) / max(1.0, (x1 - x0 - 2 * bevel_w))
        v_y = (yy - (y0 + bevel_w)) / max(1.0, (y1 - y0 - 2 * bevel_w))
        pipe_h = np.full_like(xx, 0.08)
        pipe_ao = np.full_like(xx, 0.14)
        pipe_col = np.full((by1 - by0, bx1 - bx0, 3), 24.0, dtype=np.float32)

        bands = [
            # (v0, v1, base_rgb, corrug_freq, stripe_u, stripe_rgb)
            (0.06, 0.34, (78.0, 82.0, 90.0), 0.0,  (0.68, 0.74), (178.0, 86.0, 36.0)),
            (0.38, 0.66, (66.0, 70.0, 78.0), 0.0,  (0.24, 0.29), (188.0, 152.0, 52.0)),
            (0.70, 0.94, (46.0, 48.0, 54.0), 22.0, None, None),
        ]
        for (bv0, bv1, rgb, cfreq, stu, strgb) in bands:
            vr = 2.0 * (v_y - bv0) / max(1e-4, bv1 - bv0) - 1.0
            m_p = (vr >= -0.94) & (vr <= 0.94) & in_bay
            cyl = np.sqrt(np.clip(1.0 - (vr / 0.94) ** 2, 0.0, 1.0))
            if cfreq > 0.0:
                rib = 0.5 + 0.5 * np.sin(2.0 * math.pi * cfreq * u_x)
                h_p = 0.10 + 0.34 * cyl * (0.78 + 0.22 * rib)
                a_p = (0.24 + 0.76 * (cyl ** 0.55)) * (0.74 + 0.26 * rib)
            else:
                h_p = 0.10 + 0.36 * cyl
                a_p = 0.22 + 0.78 * (cyl ** 0.55)
            pipe_h = np.where(m_p, np.maximum(pipe_h, h_p), pipe_h)
            pipe_ao = np.where(m_p, np.maximum(pipe_ao, a_p), pipe_ao)
            for c in range(3):
                cval = rgb[c] * (0.82 + 0.28 * cyl)
                if stu is not None:
                    mst = m_p & (u_x >= stu[0]) & (u_x <= stu[1])
                    cval = np.where(mst, strgb[c], cval)
                pipe_col[:, :, c] = np.where(m_p, cval, pipe_col[:, :, c])

        # 2 道亮钢卡箍压在管上
        for uc in (0.30, 0.72):
            m_cl = (np.abs(u_x - uc) <= 0.042) & in_bay
            m_ce = (np.abs(u_x - uc) >= 0.028) & m_cl
            pipe_h = np.where(m_cl, 0.46, pipe_h)
            pipe_h = np.where(m_ce, 0.38, pipe_h)
            pipe_ao = np.where(m_cl, 0.92, pipe_ao)
            pipe_ao = np.where(m_ce, 0.32, pipe_ao)
            for c, val in enumerate((104.0, 108.0, 116.0)):
                pipe_col[:, :, c] = np.where(m_cl, val, pipe_col[:, :, c])

        h_final = np.where(in_bay, pipe_h, h_bay)
        ao_final = np.where(in_bay, pipe_ao, ao_bay)
        sub_h = self.height[by0:by1, bx0:bx1]
        self.height[by0:by1, bx0:bx1] = np.where(sd <= 2.0, np.minimum(sub_h, h_final), sub_h)
        sub_ao = self.ao[by0:by1, bx0:bx1]
        self.ao[by0:by1, bx0:bx1] = np.where(sd <= 2.0, np.minimum(sub_ao, ao_final), sub_ao)
        self.curv[by0:by1, bx0:bx1] = np.maximum(self.curv[by0:by1, bx0:bx1], edge)

        # 仅槽底内部覆盖冷金属管线色（倒角框壁仍保持装甲橙漆！）
        csub = self.col[by0:by1, bx0:bx1]
        for c in range(3):
            csub[:, :, c] = np.where(in_bay, pipe_col[:, :, c], csub[:, :, c])
        csub[:, :, 3] = np.where(in_bay, 255.0, csub[:, :, 3])

    def build_images(self):
        h_u8 = np.clip(self.height * 255.0, 0, 255).astype(np.uint8)
        a_u8 = np.clip(self.ao * 255.0, 0, 255).astype(np.uint8)
        c_u8 = np.clip(self.curv * 255.0, 0, 255).astype(np.uint8)
        # 仅 0.6px 抗锯齿，保持极度凌厉的 45° CNC 倒角高光棱
        h_img = Image.fromarray(h_u8, "L").filter(ImageFilter.GaussianBlur(radius=0.6))
        relief_rgb = Image.merge("RGB", (h_img, Image.fromarray(a_u8, "L"), Image.fromarray(c_u8, "L")))
        relief_col = Image.fromarray(np.clip(self.col, 0, 255).astype(np.uint8), "RGBA")
        return relief_rgb, relief_col


def build_armor_relief():
    """在 08 模块 5 处结构合理留白区铺设高立体度科幻装甲浮雕（严格避让全部几何件，守 70/20/10 留白）。"""
    ar = ArmorReliefCanvas()

    # A1. 叠板 MID_raise_01：顺着前上长斜切的立体压筋槽 + 45° 工艺深分缝 + 2 颗快拆锁扣
    p_r0 = refpx_to_img(438, 521)
    p_r1 = refpx_to_img(493, 521)
    p_r2 = (p_r1[0] + 34, p_r1[1] - 34)
    p_r3 = (p_r1[0] + 92, p_r1[1] - 34)
    ar.add_bevel_groove_polyline([p_r0, p_r1, p_r2, p_r3], half_core=1.8, bevel_w=5.0, depth=0.34)
    ar.add_stiffener_slot(refpx_to_img(442, 525.5), refpx_to_img(486, 529.0), ch=7.0, bevel_w=5.5, depth=0.28)
    ar.add_dzus_fastener(*refpx_to_img(431, 527.5), r=6.5)
    ar.add_dzus_fastener(*refpx_to_img(494, 527.5), r=6.5)

    # A2. 上肩斜面后段（x510..547, y509..529，避开 D1 圆盖 x553）：立体嵌入式 45° 切角检修盖板 + 3 条加强压筋
    ar.add_inset_panel(refpx_to_img(510, 509.5), refpx_to_img(546, 529.0), ch=16.0, seam_core=2.4, bevel_w=6.0, depth=0.38, panel_delta=-0.03)
    for k in range(3):
        ry_a = 516.5 + k * 3.8
        ar.add_stiffener_slot(refpx_to_img(518, ry_a), refpx_to_img(540, ry_a + 1.8), ch=4.0, bevel_w=4.0, depth=0.24)

    # B. 主立面中上留白（警示纹上方 x444..528, y544..562）：宽大 45° 切角立体嵌入式检修盖板 + 拉手槽 + 45° 工艺引线收束到检修门
    ar.add_inset_panel(refpx_to_img(445, 544.5), refpx_to_img(524, 561.5), ch=18.0, seam_core=2.6, bevel_w=6.5, depth=0.40, panel_delta=-0.025)
    # 盖板右侧嵌入式拉手凹槽
    ar.add_stiffener_slot(refpx_to_img(513, 550.0), refpx_to_img(519, 556.0), ch=6.0, bevel_w=5.5, depth=0.34)
    # 45° 折角工艺分缝向后收束到检修门左侧
    p_g0 = refpx_to_img(524, 553.0)
    p_g1 = refpx_to_img(542, 553.0)
    p_g2 = refpx_to_img(550, 545.0)
    p_g3 = refpx_to_img(561, 545.0)
    ar.add_bevel_groove_polyline([p_g0, p_g1, p_g2, p_g3], half_core=2.0, bevel_w=5.2, depth=0.34)

    # C. 主立面中下留白（警示纹下方、08 左侧 x477..524, y586..602，避开 D6/D7）：深凹立体微管线检修槽！
    ar.add_recessed_conduit_bay(refpx_to_img(477, 586.5), refpx_to_img(524, 601.5), ch=15.0)
    ar.add_dzus_fastener(*refpx_to_img(473, 594.0), r=6.5)
    ar.add_dzus_fastener(*refpx_to_img(528, 594.0), r=6.5)

    # D. 端盖中段（x645..661, y550..578，避开端盖竖警示纹 x638..642 与 D10/D11）：立体嵌入式传感盖板 + 散热压槽
    ar.add_inset_panel(refpx_to_img(645.5, 552.0), refpx_to_img(660.5, 576.0), ch=12.0, seam_core=2.2, bevel_w=5.5, depth=0.38, panel_delta=-0.02)
    for k in range(3):
        ry_s = 566.5 + k * 2.8
        ar.add_stiffener_slot(refpx_to_img(648.5, ry_s), refpx_to_img(657.5, ry_s + 1.3), ch=3.0, bevel_w=3.5, depth=0.26)
    # 端盖上部 M 标下方水平工艺深缝
    ar.add_bevel_groove_polyline([refpx_to_img(639, 536.0), refpx_to_img(662, 536.0)], half_core=2.0, bevel_w=5.0, depth=0.34)

    # E. 下部护带 band_01（x476..514, y621..635）：4 条立体梯形散热压槽
    for k in range(4):
        ry_b = 622.5 + k * 3.1
        ar.add_stiffener_slot(refpx_to_img(478, ry_b), refpx_to_img(512, ry_b + 1.5), ch=4.0, bevel_w=4.0, depth=0.28)
    # band_02（x552..602, y620..635）：立体嵌入式维护小盖板（位于右侧留白）
    ar.add_inset_panel(refpx_to_img(558, 620.0), refpx_to_img(594, 634.5), ch=12.0, seam_core=2.2, bevel_w=5.5, depth=0.36, panel_delta=-0.02)

    return ar.build_images()


# ==============================================================================
# 1. 科幻工业微标 + 螺栓垫片/扭矩线 + 铭牌蚀刻 + 第三色航空点缀（与立体浮雕精确对齐）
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
    ACCENT_RED = (148, 26, 22, 225)
    ACCENT_YEL = (196, 156, 48, 215)
    TORQUE_WHT = (222, 214, 192, 185)
    WASHER_RING = (24, 20, 18, 130)

    f_big = load_font("bahnschrift.ttf", 92)
    f_sm = load_font("consolab.ttf", 23)
    f_xs = load_font("consolab.ttf", 18)
    f_micro = load_font("consolab.ttf", 13)

    # 1. 叠板 NO STEP + 暗红竖条
    tx, ty = refpx_to_img(458, 513.5)
    d.rectangle([tx - 14, ty + 2, tx - 6, ty + 18], fill=ACCENT_RED)
    d.text((tx, ty), "NO STEP // ARMOR-R", fill=INK_SUB, font=f_xs)
    hx, hy = refpx_to_img(494, 511)
    draw_hazard_ticks(d, hx, hy, 5, 16, 8, 16, 10, INK_SUB)

    # 2. 上肩斜面嵌入式盖板文字
    sx0, sy0 = refpx_to_img(514, 511.5)
    d.text((sx0, sy0), "SEC-08 / SHROUD", fill=INK_SUB, font=f_xs)
    draw_barcode(d, sx0 + 260, sy0, 95, 18, INK_SUB, rng)

    # 3. 检修门 L 型定位角标 + 第三色锁定小三角
    hx0, hy0 = refpx_to_img(560.5, 516.5)
    hx1, hy1 = refpx_to_img(598.5, 559.5)
    draw_l_corner(d, hx0, hy0, 1, 1, 28, 4, INK_DARK)
    draw_l_corner(d, hx1, hy0, -1, 1, 28, 4, INK_DARK)
    draw_l_corner(d, hx0, hy1, 1, -1, 28, 4, INK_DARK)
    draw_l_corner(d, hx1, hy1, -1, -1, 28, 4, INK_DARK)
    mx, my = refpx_to_img(576, 549)
    d.polygon([(mx - 22, my + 10), (mx - 8, my + 3), (mx - 8, my + 17)], fill=ACCENT_RED)
    d.text((mx, my), "ACCESS 08-A", fill=INK_SUB, font=f_xs)
    d.text((mx, my + 22), "TORQUE 140 N.m", fill=INK_FAINT, font=f_xs)
    mx0, my0 = refpx_to_img(563, 563.5)
    d.text((mx0 + 6, my0 + 4), "PRESSURIZED BAY // LOCK BEFORE FLIGHT", fill=INK_SUB, font=f_xs)

    # 4. 主立面中上嵌入式盖板标注（严丝合缝贴合立体盖板内部！）
    lx0, ly0 = refpx_to_img(451, 548.5)
    d.text((lx0, ly0), "HULL MODULE 08-R  //  PANEL A2", fill=INK_SUB, font=f_sm)
    draw_barcode(d, lx0, ly0 + 34, 165, 22, INK_SUB, rng)
    draw_hazard_ticks(d, lx0 + 185, ly0 + 34, 6, 18, 9, 22, 10, INK_SUB)

    # 5. 微管线检修槽上方小标签（不盖管线槽本体！）
    bx0, by0 = refpx_to_img(477, 582.5)
    d.rectangle([bx0, by0 + 3, bx0 + 10, by0 + 16], fill=ACCENT_YEL)
    d.text((bx0 + 16, by0), "HYD CONDUIT BAY // 320 BAR", fill=INK_SUB, font=f_xs)

    # 6. 下斜面护带标注
    px0, py0 = refpx_to_img(478, 617.0)
    d.text((px0, py0), "DRAIN-01 // VENT", fill=INK_LIGHT, font=f_xs)
    px1, py1 = refpx_to_img(562, 623.0)
    d.text((px1, py1), "JACK POINT  ▲  MAX 42T", fill=INK_LIGHT, font=f_xs)

    # 7. 端盖 M 标 + 传感盖板微标
    cx_m, cy_m = refpx_to_img(641.5, 518.5)
    d.text((cx_m, cy_m), "M", fill=INK_DARK, font=f_big)
    d.line([(cx_m - 6, cy_m + 96), (cx_m + 92, cy_m + 96)], fill=INK_DARK, width=5)
    d.text((cx_m, cy_m + 104), "08-AFT", fill=INK_SUB, font=f_xs)

    cm0, cm1 = refpx_to_img(647.5, 555.0)
    d.rectangle([cm0, cm1 - 12, cm0 + 36, cm1 - 6], fill=ACCENT_YEL)
    d.text((cm0, cm1), "CAUTION // AFT", fill=INK_DARK, font=f_xs)
    draw_barcode(d, cm0, cm1 + 26, 130, 18, INK_SUB, rng)

    # 8. 铭牌蚀刻微字（D6 / D7 / D8 / D11）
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

    # 9. 172 颗真实螺栓：垫片沉孔暗圈 + 微凹 Bump + 25% 防松扭矩校验漆线
    for (by, bz) in bolts:
        bx, b_py = yz_to_img(by, bz)
        r_out, r_in = 9.0, 5.5
        d.ellipse([bx - r_out, b_py - r_out, bx + r_out, b_py + r_out], outline=WASHER_RING, width=2)
        db.ellipse([bx - r_out, b_py - r_out, bx + r_out, b_py + r_out], outline=82, width=2)
        if rng.random() < 0.25:
            ang = math.radians(rng.uniform(-35, 35) + rng.choice([0, 90]))
            col_t = TORQUE_WHT if rng.random() < 0.7 else ACCENT_YEL
            d.line([(bx + math.cos(ang) * r_in, b_py + math.sin(ang) * r_in),
                    (bx + math.cos(ang) * (r_out + 7.0), b_py + math.sin(ang) * (r_out + 7.0))],
                   fill=col_t, width=2)

    # 10. 丝网印刷自然微磨损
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
# 2. 定向油渍 + 百叶后方尾流熏痕 + 渐细划痕
# ==============================================================================
def build_wear_grime(bump_img, bolts):
    rng = random.Random(20261128)
    grime = Image.new("L", (W, H), 0)
    dg = ImageDraw.Draw(grime)
    scratch = Image.new("L", (W, H), 0)
    ds = ImageDraw.Draw(scratch)

    for (by, bz) in bolts:
        if rng.random() > 0.55:
            continue
        bx, b_py = yz_to_img(by, bz)
        length = rng.uniform(26, 120)
        w0 = rng.uniform(5, 10)
        strength = rng.randint(55, 140)
        for s in range(10):
            t0, t1 = s / 10.0, (s + 1) / 10.0
            dg.line([(bx, b_py + t0 * length), (bx, b_py + t1 * length)],
                    fill=int(strength * ((1.0 - t0) ** 1.6)), width=max(1, int(w0 * (1.0 - 0.55 * t0))))

    vent_zones = [
        (563, 595, 531.5, 22, 65, 175),
        (600, 613, 544.5, 10, 50, 145),
        (420, 464, 619.5, 18, 45, 125),
        (420, 464, 640.0, 14, 35, 105),
        (478, 523, 601.5, 12, 35, 95),   # 微管线检修槽下沿极轻微油渍
    ]
    for (x0, x1, ry, n_str, lmin, lmax) in vent_zones:
        for _ in range(n_str):
            px, py = refpx_to_img(rng.uniform(x0, x1), ry)
            length = rng.uniform(lmin, lmax)
            ww = rng.randint(6, 15)
            st = rng.randint(65, 155)
            for s in range(12):
                t0, t1 = s / 12.0, (s + 1) / 12.0
                dg.line([(px, py + t0 * length), (px, py + t1 * length)],
                        fill=int(st * ((1.0 - t0) ** 1.5)), width=max(2, int(ww * (1 - 0.4 * t0))))

    for (rx_start, ry0, ry1, n_plume, l_min, l_max, st_max) in [
        (595.5, 520, 531, 16, 45, 130, 95),
        (612.5, 538.5, 544, 10, 22, 65, 115),
    ]:
        for _ in range(n_plume):
            px, py = refpx_to_img(rx_start, rng.uniform(ry0, ry1))
            plen = rng.uniform(l_min, l_max)
            ww = rng.randint(8, 22)
            st = rng.randint(35, st_max)
            for s in range(10):
                t0, t1 = s / 10.0, (s + 1) / 10.0
                dg.line([(px + t0 * plen, py), (px + t1 * plen, py)],
                        fill=int(st * ((1.0 - t0) ** 1.8)), width=max(3, int(ww * (1 + 0.5 * t0))))

    for (seam_y, count, lmin, lmax) in [(535.2, 24, 24, 90), (573.2, 32, 28, 110), (610.2, 28, 26, 95)]:
        for _ in range(count):
            px, py = refpx_to_img(rng.uniform(416, 614), seam_y)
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

    scratch_zones = [
        (408, 442, 520, 640, 85,  14, 75,  (70, 175),  0.0),
        (414, 492, 504, 526, 45,  16, 72,  (65, 165), -14.0),
        (420, 615, 612, 640, 65,  14, 65,  (60, 155),  0.0),
        (430, 615, 535, 610, 35,  12, 55,  (45, 120),  0.0),
        (637, 662, 508, 635, 38,  12, 58,  (60, 155),  0.0),
    ]
    for (x0, x1, y0, y1, cnt, lmin, lmax, (a0, a1), base_deg) in scratch_zones:
        for _ in range(cnt):
            px, py = refpx_to_img(rng.uniform(x0, x1), rng.uniform(y0, y1))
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

    for (lrx, lry) in [(573.5, 537.5), (573.5, 550.5)]:
        lx, ly = refpx_to_img(lrx, lry)
        for _ in range(18):
            ang = rng.uniform(0, 2 * math.pi)
            r0 = rng.uniform(6, 26)
            L = rng.uniform(6, 18)
            x0, y0 = lx + math.cos(ang) * r0, ly + math.sin(ang) * r0
            ds.line([(x0, y0), (x0 + math.cos(ang + 1.2) * L, y0 + math.sin(ang + 1.2) * L)],
                    fill=rng.randint(55, 130), width=1)

    scratch = scratch.filter(ImageFilter.GaussianBlur(radius=0.35))
    return Image.merge("RGB", (grime, scratch, bump_img))


# ==============================================================================
# 3. 连接颈（N1-N8）重工管线束 4K 贴图
# ==============================================================================
def build_neck_conduit_maps():
    col = np.zeros((H, W, 4), dtype=np.float32)
    height = np.full((H, W), 0.15, dtype=np.float32)
    ao_map = np.ones((H, W), dtype=np.float32)
    rough_m = np.full((H, W), 0.50, dtype=np.float32)

    nx0_f, _ = refpx_to_img(614.0, 503.0)
    nx1_f, _ = refpx_to_img(638.0, 503.0)
    nx0, nx1 = max(0, int(math.floor(nx0_f))), min(W, int(math.ceil(nx1_f)))
    xs = np.arange(nx0, nx1, dtype=np.float32)
    u_x = (xs - nx0) / max(1.0, float(nx1 - nx0))

    def paint_pipe_band(y0, y1, base_rgb, rough_val, corrug_freq=0.0, stripe_u=None, stripe_rgb=None):
        y0i, y1i = max(0, int(round(y0))), min(H, int(round(y1)))
        if y1i <= y0i + 3:
            return
        ys = np.arange(y0i, y1i, dtype=np.float32)
        v = 2.0 * (ys - y0i) / max(1.0, float(y1i - y0i - 1)) - 1.0
        r_eff = np.clip(v / 0.90, -1.0, 1.0)
        cyl = np.sqrt(np.clip(1.0 - r_eff * r_eff, 0.0, 1.0))
        inside = (np.abs(v) <= 0.92).astype(np.float32)

        H2 = cyl[:, None] * np.ones_like(u_x)[None, :]
        if corrug_freq > 0.0:
            rib = 0.5 + 0.5 * np.sin(2.0 * math.pi * corrug_freq * u_x[None, :])
            H2 = H2 * (0.76 + 0.24 * rib)
            ao_cor = 0.72 + 0.28 * rib
        else:
            ao_cor = 1.0
        ao2 = np.where(inside[:, None] > 0.5, (0.18 + 0.82 * (cyl[:, None] ** 0.55)) * ao_cor, 0.10)

        c2 = np.zeros((y1i - y0i, nx1 - nx0, 3), dtype=np.float32)
        for ch in range(3):
            c2[:, :, ch] = base_rgb[ch] * (0.85 + 0.25 * cyl[:, None])
        if stripe_u is not None and stripe_rgb is not None:
            for (su0, su1) in stripe_u:
                m_st = (u_x[None, :] >= su0) & (u_x[None, :] <= su1) & (inside[:, None] > 0.5)
                for ch in range(3):
                    c2[:, :, ch] = np.where(m_st, stripe_rgb[ch], c2[:, :, ch])

        height[y0i:y1i, nx0:nx1] = np.maximum(height[y0i:y1i, nx0:nx1], 0.12 + 0.78 * H2 * inside[:, None])
        ao_map[y0i:y1i, nx0:nx1] = np.minimum(ao_map[y0i:y1i, nx0:nx1], ao2)
        rough_m[y0i:y1i, nx0:nx1] = np.where(inside[:, None] > 0.5, rough_val, 0.75)
        col[y0i:y1i, nx0:nx1, :3] = np.where(inside[:, None, None] > 0.5, c2, 16.0)
        col[y0i:y1i, nx0:nx1, 3] = 255.0

    def paint_clamps(y0, y1, u_positions, width_u=0.055, clamp_rgb=(98, 102, 110)):
        y0i, y1i = max(0, int(round(y0))), min(H, int(round(y1)))
        if y1i <= y0i + 2:
            return
        for uc in u_positions:
            m_x = np.abs(u_x - uc) <= (width_u * 0.5)
            m_edge = (np.abs(u_x - uc) >= (width_u * 0.36)) & m_x
            if not np.any(m_x):
                continue
            height[y0i:y1i, nx0:nx1][:, m_x] = 0.96
            height[y0i:y1i, nx0:nx1][:, m_edge] = 0.80
            ao_map[y0i:y1i, nx0:nx1][:, m_x] = 0.95
            ao_map[y0i:y1i, nx0:nx1][:, m_edge] = 0.35
            rough_m[y0i:y1i, nx0:nx1][:, m_x] = 0.24
            for ch in range(3):
                col[y0i:y1i, nx0:nx1, ch][:, m_x] = clamp_rgb[ch]
            col[y0i:y1i, nx0:nx1, 3][:, m_x] = 255.0

    def paint_machined_beam(y0, y1, base_rgb=(128, 134, 144)):
        y0i, y1i = max(0, int(round(y0))), min(H, int(round(y1)))
        if y1i <= y0i + 4:
            return
        h_span = y1i - y0i
        col[y0i:y1i, nx0:nx1, :3] = base_rgb
        col[y0i:y1i, nx0:nx1, 3] = 255.0
        height[y0i:y1i, nx0:nx1] = 0.78
        ao_map[y0i:y1i, nx0:nx1] = 0.92
        rough_m[y0i:y1i, nx0:nx1] = 0.26
        sy0, sy1 = y0i + int(h_span * 0.28), y0i + int(h_span * 0.72)
        for (u0, u1) in [(0.08, 0.32), (0.38, 0.62), (0.68, 0.92)]:
            mx = (u_x >= u0) & (u_x <= u1)
            height[sy0:sy1, nx0:nx1][:, mx] = 0.32
            ao_map[sy0:sy1, nx0:nx1][:, mx] = 0.48
            rough_m[sy0:sy1, nx0:nx1][:, mx] = 0.44
            for ch in range(3):
                col[sy0:sy1, nx0:nx1, ch][:, mx] = base_rgb[ch] * 0.68

    for (nid, ry0, ry1, _d0, _mat, _src) in spec.MID08_NECK_BLOCKS:
        _, py0 = refpx_to_img(625.0, ry0)
        _, py1 = refpx_to_img(625.0, ry1)
        span = py1 - py0
        if nid == "N1":
            for k in range(3):
                paint_pipe_band(py0 + span * k / 3.0, py0 + span * (k + 1) / 3.0,
                                (62, 66, 74), 0.30, 0.0,
                                [(0.72, 0.76)] if k == 1 else None, (162, 74, 34))
            paint_clamps(py0, py1, [0.24, 0.78], 0.055)
        elif nid in ("N2", "N7"):
            paint_machined_beam(py0, py1)
        elif nid == "N3":
            paint_pipe_band(py0, py0 + span * 0.34, (46, 48, 54), 0.56, 26.0)
            paint_pipe_band(py0 + span * 0.35, py0 + span * 0.55, (74, 78, 86), 0.25,
                            0.0, [(0.30, 0.35), (0.37, 0.39)], (178, 86, 36))
            paint_pipe_band(py0 + span * 0.56, py0 + span * 0.74, (64, 68, 76), 0.28,
                            0.0, [(0.62, 0.67)], (188, 152, 52))
            for k in range(3):
                paint_pipe_band(py0 + span * (0.76 + 0.08 * k), py0 + span * (0.76 + 0.08 * (k + 1)),
                                (38, 40, 44), 0.62, 42.0)
            paint_clamps(py0, py1, [0.18, 0.50, 0.82], 0.052, (96, 100, 108))
        elif nid in ("N4", "N5"):
            for k in range(2):
                paint_pipe_band(py0 + span * k / 2.0, py0 + span * (k + 1) / 2.0, (66, 70, 78), 0.28, 0.0)
            paint_clamps(py0, py1, [0.32, 0.68], 0.055)
        elif nid == "N6":
            paint_pipe_band(py0, py0 + span * 0.52, (44, 46, 52), 0.58, 24.0)
            paint_pipe_band(py0 + span * 0.54, py1, (60, 64, 70), 0.32, 0.0)
            paint_clamps(py0, py1, [0.25, 0.75], 0.055)
        elif nid == "N8":
            for k in range(2):
                paint_pipe_band(py0 + span * k / 2.0, py0 + span * (k + 1) / 2.0, (48, 50, 56), 0.54, 28.0)
            paint_clamps(py0, py1, [0.50], 0.06)

    nrng = np.random.default_rng(20261130)
    n_s = nrng.random((H // 12, W // 12), dtype=np.float32)
    n_up = np.array(Image.fromarray((n_s * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
    col[:, :, :3] = np.clip(col[:, :, :3] * (0.86 + 0.24 * n_up[:, :, None]), 0, 255)

    conduit_img = Image.fromarray(col.astype(np.uint8), "RGBA")
    h_pil = Image.fromarray(np.clip(height * 255.0, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(radius=0.8))
    neck_height_img = Image.merge("RGB", (
        h_pil,
        Image.fromarray(np.clip(ao_map * 255.0, 0, 255).astype(np.uint8), "L"),
        Image.fromarray(np.clip(rough_m * 255.0, 0, 255).astype(np.uint8), "L"),
    ))
    return conduit_img, neck_height_img


def main():
    bolts = _load_bolts()
    decal, bump = build_tech_decal_and_bump(bolts)
    wear = build_wear_grime(bump, bolts)
    neck_col, neck_h = build_neck_conduit_maps()
    armor_rel, armor_rel_col = build_armor_relief()

    paths = {
        "decal": os.path.join(OUT_DIR, "mid08_tech_decal.png"),
        "wear": os.path.join(OUT_DIR, "mid08_wear_grime.png"),
        "neck_c": os.path.join(OUT_DIR, "mid08_neck_conduit.png"),
        "neck_h": os.path.join(OUT_DIR, "mid08_neck_height.png"),
        "armor_rel": os.path.join(OUT_DIR, "mid08_armor_relief.png"),
        "armor_rel_col": os.path.join(OUT_DIR, "mid08_armor_relief_col.png"),
    }
    decal.save(paths["decal"])
    wear.save(paths["wear"])
    neck_col.save(paths["neck_c"])
    neck_h.save(paths["neck_h"])
    armor_rel.save(paths["armor_rel"])
    armor_rel_col.save(paths["armor_rel_col"])
    print("GEN_MAPS_M6_OK", *paths.values())


if __name__ == "__main__":
    main()
