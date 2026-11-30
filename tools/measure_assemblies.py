# -*- coding: utf-8 -*-
"""B1 全船总成级量测 + 三视剪影 IoU。

用法（普通 Python）:
  python tools/measure_assemblies.py grid      # 带坐标网格的三视放大图
  python tools/measure_assemblies.py measure   # 量总成框 + 画框 + 写 gate/assemblies.json
  python tools/measure_assemblies.py iou       # 读 model_{view}.png + 参考 -> IoU/叠图
用法（Blender 无头）:
  blender -b --factory-startup --python tools/measure_assemblies.py -- iou_render build/samples/_archive/blockout_v1.blend

证据纪律：数值 = 颜色阈值 / 边界扫描实测；内部总成分界先目测取窗口再实测包围盒；
所有框画回三视供人核对，看不准的画虚线并标「待核」。
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.asset_paths import resolve_asset
SRC = os.path.join(ROOT, "spaceship_3view.jpg")
OUT = os.path.join(ROOT, "renders", "blockout2")
GATE = os.path.join(ROOT, "gate", "assemblies.json")

REGIONS = {
    "top":   (62, 55, 895, 374),
    "side":  (64, 458, 898, 695),
    "front": (960, 454, 1314, 698),
}
L, H, W_MAX, W_BODY = 46.0, 13.1, 19.5, 17.6
Z_TOP = 0.52 * H
Z_BOT = -0.48 * H
PX_M = 834.0 / L
M_PER_PX = 1.0 / PX_M
SIDE_X0, SIDE_Y0 = 64.0, 458.0

CANVAS = {
    "side": {"w": 834, "h": 238, "z_top": Z_TOP, "y0": -23.0, "y1": 23.0, "x": None},
    "top":  {"w": 833, "h": 359, "xr": 9.90, "y0": -23.0, "y1": 23.0, "z": None},
    "front": {"w": 359, "h": 237, "z_top": Z_TOP, "xr": 9.90},
}


def t_of_px(px):
    return (px - SIDE_X0) / 834.0


def z_of_px(py):
    return Z_TOP - (py - SIDE_Y0) * M_PER_PX


def y_of_t(t):
    return -L / 2.0 + t * L


# ================================================================ 图像
def load():
    import cv2
    img = cv2.imread(SRC)
    if img is None:
        raise SystemExit("cannot read " + SRC)
    return img, img[3, 3].astype("float32")


def view_mask(img, bg, view, th=26.0, min_area=900):
    import cv2
    import numpy as np
    x0, y0, x1, y1 = REGIONS[view]
    roi = img[y0:y1, x0:x1].astype("float32")
    d = np.linalg.norm(roi - bg, axis=2)
    m = (d > th).astype("uint8")
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), "uint8"))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > min_area:
            keep[lab == i] = 1
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((9, 9), "uint8"))
    return keep


def clean_mask(img, bg, view):
    """剔除标注线：侧视 y=693-694 全宽横线；正视 y<=458 虚线、y>=693 横线。"""
    m = view_mask(img, bg, view).copy()
    x0, y0, x1, y1 = REGIONS[view]
    if view == "side":
        m[693 - y0:, :] = 0
    elif view == "front":
        m[:459 - y0, :] = 0
        m[693 - y0:, :] = 0
    return m


# ================================================================ 布局（米）
LAYOUT = {
    "hulls": [
        {"obj": "FWD_blk_01", "asm": "FWD", "n": 3.2, "m": 24,
         "stations": [[0.000, 4.05, 4.72, 2.18], [0.020, 3.05, 4.77, 2.35],
                      [0.045, 0.45, 4.80, 2.60], [0.075, 0.30, 5.43, 2.95],
                      [0.105, -3.50, 5.21, 3.55], [0.150, -3.90, 5.16, 4.55],
                      [0.200, -4.40, 5.30, 6.10], [0.240, -4.60, 5.43, 6.90]]},
        {"obj": "MID_blk_01", "asm": "MID", "n": 5.0, "m": 24,
         "stations": [[0.240, -4.50, 5.45, 6.90], [0.300, -4.50, 5.55, 6.40],
                      [0.360, -4.20, 5.60, 5.90], [0.420, -4.15, 5.60, 6.10],
                      [0.500, -4.10, 5.70, 6.20], [0.600, -3.50, 5.70, 6.20],
                      [0.689, -3.30, 5.60, 6.10]]},
        {"obj": "ENG_blk_01", "asm": "ENG", "n": 5.0, "m": 24,
         "stations": [[0.689, -4.60, 6.81, 6.20], [0.720, -4.90, 6.81, 6.30],
                      [0.780, -5.00, 6.81, 6.30], [0.840, -4.80, 6.90, 6.30],
                      [0.900, -4.40, 6.85, 6.20], [0.948, -3.60, 6.30, 5.90]]},
        {"obj": "SPD_blk_01", "asm": "SPD", "n": 4.0, "m": 24,
         "stations": [[0.100, 5.00, 5.90, 2.20], [0.300, 5.20, 6.00, 2.40],
                      [0.450, 5.20, 5.95, 2.60], [0.550, 5.20, 6.40, 2.90],
                      [0.620, 5.20, 6.81, 3.00], [0.900, 5.20, 6.81, 3.00]]},
        {"obj": "CPK_blk_01", "asm": "CPK", "n": 2.6, "m": 20,
         "stations": [[0.014, 2.20, 3.00, 2.20], [0.050, 1.60, 4.90, 2.70],
                      [0.100, 1.40, 5.35, 3.15], [0.163, 2.30, 5.45, 3.40]]},
    ],
    "pods": [
        {"obj": "POD_blk_01", "asm": "POD", "n": 4.0, "m": 20,
         "stations": [[0.151, -1.60, 3.40, 5.40, 6.90], [0.190, -3.20, 3.40, 5.50, 7.20],
                      [0.250, -3.00, 3.20, 5.50, 7.15], [0.282, -2.30, 2.60, 5.60, 6.90]]},
        {"obj": "POD_blk_02", "asm": "POD", "n": 4.0, "m": 20,
         "stations": [[0.790, -2.40, 3.10, 5.40, 7.60], [0.830, -2.60, 3.20, 5.40, 8.85],
                      [0.880, -2.50, 3.10, 5.50, 8.85], [0.920, -1.80, 2.70, 5.60, 8.40]]},
        {"obj": "POD_blk_03", "asm": "POD", "n": 3.2, "m": 18,
         "stations": [[0.100, -6.10, -4.60, 0.80, 3.20], [0.150, -6.20, -3.60, 1.00, 4.30],
                      [0.210, -6.10, -3.50, 1.20, 6.10], [0.260, -6.10, -3.60, 1.30, 6.30],
                      [0.300, -5.60, -3.80, 1.40, 5.90]]},
        {"obj": "AUX_blk_01", "asm": "AUX", "n": 4.0, "m": 18,
         "stations": [[0.900, -1.90, 3.10, 3.40, 8.40], [0.948, -2.40, 3.20, 3.40, 8.80],
                      [0.985, -2.80, 3.00, 3.50, 8.80], [1.000, -2.80, 2.70, 3.60, 8.60]]},
        {"obj": "AUX_blk_02", "asm": "AUX", "n": 4.0, "m": 18,
         "stations": [[0.885, 4.60, 6.80, 1.50, 6.80], [0.920, 4.60, 6.85, 1.50, 6.85],
                      [0.975, 4.60, 6.70, 1.60, 6.50]]},
        {"obj": "AUX_blk_03", "asm": "AUX", "n": 3.2, "m": 18,
         "stations": [[0.720, -6.10, -4.40, 2.00, 5.60], [0.780, -6.15, -4.30, 2.20, 6.00],
                      [0.850, -6.05, -4.35, 2.30, 6.10], [0.900, -5.60, -4.40, 2.40, 5.90]]},
    ],
    "ducts": [
        {"obj": "DUC_blk_01", "asm": "DUC", "t0": 0.145, "t1": 0.185,
         "x0": 4.00, "x1": 7.00, "z0": 0.50, "z1": 3.00, "wall": 0.35},
        {"obj": "DUC_blk_02", "asm": "DUC", "t0": 0.145, "t1": 0.185,
         "x0": 4.00, "x1": 7.00, "z0": -3.40, "z1": -0.80, "wall": 0.35},
    ],
    "plates": [
        {"obj": "MID_blk_02", "asm": "MID", "x0": 5.90, "x1": 6.35, "c": 0.10,
         "poly": [[-12.09, -4.10], [-4.05, -4.10], [-4.05, 4.55], [-11.65, 4.65]]},
        {"obj": "MID_blk_03", "asm": "MID", "x0": 6.00, "x1": 8.88, "c": 0.10,
         "poly": [[-3.64, -3.30], [10.14, -3.30], [10.14, 4.20], [8.77, 4.77], [-3.64, 4.77]]},
        {"obj": "CPK_blk_02", "asm": "CPK", "x0": 0.0, "x1": 2.90, "c": 0.08,
         "poly": [[-21.46, 4.85], [-15.23, 5.15], [-15.23, 5.45], [-21.46, 5.15]]},
        {"obj": "ENG_blk_02", "asm": "ENG", "x0": 2.00, "x1": 7.40, "c": 0.08,
         "poly": [[20.44, -1.30], [20.77, -1.30], [20.77, 2.40], [20.44, 2.40]]},
    ],
    "vees": [
        {"obj": "TRS_blk_01", "asm": "TRS", "stations": [
            [0.400, -1.90, 2.90, 9.15, 9.60, 0.0],
            [0.520, -2.05, 3.00, 9.15, 9.77, 0.05],
            [0.700, -2.00, 3.00, 9.15, 9.77, 0.05],
            [0.800, -1.80, 2.80, 9.15, 9.60, 0.0]]},
        {"obj": "TRS_blk_03", "asm": "TRS", "stations": [
            [0.800, 2.20, 3.70, 9.05, 9.55, -0.05],
            [0.860, 2.20, 3.90, 9.05, 9.70, -0.05],
            [0.900, 2.00, 3.60, 9.05, 9.45, -0.05]]},
    ],
    "boxes": [
        {"obj": "TRS_blk_02", "asm": "TRS", "beams": [
            [8.30, 9.20, -3.22, -1.38, 0.30, 1.00],
            [8.30, 9.20, 4.14, 5.98, 0.10, 0.85],
            [8.30, 9.20, 11.50, 13.34, 0.35, 1.05]]},
        {"obj": "FWD_blk_02", "asm": "FWD", "beams": [
            [0.0, 1.30, -20.24, -16.56, -4.30, -2.60]]},
        {"obj": "MEC_blk_01", "asm": "MEC", "beams": [
            [0.80, 1.60, -19.60, -18.80, -5.95, -0.40]]},
        {"obj": "MEC_blk_02", "asm": "MEC", "beams": [
            [0.80, 1.60, -17.60, -16.90, -5.70, -0.80]]},
    ],
    "rings": [
        {"obj": "SPD_blk_02", "asm": "SPD", "y": -7.37, "z": 5.90,
         "r_out": 2.40, "r_in": 1.35, "h": 0.60, "segs": 24},
        {"obj": "SPD_blk_03", "asm": "SPD", "y": -7.37, "z": 5.90,
         "r": 1.25, "h": 0.95, "segs": 16},
    ],
}

ASM = [
    {"id": "FWD", "name": "舰首", "color": [60, 200, 255],
     "views": {"side": [64, 483, 264, 665], "top": [64, 89, 264, 340], "front": None},
     "conf": {"side": "实测", "top": "实测", "front": "不适用"},
     "method": "side/top = 剪影列剖面边界；front 由 t/z + 俯视半宽投影",
     "note": "侧视下缘不含腹下外挂舱；t=0.105 下颌跌到 -3.5"},
    {"id": "CPK", "name": "驾驶舱", "color": [255, 80, 220],
     "views": {"side": [76, 483, 200, 556], "top": [76, 153, 200, 276], "front": None},
     "conf": {"side": "实测", "top": "推断", "front": "不适用"},
     "method": "side = 深色玻璃连通域 (76,514)-(162,556) + 顶檐上沿 y=483",
     "note": "窗前沿 x=76 / Z≈3.0；玻璃后缘 x=162（t=0.118），spec 的 0.162 偏后"},
    {"id": "SPD", "name": "中轴脊柱", "color": [120, 255, 120],
     "views": {"side": [147, 458, 781, 487], "top": [147, 156, 781, 273], "front": None},
     "conf": {"side": "实测", "top": "目测", "front": "不适用"},
     "method": "side = 顶缘 y=458 平台；top = 中央暗带宽；front 由半宽推",
     "note": "俯视圆环圆心 (345,207) r≈43px；环 Z 由侧视顶缘推"},
    {"id": "MID", "name": "中段主侧甲", "color": [255, 170, 40],
     "views": {"side": [264, 478, 648, 648], "top": [264, 54, 648, 375], "front": None},
     "conf": {"side": "实测", "top": "实测", "front": "不适用"},
     "method": "side 轮廓上下缘；顶宽 = 俯视列半宽（max 159px=8.79m）；08 板取 spec MID08 实测",
     "note": "侧甲外表面 X=8.85（板），船体半宽 8.45"},
    {"id": "POD", "name": "外挂舱", "color": [0, 200, 200],
     "views": {"side": [190, 520, 299, 610], "top": [190, 56, 299, 146], "front": [978, 520, 1296, 583]},
     "conf": {"side": "实测", "top": "目测", "front": "推断"},
     "method": "前 A1.A：侧视 x=190..299 / y=520..610 色块边界；俯视对应 x=150..260",
     "note": "另有尾 A1.A（x=730..815）与腹舱（x=148..314，底 -6.1），见 parts"},
    {"id": "TRS", "name": "悬挑护盾与桁架", "color": [255, 60, 60],
     "views": {"front": [960, 527, 1314, 618], "top": [430, 55, 790, 72]},
     "conf": {"front": "实测", "top": "推断"},
     "method": "front = 全宽行 y=529..619（354px=19.54m，外缘 ±9.77）",
     "note": "俯视未画护盾翼外缘（与正视 19.5m 不自洽），顶视框待核"},
    {"id": "DUC", "name": "双层竖排涵道", "color": [180, 120, 255],
     "views": {"side": [185, 520, 218, 651], "front": [1013, 513, 1295, 651]},
     "conf": {"side": "推断", "front": "推断"},
     "method": "由正视两侧八边形舱（X 4.0..8.7 / Z 3.8..-2.8）与侧视 t=0.15 前脸推",
     "note": "待核：ident.json 把正视八边形舱判为 A1.A 前脸，涵道归属未定"},
    {"id": "ENG", "name": "尾部推进", "color": [255, 230, 60],
     "views": {"side": [639, 458, 855, 670], "top": [639, 62, 855, 367], "front": None},
     "conf": {"side": "实测", "top": "目测", "front": "不适用"},
     "method": "side = x=639..855 舱体；尾部竖面 x=852..858 为喷口面",
     "note": "喷口面实测 x=855 -> t=0.948，与 spec 0.946 一致"},
    {"id": "AUX", "name": "副推进/作动", "color": [90, 140, 255],
     "views": {"side": [855, 523, 897, 608], "top": [855, 62, 897, 153], "front": [1107, 551, 1295, 608]},
     "conf": {"side": "实测", "top": "推断", "front": "推断"},
     "method": "side = 尾端竖面块 x=855..897 / y=523..608",
     "note": "尾端块即侧视最右 105px 竖面；另含尾上舱与腹下舱"},
    {"id": "MEC", "name": "机械微件", "color": [200, 200, 200],
     "views": {"side": [90, 660, 150, 690], "top": [100, 150, 200, 210], "front": None},
     "conf": {"side": "推断", "top": "推断", "front": "不适用"},
     "method": "分布件无单一包围盒；框只示意腹下外露管线/扶手",
     "note": "待核：微件不成总成级体块，本轮只做 2 根示意扶手"},
]

PARTS = {
    "POD": [
        {"id": "POD_blk_01", "views": {"side": [190, 520, 299, 610], "top": [190, 56, 299, 146]}},
        {"id": "POD_blk_02", "views": {"side": [730, 523, 815, 645], "top": [600, 55, 790, 160]}},
        {"id": "POD_blk_03", "views": {"side": [148, 640, 314, 692], "top": [150, 285, 314, 360]}},
    ],
    "AUX": [
        {"id": "AUX_blk_01", "views": {"side": [855, 523, 897, 608], "top": [855, 55, 897, 153]}},
        {"id": "AUX_blk_02", "views": {"side": [802, 464, 877, 523]}},
        {"id": "AUX_blk_03", "views": {"side": [664, 645, 844, 692]}},
    ],
}

SPEC_PROPOSALS = [
    {"key": "H", "current": 13.1, "proposed": 12.91,
     "evidence": "侧视剪影 458..692 = 234px（693-694 为全宽标注线，原 237px 含它），234*0.055156=12.91m",
     "impact": "Z_BOTTOM -6.288 -> -6.10；本轮白模仍按 spec， belly 差 0.19m"},
    {"key": "STATIONS.canopy_back", "current": 0.162, "proposed": 0.118,
     "evidence": "侧视玻璃连通域 bbox x=76..162 -> t=0.0144..0.1175",
     "impact": "只影响驾驶舱分件"},
    {"key": "W_MAX_note", "current": 19.5, "proposed": 19.54,
     "evidence": "正视最宽行 960..1314=354px -> 19.54m；俯视最宽 319px=17.59m（=W_BODY）",
     "impact": "W_MAX 只属于 TRS 翼外缘；俯视不含翼，建议 spec 注明"},
]


# ================================================================ 绘图
def draw_view(view, path, scale=1):
    import cv2
    import numpy as np
    img, _ = load()
    x0, y0, x1, y1 = REGIONS[view]
    c = img[y0:y1, x0:x1].copy()
    h, w = c.shape[:2]
    pad = 40
    canvas = np.full((h + pad, w + pad, 3), 28, np.uint8)
    canvas[pad:, pad:] = c
    for a in ASM:
        boxes = []
        if a["id"] in PARTS and view in ("side", "top"):
            boxes = [p["views"][view] for p in PARTS[a["id"]] if view in p["views"]]
        elif a["views"].get(view):
            boxes = [a["views"][view]]
        for bb in boxes:
            bx0, by0, bx1, by1 = [int(v) for v in bb]
            X0, Y0 = pad + (bx0 - x0), pad + (by0 - y0)
            X1, Y1 = pad + (bx1 - x0), pad + (by1 - y0)
            col = tuple(int(v) for v in a["color"])
            conf = a["conf"].get(view, "推断")
            if conf == "实测":
                cv2.rectangle(canvas, (X0, Y0), (X1, Y1), col, 2)
            else:
                for xx in range(X0, X1, 8):
                    cv2.line(canvas, (xx, Y0), (min(xx + 4, X1), Y0), col, 2)
                    cv2.line(canvas, (xx, Y1), (min(xx + 4, X1), Y1), col, 2)
                for yy in range(Y0, Y1, 8):
                    cv2.line(canvas, (X0, yy), (X0, min(yy + 4, Y1)), col, 2)
                    cv2.line(canvas, (X1, yy), (X1, min(yy + 4, Y1)), col, 2)
            tag = a["id"] + " " + a["name"] + (" 待核" if conf != "实测" else "")
            cv2.putText(canvas, tag, (X0 + 2, max(10, Y0 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, col, 1, cv2.LINE_AA)
    for gx in range(0, w, 100):
        cv2.putText(canvas, str(x0 + gx), (pad + gx, canvas.shape[0] - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 0), 1, cv2.LINE_AA)
    for gy in range(0, h, 100):
        cv2.putText(canvas, str(y0 + gy), (2, pad + gy + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 0), 1, cv2.LINE_AA)
    if scale != 1:
        canvas = cv2.resize(canvas, (canvas.shape[1] * scale, canvas.shape[0] * scale), interpolation=cv2.INTER_NEAREST)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv2.imwrite(path, canvas)
    print("OVERLAY", path)


def draw_grid(view, scale=1):
    import cv2
    import numpy as np
    img, _ = load()
    x0, y0, x1, y1 = REGIONS[view]
    c = img[y0:y1, x0:x1].copy()
    h, w = c.shape[:2]
    pad = 46
    canvas = np.full((h + pad, w + pad, 3), 30, np.uint8)
    canvas[pad:, pad:] = c
    for x in range(0, w, 25):
        X = pad + x
        col = (0, 0, 255) if (x % 100 == 0) else (120, 0, 120)
        cv2.line(canvas, (X, pad), (X, canvas.shape[0]), col, 1)
    for y in range(0, h, 25):
        Y = pad + y
        col = (0, 0, 255) if (y % 100 == 0) else (120, 0, 120)
        cv2.line(canvas, (pad, Y), (canvas.shape[1], Y), col, 1)
    for x in range(0, w, 100):
        cv2.putText(canvas, str(x0 + x), (pad + x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 0), 1, cv2.LINE_AA)
    for y in range(0, h, 100):
        cv2.putText(canvas, str(y0 + y), (2, pad + y + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 0), 1, cv2.LINE_AA)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "dbg_grid_%s.png" % view)
    cv2.imwrite(p, canvas)
    print("GRID", p)


# ================================================================ 量测
def world_from_pixel(view, px, py):
    if view == "side":
        return t_of_px(px), z_of_px(py), None
    if view == "top":
        return (px - 62.0) / 833.0, None, (214.5 - py) * M_PER_PX
    return None, Z_TOP - (py - 459.0) * M_PER_PX, (px - 1137.0) * M_PER_PX


def measure():
    import numpy as np
    img, bg = load()
    masks = {v: clean_mask(img, bg, v) for v in REGIONS}
    box_world = {}

    for a in ASM:
        e = {"t": None, "z": None, "x": None, "px": {}}
        side = a["views"].get("side")
        top = a["views"].get("top")
        front = a["views"].get("front")
        if side:
            t0, z1, _ = world_from_pixel("side", side[0], side[1])
            t1, z0, _ = world_from_pixel("side", side[2], side[3])
            e["t"] = [round(t0, 3), round(t1, 3)]
            e["z"] = [round(z0, 3), round(z1, 3)]
            x0, y0 = REGIONS["side"][0], REGIONS["side"][1]
            aa = masks["side"][side[1] - y0:side[3] - y0, side[0] - x0:side[2] - x0]
            e["px"]["side_area"] = int(aa.sum())
            e["px"]["side_fill"] = round(float(aa.sum()) / max(1, (side[2] - side[0]) * (side[3] - side[1])), 3)
        if top:
            t0 = (top[0] - 62.0) / 833.0
            t1 = (top[2] - 62.0) / 833.0
            x1 = (214.5 - top[1]) * M_PER_PX
            x0 = (214.5 - top[3]) * M_PER_PX
            e["x"] = [round(x0, 3), round(x1, 3)]
            if e["t"]:
                e["t"] = [round(min(e["t"][0], t0), 3), round(max(e["t"][1], t1), 3)]
            else:
                e["t"] = [round(t0, 3), round(t1, 3)]
        if front and e["x"] is None:
            e["x"] = [(front[0] - 1137.0) * M_PER_PX, (front[2] - 1137.0) * M_PER_PX]
        if e["x"]:
            lo_x, hi_x = sorted(e["x"])
            if lo_x < 0 < hi_x:
                e["x"] = [0.0, round(hi_x, 3)]
            elif hi_x <= 0:
                e["x"] = [round(abs(hi_x), 3), round(abs(lo_x), 3)]
            else:
                e["x"] = [round(lo_x, 3), round(hi_x, 3)]
        box_world[a["id"]] = e

    for v in ("side", "top", "front"):
        draw_view(v, os.path.join(OUT, "assemblies_overlay_%s.png" % v), 1)

    g2 = g2_reference(img, bg, masks)
    doc = {
        "generated": "2026-11-26 12:5x America/Los_Angeles",
        "source": os.path.relpath(SRC, ROOT),
        "coordinate_system": "Y 舰首 -23 / 舰尾 +23；Z 上；X 半宽；单位 m",
        "mapping": {
            "px_per_m": round(PX_M, 4), "m_per_px": round(M_PER_PX, 6),
            "side": {"x0": 64, "y0": 458, "length_px": 834, "t": "(x-64)/834", "z": "6.812-(y-458)*0.055156"},
            "top": {"x0": 62, "axis_x_px": 214.5, "length_px": 833},
            "front": {"center_px": 1137.0, "top_y": 459.0},
            "clean": "侧视 y>=693、正视 y<=458 与 y>=693 的标注线已剔除",
        },
        "assemblies": [dict(a, world=box_world[a["id"]], parts=PARTS.get(a["id"], [])) for a in ASM],
        "layout": LAYOUT,
        "g2": g2,
        "spec_proposals": SPEC_PROPOSALS,
        "confidence_key": {"实测": "工具量出的边界", "目测": "图上读的大致位置", "推断": "由他视/规制推出，未独立读数"},
    }
    os.makedirs(os.path.dirname(GATE), exist_ok=True)
    with open(GATE, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("WROTE", GATE)
    for a in ASM:
        w = box_world[a["id"]]
        print("%-4s t=%s z=%s x=%s" % (a["id"], w["t"], w["z"], w["x"]))
    return doc


def g2_reference(img, bg, masks):
    import cv2
    import numpy as np
    m = masks["side"]
    cols = np.flatnonzero(m.sum(0))
    x = int(cols.min())
    ys = np.flatnonzero(m[:, x])
    nose = [SIDE_X0 + x, SIDE_Y0 + (ys.min() + ys.max()) / 2.0]

    x0, y0, x1, y1 = 64, 480, 180, 570
    roi = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    gm = ((v < 115) & (s < 150)).astype("uint8")
    n, lab, st, cen = cv2.connectedComponentsWithStats(gm, 8)
    cand = max(range(1, n), key=lambda i: st[i, cv2.CC_STAT_AREA])
    gx = int(st[cand, 0] + x0)
    gy0 = int(st[cand, 1] + y0)
    gy1 = int(st[cand, 1] + st[cand, 3] + y0)
    canopy = [gx, (gy0 + gy1) / 2.0]

    ring = [345.0, 207.0]
    noz = [855.0, 584.0]

    mt = masks["top"]
    best = (0, 0)
    for xx in range(mt.shape[1]):
        yy = np.flatnonzero(mt[:, xx])
        if len(yy) > best[1]:
            best = (xx, len(yy))
    halfw = best[1] / 2.0 * M_PER_PX
    pod = [190.0, 565.0]

    def P(px, py, view):
        if view == "side":
            return {"px": [round(px, 1), round(py, 1)], "Y": round(y_of_t(t_of_px(px)), 3),
                    "Z": round(z_of_px(py), 3)}
        return {"px": [round(px, 1), round(py, 1)], "Y": round(y_of_t((px - 62.0) / 833.0), 3),
                "X": round((214.5 - py) * M_PER_PX, 3)}

    pts = {
        "nose_tip": dict(name="舰首尖端", ref=P(*nose, "side"), conf="实测"),
        "canopy_front": dict(name="驾驶舱窗前沿", ref=P(*canopy, "side"), conf="实测"),
        "ring_center": dict(name="俯视圆形结构圆心", ref=P(ring[0], ring[1], "top"), conf="实测(平面) / Z 推断"),
        "nozzle_face": dict(name="尾部主喷口面", ref=P(*noz, "side"), conf="实测"),
        "side_armor_edge": dict(name="侧甲最外缘",
                                ref={"px": [best[0] + 62, 214.5], "X": round(halfw, 3), "Z": 0.5},
                                conf="实测(X) / Y 取最宽列代表值"),
        "pod_front": dict(name="外挂舱前缘", ref=P(*pod, "side"), conf="实测"),
    }
    return {"tolerance_m": round(2.0 * L / 100.0, 3), "tolerance_note": "2% L = 0.92 m",
            "points": pts, "model": None}


# ================================================================ Blender：模型三视掩膜 + 特征点
def render_model_masks(blend):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (1, 1, 1)
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.view_settings.view_transform = "Standard"

    cam_data = bpy.data.cameras.new("IOU_CAM")
    cam = bpy.data.objects.new("IOU_CAM", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"

    conf = {
        "side": dict(loc=(60, 0, 0.248), look=(-1, 0, 0), scale=46.0, res=(834, 238), fit="HORIZONTAL"),
        "top": dict(loc=(0, 0, 60), look=(0, 0, -1), scale=46.0, res=(833, 359), fit="HORIZONTAL"),
        "front": dict(loc=(0, -60, 0.2755), look=(0, 1, 0), scale=13.073, res=(359, 237), fit="VERTICAL"),
    }
    os.makedirs(OUT, exist_ok=True)
    paths = {}
    for v, c in conf.items():
        cam.location = c["loc"]
        if v == "top":
            cam.rotation_euler = (0.0, 0.0, math.pi / 2.0)
        else:
            d = Vector(c["look"])
            cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam_data.ortho_scale = c["scale"]
        cam_data.sensor_fit = c["fit"]
        scene.render.resolution_x, scene.render.resolution_y = c["res"]
        p = os.path.join(OUT, "model_%s.png" % v)
        scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths[v] = p
        print("MODEL_MASK", p)

    # 模型特征点（求值后含 Mirror）
    dg = bpy.context.evaluated_depsgraph_get()
    A = {"FWD": [], "CPK": [], "SPD": [], "MID": [], "ENG": [], "POD": []}
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        key = ob.name.split("_blk_")[0]
        if key not in A:
            continue
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        mw = obe.matrix_world
        A[key].extend([mw @ v.co for v in me.vertices])
        obe.to_mesh_clear()

    def ext(pts):
        return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]

    lo, hi = ext(A["FWD"])
    tip = [p for p in A["FWD"] if p.y < lo[1] + 1e-4]
    nose = {"Y": round(lo[1], 3), "Z": round(sum(p.z for p in tip) / len(tip), 3), "X": 0.0}
    lo2, hi2 = ext(A["CPK"])
    tip2 = [p for p in A["CPK"] if p.y < lo2[1] + 1e-4]
    canopy = {"Y": round(lo2[1], 3), "Z": round(sum(p.z for p in tip2) / len(tip2), 3)}
    ring = bpy.data.objects.get("SPD_blk_02")
    rlo, rhi = ext([ring.matrix_world @ v.co for v in ring.data.vertices])
    ringc = {"Y": round((rlo[1] + rhi[1]) / 2, 3), "X": 0.0, "Z": round((rlo[2] + rhi[2]) / 2, 3)}
    elo, ehi = ext(A["ENG"])
    noz = [p for p in A["ENG"] if p.y > ehi[1] - 1e-4]
    nozzle = {"Y": round(ehi[1], 3), "Z": round(sum(p.z for p in noz) / len(noz), 3)}
    mlo, mhi = ext(A["MID"])
    armor = {"X": round(mhi[0], 3)}
    ob1 = bpy.data.objects["POD_blk_01"]
    olo, ohi = ext([ob1.matrix_world @ v.co for v in ob1.data.vertices])
    tip3 = [p for p in [ob1.matrix_world @ v.co for v in ob1.data.vertices] if p.y < olo[1] + 1e-4]
    pod = {"Y": round(olo[1], 3), "Z": round(sum(p.z for p in tip3) / len(tip3), 3)}
    pts = {"nose_tip": nose, "canopy_front": canopy, "ring_center": ringc,
           "nozzle_face": nozzle, "side_armor_edge": armor, "pod_front": pod}
    with open(os.path.join(OUT, "model_points.json"), "w", encoding="utf-8") as f:
        json.dump({"blend": os.path.relpath(blend, ROOT), "points": pts,
                   "counts": {k: len(v) for k, v in A.items()}}, f, ensure_ascii=False, indent=1)
    print("MODEL_POINTS", json.dumps(pts, ensure_ascii=False))


# ================================================================ 普通 Python：IoU + 叠图
def do_iou():
    import numpy as np
    from PIL import Image, ImageDraw
    img, bg = load()
    refs = {"side": clean_mask(img, bg, "side"),
            "top": clean_mask(img, bg, "top"),
            "front": clean_mask(img, bg, "front")}
    off = {"side": (0, 0), "top": (0, 20), "front": (2, 0)}
    ious = {}
    for v, c in CANVAS.items():
        W, Hh = c["w"], c["h"]
        ref = np.zeros((Hh, W), bool)
        r = refs[v]
        oy, ox = off[v]
        ref[oy:oy + r.shape[0], ox:ox + r.shape[1]] = r[:min(r.shape[0], Hh - oy), :min(r.shape[1], W - ox)] > 0
        m = Image.open(os.path.join(OUT, "model_%s.png" % v)).convert("RGBA")
        ma = np.asarray(m)[..., 3] > 127
        if ma.shape != (Hh, W):
            raise SystemExit("model mask %s %s != canvas %s" % (v, ma.shape, (Hh, W)))
        inter = ref & ma
        union = ref | ma
        iou = float(inter.sum()) / max(1, int(union.sum()))
        ious[v] = {"iou": round(iou, 4),
                   "ref_only": round(float((ref & ~ma).sum()) / max(1, int(union.sum())), 4),
                   "model_only": round(float((ma & ~ref).sum()) / max(1, int(union.sum())), 4),
                   "ref_area": int(ref.sum()), "model_area": int(ma.sum())}
        rgb = np.zeros((Hh, W, 3), np.uint8)
        rgb[inter] = (255, 255, 255)
        rgb[ref & ~ma] = (235, 40, 40)
        rgb[ma & ~ref] = (40, 220, 220)
        rgb[~(ref | ma)] = (18, 18, 20)
        im = Image.fromarray(rgb)
        dr = ImageDraw.Draw(im)
        dr.text((6, 4), "%s  IoU %.4f  red=ref only  cyan=model only" % (v.upper(), iou), fill=(255, 255, 0))
        p = os.path.join(OUT, "iou_%s.png" % v)
        im.save(p)
        print("IOU", v, ious[v], p)

    # 合并 g2
    with open(GATE, encoding="utf-8") as f:
        doc = json.load(f)
    mp = os.path.join(OUT, "model_points.json")
    model = json.load(open(mp, encoding="utf-8"))["points"] if os.path.exists(mp) else None
    tol = doc["g2"]["tolerance_m"]
    rows = {}
    if model:
        for k, item in doc["g2"]["points"].items():
            ref = item["ref"]
            mv = model.get(k, {})
            axes = {}
            for ax in ("Y", "Z", "X"):
                if ax in ref and ref.get(ax) is not None and mv.get(ax) is not None:
                    axes[ax] = round(mv[ax] - ref[ax], 3)
            d = math.sqrt(sum(v * v for v in axes.values())) if axes else None
            rows[k] = {"name": item["name"], "ref": ref, "model": mv, "delta": axes,
                       "dist_m": round(d, 3) if d is not None else None,
                       "pass": bool(d is not None and d <= tol)}
        doc["g2"]["model"] = model
        doc["g2"]["compare"] = rows
    doc["iou"] = {"canvases": {k: [v["w"], v["h"]] for k, v in CANVAS.items()},
                  "offsets": off, "views": ious,
                  "method": "同一像素尺度 18.13px/m；参考掩膜按实测外框放到模型正交画布同一位置；"
                            "side: 834x238 / top: 833x359 / front: 359x237"}
    with open(GATE, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("WROTE", GATE)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    cmd = argv[0] if argv else "measure"
    if cmd == "grid":
        for v in ("side", "top", "front"):
            draw_grid(v)
    elif cmd == "measure":
        measure()
    elif cmd == "iou":
        do_iou()
    elif cmd == "iou_render":
        render_model_masks(resolve_asset(argv[1] if len(argv) > 1 else "build/samples/blockout_v1.blend"))
    else:
        print(__doc__)
