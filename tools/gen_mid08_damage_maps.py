# -*- coding: utf-8 -*-
"""tools/gen_mid08_damage_maps.py —— 08 模块精修战损变体 4K 贴图生成器（m6_damaged）

修正 m5 的全部问题：
1. 彻底删除板心两条对称粗黑斜纹（黑毛毛虫）。
2. 改用影视 VFX 物理规律的「单向迎流掠射擦伤」：从舰首迎流前缘切入（紧凑深熔+锯齿崩漆+蓝紫热氧化微边），
   顺航向近水平略斜（7°）向后自然消散为细锐划痕与极柔和淡炭黑烟晕，不突兀劈开板心。
3. 叠板与端盖弹片改为不规则锯齿崩边 + 拉长方向划痕尾迹 + 淡烟外晕（彻底去「圆水滴/荷包蛋」）。
4. 下护带 REP-04 应急焊补板右移至 x558..594 彻底避开几何立柱，增加 45° 倒角凸起钢板台阶 + 不规则鱼鳞焊道高度图。
5. 保留连接颈 N3 液压管湿亮黑油渗漏（Roughness ~0.09）+ N4/N5 电弧烟熏。
"""
import os
import sys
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
    return yz_to_img(spec.y_of(spec.t_of_px(rx)), spec.z_of_px(ry))


def load_font(size):
    for p in (r"C:\Windows\Fonts\bahnschrift.ttf", r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_fbm_noise(seed, scales=((64, 0.42), (16, 0.34), (4, 0.24))):
    rng = np.random.default_rng(seed)
    acc = np.zeros((H, W), dtype=np.float32)
    for div, w in scales:
        g = rng.random((max(2, H // div), max(2, W // div)), dtype=np.float32)
        up = np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
        acc += up * w
    return np.clip(acc, 0.0, 1.0)


class DamageCanvas:
    def __init__(self):
        self.col = np.zeros((H, W, 3), dtype=np.float32)
        self.alpha = np.zeros((H, W), dtype=np.float32)
        self.height = np.full((H, W), 0.50, dtype=np.float32)
        self.metal = np.full((H, W), 0.10, dtype=np.float32)
        self.rough = np.full((H, W), 0.50, dtype=np.float32)
        self.fbm = make_fbm_noise(20261211)
        self.fbm2 = make_fbm_noise(20261213, scales=((24, 0.45), (8, 0.35), (2, 0.20)))

    def blend(self, mask, rgb, h=None, met=None, rou=None):
        m = np.clip(mask, 0.0, 1.0)
        if not np.any(m > 1e-4):
            return
        for c in range(3):
            self.col[:, :, c] = self.col[:, :, c] * (1.0 - m) + rgb[c] * m
        self.alpha = np.clip(self.alpha + m * (1.0 - self.alpha), 0.0, 1.0)
        if h is not None:
            self.height = self.height * (1.0 - m) + h * m
        if met is not None:
            self.metal = self.metal * (1.0 - m) + met * m
        if rou is not None:
            self.rough = self.rough * (1.0 - m) + rou * m

    def add_glancing_burn(self, p0, p1, half_w=13.0):
        """影视 VFX 级单向掠射擦伤：入口紧凑最深 → 沿航向自然衰减拖尾 + 外围柔和烟晕。"""
        x0, y0 = p0
        x1, y1 = p1
        pad = 160
        bx0, bx1 = max(0, int(min(x0, x1) - pad)), min(W, int(max(x0, x1) + pad + 180))
        by0, by1 = max(0, int(min(y0, y1) - pad)), min(H, int(max(y0, y1) + pad))

        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        dx, dy = x1 - x0, y1 - y0
        L = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / L, dy / L
        # 沿轨迹坐标 s (0..L) 与法向距离 n_d
        s = (xx - x0) * ux + (yy - y0) * uy
        n_d = np.abs(-(xx - x0) * uy + (yy - y0) * ux)
        t = np.clip(s / L, 0.0, 1.0)
        in_len = (s >= -18.0) & (s <= L * 1.15)

        n1 = self.fbm[by0:by1, bx0:bx1]
        n2 = self.fbm2[by0:by1, bx0:bx1]

        # 单向衰减包络：t=0.05 入口最猛最宽，向 t=1.0 线性衰减成极细划痕！
        entry = np.clip((s + 12.0) / 24.0, 0.0, 1.0)
        taper = np.clip(1.0 - t, 0.0, 1.0) ** 1.35
        w_eff = half_w * entry * (0.12 + 0.95 * taper)

        # ① 最外层柔和淡炭黑气化烟晕（沿 +X 气流自然拖淡扩散，绝不生硬！）
        smoke_w = np.maximum(14.0, w_eff * (4.8 + 2.8 * n1))
        smoke_t = np.clip((s + 20.0) / (L * 1.35), 0.0, 1.0)
        smoke_env = np.clip(1.0 - smoke_t, 0.0, 1.0) ** 0.9 * np.clip((s + 22.0) / 36.0, 0.0, 1.0)
        smoke = np.exp(-((n_d / smoke_w) ** 1.6)) * smoke_env * (0.35 + 0.65 * n1) * 0.58
        sm = np.zeros((H, W), dtype=np.float32)
        sm[by0:by1, bx0:bx1] = smoke
        self.blend(sm, (18.0, 16.0, 16.0), h=None, met=0.04, rou=0.88)

        # ② 锯齿崩漆：窄米灰底漆边 + 裸冷钛钢
        dj = n_d + (n2 - 0.5) * w_eff * 2.1 + (n1 - 0.5) * w_eff * 0.9
        pm = np.zeros((H, W), dtype=np.float32)
        pm[by0:by1, bx0:bx1] = ((dj < w_eff * 1.55) & (dj >= w_eff * 1.02) & in_len & (taper > 0.15) & (n2 > 0.42)).astype(np.float32) * 0.85
        self.blend(pm, (162.0, 154.0, 136.0), h=0.45, met=0.06, rou=0.66)

        stm = np.zeros((H, W), dtype=np.float32)
        stm[by0:by1, bx0:bx1] = ((dj < w_eff * 1.08) & in_len & (taper > 0.08)).astype(np.float32) * 0.94
        self.blend(stm, (124.0, 130.0, 140.0), h=0.38, met=0.92, rou=0.24)

        # ③ 入口高热氧化微边 + 深熔细槽（只在前 55% 强烈，后半段消散成裸钢划痕）
        heat_env = np.clip(1.0 - t * 1.65, 0.0, 1.0)
        rim = np.exp(-((dj - w_eff * 0.72) / np.maximum(2.0, w_eff * 0.25)) ** 2) * heat_env * entry
        rm = np.zeros((H, W), dtype=np.float32)
        rm[by0:by1, bx0:bx1] = np.clip(rim * 0.75, 0.0, 1.0)
        self.blend(rm, (66.0, 56.0, 76.0), h=0.70, met=0.84, rou=0.28)

        core = np.clip(1.0 - (dj / np.maximum(1.8, w_eff * 0.55)) ** 2, 0.0, 1.0) * heat_env * entry
        cm = np.zeros((H, W), dtype=np.float32)
        cm[by0:by1, bx0:bx1] = core
        h_core = np.full((H, W), 0.50, dtype=np.float32)
        h_core[by0:by1, bx0:bx1] = 0.50 - 0.38 * core
        self.blend(cm, (42.0, 44.0, 50.0), h=None, met=0.86, rou=0.30)
        self.height = np.where(cm > 0.05, np.minimum(self.height, h_core), self.height)

    def add_jagged_shrapnel(self, cx, cy, length=26.0, width=7.0, angle_deg=-8.0):
        """精修动能弹片擦撞坑：细长尖锐锯齿崩边 + 拉长入射刮痕尾迹 + 柔和淡烟外晕（绝不圆滚滚）。"""
        pad = int(length * 3.5)
        bx0, bx1 = max(0, int(cx - pad)), min(W, int(cx + pad))
        by0, by1 = max(0, int(cy - pad)), min(H, int(cy + pad))
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        lx = (xx - cx) * ca + (yy - cy) * sa
        ly = -(xx - cx) * sa + (yy - cy) * ca
        n1 = self.fbm[by0:by1, bx0:bx1]
        n2 = self.fbm2[by0:by1, bx0:bx1]

        # 柔和淡烟外晕（向 +lx 下游飘淡）
        d_sm = np.hypot((lx - length * 0.65) / (length * 1.8), ly / (width * 2.8))
        sm = np.zeros((H, W), dtype=np.float32)
        sm[by0:by1, bx0:bx1] = (np.clip(1.0 - d_sm, 0.0, 1.0) ** 1.8) * (0.4 + 0.6 * n1) * 0.45
        self.blend(sm, (20.0, 18.0, 18.0), h=None, met=0.05, rou=0.84)

        # 锯齿崩漆轮廓（高权重 fbm2 打碎成不规则碎裂边）
        r_j = np.hypot(lx / (length * 0.52), ly / (width * 0.55)) + (n2 - 0.5) * 1.15 + (n1 - 0.5) * 0.45
        # 下游细锐金属刮痕尾迹
        streak = (lx >= 0.0) & (lx <= length * 1.8) & (np.abs(ly + (n2 - 0.5) * 3.5) <= np.maximum(0.9, width * 0.22 * (1.0 - lx / (length * 1.8))))

        pm = np.zeros((H, W), dtype=np.float32)
        pm[by0:by1, bx0:bx1] = ((r_j < 1.25) & (r_j >= 0.88) & (n2 > 0.44)).astype(np.float32) * 0.82
        self.blend(pm, (162.0, 154.0, 136.0), h=0.45, met=0.06, rou=0.66)

        km = np.zeros((H, W), dtype=np.float32)
        pit = np.clip(1.0 - (r_j / 0.88) ** 2, 0.0, 1.0)
        km[by0:by1, bx0:bx1] = np.maximum(pit, streak.astype(np.float32) * 0.78)
        self.blend(km, (122.0, 128.0, 138.0), h=0.22, met=0.92, rou=0.22)

    def add_field_repair_patch(self, p0, p1):
        """精修战地应急焊补板：45° 倒角凸起钢板台阶 + 不规则鱼鳞焊波纹 + 焊边烟熏 + REP-04（避开几何立柱）。"""
        x0, y0 = min(p0[0], p1[0]), min(p0[1], p1[1])
        x1, y1 = max(p0[0], p1[0]), max(p0[1], p1[1])
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        hx, hy = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
        ch = 24.0
        pad = 45
        bx0, bx1 = max(0, int(x0 - pad)), min(W, int(x1 + pad))
        by0, by1 = max(0, int(y0 - pad)), min(H, int(y1 + pad))
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)

        ax, ay = np.abs(xx - cx), np.abs(yy - cy)
        sd = np.maximum(np.maximum(ax - hx, ay - hy), ((ax - (hx - ch)) + (ay - (hy - ch)) - ch) * 0.70710678)
        n1 = self.fbm[by0:by1, bx0:bx1]
        n2 = self.fbm2[by0:by1, bx0:bx1]

        # 1) 焊边热熏暗晕
        sm = np.zeros((H, W), dtype=np.float32)
        sm[by0:by1, bx0:bx1] = np.exp(-((np.maximum(0.0, sd) / 22.0) ** 1.5)) * (sd > -2.0) * (0.45 + 0.55 * n1) * 0.65
        self.blend(sm, (22.0, 19.0, 18.0), h=None, met=0.06, rou=0.84)

        # 2) 凸起 45° 倒角灰底漆钢板本体（清晰台阶隆起 h=0.66！）
        t_bev = np.clip(-sd / 7.0, 0.0, 1.0)
        fm = np.zeros((H, W), dtype=np.float32)
        fm[by0:by1, bx0:bx1] = (sd <= 0.0).astype(np.float32) * 0.96
        h_plate = np.full((H, W), 0.50, dtype=np.float32)
        h_plate[by0:by1, bx0:bx1] = 0.50 + 0.16 * t_bev
        self.blend(fm, (120.0, 123.0, 118.0), h=None, met=0.22, rou=0.58)
        self.height = np.where(fm > 0.1, np.maximum(self.height, h_plate), self.height)

        # 3) 不规则鱼鳞焊道（周期波纹 + 噪波隆起 h=0.88！）
        ripple = 0.5 + 0.5 * np.sin((xx + yy) * 0.45 + n2 * 4.0)
        bead = np.exp(-((sd / 5.5) ** 2)) * (0.55 + 0.45 * ripple) * (0.65 + 0.35 * n2)
        wm = np.zeros((H, W), dtype=np.float32)
        wm[by0:by1, bx0:bx1] = np.clip(bead * 0.95, 0.0, 1.0)
        self.blend(wm, (96.0, 98.0, 104.0), h=0.88, met=0.82, rou=0.32)

        # 4) 手喷白色编号 REP-04
        txt_img = Image.new("L", (W, H), 0)
        dt = ImageDraw.Draw(txt_img)
        dt.text((x0 + 34, y0 + 26), "REP-04", fill=232, font=load_font(40))
        dt.text((x0 + 34, y0 + 74), "FIELD WELD // OK", fill=190, font=load_font(19))
        tm = (np.array(txt_img, dtype=np.float32) / 255.0) * (0.55 + 0.45 * self.fbm2)
        self.blend(tm, (224.0, 220.0, 210.0), h=None, met=0.0, rou=0.68)

    def add_neck_oil_leak_and_arc(self):
        rng = random.Random(20261204)
        oil_img = Image.new("L", (W, H), 0)
        do = ImageDraw.Draw(oil_img)
        for _ in range(20):
            px, py = refpx_to_img(rng.uniform(623.5, 634.0), rng.uniform(550.0, 560.0))
            length = rng.uniform(50, 200)
            w0 = rng.randint(5, 14)
            st = rng.randint(155, 240)
            for s in range(12):
                t0, t1 = s / 12.0, (s + 1) / 12.0
                do.line([(px, py + t0 * length), (px, py + t1 * length)],
                        fill=int(st * ((1.0 - t0) ** 1.15)), width=max(2, int(w0 * (1.0 - 0.35 * t0))))
        oil_m = np.array(oil_img.filter(ImageFilter.GaussianBlur(radius=2.8)), dtype=np.float32) / 255.0
        oil_m = np.clip(oil_m * (0.7 + 0.5 * self.fbm2), 0.0, 1.0)
        self.blend(oil_m * 0.92, (9.0, 10.0, 12.0), h=None, met=0.14, rou=0.08)

        ax, ay = refpx_to_img(619.5, 574.0)
        pad = 90
        bx0, bx1 = max(0, int(ax - pad)), min(W, int(ax + pad))
        by0, by1 = max(0, int(ay - pad)), min(H, int(ay + pad))
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        d = np.hypot((xx - ax) / 50.0, (yy - ay) / 65.0)
        am = np.zeros((H, W), dtype=np.float32)
        am[by0:by1, bx0:bx1] = (np.clip(1.0 - d * (0.7 + 0.55 * self.fbm[by0:by1, bx0:bx1]), 0.0, 1.0) ** 1.6) * 0.80
        self.blend(am, (15.0, 14.0, 15.0), h=None, met=0.04, rou=0.88)

    def save(self):
        rgba = np.zeros((H, W, 4), dtype=np.uint8)
        rgba[:, :, :3] = np.clip(self.col, 0, 255).astype(np.uint8)
        rgba[:, :, 3] = np.clip(self.alpha * 255.0, 0, 255).astype(np.uint8)
        p_col = os.path.join(OUT_DIR, "mid08_damage_col.png")
        Image.fromarray(rgba, "RGBA").save(p_col)

        h_img = Image.fromarray(np.clip(self.height * 255.0, 0, 255).astype(np.uint8), "L").filter(
            ImageFilter.GaussianBlur(radius=0.6)
        )
        m_img = Image.fromarray(np.clip(self.metal * 255.0, 0, 255).astype(np.uint8), "L")
        r_img = Image.fromarray(np.clip(self.rough * 255.0, 0, 255).astype(np.uint8), "L")
        p_data = os.path.join(OUT_DIR, "mid08_damage_data.png")
        Image.merge("RGB", (h_img, m_img, r_img)).save(p_data)
        print("GEN_DAMAGE_M6_OK", p_col, p_data)


def main():
    cv = DamageCanvas()

    # 焦点 1：迎流前缘单向掠射擦伤（入口紧凑深熔 → 近水平 7° 向后自然消散，彻底取代板心大黑斜纹！）
    cv.add_glancing_burn(refpx_to_img(413.5, 560.0), refpx_to_img(458.0, 566.5), half_w=11.5)

    # 焦点 2：迎流前上叠板与前缘锯齿弹片擦撞簇（拉长方向尾迹，绝不圆滚滚）
    hits = [
        (427.0, 524.0, 28, 6.5, -12),
        (440.0, 519.5, 34, 7.5, -13),
        (451.0, 526.0, 22, 5.5, -11),
        (422.0, 548.0, 26, 6.0, -7),
        (648.0, 623.0, 22, 5.5, -9),
        (655.0, 628.0, 18, 5.0, -10),
    ]
    for (rx, ry, L, Wd, ang) in hits:
        cv.add_jagged_shrapnel(*refpx_to_img(rx, ry), length=L, width=Wd, angle_deg=ang)

    # 焦点 3：band_02 应急焊补板右移避开几何立柱（x558..594）+ 45° 凸起台阶与鱼鳞焊道
    cv.add_field_repair_patch(refpx_to_img(558.0, 619.5), refpx_to_img(594.0, 635.0))

    # 焦点 4：连接颈 N3 液压管湿亮黑油渗漏 + N4/N5 电弧熏黑
    cv.add_neck_oil_leak_and_arc()

    cv.save()


if __name__ == "__main__":
    main()
