# -*- coding: utf-8 -*-
"""
tools/gen_phase1_crops.py —— 第一阶段主骨架（SPD_keel / FWD_wedge / ENG_housing）
三视工具实测读图核对图生成器（严守 AGENTS.md 证据纪律）

图例口径：
  - 青色（Cyan）    = 工具实测边界（背景色差剪影扫描 / 橙-深灰颜色阈值边界扫描）
  - 黄色（Yellow）  = 先验/推断分界建议（供老大红/绿线确认或修改，改完才写入 spec.py）
  - 白色标尺        = 原图像素坐标 (px) 与世界坐标 (Y / Z / X, m)

输出：
  - gate/crops/SPD_keel_read.png
  - gate/crops/FWD_wedge_read.png
  - gate/crops/ENG_housing_read.png
  - gate/crops/phase1_read_summary.json（实测关键像素与世界坐标摘要）
"""
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import spec

REF_PATH = os.path.join(ROOT, "spaceship_3view.jpg")
OUT_DIR = os.path.join(ROOT, "gate", "crops")
os.makedirs(OUT_DIR, exist_ok=True)

# 参考图坐标映射（与 gate/assemblies.json & spec.py 一致）
SIDE_X0, SIDE_X1, SIDE_Y0 = 64.0, 898.0, 458.0
TOP_X0, TOP_AXIS_Y = 62.0, 214.5
FRONT_CX, FRONT_Y0 = 1137.0, 459.0


def load_font(size):
    for path in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_T = load_font(18)
FONT_S = load_font(13)
FONT_XS = load_font(11)


def is_fg(arr, bg_rgb, thresh=22.0):
    """背景色差剪影掩膜（实测法 1：L1 RGB 差 > thresh）。"""
    diff = np.abs(arr.astype(np.float32) - bg_rgb[None, None, :]).sum(axis=2)
    return diff > thresh


def is_orange(arr):
    """橙色装甲掩膜（实测法 2：R>125 且 R-B>45 且 R-G>22）。"""
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    return (r > 125) & ((r - b) > 45) & ((r - g) > 22)


def is_dark_metal(arr, fg):
    """深灰金属结构掩膜（实测法 3：前景内非橙色且亮度 < 115）。"""
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    return fg & (~is_orange(arr)) & (lum < 115.0)


def scan_top_edge(mask, x0, x1, y0, y1):
    """逐列扫描最上前景像素 y（排除顶部水平虚线噪声：要求连续 ≥2 px 为前景）。"""
    pts = []
    for x in range(x0, x1 + 1):
        col = mask[y0:y1 + 1, x]
        hit = None
        for k in range(len(col) - 1):
            if col[k] and col[k + 1]:
                hit = y0 + k
                break
        if hit is not None:
            pts.append((x, hit))
    return pts


def scan_bot_edge(mask, x0, x1, y0, y1):
    """逐列扫描最下前景像素 y（连续 ≥2 px，过滤底标注线）。"""
    pts = []
    for x in range(x0, x1 + 1):
        col = mask[y0:y1 + 1, x]
        hit = None
        for k in range(len(col) - 1, 0, -1):
            if col[k] and col[k - 1]:
                hit = y0 + k
                break
        if hit is not None:
            pts.append((x, hit))
    return pts


def scan_left_edge(mask, x0, x1, y0, y1):
    pts = []
    for y in range(y0, y1 + 1):
        row = mask[y, x0:x1 + 1]
        hit = None
        for k in range(len(row) - 1):
            if row[k] and row[k + 1]:
                hit = x0 + k
                break
        if hit is not None:
            pts.append((hit, y))
    return pts


def crop_zoom(img, box, scale):
    x0, y0, x1, y1 = box
    sub = img.crop((x0, y0, x1, y1))
    return sub.resize(((x1 - x0) * scale, (y1 - y0) * scale), Image.Resampling.NEAREST)


def make_panel(ref_img, box, scale, title, margin_l=62, margin_t=36, margin_r=22, margin_b=32,
               tick_x=50, tick_y=20, x_world_fn=None, y_world_fn=None):
    x0, y0, x1, y1 = box
    z = crop_zoom(ref_img, box, scale)
    zw, zh = z.size
    pw = margin_l + zw + margin_r
    ph = margin_t + zh + margin_b
    canvas = Image.new("RGB", (pw, ph), (22, 24, 28))
    canvas.paste(z, (margin_l, margin_t))
    dr = ImageDraw.Draw(canvas)

    # 边框与标题
    dr.rectangle((margin_l - 1, margin_t - 1, margin_l + zw, margin_t + zh), outline=(95, 102, 112), width=1)
    dr.text((margin_l, 8), title, fill=(235, 240, 245), font=FONT_T)

    def to_xy(px, py):
        return (margin_l + (px - x0) * scale, margin_t + (py - y0) * scale)

    # X 刻度（底部）
    sx0 = int((x0 // tick_x + 1) * tick_x)
    for px in range(sx0, x1, tick_x):
        cx, _ = to_xy(px, y0)
        dr.line((cx, margin_t + zh, cx, margin_t + zh + 5), fill=(180, 188, 198), width=1)
        dr.line((cx, margin_t, cx, margin_t + zh), fill=(70, 75, 84), width=1)
        lbl = f"{px}"
        if x_world_fn is not None:
            lbl += f" ({x_world_fn(px):+.1f}m)"
        dr.text((cx - 22, margin_t + zh + 7), lbl, fill=(205, 212, 220), font=FONT_XS)

    # Y 刻度（左侧）
    sy0 = int((y0 // tick_y + 1) * tick_y)
    for py in range(sy0, y1, tick_y):
        _, cy = to_xy(x0, py)
        dr.line((margin_l - 5, cy, margin_l, cy), fill=(180, 188, 198), width=1)
        dr.line((margin_l, cy, margin_l + zw, cy), fill=(70, 75, 84), width=1)
        lbl = f"{py}"
        if y_world_fn is not None:
            lbl = f"{py}\n{y_world_fn(py):+.1f}m"
        dr.text((4, cy - 10), lbl, fill=(205, 212, 220), font=FONT_XS)

    return canvas, dr, to_xy


def draw_polyline(dr, to_xy, pts, color, width=2):
    if len(pts) < 2:
        return
    mapped = [to_xy(x, y) for x, y in pts]
    dr.line(mapped, fill=color, width=width)


def draw_dashed_line(dr, to_xy, p0, p1, color, width=2, dash=8):
    a = to_xy(*p0)
    b = to_xy(*p1)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = (dx * dx + dy * dy) ** 0.5
    if L < 1e-3:
        return
    n = max(1, int(L / (dash * 2)))
    for i in range(n + 1):
        t0 = min(1.0, (i * 2 * dash) / L)
        t1 = min(1.0, ((i * 2 + 1) * dash) / L)
        dr.line((a[0] + dx * t0, a[1] + dy * t0, a[0] + dx * t1, a[1] + dy * t1), fill=color, width=width)


def draw_box(dr, to_xy, x0, y0, x1, y1, color, width=2, label=None, label_pos="tl"):
    a = to_xy(x0, y0)
    b = to_xy(x1, y1)
    dr.rectangle((a[0], a[1], b[0], b[1]), outline=color, width=width)
    if label:
        tx, ty = (a[0] + 4, a[1] + 3) if label_pos == "tl" else (a[0] + 4, b[1] - 18)
        draw_tag(dr, tx, ty, label, color)


def draw_tag(dr, x, y, text, color):
    bb = dr.textbbox((x, y), text, font=FONT_S)
    dr.rectangle((bb[0] - 3, bb[1] - 2, bb[2] + 3, bb[3] + 2), fill=(18, 20, 24))
    dr.text((x, y), text, fill=color, font=FONT_S)


def stack_panels(panels, header_text, legend_text):
    W = max(p.width for p in panels)
    head_h = 58
    gap = 10
    H = head_h + sum(p.height for p in panels) + gap * len(panels) + 8
    out = Image.new("RGB", (W, H), (16, 18, 22))
    dr = ImageDraw.Draw(out)
    dr.text((16, 8), header_text, fill=(245, 248, 252), font=FONT_T)
    dr.text((16, 33), legend_text, fill=(190, 205, 218), font=FONT_S)
    y = head_h
    for p in panels:
        out.paste(p, (0, y))
        y += p.height + gap
    return out


def side_y_m(px):
    return spec.y_of(spec.t_of_px(px))


def side_z_m(py):
    return spec.z_of_px(py)


def top_x_m(py):
    return (TOP_AXIS_Y - py) * spec.M_PER_PX


def front_x_m(px):
    return (px - FRONT_CX) * spec.M_PER_PX


def main():
    ref_img = Image.open(REF_PATH).convert("RGB")
    arr = np.array(ref_img)
    # 取角落背景中值 RGB（避免压缩噪点）
    bg_rgb = np.median(arr[10:40, 10:40].reshape(-1, 3), axis=0)
    fg = is_fg(arr, bg_rgb, thresh=22.0)
    org = is_orange(arr)
    drk = is_dark_metal(arr, fg)

    summary = {"bg_rgb": [round(float(v), 1) for v in bg_rgb], "targets": {}}

    CYAN = (0, 240, 255)
    TEAL = (70, 255, 170)
    YEL = (255, 220, 40)
    MAG = (255, 105, 210)

    # ============================================================ 1. SPD_keel 三视核对图
    # Side view: x=120..860, y=450..538 (scale 2)
    p1, d1, xy1 = make_panel(
        ref_img, (120, 450, 860, 538), scale=2,
        title="1A. SIDE VIEW (x=120..860, y=450..538, 2x) — 顶缘轮廓与橙/深灰分界",
        tick_x=50, tick_y=20, x_world_fn=side_y_m, y_world_fn=side_z_m,
    )
    spd_top_edge = scan_top_edge(fg, 130, 850, 452, 530)
    # 实测：每列橙色甲板最上沿（区分黑色背脊与下方橙色上甲板）
    spd_org_top = scan_top_edge(org, 130, 680, 465, 535)
    draw_polyline(d1, xy1, spd_top_edge, CYAN, width=2)
    draw_polyline(d1, xy1, spd_org_top, TEAL, width=2)
    # 先验标注（黄）
    draw_box(d1, xy1, 300, 467, 396, 483, YEL, width=2, label="先验 SPD_ring/dome (x300-396, 露出<=8%H)")
    draw_dashed_line(d1, xy1, (505, 454), (505, 530), YEL, width=2)
    draw_dashed_line(d1, xy1, (585, 454), (585, 530), YEL, width=2)
    draw_tag(d1, *xy1(508, 454), "先验爬坡段 x505-585", YEL)
    draw_dashed_line(d1, xy1, (781, 454), (781, 530), YEL, width=2)
    draw_tag(d1, *xy1(630, 462), "实测最高顶缘 y458 (Z=+6.71m)", CYAN)
    draw_tag(d1, *xy1(414, 508), "青绿=实测橙色上甲顶缘 / 下接08顶y503", TEAL)

    # Top view: x=120..860, y=130..300 (scale 2)
    p2, d2, xy2 = make_panel(
        ref_img, (120, 130, 860, 300), scale=2,
        title="1B. TOP VIEW (x=120..860, y=130..300, 2x) — 中轴深灰脊柱宽度与圆环定位",
        tick_x=50, tick_y=25, x_world_fn=side_y_m, y_world_fn=top_x_m,
    )
    # 实测：中轴附近（y 145..214 上半边）深灰脊柱外缘
    spd_dark_upper = []
    for x in range(295, 845):
        # 从中轴 y=214 向上找深灰脊柱连续外缘（避开孤立噪点）
        col_d = drk[150:215, x]
        # 找自上而下第一个深灰像素
        ys = np.nonzero(col_d)[0]
        if len(ys) >= 4:
            spd_dark_upper.append((x, 150 + int(ys[0])))
    draw_polyline(d2, xy2, spd_dark_upper, CYAN, width=2)
    draw_dashed_line(d2, xy2, (125, 214.5), (855, 214.5), (255, 255, 255), width=1)
    draw_tag(d2, *xy2(132, 218), "对称中轴 y=214.5 (X=0)", (230, 235, 240))
    # 圆环先验圈（按对称中轴 y=214.5 对齐；assemblies.json 原记 207 偏上 ~7.5px）
    cx, cy = xy2(345, 214.5)
    rr = 42 * 2
    d2.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=YEL, width=2)
    draw_tag(d2, cx + 10, cy - rr - 18, "先验 SPD_ring (345,214.5) r=42px (~2.31m)", YEL)
    draw_box(d2, xy2, 505, 191, 596, 238, YEL, width=2, label="先验散热栅 x505-596")
    draw_box(d2, xy2, 688, 193, 782, 236, YEL, width=2, label="先验尾管束 x688-782")
    # 标注 4 个截面站位
    for sx, sname in ((345, "S1"), (460, "S2"), (620, "S3"), (780, "S4")):
        draw_dashed_line(d2, xy2, (sx, 142), (sx, 288), MAG, width=1)
        draw_tag(d2, *xy2(sx + 2, 136), sname, MAG)

    # Front view: x=1010..1264, y=452..535 (scale 4)
    p3, d3, xy3 = make_panel(
        ref_img, (1010, 452, 1264, 535), scale=4,
        title="1C. FRONT VIEW 顶部脊柱区 (x=1010..1264, y=452..535, 4x) — 正视脊柱高宽与斜肩",
        tick_x=30, tick_y=20, x_world_fn=front_x_m, y_world_fn=side_z_m,
    )
    fr_top = scan_top_edge(fg, 1020, 1254, 454, 530)
    draw_polyline(d3, xy3, fr_top, CYAN, width=2)
    draw_dashed_line(d3, xy3, (FRONT_CX, 454), (FRONT_CX, 532), (255, 255, 255), width=1)
    draw_box(d3, xy3, 1085, 459, 1189, 488, YEL, width=2, label="先验 SPD_keel 正视截面投影 (半宽~2.86m)")
    draw_tag(d3, *xy3(1018, 462), "左上/右上深灰角=后方引擎上倾进气口(ENG)", MAG)

    spd_sheet = stack_panels(
        [p1, p2, p3],
        "Phase 1 参考核对图 #1：SPD_keel（中轴脊柱主龙骨）— 改 spec.py 前请老大确认/画红绿线",
        "图例：青色=工具实测剪影/深灰边界 | 青绿=实测橙甲顶缘 | 黄色=先验分区与特征位置（待核） | 品红=拟定截面站位",
    )
    spd_path = os.path.join(OUT_DIR, "SPD_keel_read.png")
    spd_sheet.save(spd_path)

    # 记录 SPD 实测抽样点
    spd_samples = {}
    top_dict = dict(spd_top_edge)
    dark_dict = dict(spd_dark_upper)
    for sx in (150, 250, 345, 415, 505, 585, 650, 750, 820):
        yt = top_dict.get(sx)
        yd = dark_dict.get(sx)
        spd_samples[str(sx)] = {
            "y_world_m": round(side_y_m(sx), 3),
            "side_top_px": yt,
            "z_top_m": round(side_z_m(yt), 3) if yt is not None else None,
            "top_dark_edge_px": yd,
            "x_dark_half_m": round(top_x_m(yd), 3) if yd is not None else None,
        }
    summary["targets"]["SPD_keel"] = {"image": spd_path, "samples": spd_samples}

    # ============================================================ 2. FWD_wedge 三视核对图
    p4, d4, xy4 = make_panel(
        ref_img, (52, 466, 430, 698), scale=3,
        title="2A. SIDE VIEW 舰首全段 (x=52..430, y=466..698, 3x) — 实测外廓与总成分界",
        tick_x=40, tick_y=25, x_world_fn=side_y_m, y_world_fn=side_z_m,
    )
    fwd_top = scan_top_edge(fg, 62, 422, 470, 620)
    fwd_bot = scan_bot_edge(fg, 62, 422, 480, 691)
    fwd_org_top = scan_top_edge(org, 62, 422, 470, 640)
    draw_polyline(d4, xy4, fwd_top, CYAN, width=2)
    draw_polyline(d4, xy4, fwd_bot, CYAN, width=2)
    draw_polyline(d4, xy4, fwd_org_top, TEAL, width=2)
    # 清晰标出 FWD_wedge 与 CPK / POD_A1A / FWD_jaw / FWD_sensor 的分界建议
    draw_box(d4, xy4, 64, 483, 200, 560, YEL, width=2, label="CPK 驾驶舱+顶檐 (x64-200)")
    draw_box(d4, xy4, 200, 474, 414, 540, YEL, width=2, label="FWD_wedge 舰首上肩甲主体 (x200-414)")
    draw_box(d4, xy4, 190, 520, 299, 645, MAG, width=2, label="POD_A1A 前外挂舱 (B5)", label_pos="bl")
    draw_box(d4, xy4, 86, 558, 190, 628, YEL, width=2, label="FWD_chin/sensor 下颌传感舱", label_pos="bl")
    draw_box(d4, xy4, 148, 636, 314, 692, MAG, width=1, label="POD_lower 腹下外挂/起落架", label_pos="bl")
    draw_dashed_line(d4, xy4, (414, 470), (414, 690), (255, 255, 255), width=2)
    draw_tag(d4, *xy4(375, 675), "08前端 x414", (255, 255, 255))

    p5, d5, xy5 = make_panel(
        ref_img, (52, 72, 430, 356), scale=3,
        title="2B. TOP VIEW 舰首全段 (x=52..430, y=72..356, 3x) — 俯视梯形收分实测",
        tick_x=40, tick_y=30, x_world_fn=side_y_m, y_world_fn=top_x_m,
    )
    fwd_plan_top = scan_top_edge(fg, 60, 422, 75, 210)
    fwd_plan_org = scan_top_edge(org, 60, 422, 75, 210)
    draw_polyline(d5, xy5, fwd_plan_top, CYAN, width=2)
    draw_polyline(d5, xy5, fwd_plan_org, TEAL, width=2)
    draw_dashed_line(d5, xy5, (55, 214.5), (426, 214.5), (255, 255, 255), width=1)
    draw_dashed_line(d5, xy5, (200, 78), (200, 350), YEL, width=2)
    draw_dashed_line(d5, xy5, (414, 78), (414, 350), (255, 255, 255), width=2)
    draw_tag(d5, *xy5(68, 120), "实测舰首最窄半宽(x64) -> 阶梯扩宽至x414", CYAN)
    draw_tag(d5, *xy5(188, 92), "POD_A1A 外凸 (x190-299)", MAG)

    p6, d6, xy6 = make_panel(
        ref_img, (950, 452, 1324, 698), scale=3,
        title="2C. FRONT VIEW 真正视图全貌 (x=950..1324, y=452..698, 3x) — 各总成正面分区确认",
        tick_x=40, tick_y=30, x_world_fn=front_x_m, y_world_fn=side_z_m,
    )
    fr_all_top = scan_top_edge(fg, 956, 1318, 455, 680)
    fr_all_bot = scan_bot_edge(fg, 956, 1318, 460, 691)
    draw_polyline(d6, xy6, fr_all_top, CYAN, width=2)
    draw_polyline(d6, xy6, fr_all_bot, CYAN, width=2)
    draw_dashed_line(d6, xy6, (FRONT_CX, 454), (FRONT_CX, 695), (255, 255, 255), width=1)
    # 标出已确认正视分区（右半 +X 为示例，对称）
    draw_box(d6, xy6, 1137, 483, 1206, 560, YEL, width=2, label="CPK 驾驶舱右半")
    draw_box(d6, xy6, 1206, 520, 1270, 646, MAG, width=2, label="DUC 竖排涵道(右)", label_pos="bl")
    draw_box(d6, xy6, 1272, 502, 1315, 646, TEAL, width=2, label="MID 08 C壳")
    draw_box(d6, xy6, 1137, 562, 1204, 636, YEL, width=2, label="FWD_sensor 下颌", label_pos="bl")
    draw_box(d6, xy6, 1137, 636, 1196, 692, MAG, width=1, label="腹下框架", label_pos="bl")

    fwd_sheet = stack_panels(
        [p4, p5, p6],
        "Phase 1 参考核对图 #2：FWD_wedge（舰首主楔形 + 正视图总成分区确认）— 改 spec.py 前请老大确认",
        "图例：青色=工具实测剪影外廓 | 青绿=实测橙甲轮廓 | 黄色=FWD/CPK 分界先验（待核） | 品红=相邻总成(POD/DUC)避让区",
    )
    fwd_path = os.path.join(OUT_DIR, "FWD_wedge_read.png")
    fwd_sheet.save(fwd_path)

    fwd_samples = {}
    ft_d, fb_d, fp_d = dict(fwd_top), dict(fwd_bot), dict(fwd_plan_org)
    for sx in (64, 80, 120, 162, 200, 264, 340, 414):
        yt, yb, yp = ft_d.get(sx), fb_d.get(sx), fp_d.get(sx)
        fwd_samples[str(sx)] = {
            "y_world_m": round(side_y_m(sx), 3),
            "side_top_px": yt,
            "z_top_m": round(side_z_m(yt), 3) if yt is not None else None,
            "side_bot_px": yb,
            "z_bot_m": round(side_z_m(yb), 3) if yb is not None else None,
            "plan_org_y_px": yp,
            "x_org_half_m": round(top_x_m(yp), 3) if yp is not None else None,
        }
    summary["targets"]["FWD_wedge"] = {"image": fwd_path, "samples": fwd_samples}

    # ============================================================ 3. ENG_housing 三视核对图
    p7, d7, xy7 = make_panel(
        ref_img, (625, 452, 910, 698), scale=3,
        title="3A. SIDE VIEW 尾部推进总成 (x=625..910, y=452..698, 3x) — 与 08 端盖衔接及分层",
        tick_x=30, tick_y=25, x_world_fn=side_y_m, y_world_fn=side_z_m,
    )
    eng_top = scan_top_edge(fg, 635, 902, 455, 650)
    eng_bot = scan_bot_edge(fg, 635, 902, 460, 691)
    draw_polyline(d7, xy7, eng_top, CYAN, width=2)
    draw_polyline(d7, xy7, eng_bot, CYAN, width=2)
    draw_dashed_line(d7, xy7, (666, 456), (666, 692), (255, 255, 255), width=2)
    draw_tag(d7, *xy7(628, 675), "08端盖后缘 x666", (255, 255, 255))
    draw_box(d7, xy7, 670, 458, 882, 540, YEL, width=2, label="ENG_upper 上斜引擎舱(黑+橙, x670-882)")
    draw_box(d7, xy7, 725, 523, 855, 645, YEL, width=2, label="ENG_housing 主侧推进舱 A1.A (x725-855)", label_pos="bl")
    draw_box(d7, xy7, 855, 518, 898, 645, MAG, width=2, label="尾喷/尾块 x855-898", label_pos="bl")
    draw_box(d7, xy7, 652, 642, 855, 692, MAG, width=2, label="AUX_module 腹侧副推/滑撬 (B9)", label_pos="bl")

    p8, d8, xy8 = make_panel(
        ref_img, (625, 48, 910, 380), scale=3,
        title="3B. TOP VIEW 尾部推进总成 (x=625..910, y=48..380, 3x) — 对称双引擎组与中轴间距",
        tick_x=30, tick_y=30, x_world_fn=side_y_m, y_world_fn=top_x_m,
    )
    eng_p_top = scan_top_edge(fg, 635, 902, 52, 210)
    eng_p_org = scan_top_edge(org, 635, 902, 52, 210)
    draw_polyline(d8, xy8, eng_p_top, CYAN, width=2)
    draw_polyline(d8, xy8, eng_p_org, TEAL, width=2)
    draw_dashed_line(d8, xy8, (630, 214.5), (905, 214.5), (255, 255, 255), width=1)
    draw_box(d8, xy8, 678, 86, 894, 152, YEL, width=2, label="ENG_upper 橙+黑上舱 (X≈3.4..7.1m)")
    draw_box(d8, xy8, 725, 55, 896, 86, MAG, width=2, label="ENG_housing 外侧黑舱 (X≈7.1..8.8m)")
    draw_box(d8, xy8, 666, 156, 855, 273, TEAL, width=1, label="SPD_keel 脊柱尾端 (X<=3.2m)")

    eng_sheet = stack_panels(
        [p7, p8],
        "Phase 1 参考核对图 #3：ENG_housing（尾部对称双引擎舱总成）— 改 spec.py 前请老大确认",
        "图例：青色=工具实测剪影外廓 | 青绿=实测橙甲轮廓/脊柱区 | 黄色=ENG 上/下主舱分界先验 | 品红=尾块/AUX 避让区",
    )
    eng_path = os.path.join(OUT_DIR, "ENG_housing_read.png")
    eng_sheet.save(eng_path)

    eng_samples = {}
    et_d, eb_d, ep_d = dict(eng_top), dict(eng_bot), dict(eng_p_top)
    for sx in (666, 685, 725, 780, 825, 855, 882, 896):
        yt, yb, yp = et_d.get(sx), eb_d.get(sx), ep_d.get(sx)
        eng_samples[str(sx)] = {
            "y_world_m": round(side_y_m(sx), 3),
            "side_top_px": yt,
            "z_top_m": round(side_z_m(yt), 3) if yt is not None else None,
            "side_bot_px": yb,
            "z_bot_m": round(side_z_m(yb), 3) if yb is not None else None,
            "plan_outer_y_px": yp,
            "x_outer_half_m": round(top_x_m(yp), 3) if yp is not None else None,
        }
    summary["targets"]["ENG_housing"] = {"image": eng_path, "samples": eng_samples}

    sum_path = os.path.join(OUT_DIR, "phase1_read_summary.json")
    with open(sum_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("DSH_RESULT " + json.dumps({
        "ok": True,
        "images": [spd_path, fwd_path, eng_path],
        "summary_json": sum_path,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
