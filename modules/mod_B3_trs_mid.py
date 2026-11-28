# -*- coding: utf-8 -*-
"""B3 TRS_mid —— 中段露空跨接桁架总成 v1

依据：DECISIONS D040、WorkLog202611271940 §4.2(3)/§5/§6 R5、briefs/R5_trs_mid_v1.md。
全部坐标读 spec.TRS_MID / spec.INTERFACES["MID_08"]；Z 以 spec.z_of_px 基准。

对象（8 主件 + 1 紧固件明细）：
  TRS_wall_01        侧向 Warren 桁架墙（5 横框站位竖杆 + 2 端杆 / 5 箱形斜撑 / 节点膝板）
  TRS_long_beams_01  低位主纵梁 0.45 + 上纵梁 0.50（八角截面 + 外覆压条，埋芯壁 20 mm）
  TRS_frames_01      5 道横框：上弦 I 梁 3.80..4.12 / 下弦箱梁 1.00..1.30 / K 斜撑 / 外端 4 螺栓挂接板；
                     主框 Y+3.40 为 1.00 m 宽双腹板箱框（对齐俯视实测 1.0 m 主柱）
  TRS_brace_plan_01  上弦平面 Ø0.16 交叉圆管（Y -2.0→+0.9、+3.4→+6.5）+ 节点板
  TRS_sill_01        08 底槛轨（工字轨截面）+ 5 根托柱承下弦
  TRS_pipes_01       2 根纵向露空主管 Ø0.24 / Ø0.18 + 每横框 1 套管箍（主框为横担）
  TRS_catwalk_01     横框 3–4 间格栅踏板 1.20 m + Ø0.05 护栏
  TRS_cap_arm_01     08 端盖悬臂：空心箱梁 0.70×0.90 + 上下三角加劲板 + 根部楔板
  TRS_bolts_01       结构螺栓（横框端板 / 纵梁压条 / 管法兰 / 托柱）

边界（硬）：
  - 主体 X <= 7.06；仅横框端板 / 端盖悬臂端板到 7.09（08 shoulder/cap 内缘实测 7.0922，留 2.2 mm）
  - 内侧埋 FWD_core_wall 外面 X 4.35 以内 20 mm（4.33）
  - 顶面：上纵梁 4.30；横框上弦压到 4.12（R4 实测 Y=-2.0 处 20° 甲板外坡底 4.16，留 40 mm）
  - 只建 +X 右舷，无 MIRROR

建法：全部封闭多壳 SB（每壳独立闭合，靠体积互嵌焊接，不做布尔），收尾统一挂 BEVEL + WEIGHTED_NORMAL。
"""
import json
import math

import bpy
from mathutils import Matrix, Vector

import spec
from modules import ship_kit as kit

TR = spec.TRS_MID
I08 = spec.INTERFACES["MID_08"]

GU, BK, LG, WH, OR = kit.GU, kit.BK, kit.LG, kit.WH, kit.OR

X_IN = float(TR["x_in"])            # 4.35 芯壁外面
X_OUT = float(TR["x_out"])          # 7.06 主体外边界（08 内缘 -32 mm）
X_MOUNT = 7.09                      # 端板挂接面（08 内缘 7.0922，留 2.2 mm）
X_ROOT = 4.33                       # 埋入芯壁 20 mm
Y0, Y1 = float(TR["y0"]), float(TR["y1"])
WY0, WY1 = float(TR["wall_y"][0]), float(TR["wall_y"][1])
VX0, VX1 = 4.40, 4.70               # 墙竖杆 / 斜撑 X 厚 0.30
WZ0, WZ1 = float(TR["wall_z"][0]), float(TR["wall_z"][1])
FYS = tuple(float(y) for y in TR["frame_ys"])
MAIN_Y = float(TR["main_frame_y"])  # +3.40
MAIN_W = float(TR["main_frame_w"])  # 1.00
UP_Z0 = float(TR["long_up_z"][0])   # 3.80
UP_Z1 = float(TR["long_up_z"][1])   # 4.30
FR_UP_Z0 = float(TR["upper_chord_z"][0])   # 3.80
FR_UP_Z1 = 4.12                     # <= 4.18 上限：实测甲板底 4.16，留 40 mm
LO_Z0, LO_Z1 = float(TR["lower_chord_z"][0]), float(TR["lower_chord_z"][1])
END_Z0, END_Z1 = 0.94, 4.18         # 横框外端挂接板
PX0, PX1 = 0.0, 0.0                 # 占位，管线参数在 build_pipes 内读
BEVELS = []


# ================================================================ 0. 公共原语
def _keep_bevel(ob, w, segments=2, angle_deg=40.0):
    BEVELS.append((ob, w, segments, angle_deg))
    return ob


def _oct(x0, x1, z0, z1, c):
    """XZ 八角截面（下左起逆时针）。"""
    return [(x0, z0 + c), (x0 + c, z0), (x1 - c, z0), (x1, z0 + c),
            (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c)]


def _bar(sb, p0, p1, ax, h1, h2, mat):
    """两点间矩形截面杆：ax 为截面一轴（自动正交化），另一轴 = dir x ax。"""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    if L < 1e-6:
        return
    d = d / L
    u = Vector(ax)
    u = u - d * u.dot(d)
    if u.length < 1e-6:
        return
    u.normalize()
    v = d.cross(u).normalized()
    C = []
    for p in (a, b):
        for su, sv in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
            C.append(tuple(p + u * (h1 * su) + v * (h2 * sv)))
    sb.face([C[0], C[1], C[2], C[3]], mat)
    sb.face([C[4], C[5], C[6], C[7]], mat)
    for k in range(4):
        j = (k + 1) % 4
        sb.quad(C[k], C[j], C[4 + j], C[4 + k], mat)


def _bar_yz(sb, y0, z0, y1, z1, x0, x1, w, mat):
    """YZ 平面内斜杆（沿 X 拉伸，厚 x1-x0），用于墙斜撑。"""
    dy, dz = y1 - y0, z1 - z0
    L = math.hypot(dy, dz)
    if L < 1e-9:
        return
    py, pz = -dz / L * w * 0.5, dy / L * w * 0.5
    pts = [(y0 + py, z0 + pz), (y1 + py, z1 + pz), (y1 - py, z1 - pz), (y0 - py, z0 - pz)]
    kit.prism_x(sb, pts, x0, x1, mat)


def _bar_xz(sb, x0, z0, x1, z1, y0, y1, w, mat):
    """XZ 平面内斜杆（沿 Y 拉伸，厚 y1-y0），用于横框 K 斜撑。"""
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1e-9:
        return
    px, pz = -dz / L * w * 0.5, dx / L * w * 0.5
    pts = [(x0 + px, z0 + pz), (x1 + px, z1 + pz), (x1 - px, z1 - pz), (x0 - px, z0 - pz)]
    kit.prism_y(sb, pts, y0, y1, mat)


def _tube(sb, p0, p1, r, seg, mat):
    """两点间圆管（端面封口）。"""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    if L < 1e-6:
        return
    d = d / L
    ref = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    A, B = [], []
    for k in range(seg):
        t = 2.0 * math.pi * k / seg
        off = u * (r * math.cos(t)) + v * (r * math.sin(t))
        A.append(tuple(a + off))
        B.append(tuple(b + off))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        j = (k + 1) % seg
        sb.quad(A[k], A[j], B[j], B[k], mat)


def _ring_poly_y(sb, outer, inner, y0, y1, mat):
    """两个同点数 XZ 闭环沿 Y 拉伸成闭合环管（前后面环带）。"""
    n = len(outer)

    def P(q, y):
        return (q[0], y, q[1])

    for k in range(n):
        k2 = (k + 1) % n
        sb.quad(P(outer[k], y0), P(outer[k2], y0), P(inner[k2], y0), P(inner[k], y0), mat)
        sb.quad(P(outer[k], y1), P(inner[k], y1), P(inner[k2], y1), P(outer[k2], y1), mat)
        sb.quad(P(outer[k2], y0), P(outer[k2], y1), P(outer[k], y1), P(outer[k], y0), mat)
        sb.quad(P(inner[k], y0), P(inner[k], y1), P(inner[k2], y1), P(inner[k2], y0), mat)


def _ring_circ_y(sb, cx, cz, r_in, r_out, y0, y1, seg, mat):
    outer = [(cx + r_out * math.cos(2.0 * math.pi * k / seg),
              cz + r_out * math.sin(2.0 * math.pi * k / seg)) for k in range(seg)]
    inner = [(cx + r_in * math.cos(2.0 * math.pi * k / seg),
              cz + r_in * math.sin(2.0 * math.pi * k / seg)) for k in range(seg)]
    _ring_poly_y(sb, outer, inner, y0, y1, mat)


def _m_px(x, y, z):
    return Matrix(((0.0, 0.0, 1.0, x), (1.0, 0.0, 0.0, y), (0.0, 1.0, 0.0, z), (0.0, 0.0, 0.0, 1.0)))


def _m_nx(x, y, z):
    return Matrix(((0.0, 0.0, -1.0, x), (-1.0, 0.0, 0.0, y), (0.0, 1.0, 0.0, z), (0.0, 0.0, 0.0, 1.0)))


def _m_py(x, y, z):
    return Matrix(((1.0, 0.0, 0.0, x), (0.0, 0.0, 1.0, y), (0.0, -1.0, 0.0, z), (0.0, 0.0, 0.0, 1.0)))


def _plate_yz(sb, yc, hw, z0, z1, ch, x0, x1, mat):
    """YZ 平面切角板（沿 X 拉伸）。"""
    kit.prism_x(sb, kit.chamfer_rect(yc - hw, yc + hw, z0, z1, ch), x0, x1, mat)


# ================================================================ 1. 侧向桁架墙
def build_wall(col):
    # 竖杆：5 个横框站位各 1 根 + 前后 2 根端杆（0.24 x 0.30）
    # 功能：把上下纵梁连成侧向深梁 | 位置：横框反力直接落在竖杆上 | 装配：埋入上下纵梁 30 mm
    sb = kit.SB()
    post_ys = (-3.58,) + FYS + (7.98,)
    for yc in post_ys:
        kit.box(sb, VX0, VX1, yc - 0.12, yc + 0.12, 0.42, 3.83, GU)
        for z0, z1 in ((0.45, 0.60), (3.65, 3.80)):
            ya = max(WY0 + 0.02, yc - 0.30)
            yb = min(WY1 - 0.02, yc + 0.30)
            _plate_yz(sb, 0.5 * (ya + yb), 0.5 * (yb - ya), z0, z1, 0.05, 4.69, 4.73, GU)
    # Y-Z 箱形斜撑：每开间 1 根，Warren 式上下交替
    bays = [(-3.58, 0.40, -2.00, 3.85), (-2.00, 3.85, 0.90, 0.40), (0.90, 0.40, 3.40, 3.85),
            (3.40, 3.85, 6.50, 0.40), (6.50, 0.40, 7.70, 3.85)]
    for y0, z0, y1, z1 in bays:
        _bar_yz(sb, y0, z0, y1, z1, 4.45, 4.70, 0.20, GU)
    # 端部封口板（严格收在 WY0 / WY1 内）
    for ya, yb in ((WY0, WY0 + 0.05), (WY1 - 0.05, WY1)):
        kit.box(sb, 4.36, 4.74, ya, yb, 0.10, 4.20, GU)
    ob = kit.finish("TRS_wall_01", sb, col, 0.0, True)
    return _keep_bevel(ob, 0.010, segments=1)


# ================================================================ 2. 上下纵梁
def build_long_beams(col):
    # 低位主纵梁 0.45x0.45 + 上纵梁 0.40x0.50；八角截面 + 外侧分段压条
    # 功能：墙的上下弦兼承力主梁 | 位置：X 4.35..4.80 / 4.35..4.75 | 装配：内缘埋芯壁 20 mm
    sb = kit.SB()
    low = _oct(X_ROOT, 4.78, 0.00, 0.45, 0.06)
    kit.prism_y(sb, low, WY0, WY1, GU)
    up = _oct(X_ROOT, 4.75, UP_Z0, UP_Z1, 0.06)
    kit.prism_y(sb, up, WY0, WY1, GU)
    # 下梁外覆压条 7 段（留 40 mm 工艺缝），说明可拆检修压板
    n, gap = 7, 0.04
    span = (WY1 - WY0) - 2 * 0.04
    seg = (span - gap * (n - 1)) / n
    y = WY0 + 0.04
    for _ in range(n):
        kit.box(sb, 4.775, 4.80, y, y + seg, 0.10, 0.35, GU)
        y += seg + gap
    # 上梁与横框上弦的对接压板（5 处，压住对接缝）
    for yc in FYS:
        kit.box(sb, 4.74, 4.78, yc - 0.20, yc + 0.20, 3.76, 4.16, GU)
    ob = kit.finish("TRS_long_beams_01", sb, col, 0.0, True)
    return _keep_bevel(ob, 0.010)


# ================================================================ 3. 五道横框
def _top_chord(sb, y0, y1):
    """上弦 I 梁：下翼缘 / 腹板 / 上翼缘（Z 3.80..4.12），X 4.75..7.03。"""
    kit.box(sb, 4.75, 7.03, y0, y1, FR_UP_Z0, FR_UP_Z0 + 0.06, GU)
    kit.box(sb, 4.75, 7.03, y0, y1, FR_UP_Z1 - 0.06, FR_UP_Z1, GU)
    yc = 0.5 * (y0 + y1)
    hw = min(0.055, (y1 - y0) * 0.22)
    kit.box(sb, 4.75, 7.03, yc - hw, yc + hw, FR_UP_Z0 + 0.04, FR_UP_Z1 - 0.04, GU)


def _web_stiff(sb, xc, yc, hw):
    kit.box(sb, xc - 0.022, xc + 0.022, yc - hw, yc + hw, FR_UP_Z0 + 0.04, FR_UP_Z1 - 0.04, GU)


def _end_plate(sb, yc, hw):
    """外端挂接板：到 X 7.09，上下切角。"""
    pts = [(yc - hw, END_Z0 + 0.05), (yc - hw + 0.05, END_Z0), (yc + hw - 0.05, END_Z0),
           (yc + hw, END_Z0 + 0.05), (yc + hw, END_Z1 - 0.06), (yc + hw - 0.06, END_Z1),
           (yc - hw + 0.06, END_Z1), (yc - hw, END_Z1 - 0.06)]
    kit.prism_x(sb, pts, 7.00, X_MOUNT, GU)


def _lower_chord_prism(sb, yc, hw):
    pts = [(yc - hw, LO_Z0 + 0.04), (yc - hw + 0.04, LO_Z0), (yc + hw - 0.04, LO_Z0),
           (yc + hw, LO_Z0 + 0.04), (yc + hw, LO_Z1 - 0.04), (yc + hw - 0.04, LO_Z1),
           (yc - hw + 0.04, LO_Z1), (yc - hw, LO_Z1 - 0.04)]
    kit.prism_x(sb, pts, 4.75, 7.03, GU)


def build_frames(col):
    # 5 道横框：上弦 I 梁 + 下弦箱梁 + K 斜撑 + 外端 4 螺栓挂接板
    # 功能：把墙（芯壁）荷载跨到 08 内框 | 位置：俯视实测主柱 Y 2.84-3.89 等 | 装配：端板 7.09 挂接
    sb = kit.SB()
    for yc in FYS:
        if abs(yc - MAIN_Y) < 1e-6:
            _frame_main(sb)
            continue
        hw = 0.13
        _top_chord(sb, yc - hw, yc + hw)
        _web_stiff(sb, 5.56, yc, 0.10)
        _web_stiff(sb, 6.42, yc, 0.10)
        _lower_chord_prism(sb, yc, hw)
        _end_plate(sb, yc, 0.14)
        # 外端竖杆 + K 斜撑 + 中竖杆
        kit.box(sb, 6.86, 7.03, yc - 0.10, yc + 0.10, 1.26, 3.84, GU)
        _bar_xz(sb, 4.78, 1.22, 6.94, 2.80, yc - 0.09, yc + 0.09, 0.20, GU)
        kit.box(sb, 5.82, 5.90, yc - 0.09, yc + 0.09, 1.26, 2.06, GU)
        # 端板内侧加劲肋（贴外端竖杆）
        kit.box(sb, 6.94, 7.00, yc - 0.045, yc + 0.045, 2.80, 3.80, GU)
    ob = kit.finish("TRS_frames_01", sb, col, 0.0, True)
    return _keep_bevel(ob, 0.008, segments=1)


def _frame_main(sb):
    """Y +3.40 主框：1.00 m 宽双腹板箱框 + 双 K 斜撑。"""
    yA, yB = MAIN_Y - 0.5 * MAIN_W, MAIN_Y + 0.5 * MAIN_W
    wi = 0.06
    # 上弦箱：上下盖板 + 双腹板 + 3 道横隔
    kit.box(sb, 4.75, 7.03, yA, yB, FR_UP_Z0, FR_UP_Z0 + 0.06, GU)
    kit.box(sb, 4.75, 7.03, yA, yB, FR_UP_Z1 - 0.06, FR_UP_Z1, GU)
    kit.box(sb, 4.75, 7.03, yA, yA + wi, FR_UP_Z0 + 0.04, FR_UP_Z1 - 0.04, GU)
    kit.box(sb, 4.75, 7.03, yB - wi, yB, FR_UP_Z0 + 0.04, FR_UP_Z1 - 0.04, GU)
    for xc in (5.15, 5.85, 6.55):
        kit.box(sb, xc - 0.02, xc + 0.02, yA + wi, yB - wi, FR_UP_Z0 + 0.04, FR_UP_Z1 - 0.04, GU)
    # 下弦箱
    kit.box(sb, 4.75, 7.03, yA, yB, LO_Z0, LO_Z0 + 0.06, GU)
    kit.box(sb, 4.75, 7.03, yA, yB, LO_Z1 - 0.06, LO_Z1, GU)
    kit.box(sb, 4.75, 7.03, yA, yA + wi, LO_Z0 + 0.04, LO_Z1 - 0.04, GU)
    kit.box(sb, 4.75, 7.03, yB - wi, yB, LO_Z0 + 0.04, LO_Z1 - 0.04, GU)
    for xc in (5.15, 5.85, 6.55):
        kit.box(sb, xc - 0.02, xc + 0.02, yA + wi, yB - wi, LO_Z0 + 0.04, LO_Z1 - 0.04, GU)
    # 双腹板 K 斜撑 + 中竖杆 + 外端竖杆
    for yw in (yA + 0.03, yB - 0.03):
        kit.box(sb, 6.86, 7.03, yw - 0.04, yw + 0.04, 1.26, 3.84, GU)
        _bar_xz(sb, 4.78, 1.22, 6.94, 2.80, yw - 0.04, yw + 0.04, 0.20, GU)
        kit.box(sb, 5.82, 5.90, yw - 0.04, yw + 0.04, 1.26, 2.06, GU)
    # 端板不是整面盲板：上下挂接座 + 两侧边条，中间开窗露出框内斜撑
    for z0, z1 in ((END_Z0, 1.46), (3.66, END_Z1)):
        _plate_yz(sb, MAIN_Y, 0.54, z0, z1, 0.05, 7.00, X_MOUNT, GU)
    for ya, yb in ((MAIN_Y - 0.54, MAIN_Y - 0.40), (MAIN_Y + 0.40, MAIN_Y + 0.54)):
        kit.prism_x(sb, kit.chamfer_rect(ya, yb, 1.40, 3.72, 0.04), 7.00, X_MOUNT, GU)


# ================================================================ 4. 上弦平面交叉撑
def build_brace_plan(col):
    # 上弦平面 X 形交叉圆管，只布两处露空开间（俯视露空带核心读层）
    # 功能：抗侧向扭转 | 位置：-2.0→+0.9、+3.4→+6.5 | 装配：端头插入上弦 I 梁腹板
    sb = kit.SB()
    for ya, yb in ((-2.00, 0.90), (3.40, 6.50)):
        _tube(sb, (4.98, ya, 4.02), (6.82, yb, 4.02), 0.08, 12, LG)
        _tube(sb, (4.98, yb, 3.88), (6.82, ya, 3.88), 0.08, 12, LG)
        # 交叉点节点板
        pts = kit.chamfer_rect(5.62, 6.18, 0.5 * (ya + yb) - 0.30, 0.5 * (ya + yb) + 0.30, 0.06)
        kit.prism_z(sb, pts, 3.905, 3.94, GU)
        # 四角节点板
        for xa in (4.95, 6.84):
            for yy, s in ((ya, 1.0), (yb, -1.0)):
                yc = yy + s * 0.28
                pts = kit.chamfer_rect(xa - 0.20, xa + 0.20, yc - 0.22, yc + 0.22, 0.05)
                kit.prism_z(sb, pts, 3.80, 3.835, GU)
    ob = kit.finish("TRS_brace_plan_01", sb, col, 0.0, True)
    return _keep_bevel(ob, 0.008, segments=1)


# ================================================================ 5. 08 底槛轨
def build_sill(col):
    # 工字轨：底翼 / 腹板 / 顶翼，顶翼承 5 根托柱 -> 下弦
    # 功能：贯通底槛兼托梁 | 位置：08 内框下沿 | 装配：托柱上端顶下弦 10 mm
    sb = kit.SB()
    # 工字轨：底翼 + 腹板 + 顶翼（叠 10 mm 防共面）
    kit.box(sb, 6.75, 7.06, Y0, 7.45, 0.00, 0.06, GU)
    kit.box(sb, 6.83, 6.98, Y0, 7.45, 0.05, 0.25, GU)
    kit.box(sb, 6.75, 7.06, Y0, 7.45, 0.24, 0.30, GU)
    for yc in FYS:
        kit.box(sb, 6.82, 6.98, yc - 0.07, yc + 0.07, 0.28, 1.02, GU)
        kit.box(sb, 6.78, 7.02, yc - 0.11, yc + 0.11, 0.24, 0.30, GU)
        kit.box(sb, 6.80, 6.99, yc - 0.10, yc + 0.10, 1.00, 1.06, GU)
    for yy, s in ((Y0 + 0.003, 1.0), (7.45 - 0.048, -1.0)):
        kit.box(sb, 6.745, 7.055, yy, yy + 0.045, 0.001, 0.309, GU)
    ob = kit.finish("TRS_sill_01", sb, col, 0.0, True)
    return _keep_bevel(ob, 0.008, segments=1)


# ================================================================ 6. 纵向露空主管
def build_pipes(col):
    # 2 根纵向主管 + 每横框 1 套管箍支架（主框为横担），斜撑上立托座
    # 功能：冷却/液压主干 | 位置：X 5.40 Z 2.20 / X 6.15 Z 2.60 | 装配：管箍抱管 + 托座坐在 K 斜撑上
    P1 = float(TR["pipes"][0][0]), float(TR["pipes"][0][1]), float(TR["pipes"][0][2])
    P2 = float(TR["pipes"][1][0]), float(TR["pipes"][1][1]), float(TR["pipes"][1][2])
    py0, py1 = float(TR["pipes_y"][0]), float(TR["pipes_y"][1])
    sb = kit.SB()
    kit.cyl_y(sb, P1[0], P1[1], py0, py1, P1[2], 12, LG)
    kit.cyl_y(sb, P2[0], P2[1], py0, py1, P2[2], 12, LG)
    # 两端法兰（离端头 20 mm，露出管头）
    for (cx, cz, r) in (P1, P2):
        for yy in (py0 + 0.02, py1 - 0.08):
            kit.cyl_y(sb, cx, cz, yy, yy + 0.06, r + 0.045, 12, GU)
    # 每横框一套管箍
    for yc in FYS:
        for (cx, cz, r, ped_z0) in ((P1[0], P1[1], P1[2], 1.70), (P2[0], P2[1], P2[2], 2.26)):
            wy = 0.055 if abs(yc - MAIN_Y) > 1e-6 else 0.12
            _ring_circ_y(sb, cx, cz, r + 0.003, r + 0.035, yc - wy, yc + wy, 12, GU)
            kit.box(sb, cx - 0.05, cx + 0.05, yc - 0.045, yc + 0.045, cz - r - 0.06, cz - r + 0.01, GU)
            if abs(yc - MAIN_Y) < 1e-6:
                kit.box(sb, cx - 0.06, cx + 0.06, MAIN_Y - 0.5, MAIN_Y + 0.5, ped_z0, cz - r + 0.01, GU)
            else:
                kit.box(sb, cx - 0.06, cx + 0.06, yc - 0.05, yc + 0.05, ped_z0, cz - r + 0.01, GU)
    ob = kit.finish("TRS_pipes_01", sb, col, 0.0, True)
    return _keep_bevel(ob, 0.004, segments=1)


# ================================================================ 7. 检修格栅台
def build_catwalk(col):
    # 横框 3-4 之间格栅踏板 + 内舷 Ø0.05 护栏（外舷让开管束不放栏杆）
    # 功能：检修站立面 | 位置：Y 3.90..6.00, X 5.05..6.25, Z 1.30 | 装配：纵梁坐在横框下弦上
    CW = TR["catwalk"]
    y0, y1 = float(CW["y0"]), float(CW["y1"])
    z = float(CW["z"])
    x0, x1 = 5.05, 6.25
    sb = kit.SB()
    for xa in (x0 + 0.06, 5.63, x1 - 0.06):
        kit.box(sb, xa - 0.05, xa + 0.05, y0, y1, z - 0.06, z, LG)
    # 格栅条：横向密排（40/60 开孔率）
    n = 24
    pitch = (y1 - y0 - 0.06) / n
    for k in range(n):
        ya = y0 + 0.03 + k * pitch
        kit.box(sb, x0, x1, ya, ya + 0.034, z - 0.04, z, BK)
    # 内舷踢脚板
    kit.box(sb, x0, x0 + 0.04, y0, y1, z, z + 0.12, BK)
    # 护栏：3 根立柱 + 上下两道横杆（内舷）
    for yy in (y0 + 0.06, 0.5 * (y0 + y1), y1 - 0.06):
        kit.cyl_z(sb, 5.10, yy, z + 0.10, z + 1.02, 0.025, 10, LG)
        kit.box(sb, 5.06, 5.14, yy - 0.04, yy + 0.04, z + 0.10, z + 0.14, LG)
    kit.cyl_y(sb, 5.10, z + 1.00, y0 + 0.06, y1 - 0.06, 0.025, 10, LG)
    kit.cyl_y(sb, 5.10, z + 0.58, y0 + 0.06, y1 - 0.06, 0.020, 10, LG)
    ob = kit.finish("TRS_catwalk_01", sb, col, 0.0, True)
    return _keep_bevel(ob, 0.003, segments=1)


# ================================================================ 8. 08 端盖悬臂
def build_cap_arm(col):
    # 空心箱梁 0.70x0.90：上下盖板 + 双腹板 + 5 道横隔；端部上下三角加劲板挂 08 端盖内面
    # 功能：把 08 端盖（尾翼段）吊在中段承力框上 | 位置：Y 9.05..9.75, Z 3.30..4.20 | 装配：根部埋芯壁 20 mm
    CA = TR["cap_arm"]
    cy0, cy1 = 9.05, 9.75
    z0, z1 = float(CA["z0"]), float(CA["z1"])
    sb = kit.SB()
    kit.box(sb, X_ROOT, X_MOUNT, cy0, cy1, z1 - 0.10, z1, GU)
    kit.box(sb, X_ROOT, X_MOUNT, cy0, cy1, z0, z0 + 0.10, GU)
    kit.box(sb, X_ROOT, X_MOUNT, cy0, cy0 + 0.08, z0 + 0.08, z1 - 0.08, GU)
    kit.box(sb, X_ROOT, X_MOUNT, cy1 - 0.08, cy1, z0 + 0.08, z1 - 0.08, GU)
    for xc in (4.72, 5.24, 5.78, 6.32, 6.84):
        kit.box(sb, xc - 0.015, xc + 0.015, cy0 + 0.08, cy1 - 0.08, z0 + 0.08, z1 - 0.08, GU)
    # 根部法兰（埋芯壁 20 mm）与 08 端盖挂接板
    kit.box(sb, X_ROOT, 4.37, 8.95, 9.85, z0, z1, GU)
    kit.box(sb, 7.03, X_MOUNT, 8.85, 9.95, z0, z1, GU)
    # 端盖侧上下三角加劲板（贴在端板前面、梁腹两侧）
    for za, zb in ((z1 - 0.09, z1 - 0.01), (z0 + 0.01, z0 + 0.09)):
        kit.prism_z(sb, [(6.55, 8.60), (7.09, 8.60), (7.09, 9.10)], za, zb, GU)
        kit.prism_z(sb, [(6.55, 10.20), (7.09, 10.20), (7.09, 9.70)], za, zb, GU)
    # 加劲板外缘立条（把两片翼连成挂接框）
    kit.box(sb, 7.02, 7.09, 8.60, 8.66, z0 + 0.02, z1 - 0.02, GU)
    kit.box(sb, 7.02, 7.09, 10.14, 10.20, z0 + 0.02, z1 - 0.02, GU)
    # 腹板竖向加劲肋（打破大平面）
    for xc in (4.92, 6.38):
        kit.box(sb, xc - 0.035, xc + 0.035, cy0 - 0.020, cy0 + 0.020, z0 + 0.10, z1 - 0.10, GU)
        kit.box(sb, xc - 0.035, xc + 0.035, cy1 - 0.020, cy1 + 0.020, z0 + 0.10, z1 - 0.10, GU)
    # 根部上下楔板（向芯壁放脚）
    kit.prism_z(sb, [(4.36, 8.88), (5.10, cy0), (5.10, cy1), (4.36, 9.92)], z1 - 0.08, z1 - 0.02, GU)
    kit.prism_z(sb, [(4.36, 8.88), (5.10, cy0), (5.10, cy1), (4.36, 9.92)], z0 + 0.02, z0 + 0.08, GU)
    ob = kit.finish("TRS_cap_arm_01", sb, col, 0.0, True)
    # D040 薄单指定 polytope_from_planes：端头上下外角 45 度切角
    kit.polytope_from_planes(ob, [((7.02, 0.0, z1 - 0.06), (0.7071, 0.0, 0.7071)),
                                  ((7.02, 0.0, z0 + 0.06), (0.7071, 0.0, -0.7071))])
    return _keep_bevel(ob, 0.010)


# ================================================================ 9. 结构螺栓
def build_bolts(col):
    # 只放结构性紧固件：横框端板 / 主框 / 端盖悬臂 / 纵梁压条 / 托柱 / 管法兰
    sb = kit.SB()
    af, rise = 0.042, 0.013
    for yc in FYS:
        if abs(yc - MAIN_Y) < 1e-6:
            for yy in (MAIN_Y - 0.36, MAIN_Y + 0.36):
                for zz in (1.08, 1.22, 3.86, 4.04):
                    kit.hex_head(sb, _m_nx(7.00, yy, zz), af, rise, LG)
        else:
            for yy in (yc - 0.075, yc + 0.075):
                for zz in (1.08, 1.22, 3.86, 4.04):
                    kit.hex_head(sb, _m_nx(7.00, yy, zz), af, rise, LG)
    for yy in (9.16, 9.64):
        for zz in (3.46, 4.04):
            kit.hex_head(sb, _m_nx(7.03, yy, zz), af, rise, LG)
    # 纵梁压条 2 颗/段
    n, gap = 7, 0.04
    span = (WY1 - WY0) - 2 * 0.04
    seg = (span - gap * (n - 1)) / n
    y = WY0 + 0.04
    for _ in range(n):
        kit.hex_head(sb, _m_px(4.80, y + 0.30, 0.225), af, rise, LG)
        kit.hex_head(sb, _m_px(4.80, y + seg - 0.30, 0.225), af, rise, LG)
        y += seg + gap
    # 托柱 2 颗
    for yc in FYS:
        for zz in (0.62, 0.88):
            kit.hex_head(sb, _m_px(6.98, yc, zz), af, rise, LG)
    # 管法兰 4 颗（+Y 端）
    for cx, cz, r in ((5.40, 2.20, 0.24), (6.15, 2.60, 0.18)):
        for k in range(4):
            a = math.radians(45.0 + 90.0 * k)
            kit.hex_head(sb, _m_py(cx + (r * 0.5 + 0.035) * math.cos(a),
                                   float(TR["pipes_y"][1]) - 0.08,
                                   cz + (r * 0.5 + 0.035) * math.sin(a)), af, rise, LG)
    return kit.finish("TRS_bolts_01", sb, col, 0.0, True)


# ================================================================ 自检
def _report(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    per = {}
    boxes = {}
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        per[ob.name] = sum(max(len(f.vertices) - 2, 0) for f in me.polygons)
        vs = [obe.matrix_world @ v.co for v in me.vertices]
        if vs:
            boxes[ob.name] = [[round(min(v[i] for v in vs), 3) for i in range(3)],
                              [round(max(v[i] for v in vs), 3) for i in range(3)]]
        obe.to_mesh_clear()
    bb = a["bbox"]
    out = dict(a)
    out.update({
        "tris_per_object": per,
        "boxes": boxes,
        "x_ok": bool(bb and bb[0][0] >= 4.32 and bb[1][0] <= 7.10),
        "y_ok": bool(bb and -3.75 <= bb[0][1] <= -3.68 and 10.19 <= bb[1][1] <= 10.22),
        "z_ok": bool(bb and -0.01 <= bb[0][2] and bb[1][2] <= 4.31),
        "clear_08": round(float(I08["shoulder_x_in"]) - bb[1][0], 4) if bb else None,
        "top_ok": bool(a["tris"] <= 28000 and a["nonmanifold"] == 0 and a["degenerate"] == 0
                       and not a["bad_slots"]),
    })
    print("DSH_TRS_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ================================================================ 入口
def build(ctx):
    col = ctx["collection"]
    BEVELS.clear()
    made = []
    made.append(build_wall(col))
    made.append(build_long_beams(col))
    made.append(build_frames(col))
    made.append(build_brace_plan(col))
    made.append(build_sill(col))
    made.append(build_pipes(col))
    made.append(build_catwalk(col))
    made.append(build_cap_arm(col))
    made.append(build_bolts(col))
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names

