# -*- coding: utf-8 -*-
"""tools/analyze_ship_structure.py —— 全船三视图三维结构、流线斜率、管线走势与宽窄收放实测脚本

严格遵循 AGENTS.md 证据纪律：
- 所有坐标与尺寸采用 spaceship_3view.jpg (1376x768) 正交实测换算（M_PER_PX = 0.055156，与 gate/assemblies.json 完全一致）；
- 区分「实测（颜色/亮度边界扫描）」与「标注核对（画在参考图上供老大逐条确认/否决）」；
- 输出：
  * gate/structural_analysis_20261127.json
  * gate/crops/analysis_01_top_plan.png
  * gate/crops/analysis_02_side_profile.png
  * gate/crops/analysis_03_front_section.png
"""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_PATH = os.path.join(ROOT, "spaceship_3view.jpg")
OUT_DIR = os.path.join(ROOT, "gate", "crops")
os.makedirs(OUT_DIR, exist_ok=True)

# 校准参数（与 gate/assemblies.json 严格一致）
M_PER_PX = 0.055156
TOP_X0 = 62.0
TOP_LEN = 833.0
TOP_AXIS_Y = 214.5
SIDE_X0 = 64.0
SIDE_LEN = 834.0
SIDE_TOP_Y = 458.0
SIDE_TOP_Z = 6.812
FRONT_CX = 1137.0
FRONT_TOP_Y = 459.0
L_SHIP = 46.0


def px_to_y_top(px):
    return ((px - TOP_X0) / TOP_LEN - 0.5) * L_SHIP


def y_to_px_top(y):
    return TOP_X0 + (y / L_SHIP + 0.5) * TOP_LEN


def px_to_x_top(py):
    return abs(py - TOP_AXIS_Y) * M_PER_PX


def x_to_py_top(x, sign=-1):
    # sign=-1 为图上方（+X 右舷俯视一侧），sign=+1 为图下方
    return TOP_AXIS_Y + sign * (x / M_PER_PX)


def px_to_y_side(px):
    return ((px - SIDE_X0) / SIDE_LEN - 0.5) * L_SHIP


def y_to_px_side(y):
    return SIDE_X0 + (y / L_SHIP + 0.5) * SIDE_LEN


def px_to_z_side(py):
    return SIDE_TOP_Z - (py - SIDE_TOP_Y) * M_PER_PX


def z_to_py_side(z):
    return SIDE_TOP_Y + (SIDE_TOP_Z - z) / M_PER_PX


def px_to_x_front(px):
    return (px - FRONT_CX) * M_PER_PX


def x_to_px_front(x):
    return FRONT_CX + x / M_PER_PX


def px_to_z_front(py):
    return SIDE_TOP_Z - (py - FRONT_TOP_Y) * M_PER_PX


def z_to_py_front(z):
    return FRONT_TOP_Y + (SIDE_TOP_Z - z) / M_PER_PX


def _font(sz):
    for fp in (r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, sz)
            except Exception:
                pass
    return ImageFont.load_default()


def main():
    im = Image.open(IMG_PATH).convert("RGB")
    arr = np.array(im, dtype=np.int16)
    R, G, B = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = (0.299 * R + 0.587 * G + 0.114 * B)

    # 颜色掩码（实测判据，写入结果便于复核）
    # 背景灰约 RGB(154,158,162)，色差小且亮度高
    is_bg = (np.abs(R - G) < 12) & (np.abs(G - B) < 12) & (lum > 138) & (lum < 178)
    is_orange = (R > 130) & ((R - B) > 45) & ((R - G) > 22)
    is_dark = (~is_bg) & (~is_orange) & (lum < 125)

    results = {
        "calibration": {
            "source": "spaceship_3view.jpg (1376x768)",
            "m_per_px": M_PER_PX,
            "top_axis_y": TOP_AXIS_Y,
            "side_top_y": SIDE_TOP_Y,
            "side_top_z": SIDE_TOP_Z,
            "front_cx": FRONT_CX,
        },
        "top_orange_hull_curve": [],
        "top_spine_width_curve": [],
        "side_dorsal_profile": [],
        "front_crown_profile": [],
        "measured_features": {},
    }

    # ================================================================
    # 1. 俯视实测：橙色主船体（不含外侧 08 与前 POD）外半宽曲线 + 中轴暗色脊柱半宽曲线
    # ================================================================
    # 扫描上部半幅（py < TOP_AXIS_Y），避开外侧 08（x > 7.1m => py < 85）与前 POD（px 190..300, py < 118）
    for y_m in range(-22, 13, 2):
        px = int(round(y_to_px_top(y_m)))
        # 中轴向外扫描暗色脊柱外缘（在 y >= -10.5 区间）
        spine_x = None
        if y_m >= -10:
            # 从中轴 py=214 向上扫描，找到暗色脊柱到橙甲（或背景）的跳变
            col_or = is_orange[90:215, px - 1:px + 2].mean(axis=1)
            col_dk = is_dark[90:215, px - 1:px + 2].mean(axis=1)
            # 从中心(idx=124)向外(idx 递减)找最后一个暗色区
            last_dk = None
            for k in range(124, 10, -1):
                if col_dk[k] > 0.35:
                    last_dk = 90 + k
                elif last_dk is not None and col_or[k] > 0.35:
                    break
            if last_dk is not None:
                spine_x = round(px_to_x_top(last_dk), 2)

        # 主橙甲外缘扫描（从内向外，避开外侧独立 08 壳与前 POD_A1A 外挂）
        py_lo = 95  # 排除 08 外侧 (x > 6.6m)
        if -17 <= y_m <= -10:
            py_lo = 116  # 排除前 POD_A1A 探出块 (x > 5.4m)
        if y_m >= -4:
            py_lo = 100  # 08 区间：排除 08 侧壳 (py 56..92)，扫描内侧收窄橙甲外缘！
        col_or2 = is_orange[py_lo:215, px - 1:px + 2].mean(axis=1)
        idx_or = np.where(col_or2 > 0.40)[0]
        orange_x = round(px_to_x_top(py_lo + int(idx_or[0])), 2) if len(idx_or) > 0 else None
        results["top_orange_hull_curve"].append({"y_m": y_m, "px": px, "orange_outer_x_m": orange_x, "spine_outer_x_m": spine_x})

    # 更精细扫描 08 区间（Y = -6 .. +12，每 1m 一站）看橙甲收窄斜率与露空桁架宽度
    trs_gap_scan = []
    for y_m in range(-6, 12, 1):
        px = int(round(y_to_px_top(y_m)))
        # 内侧橙甲外缘（py 105..190）
        col_or = is_orange[105:195, px - 1:px + 2].mean(axis=1)
        idx_or = np.where(col_or > 0.40)[0]
        or_out_x = round(px_to_x_top(105 + int(idx_or[0])), 2) if len(idx_or) > 0 else None
        # 外侧 08 内缘（py 56..102 找橙色最靠内像素）
        col_08 = is_orange[55:104, px - 1:px + 2].mean(axis=1)
        idx_08 = np.where(col_08 > 0.40)[0]
        c08_in_x = round(px_to_x_top(55 + int(idx_08[-1])), 2) if len(idx_08) > 0 else None
        gap_w = round(c08_in_x - or_out_x, 2) if (c08_in_x is not None and or_out_x is not None) else None
        trs_gap_scan.append({"y_m": y_m, "px": px, "orange_deck_x": or_out_x, "mid08_inner_x": c08_in_x, "open_truss_gap_m": gap_w})
    results["measured_features"]["mid_trs_gap_scan"] = trs_gap_scan

    # 扫描俯视尾段中轴管道剖面（Y = +13.5m 处沿 py=155..275 逐像素亮度，定量数出每一根管的中心与直径！）
    px_aft_pipes = int(round(y_to_px_top(13.8)))
    prof_aft = lum[165:265, px_aft_pipes - 2:px_aft_pipes + 3].mean(axis=1)
    # 找出局部亮峰（管顶高光）
    peaks = []
    for k in range(2, len(prof_aft) - 2):
        if prof_aft[k] > prof_aft[k - 1] and prof_aft[k] >= prof_aft[k + 1] and prof_aft[k] > 72:
            py_abs = 165 + k
            peaks.append({"py": py_abs, "x_signed_m": round((py_abs - TOP_AXIS_Y) * M_PER_PX, 2), "lum": round(float(prof_aft[k]), 1)})
    results["measured_features"]["aft_trough_pipe_peaks_at_Y13p8"] = peaks

    # 扫描中段散热槽（Y = +3.5m 处）槽宽与纵向管数
    px_rad = int(round(y_to_px_top(3.5)))
    prof_rad = lum[175:255, px_rad - 2:px_rad + 3].mean(axis=1)
    rad_peaks = []
    for k in range(1, len(prof_rad) - 1):
        if prof_rad[k] > prof_rad[k - 1] and prof_rad[k] >= prof_rad[k + 1] and prof_rad[k] > 95:
            py_abs = 175 + k
            rad_peaks.append({"py": py_abs, "x_signed_m": round((py_abs - TOP_AXIS_Y) * M_PER_PX, 2), "lum": round(float(prof_rad[k]), 1)})
    results["measured_features"]["mid_radiator_tube_peaks_at_Y3p5"] = rad_peaks

    # ================================================================
    # 2. 侧视实测：流线型顶部背脊包络 Z_top(Y)（每 2m 一站）
    # ================================================================
    for y_m in range(-22, 23, 2):
        px = int(round(y_to_px_side(y_m)))
        col_fg = (~is_bg[450:660, px - 1:px + 2]).mean(axis=1)
        idx = np.where(col_fg > 0.5)[0]
        if len(idx) > 0:
            py_top = 450 + int(idx[0])
            z_top = round(px_to_z_side(py_top), 2)
            results["side_dorsal_profile"].append({"y_m": y_m, "px": px, "py_top": py_top, "z_top_m": z_top})

    # ================================================================
    # 3. 正视实测：顶部流线拱形橙色主壳轮廓 Z_orange(X)（X = 0..7.5m，每 0.5m 一站）
    # ================================================================
    for xi in range(0, 16):
        x_m = xi * 0.5
        px = int(round(x_to_px_front(x_m)))
        # 扫橙色顶缘（y = 470..560）
        col_or = is_orange[470:565, px - 1:px + 2].mean(axis=1)
        idx = np.where(col_or > 0.35)[0]
        if len(idx) > 0:
            py_top = 470 + int(idx[0])
            z_top = round(px_to_z_front(py_top), 2)
            results["front_crown_profile"].append({"x_m": x_m, "px": px, "py_top": py_top, "z_orange_top_m": z_top})

    # 计算正视顶甲流线斜率（X=2.0 -> 6.0m）
    pts_f = {p["x_m"]: p["z_orange_top_m"] for p in results["front_crown_profile"]}
    if 2.0 in pts_f and 6.0 in pts_f:
        dz = pts_f[6.0] - pts_f[2.0]
        ang = math.degrees(math.atan2(abs(dz), 4.0))
        results["measured_features"]["front_roof_slope_X2_to_X6"] = {
            "z_at_x2": pts_f[2.0], "z_at_x6": pts_f[6.0], "dz_m": round(dz, 2), "slope_deg": round(ang, 1)
        }

    # 保存 JSON
    jpath = os.path.join(ROOT, "gate", "structural_analysis_20261127.json")
    with open(jpath, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # ================================================================
    # 4. 生成 3 张高清晰标注核对蓝图（画在原图上，直接给老大目视复核）
    # ================================================================
    f_sm = _font(14)
    f_md = _font(18)

    # --- 图 1：俯视结构实测标注图（2x 放大）---
    top_crop = im.crop((45, 40, 915, 390)).resize((1740, 700), Image.NEAREST)
    dr1 = ImageDraw.Draw(top_crop)
    def T(px, py):
        return ((px - 45) * 2, (py - 40) * 2)

    # 中轴虚线
    dr1.line([T(62, TOP_AXIS_Y), T(895, TOP_AXIS_Y)], fill=(255, 255, 255), width=1)
    # 画实测橙甲外沿收窄曲线（青色）与 08 内缘（绿色），直观显示露空桁架宽度
    pts_or_draw = []
    for row in trs_gap_scan:
        if row["orange_deck_x"] is not None:
            pts_or_draw.append(T(row["px"], x_to_py_top(row["orange_deck_x"], -1)))
    if len(pts_or_draw) > 1:
        dr1.line(pts_or_draw, fill=(0, 255, 255), width=3)
    # 画舰首至前肩橙甲外缘（青色）
    pts_bow_draw = []
    for row in results["top_orange_hull_curve"]:
        if row["y_m"] <= -6 and row["orange_outer_x_m"] is not None:
            pts_bow_draw.append(T(row["px"], x_to_py_top(row["orange_outer_x_m"], -1)))
    if len(pts_bow_draw) > 1:
        dr1.line(pts_bow_draw, fill=(0, 255, 255), width=3)
    # 画中轴脊柱外沿收腰曲线（黄色）
    pts_sp_draw = []
    for row in results["top_orange_hull_curve"]:
        if row["spine_outer_x_m"] is not None:
            pts_sp_draw.append(T(row["px"], x_to_py_top(row["spine_outer_x_m"], -1)))
    if len(pts_sp_draw) > 1:
        dr1.line(pts_sp_draw, fill=(255, 230, 0), width=3)

    # 标注关键站位数字（下方对称半幅留白处写字，不遮挡上部实测线）
    for ym in (-20, -14, -8, -4, 0, 4, 8, 14, 18):
        px = y_to_px_top(ym)
        dr1.line([T(px, 50), T(px, 380)], fill=(120, 220, 255), width=1)
        dr1.text(T(px + 2, 368), f"Y={ym:+d}m", fill=(0, 255, 255), font=f_sm)

    # 标注尾段管道扫描剖面线（品红）与读出峰点
    dr1.line([T(px_aft_pipes, 155), T(px_aft_pipes, 275)], fill=(255, 60, 220), width=2)
    for pk in peaks:
        cx, cy = T(px_aft_pipes, pk["py"])
        dr1.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], outline=(255, 60, 220), width=2)
    dr1.text((20, 12), "TOP VIEW 实测结构图 | 青线=橙甲流线宽窄外廓  黄线=中轴脊柱收腰外廓  品红点=Y+13.8m尾管高光峰", fill=(255, 255, 0), font=f_md)
    top_crop.save(os.path.join(OUT_DIR, "analysis_01_top_plan.png"))

    # --- 图 2：侧视流线背脊实测标注图（2x 放大）---
    side_crop = im.crop((45, 445, 915, 705)).resize((1740, 520), Image.NEAREST)
    dr2 = ImageDraw.Draw(side_crop)
    def S(px, py):
        return ((px - 45) * 2, (py - 445) * 2)
    pts_sd = [S(r["px"], r["py_top"]) for r in results["side_dorsal_profile"]]
    if len(pts_sd) > 1:
        dr2.line(pts_sd, fill=(0, 255, 180), width=3)
    for r in results["side_dorsal_profile"][::2]:
        cx, cy = S(r["px"], r["py_top"])
        dr2.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(255, 230, 0))
        dr2.text((cx - 18, max(28, cy - 22)), f"Z={r['z_top_m']:.1f}", fill=(0, 255, 200), font=f_sm)
    dr2.text((20, 8), "SIDE VIEW 实测流线背脊高度 Z_top(Y)（绿线=实测顶部轮廓，单位 m）", fill=(255, 255, 0), font=f_md)
    side_crop.save(os.path.join(OUT_DIR, "analysis_02_side_profile.png"))

    # --- 图 3：正视流线拱顶斜率实测图（2x 放大）---
    front_crop = im.crop((935, 445, 1340, 705)).resize((810, 520), Image.NEAREST)
    dr3 = ImageDraw.Draw(front_crop)
    def F(px, py):
        return ((px - 935) * 2, (py - 445) * 2)
    dr3.line([F(FRONT_CX, 450), F(FRONT_CX, 695)], fill=(255, 255, 255), width=1)
    pts_fr = [F(r["px"], r["py_top"]) for r in results["front_crown_profile"]]
    if len(pts_fr) > 1:
        dr3.line(pts_fr, fill=(0, 255, 255), width=3)
    for r in results["front_crown_profile"][::2]:
        cx, cy = F(r["px"], r["py_top"])
        dr3.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(255, 230, 0))
        dr3.text((cx - 12, max(28, cy - 20)), f"{r['z_orange_top_m']:.1f}", fill=(0, 255, 255), font=f_sm)
    sl = results["measured_features"].get("front_roof_slope_X2_to_X6", {})
    dr3.text((16, 8), f"FRONT VIEW 顶甲流线斜坡实测: X=2->6m 降 {sl.get('dz_m')}m (斜角 {sl.get('slope_deg')} deg)", fill=(255, 255, 0), font=f_sm)
    front_crop.save(os.path.join(OUT_DIR, "analysis_03_front_section.png"))

    print("ANALYSIS_OK")
    print("FRONT_ROOF_SLOPE:", sl)
    print("AFT_PIPE_PEAKS (Y=+13.8m):", len(peaks), peaks)
    print("MID_RAD_PEAKS (Y=+3.5m):", len(rad_peaks))
    print("TRS_GAP_SAMPLE:", [x for x in trs_gap_scan if x["y_m"] in (-4, -2, 0, 2, 4, 6, 8, 10)])
    print("SPINE_WIDTH_SAMPLE:", [x for x in results["top_orange_hull_curve"] if x["y_m"] in (-20, -14, -8, -4, 0, 4, 8, 12)])


if __name__ == "__main__":
    main()
