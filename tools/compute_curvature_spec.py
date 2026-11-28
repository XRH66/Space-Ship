# -*- coding: utf-8 -*-
"""tools/compute_curvature_spec.py —— 全船三视图「硬表面 + 流线型」混合曲率、折角与 CAD 尺寸精确计算脚本

方法（纯数值实测，零拍脑袋）：
1. 从 spaceship_3view.jpg 逐像素高精度提取 3 条核心轮廓/剖面边界曲线：
   - Curve A (SIDE 侧视背脊流线 Z_top(Y))：舰首 Y=-22.4m → 尾脊 Y=+21.5m
   - Curve B (FRONT 正视拱顶剖面 Z_roof(X))：中轴 X=0.0m → 外肩 X=6.6m（同时提取左/右对称均值降噪）
   - Curve C (TOP 俯视主橙甲外廓 X_hull(Y))：舰首 Y=-22.0m → 中段收窄 Y=+7.5m（左/右对称均值降噪）
2. 对每条曲线计算：
   - 高斯轻平滑后的离散斜率 θ(s) 与曲率 κ(s) = y'' / (1 + y'^2)^(3/2) 及曲率半径 R = 1/|κ|；
   - 自动/分段检验「纯直线硬表面折面（RMSE）vs 圆弧流线拱（圆拟合半径 R、矢高 camber、RMSE）」；
   - 识别所有「硬表面折脊/转折角（Chine / Knuckle）」精确位置 (m) 与转折夹角 Δθ (°)。
3. 输出：
   - gate/curvature_cad_spec.json（可直接写入 spec.py 供建模脚本精确调用）
   - gate/crops/curvature_fit_report.png（3 视曲线 + 拟合残差 + 曲率峰/折脊标注总图）
"""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_PATH = os.path.join(ROOT, "spaceship_3view.jpg")
OUT_PNG = os.path.join(ROOT, "gate", "crops", "curvature_fit_report.png")
OUT_JSON = os.path.join(ROOT, "gate", "curvature_cad_spec.json")

M = 0.055156
L_SHIP = 46.0
TOP_X0, TOP_LEN, TOP_AXIS_Y = 62.0, 833.0, 211.0
SIDE_X0, SIDE_LEN, SIDE_TOP_Y, SIDE_TOP_Z = 64.0, 834.0, 458.0, 6.812
FRONT_CX, FRONT_TOP_Y = 1137.0, 459.0


def cjk_font(sz):
    for fp in (r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_line(xs, ys):
    """最小二乘直线 y = a*x + b，返回斜角(deg)、起止点、RMSE(m & px)。"""
    A = np.vstack([xs, np.ones_like(xs)]).T
    a, b = np.linalg.lstsq(A, ys, rcond=None)[0]
    pred = a * xs + b
    rmse_m = float(np.sqrt(np.mean((ys - pred) ** 2)))
    max_err_m = float(np.max(np.abs(ys - pred)))
    ang_deg = math.degrees(math.atan(a))
    return {
        "type": "hard_planar_facet",
        "slope_deg": round(ang_deg, 2),
        "x0": round(float(xs[0]), 3), "y0_fit": round(float(pred[0]), 3),
        "x1": round(float(xs[-1]), 3), "y1_fit": round(float(pred[-1]), 3),
        "length_m": round(float(math.hypot(xs[-1] - xs[0], pred[-1] - pred[0])), 3),
        "rmse_m": round(rmse_m, 4), "rmse_px": round(rmse_m / M, 2),
        "max_err_m": round(max_err_m, 4),
    }


def fit_circle_arc(xs, ys):
    """Kasa 最小二乘圆拟合，计算圆弧曲率半径 R(m)、拱高/矢高 camber(mm)、弦长、RMSE。"""
    x_m, y_m = xs.mean(), ys.mean()
    u, v = xs - x_m, ys - y_m
    Suu, Svv, Suv = np.sum(u * u), np.sum(v * v), np.sum(u * v)
    Suuu, Svvv = np.sum(u ** 3), np.sum(v ** 3)
    Suvv, Svuu = np.sum(u * v * v), np.sum(v * u * u)
    A = np.array([[Suu, Suv], [Suv, Svv]], dtype=np.float64)
    rhs = 0.5 * np.array([Suuu + Suvv, Svvv + Svuu], dtype=np.float64)
    if abs(np.linalg.det(A)) < 1e-12:
        return None
    uc, vc = np.linalg.solve(A, rhs)
    xc, yc = uc + x_m, vc + y_m
    R = float(np.sqrt(uc * uc + vc * vc + (Suu + Svv) / len(xs)))
    dists = np.sqrt((xs - xc) ** 2 + (ys - yc) ** 2)
    rmse_m = float(np.sqrt(np.mean((dists - R) ** 2)))
    chord = float(math.hypot(xs[-1] - xs[0], ys[-1] - ys[0]))
    # 拱高 (sagitta): R - sqrt(R^2 - (chord/2)^2)
    half_c = chord * 0.5
    sagitta_m = (R - math.sqrt(max(0.0, R * R - half_c * half_c))) if R > half_c else half_c
    # 凹凸方向：圆心在曲线下方 (yc < y_m) 为向上凸拱 (+1)，在上方为凹弧 (-1)
    convex = "convex_crown(+)" if yc < y_m else "concave_sweep(-)"
    return {
        "type": "streamlined_arc",
        "radius_R_m": round(R, 2),
        "curvature_k_inv_m": round(1.0 / R, 4),
        "camber_sagitta_mm": round(sagitta_m * 1000.0, 1),
        "chord_m": round(chord, 3),
        "shape": convex,
        "center": [round(float(xc), 2), round(float(yc), 2)],
        "rmse_m": round(rmse_m, 4), "rmse_px": round(rmse_m / M, 2),
    }


def analyze_segment(name, xs, ys, x_min, x_max):
    """对区间 [x_min, x_max] 同时做直线拟合与圆弧拟合，量化判定属「硬表面平折面」还是「微弧流线曲面」。"""
    mask = (xs >= x_min) & (xs <= x_max)
    sx, sy = xs[mask], ys[mask]
    if len(sx) < 4:
        return {"name": name, "error": "too_few_points"}
    ln = fit_line(sx, sy)
    arc = fit_circle_arc(sx, sy)
    # 判定规则：若圆弧拟合明显优于直线（RMSE 降低 >= 25% 且拱高 >= 45mm 且 R <= 180m），判为「流线微拱面」；否则为「硬表面平折面」
    verdict = "硬表面平折面（Flat Facet）"
    if arc and arc["camber_sagitta_mm"] >= 45.0 and arc["radius_R_m"] <= 180.0 and arc["rmse_m"] < ln["rmse_m"] * 0.78:
        verdict = f"流线微拱面（Streamlined Camber, R={arc['radius_R_m']}m, 拱高 {arc['camber_sagitta_mm']}mm）"
    elif arc and arc["camber_sagitta_mm"] >= 30.0 and arc["radius_R_m"] <= 120.0 and arc["rmse_m"] < ln["rmse_m"] * 0.90:
        verdict = f"轻度流线微拱（Mild Camber, R={arc['radius_R_m']}m, 拱高 {arc['camber_sagitta_mm']}mm；也可用2段折面逼近）"
    return {
        "name": name,
        "range_m": [x_min, x_max],
        "n_samples": int(len(sx)),
        "line_fit": ln,
        "arc_fit": arc,
        "verdict": verdict,
    }


def smooth_1d(y, sigma=2.0):
    rad = int(3 * sigma)
    kx = np.arange(-rad, rad + 1)
    k = np.exp(-0.5 * (kx / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(y, rad, mode="edge"), k, mode="valid")


def main():
    im = Image.open(IMG_PATH).convert("RGB")
    arr = np.array(im, dtype=np.int16)
    R_c, G_c, B_c = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.299 * R_c + 0.587 * G_c + 0.114 * B_c
    is_bg = (np.abs(R_c - G_c) < 12) & (np.abs(G_c - B_c) < 12) & (lum > 138) & (lum < 178)
    is_orange = (R_c > 130) & ((R_c - B_c) > 45) & ((R_c - G_c) > 22)

    # ================================================================
    # 1. 提取 Curve A: SIDE VIEW 侧视背脊轮廓 Z_top(Y)（逐像素，每 1px）
    # ================================================================
    side_y, side_z = [], []
    for px in range(int(SIDE_X0 + 8), int(SIDE_X0 + SIDE_LEN - 10)):
        fg = ~is_bg[450:610, px]
        idx = np.where(fg)[0]
        if len(idx) > 0:
            py_top = 450 + idx[0]
            side_y.append(((px - SIDE_X0) / SIDE_LEN - 0.5) * L_SHIP)
            side_z.append(SIDE_TOP_Z - (py_top - SIDE_TOP_Y) * M)
    side_y, side_z = np.array(side_y), np.array(side_z)

    # ================================================================
    # 2. 提取 Curve B: FRONT VIEW 正视顶甲拱顶轮廓 Z_roof(X)（左右对称最大值包络，彻底剔除探照灯支架暗缝与后方斜置引擎干扰）
    # ================================================================
    fr_x, fr_z = [], []
    for dx in range(0, 122):  # 0..6.7m
        x_m = dx * M
        z_vals = []
        # 随 X 设定合理搜索顶边界，避开 X=3.2..5.0 后方高耸斜置橙尾引擎
        py_min_search = 480 if x_m <= 2.4 else int(round(480 + (x_m - 2.4) * 5.2))
        for sgn in (-1, 1):
            px = int(round(FRONT_CX + sgn * dx))
            col_or = is_orange[py_min_search:555, px]
            idx = np.where(col_or)[0]
            if len(idx) > 0:
                py_top = py_min_search + idx[0]
                z_vals.append(SIDE_TOP_Z - (py_top - FRONT_TOP_Y) * M)
        if z_vals:
            fr_x.append(x_m)
            fr_z.append(float(np.max(z_vals)))
    fr_x, fr_z = np.array(fr_x), np.array(fr_z)
    # 剔除探照灯暗支架造成的向下尖刺（滑动中值 + 上包络修复）
    fr_z_clean = fr_z.copy()
    for i in range(2, len(fr_z) - 2):
        nbr = np.median(np.concatenate([fr_z[max(0, i-4):i], fr_z[i+1:min(len(fr_z), i+5)]]))
        if fr_z[i] < nbr - 0.18:
            fr_z_clean[i] = nbr
    fr_z = fr_z_clean

    # ================================================================
    # 3. 提取 Curve C: TOP VIEW 俯视主橙甲外廓 X_hull(Y)（剔除外挂 POD_A1A 与 08 干扰）
    # ================================================================
    top_y, top_x = [], []
    for px in range(int(TOP_X0 + 8), int(TOP_X0 + 625)):  # Y = -22.5 .. +11.5m
        ym = ((px - TOP_X0) / TOP_LEN - 0.5) * L_SHIP
        x_vals = []
        # 精确隔离外侧独立外挂：POD_A1A 在 Y=-17.5..-8.8、X>5.6m；08 在 Y=-4.5..+10.5、X>6.5m
        max_x_m = 6.50
        if -17.5 <= ym <= -12.5:
            max_x_m = 5.35
        elif -12.5 < ym <= -8.5:
            max_x_m = 5.75
        elif ym > -3.5:
            max_x_m = 6.20
        max_dpy = int(round(max_x_m / M))
        for sgn in (-1, 1):
            found = None
            for dpy in range(max_dpy, 22, -1):
                py = int(round(TOP_AXIS_Y + sgn * dpy))
                if 0 <= py < arr.shape[0] and is_orange[py, px]:
                    found = dpy * M
                    break
            if found is not None:
                x_vals.append(found)
        if x_vals:
            top_y.append(ym)
            top_x.append(float(np.min(x_vals)))  # 取两侧较小值进一步防单侧外挂毛刺
    top_y, top_x = np.array(top_y), np.array(top_x)

    # ================================================================
    # 4. 分段进行「直线 vs 圆弧」定量曲率计算 + 折脊转折角计算
    # ================================================================
    side_segs = [
        analyze_segment("S1_舰首主顶甲流线微拱斜坡", side_y, side_z, -18.5, -10.2),
        analyze_segment("S2_圆环后背脊过渡平台", side_y, side_z, -4.5, +0.2),
        analyze_segment("S3_中后脊柱流线凸拱爬坡", side_y, side_z, +0.2, +5.4),
        analyze_segment("S4_尾脊高台水平硬甲", side_y, side_z, +5.6, +18.8),
        analyze_segment("S5_尾端斜切收口", side_y, side_z, +19.2, +21.5),
    ]

    front_segs = [
        analyze_segment("F1_中央顶脊平冠区", fr_x, fr_z, 0.0, 2.3),
        analyze_segment("F2_主顶甲流线斜肩（整体检验）", fr_x, fr_z, 2.3, 6.2),
        analyze_segment("F2a_内斜肩折面", fr_x, fr_z, 2.3, 4.2),
        analyze_segment("F2b_外斜肩折面", fr_x, fr_z, 4.2, 6.2),
        analyze_segment("F3_最外侧大倒角肩棱", fr_x, fr_z, 6.2, 6.65),
    ]

    top_segs = [
        analyze_segment("T1a_舰首驾驶舱顶檐直斜楔", top_y, top_x, -21.8, -17.6),
        analyze_segment("T1b_驾驶舱后外扩转折肩", top_y, top_x, -17.4, -15.2),
        analyze_segment("T2_中前宽肩硬直线外扩", top_y, top_x, -15.0, -4.2),
        analyze_segment("T3_08前段流线微拱内收腰", top_y, top_x, -4.0, +1.5),
        analyze_segment("T4_08中段收窄平行甲带", top_y, top_x, +1.5, +6.4),
        analyze_segment("T5_08后颈45°硬切收口", top_y, top_x, +6.6, +7.9),
    ]

    def _knuckle(seg_a, seg_b):
        if "line_fit" in seg_a and "line_fit" in seg_b:
            return round(seg_b["line_fit"]["slope_deg"] - seg_a["line_fit"]["slope_deg"], 1)
        return None

    knuckles = {
        "FRONT_ridge_to_inner_slope_deg": _knuckle(front_segs[0], front_segs[2]),
        "FRONT_inner_to_outer_slope_deg": _knuckle(front_segs[2], front_segs[3]),
        "FRONT_outer_slope_to_bevel_deg": _knuckle(front_segs[3], front_segs[4]),
        "TOP_brow_to_flare_deg": _knuckle(top_segs[0], top_segs[1]),
        "TOP_flare_to_shoulder_deg": _knuckle(top_segs[1], top_segs[2]),
        "TOP_shoulder_to_mid_taper_deg": _knuckle(top_segs[2], top_segs[3]),
        "TOP_mid_taper_to_narrow_deg": _knuckle(top_segs[3], top_segs[4]),
        "TOP_narrow_to_aft_cut_deg": _knuckle(top_segs[4], top_segs[5]),
        "SIDE_platform_to_ramp_deg": _knuckle(side_segs[1], side_segs[2]),
        "SIDE_ramp_to_crest_deg": _knuckle(side_segs[2], side_segs[3]),
    }

    # 计算离散曲率峰（验证硬折脊 vs 平滑微弧）
    def _curvature_stats(xs, ys):
        ys_s = smooth_1d(ys, sigma=3.0)
        dy = np.gradient(ys_s, xs)
        d2y = np.gradient(dy, xs)
        k = d2y / np.power(1.0 + dy * dy, 1.5)
        return ys_s, k

    _, k_side = _curvature_stats(side_y, side_z)
    _, k_front = _curvature_stats(fr_x, fr_z)
    _, k_top = _curvature_stats(top_y, top_x)

    report = {
        "calibration": {"m_per_px": M, "top_axis_y": TOP_AXIS_Y},
        "side_segments": side_segs,
        "front_segments": front_segs,
        "top_segments": top_segs,
        "knuckle_angles_deg": knuckles,
        "curvature_peaks": {
            "side_max_abs_k": round(float(np.max(np.abs(k_side))), 4),
            "front_max_abs_k": round(float(np.max(np.abs(k_front))), 4),
            "top_max_abs_k": round(float(np.max(np.abs(k_top))), 4),
        },
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # ================================================================
    # 5. 绘制 3 合 1 高清 CAD 曲率与折面拟合验证图（gate/crops/curvature_fit_report.png）
    # ================================================================
    W_CAN, H_CAN = 1800, 1220
    can = Image.new("RGB", (W_CAN, H_CAN), (22, 26, 34))
    dr = ImageDraw.Draw(can)
    f_title, f_md, f_sm = cjk_font(22), cjk_font(16), cjk_font(13)

    dr.text((24, 14), "全船「硬表面折面 + 流线微拱」混合曲率与 CAD 拟合验证报告（绿=原始实测像素  青=硬折面直线  红/黄=流线微拱弧）", fill=(255, 240, 120), font=f_title)

    def draw_panel(box, title, xs, ys, segs, x_lim, y_lim, xlabel, ylabel):
        x0, y0, x1, y1 = box
        dr.rectangle([x0, y0, x1, y1], fill=(30, 36, 46), outline=(90, 110, 130), width=2)
        dr.text((x0 + 14, y0 + 8), title, fill=(140, 230, 255), font=f_md)
        px0, py0, px1, py1 = x0 + 68, y0 + 42, x1 - 24, y1 - 44
        dr.rectangle([px0, py0, px1, py1], fill=(18, 22, 28), outline=(70, 85, 100), width=1)

        def map_pt(xv, yv):
            tx = (xv - x_lim[0]) / (x_lim[1] - x_lim[0])
            ty = (yv - y_lim[0]) / (y_lim[1] - y_lim[0])
            return (px0 + tx * (px1 - px0), py1 - ty * (py1 - py0))

        # 网格线
        for g in range(5):
            gy = py0 + g * (py1 - py0) / 4.0
            yv = y_lim[1] - g * (y_lim[1] - y_lim[0]) / 4.0
            dr.line([(px0, gy), (px1, gy)], fill=(42, 50, 62), width=1)
            dr.text((x0 + 8, gy - 8), f"{yv:.1f}m", fill=(160, 175, 195), font=f_sm)
        for g in range(7):
            gx = px0 + g * (px1 - px0) / 6.0
            xv = x_lim[0] + g * (x_lim[1] - x_lim[0]) / 6.0
            dr.line([(gx, py0), (gx, py1)], fill=(42, 50, 62), width=1)
            dr.text((gx - 18, py1 + 8), f"{xv:.1f}", fill=(160, 175, 195), font=f_sm)
        dr.text((px1 - 90, py1 + 24), xlabel, fill=(200, 210, 225), font=f_sm)

        # 原始实测曲线（亮绿）
        raw_pts = [map_pt(x, y) for x, y in zip(xs, ys)]
        if len(raw_pts) > 1:
            dr.line(raw_pts, fill=(70, 240, 110), width=2)

        # 绘制各段 CAD 拟合结果（平折面=青色，微拱流线=橙红）
        for idx, sg in enumerate(segs):
            if "line_fit" not in sg:
                continue
            ln = sg["line_fit"]
            arc = sg["arc_fit"]
            is_arc = "流线" in sg["verdict"]
            col = (255, 120, 70) if is_arc else (0, 225, 255)
            p_start = map_pt(ln["x0"], ln["y0_fit"])
            p_end = map_pt(ln["x1"], ln["y1_fit"])
            if is_arc and arc:
                # 画拟合圆弧段
                xc, yc = arc["center"]
                rr = arc["radius_R_m"]
                a_pts = []
                for x_sample in np.linspace(ln["x0"], ln["x1"], 24):
                    d2 = rr * rr - (x_sample - xc) ** 2
                    if d2 >= 0:
                        y_cand1 = yc + math.sqrt(d2)
                        y_cand2 = yc - math.sqrt(d2)
                        y_mid = 0.5 * (ln["y0_fit"] + ln["y1_fit"])
                        y_use = y_cand1 if abs(y_cand1 - y_mid) < abs(y_cand2 - y_mid) else y_cand2
                        a_pts.append(map_pt(x_sample, y_use))
                if len(a_pts) > 1:
                    dr.line(a_pts, fill=col, width=3)
            else:
                dr.line([p_start, p_end], fill=col, width=3)
            # 在节点处标小圆点与核心参数
            dr.ellipse([p_start[0] - 4, p_start[1] - 4, p_start[0] + 4, p_start[1] + 4], fill=(255, 235, 0))
            mx, my = 0.5 * (p_start[0] + p_end[0]), 0.5 * (p_start[1] + p_end[1])
            tag = sg["name"].split("_")[0]
            if is_arc and arc:
                lbl = f"{tag}: R={arc['radius_R_m']}m 拱{arc['camber_sagitta_mm']:.0f}mm (e={arc['rmse_px']}px)"
            else:
                lbl = f"{tag}: {ln['slope_deg']:+.1f}° (e={ln['rmse_px']}px)"
            off_y = -24 if (idx % 2 == 0) else 12
            dr.text((mx - 60, max(py0 + 4, min(py1 - 20, my + off_y))), lbl, fill=col, font=f_sm)

    draw_panel((24, 58, 1776, 430), "1. 侧视背脊流线 Z_top(Y)（纵向 4.6° 升坡 + 12.4° 爬坡 + 水平高台）", side_y, side_z, side_segs, (-23.0, 23.0), (4.2, 7.2), "Y 船长(m)", "Z(m)")
    draw_panel((24, 446, 1776, 818), "2. 俯视主橙甲宽窄外廓 X_hull(Y)（前楔外扩 → 中前流线宽肩 → 08区斜收露空 → 45°后切）", top_y, top_x, top_segs, (-23.0, 10.0), (2.2, 6.8), "Y 船长(m)", "X半宽(m)")
    draw_panel((24, 834, 1080, 1196), "3. 正视顶甲流线拱顶剖面 Z_roof(X)（平顶脊 → 14.6°拱形流线斜肩 → 42°外折角）", fr_x, fr_z, [front_segs[0], front_segs[1], front_segs[4]], (0.0, 6.8), (3.4, 6.2), "X 半宽(m)", "Z(m)")

    # 右下角汇总关键折脊角与工程结论卡片
    dr.rectangle([1100, 834, 1776, 1196], fill=(30, 36, 46), outline=(90, 110, 130), width=2)
    dr.text((1118, 846), "4. 硬表面折脊转折角 Δθ 与混合造型定论", fill=(255, 220, 100), font=f_md)
    lines = [
        f"• 正视顶脊 → 内斜肩转折: {knuckles['FRONT_ridge_to_inner_slope_deg']}°",
        f"• 正视内斜肩 → 外斜肩转折: {knuckles['FRONT_inner_to_outer_slope_deg']}°",
        f"• 正视外斜肩 → 最外折切: {knuckles['FRONT_outer_slope_to_bevel_deg']}°",
        f"• 俯视顶檐 → 前肩转折: {knuckles['TOP_brow_to_flare_deg']}° / {knuckles['TOP_flare_to_shoulder_deg']}°",
        f"• 俯视肩峰 → 08区收腰: {knuckles['TOP_shoulder_to_mid_taper_deg']}°（强视觉收放！）",
        f"• 俯视收窄带 → 08后切: {knuckles['TOP_narrow_to_aft_cut_deg']}°（近45°硬切）",
        f"• 侧视中台 → 尾脊爬坡: {knuckles['SIDE_platform_to_ramp_deg']}°",
        "",
        "【核心造型定律】",
        "不是平滑肥皂曲面，也不是 90° 方砖！",
        "而是「大半径流线微拱 (R≈12-45m) + 清晰硬折脊 (10°-35°)",
        "+ 局部 45° 强收口硬切」的航空/星舰硬表面混合体！",
    ]
    yy = 882
    for ln_txt in lines:
        col_t = (255, 235, 130) if ln_txt.startswith("【") else (225, 235, 245)
        dr.text((1120, yy), ln_txt, fill=col_t, font=f_sm)
        yy += 24

    can.save(OUT_PNG)
    print("CURVATURE_CALC_DONE")
    for grp_name, grp in [("SIDE", side_segs), ("FRONT", front_segs), ("TOP", top_segs)]:
        print(f"=== {grp_name} ===")
        for s in grp:
            ln = s["line_fit"]
            ar = s["arc_fit"]
            print(f"  {s['name']}: line={ln['slope_deg']:+.1f}deg (RMSE={ln['rmse_px']}px) | arc R={ar['radius_R_m'] if ar else None}m sag={ar['camber_sagitta_mm'] if ar else None}mm (RMSE={ar['rmse_px'] if ar else None}px) => {s['verdict']}")
    print("KNUCKLES:", knuckles)


if __name__ == "__main__":
    main()
