# -*- coding: utf-8 -*-
"""B2 全景嵌套驾驶舱与前防撞护杠 —— CPK_frame / CPK_glass / CPK_interior /
CPK_console / CPK_seat / FWD_jaw（v1，只建 +X 右舷，X=0 为对称切面）

依据：briefs/B2_cockpit_v1.md、D036 全景三面通透、FWD_wedge v5（mod_B1_fwd_wedge.py）
实测接口（2026-11-27 无头射线复核 fwd_wedge_v5.blend）：
  - 顶檐下底面 Z=4.18，前缘（Z=4.18）Y=-22.276，后隔墙 Y=-17.60，
    外缘 X=2.75@Y=-22.45 -> 3.55@Y=-17.55
  - 下窗台顶面 Z=1.72，前缘 Y=-21.15，外缘 X=2.45@Y=-21.15 -> 3.25@Y=-17.55
  - 下窗台底面 Z=1.15；后过渡隔墙底面在 Y=-16.65 处实测 Z=1.548（45° 上收）
  - 驾驶舱区 Z 1.72..4.18 三面敞开，无布尔隧道

几何决策（与派单数值的差异必须记录）：
  1. 侧玻璃四点共面修正：派单给的上沿 X 2.58->3.42（Y -22.08..-17.64）与下沿
     X 2.30->3.14（Y -21.04..-17.64）在不改前缘斜度时并非共面（实测最大偏差
     ~0.19 m）。本模块固定 A 柱前缘与上沿，令下沿后角由平面方程反解为
     X=2.939（Y=-17.66），四点共面误差 < 1e-6；玻璃后缘收在 B 柱内 20 mm。
  2. 护杠后端：派单终点 (Y=-16.65, Z=1.45) 位于后隔墙底面(Z=1.548)下方 98 mm，
     因此保留该 45° 折点，再接一小段收头管 + 深炭端部抱箍/立板桥接进隔墙，
     保证“不悬空”，桥接关系在自检里输出。
  3. 材质槽：M_Glass_Canopy / M_Emissive_Core 是全船 7 槽标准名（spec.MATERIAL_ID_MAP
     的语义端）。kit 只有占位别名 M_Glass / M_RedLamp，本模块在落对象后按槽替换成
     标准名，并给玻璃设置 35 mm 实体、低粗糙度、Alpha 0.35 的熏黑玻璃参数。
     不修改 ship_kit.py / run_module.py / spec.py。

层结构（v1 基础 6 件 + v2 英雄级 4 件 = 10 件）：
  1 CPK_frame_01    头/窗台嵌槽压条 + 斜置八角 A 柱 + B 柱 + 后横梁（无中央立柱）
  2 CPK_glass_01    35 mm 真实厚度、100% 平面四边形前风挡 + 侧全景玻璃
  3 CPK_interior_01 地板 / 防眩顶棚 / 后隔舱壁（竖肋 / 气密门 / 防滚支架）
  4 CPK_console_01  前倾仪表台 + 防眩檐 + 2 块内凹发光屏 + 操纵杆 + 节流阀组
    CPK_seat_01     右舷重工装甲座椅（镜像后成并列双座）
  5 FWD_jaw_01      下沿橙色八角管状防撞护杠 + 3 组抱箍支座 + 后部端座
  6 CPK_roof_lights_01 顶檐双探照灯组（右舷 1 套，合龙镜像成对称双灯）：
                       深炭法兰座 + 转台 + U 型双耳俯仰支架 + 12° 前倾大倒角橙壳
                       + 深炭前框/黑色内衬环/内凹发光透镜 + 灯尾软管与接线盒
  7 CPK_roof_rails_01  低矮安全护栏（4 立柱 + 3 段八角管 + 节点抱箍）
                       + 前唇台阶式防撞压条（GU 两级 + BK 暗槽 + 防撞棱）
                       + 外前角示廓/对接小灯（GU 座 + EM 前透镜 + RL 顶灯）
  8 CPK_ext_tools_01   侧后外挂液压传感长杆（裸钢/深炭两段 + 3 组卡箍吊耳 + 接线盒/护线）
                       + 前肩外缘齐平多边形传感盒（45° 切角盖 + BK 光学窄槽 + LG 紧固框）
                       + B 柱外前角 RCS/对接喷口簇（2 组叠加深凹方口）
                       + 下窗台外侧拉手与 3 处防滑踩踏点
  9 FWD_sensor_01      下颌深凹光电/机炮传感舱：多面体装甲壳（45° 切角 + 折面刻槽）
                       + 前脸台阶板 + 深凹光学腔（BK 内壁 + LG 圆形镜头环 + EM 内凹镜）
                       + 双联细长传感/机炮短管（消焰环 + 校准环 + 深凹膛口）
                       + 下颌龙骨压条 + 侧面扣块 + 后栓接耳板（跨 160 mm 暗缝）

v2 接口全部以 fwd_wedge_v5.blend 逐点射线实测（2026-11-27 09:04）：
  - 顶檐顶面 Z=4.78 平直；顶面外沿 = brow_x(y) - 0.118（45° 折肩）
  - 前唇 25° 斜面 Y(z) = -22.276 - tan25°(z-4.18)，顶沿 Y=-22.556
  - 后段橙壁外侧 X = 3.55@-17.60 -> 4.55@-15.50；底面收利线 1.00@-17.0 -> 3.35@-15.5
  - 前肩梁顶面 Z = 5.042@-15.10、5.013@-13.66（斜率 -0.0206/m），外沿 4.55@-15.47 -> 6.65@-10.219
  - 前肩梁悬挑底：内侧 4.52；外侧斜面 4.52@x4.40 -> 3.30@x_out-0.18
  - 下窗台底面 1.15、外侧面 2.45@-21.15 -> 3.25@-17.55；芯体前壁 -17.495、后隔墙前脸 -17.60

与派单数值的差异（按实测校正，避免悬浮/穿模，均须保留）：
  1. 护栏中心线取 brow_x(y)-0.19：法兰外缘正好落在顶面外沿内 ~1 cm，派单 -0.12 会把法兰压出折肩；
  2. 前唇压条下段 X<=2.44（z=4.62 处折肩只到 x~2.46）、上段 X<=2.58，端头 45° 收斜；
  3. RCS 簇 X 改 3.46..3.90（该 Y 段橙壁为 3.53..3.71），派单 3.35..3.68 会整块埋进橙甲；
  4. 外挂长杆 Z=3.245；吊耳 B 改横向凸耳栓入橙壁（该处橙壁底 3.32，竖向吊耳无生根面）；
     吊耳 C 沿肩梁悬挑底斜面做楔形顶边（埋入 50 mm）；长杆前端让开 RCS 簇移至 Y=-17.15；
  5. 下颌传感舱后端 -17.655 与芯体前壁 -17.495 之间 160 mm 暗缝用 2 块后栓接耳板跨接
     （伸至 -17.40、埋入芯体 95 mm）；舱顶与窗台底面留 2 mm 暗缝；
  6. 传感舱侧面扣块凸至 X=2.19（派单 2.15 为壳体面），作栓接凸台用。

自检硬门禁：nonmanifold=0 / degenerate=0 / tris<=28000 / bad_slots=[] / min_x=0；
v1 冻结 6 件逐件与 modules/versions/cockpit_v1.py 产物比对零漂移（tris/包围盒/材质槽全等）。
"""
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

import spec
from modules import ship_kit as kit

OR, GU, BK, WH, LG, RL, GL = kit.OR, kit.GU, kit.BK, kit.WH, kit.LG, kit.RL, kit.GL
EM = kit.EM
BT = spec.BEVEL_TIERS

# ============================================================ FWD_wedge v5 接口
BROW_BOT_Z = 4.18
BROW_FRONT_Y = -22.276
BROW_X0, BROW_Y0 = 2.75, -22.45
BROW_X1, BROW_Y1 = 3.55, -17.55
SILL_TOP_Z = 1.72
SILL_FRONT_Y = -21.15
SILL_BOT_Z = 1.15
SILL_X0, SILL_Y0 = 2.45, -21.15
SILL_X1, SILL_Y1 = 3.25, -17.55
BACK_Y = -17.60
BLOCK_BOT_AT = {  # 后隔墙底面实测（Y -> Z）
    -17.30: 1.000, -17.10: 1.000, -16.75: 1.3917, -16.65: 1.5483, -16.55: 1.7050,
}


def brow_x(y):
    return BROW_X0 + (BROW_X1 - BROW_X0) * (y - BROW_Y0) / (BROW_Y1 - BROW_Y0)


def sill_x(y):
    return SILL_X0 + (SILL_X1 - SILL_X0) * (y - SILL_Y0) / (SILL_Y1 - SILL_Y0)


def block_bot(y):
    """后隔墙底面（-17.30..-15.50 为 45° 上收段，实测线性 1.5667/m）。"""
    if y <= -17.30:
        return 1.000
    return 1.000 + 1.5667 * (y + 17.00)


# ---- 玻璃（格构基准） ---------------------------------------------------------
GLASS_T = 0.035
FG_TOP_Z, FG_BOT_Z = 4.10, 1.80
FG_TOP_Y, FG_BOT_Y = -22.10, -21.04
FG_TOP_X, FG_BOT_X = 2.52, 2.25

SG_TOP_Z, SG_BOT_Z = 4.10, 1.80
SG_FRONT_Y, SG_REAR_Y = -22.08, -17.66
SG_TOP_FRONT_X = 2.58
SG_TOP_REAR_X = 2.58 + (3.42 - 2.58) * (SG_REAR_Y + 22.08) / ( -17.64 + 22.08)
SG_BOT_FRONT_X = 2.30

FRONT_QUAD = [Vector((0.0, FG_TOP_Y, FG_TOP_Z)), Vector((FG_TOP_X, FG_TOP_Y, FG_TOP_Z)),
              Vector((FG_BOT_X, FG_BOT_Y, FG_BOT_Z)), Vector((0.0, FG_BOT_Y, FG_BOT_Z))]


def _plane_n(a, b, c):
    return (Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)).normalized()


FRONT_N = _plane_n(FRONT_QUAD[0], FRONT_QUAD[1], FRONT_QUAD[2])
if FRONT_N.y > 0:
    FRONT_N = -FRONT_N  # 外法向朝前（-Y）

_SG_A = Vector((SG_TOP_FRONT_X, SG_FRONT_Y, SG_TOP_Z))
_SG_B = Vector((SG_TOP_REAR_X, SG_REAR_Y, SG_TOP_Z))
_SG_C = Vector((SG_BOT_FRONT_X, FG_BOT_Y, SG_BOT_Z))
SIDE_N = _plane_n(_SG_A, _SG_B, _SG_C)
if SIDE_N.x < 0:
    SIDE_N = -SIDE_N  # 外法向朝 +X


def _plane_x(n, p, y, z):
    """平面 n·(P-p)=0 上给定 (y,z) 的 x。用于把侧玻璃下沿后角严格投到同一个平面。"""
    return p.x - (n.y * (y - p.y) + n.z * (z - p.z)) / n.x


_SG_D = Vector((_plane_x(SIDE_N, _SG_A, SG_REAR_Y, SG_BOT_Z), SG_REAR_Y, SG_BOT_Z))
SIDE_QUAD = [_SG_A.copy(), _SG_B.copy(), _SG_D.copy(), _SG_C.copy()]

# 侧玻璃平面 X(Y,Z)：用来给 B 柱 / 侧压条做 1.5 mm 贴合间隙
def side_x(y, z):
    return _plane_x(SIDE_N, _SG_A, y, z)


SIDE_TOP_X = {  # 上沿 X(Y)
    -22.08: SG_TOP_FRONT_X, -17.66: SG_TOP_REAR_X,
}


def side_top_x(y):
    return SG_TOP_FRONT_X + (SG_TOP_REAR_X - SG_TOP_FRONT_X) * (y - SG_FRONT_Y) / (SG_REAR_Y - SG_FRONT_Y)


def side_bot_x(y):
    return SG_BOT_FRONT_X + (SIDE_QUAD[2].x - SG_BOT_FRONT_X) * (y - FG_BOT_Y) / (SG_REAR_Y - FG_BOT_Y)


# ============================================================ 公共小工具
def _box(sb, x0, x1, y0, y1, z0, z1, mat):
    kit.box(sb, x0, x1, y0, y1, z0, z1, mat)


def _prism_x(sb, poly_yz, x0, x1, mat):
    kit.prism_x(sb, poly_yz, x0, x1, mat)


def _prism_y(sb, poly_xz, y0, y1, mat):
    kit.prism_y(sb, poly_xz, y0, y1, mat)


def _prism_z(sb, poly_xy, z0, z1, mat):
    kit.prism_z(sb, poly_xy, z0, z1, mat)


def _m4(x_axis, y_axis, z_axis, origin):
    m = Matrix((Vector(x_axis), Vector(y_axis), Vector(z_axis))).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def _slab(sb, quad, n_out, thick, mat):
    """沿外法向的反方向挤出 thick 的封闭平板（面数最少，平面严格）。"""
    n_in = -Vector(n_out).normalized() * thick
    A = [Vector(q) for q in quad]
    B = [q + n_in for q in A]
    sb.face(A, mat)
    sb.face(B[::-1], mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(A[i], A[j], B[j], B[i], mat)


def _sweep_rect(sb, p0, p1, pts2d, mat):
    """沿 p0->p1 扫掠局部 (u,v) 截面；u 取垂直于轴线的 YZ 方向，v 取 +X 近似。"""
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = (p1 - p0).normalized()
    u = Vector((0.0, d.z, -d.y))
    if u.length < 1e-9:
        u = Vector((0.0, 1.0, 0.0))
    u.normalize()
    v = u.cross(d)
    v.normalize()
    A = [p0 + u * a + v * b for a, b in pts2d]
    B = [p1 + u * a + v * b for a, b in pts2d]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(A[i], A[j], B[j], B[i], mat)


def _oct_section(w_af, ch=0.0):
    """边长按对边距 w_af 的正八边形截面（u 方向为 0°，上下左右均为平面）。"""
    r = (w_af * 0.5) / math.cos(math.radians(22.5))
    out = []
    for k in range(8):
        a = math.radians(22.5 + 45.0 * k)
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def _chamfer_rect_pts(u0, u1, v0, v1, c):
    return kit.chamfer_rect(u0, u1, v0, v1, c)


def _tube(sb, p0, p1, af, mat, caps=True):
    _sweep_rect(sb, p0, p1, _oct_section(af), mat)


def _tube_node(sb, p, d, af, length, mat):
    d = Vector(d).normalized()
    _tube(sb, Vector(p) - d * (length * 0.5), Vector(p) + d * (length * 0.5), af, mat)


def _bolt(sb, m4, af=0.045, rise=0.014, mat=LG):
    kit.hex_frustum(sb, m4, af, -0.002, rise, min(0.006, rise * 0.4), mat)


def _finish(name, sb, col, bevel=0.0, seg=1, angle=40.0, weld=0.0):
    ob = kit.finish(name, sb, col, bevel=0.0, seal=False)
    if bevel > 0:
        kit.add_bevel(ob, bevel, segments=seg, angle_deg=angle)
        if weld > 0:
            # 细长盒体倒角后可能在截面尖角留下 <1 mm 三角面；WELD 收口后重新挂 WN
            for m in list(ob.modifiers):
                if m.type == "WEIGHTED_NORMAL":
                    ob.modifiers.remove(m)
            wm = ob.modifiers.new("WELD", "WELD")
            wm.merge_threshold = weld
            wm.mode = "ALL"
            wn = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
            wn.keep_sharp = True
    return ob


def _swap_slot(ob, old_name, new_mat):
    for s in ob.material_slots:
        if s.material and s.material.name == old_name:
            s.material = new_mat


def _principled(m):
    m.use_nodes = True
    return m.node_tree.nodes.get("Principled BSDF")


def _set_in(bsdf, names, value):
    if bsdf is None:
        return
    for k in names:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = value
            return


def _ensure_special_mats():
    """标准 7 槽里的玻璃/自发光材质（kit 只有别名，这里按标准名建实体）。"""
    g = bpy.data.materials.get("M_Glass_Canopy") or bpy.data.materials.new("M_Glass_Canopy")
    b = _principled(g)
    _set_in(b, ("Base Color",), (0.035, 0.050, 0.065, 1.0))
    _set_in(b, ("Metallic",), 0.0)
    _set_in(b, ("Roughness",), 0.06)
    _set_in(b, ("IOR",), 1.47)
    _set_in(b, ("Alpha",), 0.35)
    _set_in(b, ("Coat Weight", "Clearcoat"), 0.25)
    _set_in(b, ("Coat Roughness", "Clearcoat Roughness"), 0.03)
    g.diffuse_color = (0.035, 0.050, 0.065, 0.35)

    e = bpy.data.materials.get("M_Emissive_Core") or bpy.data.materials.new("M_Emissive_Core")
    b = _principled(e)
    _set_in(b, ("Base Color",), (0.02, 0.05, 0.06, 1.0))
    _set_in(b, ("Metallic",), 0.0)
    _set_in(b, ("Roughness",), 0.32)
    _set_in(b, ("Emission Color", "Emission"), (0.16, 0.72, 0.82, 1.0))
    _set_in(b, ("Emission Strength",), 3.0)
    e.diffuse_color = (0.10, 0.55, 0.65, 1.0)
    return g, e


# ============================================================ 1. 窗框与嵌槽
def build_frame(col):
    sb = kit.SB()

    # ---- 上嵌槽压条（正面）：Z 4.02..4.19，Y -22.245..-22.095，X 0..2.56
    # 功能：托住风挡上缘并压紧密封 | 位置：紧贴顶檐下沿、内收 3 cm | 装配：上沿嵌进橙甲 10 mm
    _prism_x(sb, kit.chamfer_rect(-22.245, -22.095, 4.020, 4.190, 0.022), 0.0, 2.56, GU)
    # 下沿挡水唇（在风挡面上方压 25 mm，形成真实止口）
    _prism_x(sb, kit.chamfer_rect(-22.190, -22.115, 4.020, 4.052, 0.012), 0.0, 2.545, GU)

    # ---- 上嵌槽压条（侧）：沿侧玻璃上沿，外缘贴顶檐外缘内收 30 mm
    yf, yr = -22.115, -17.710
    hdr_poly = [
        (side_top_x(yf) - 0.005, yf),
        (side_top_x(yr) - 0.005, yr),
        (brow_x(yr) - 0.030, yr),
        (brow_x(yf) - 0.030, yf),
    ]
    _prism_z(sb, hdr_poly, 4.020, 4.190, GU)
    # 侧面外缘压边条（三级纹：8 mm 阶差）
    _prism_z(sb, [
        (brow_x(yf) - 0.030, yf), (brow_x(yr) - 0.030, yr),
        (brow_x(yr) - 0.018, yr), (brow_x(yf) - 0.018, yf),
    ], 4.052, 4.150, GU)

    # ---- 下嵌槽压条（正面）：Z 1.71..1.88，Y -21.16..-20.99，X 0..2.31
    # 功能：承玻璃下缘、导入风挡排水 | 位置：窗台顶沿 | 装配：压条底嵌进橙甲 10 mm
    _prism_x(sb, kit.chamfer_rect(-21.160, -20.990, 1.710, 1.880, 0.024), 0.0, 2.31, GU)
    # 迎风面 45° 导水斜边（8 mm 台阶）
    _prism_x(sb, kit.chamfer_rect(-21.205, -21.160, 1.735, 1.850, 0.018), 0.0, 2.30, GU)

    # ---- 下嵌槽压条（侧）：沿侧玻璃下沿，向外盖住橙甲倒棱顶边
    yf2, yr2 = -21.050, -17.710
    sill_poly = [
        (side_bot_x(yf2) - 0.005, yf2),
        (side_bot_x(yr2) - 0.005, yr2),
        (sill_x(yr2) - 0.010, yr2),
        (sill_x(yf2) - 0.010, yf2),
    ]
    _prism_z(sb, sill_poly, 1.710, 1.880, GU)
    # 外侧压边（与 B 柱同族的深炭收口）
    _prism_z(sb, [
        (sill_x(yf2) - 0.026, yf2), (sill_x(yr2) - 0.026, yr2),
        (sill_x(yr2) - 0.008, yr2), (sill_x(yf2) - 0.008, yf2),
    ], 1.742, 1.848, BK)

    # ---- A 柱：八角重工斜柱，中心线 (2.60,-22.08,4.18)->(2.32,-21.05,1.72)
    ap0 = Vector((2.3169, -21.0385, 1.6925))
    ap1 = Vector((2.6031, -22.0915, 4.2075))
    _sweep_rect(sb, ap0, ap1, _chamfer_rect_pts(-0.090, 0.090, -0.110, 0.110, 0.034), GU)
    d_ap = (ap1 - ap0).normalized()
    u_ap = Vector((0.0, d_ap.z, -d_ap.y)).normalized()
    v_ap = u_ap.cross(d_ap).normalized()
    # 法兰垫片 + 沉头螺栓（M_LabelGrey）
    for t in (0.16, 0.84):
        p = ap0 + (ap1 - ap0) * t + v_ap * 0.112
        m = _m4(u_ap, d_ap, v_ap, p)
        kit.lbox(sb, -0.058, 0.058, -0.075, 0.075, -0.004, 0.012, LG, m)
        _bolt(sb, m @ Matrix.Translation((0.0, 0.0, 0.012)), 0.044, 0.013, LG)
    # A 柱内侧密封胶条（黑色，贴玻璃边）
    for t in (0.35, 0.65):
        p = ap0 + (ap1 - ap0) * t - v_ap * 0.112
        m = _m4(u_ap, d_ap, -v_ap, p)
        kit.lbox(sb, -0.052, 0.052, -0.12, 0.12, -0.002, 0.010, BK, m)

    # ---- B 柱：贴合侧玻璃平面的斜置厚压边（后缘压进后隔墙）
    yf3, yr3 = -17.800, -17.660
    zin = [(yf3, 1.710), (yf3, 4.190), (yr3, 4.190), (yr3, 1.710)]
    vin = [(side_x(y, z) + 0.0015, y, z) for y, z in zin]
    m_in = [Vector(q) for q in vin]
    # 内、外两面（外 = 内 + 65 mm X），顶/底/前/后四面封闭
    out = [q + Vector((0.065, 0.0, 0.0)) for q in m_in]
    sb.face([m_in[0], m_in[3], m_in[2], m_in[1]], GU)      # 内面（前下,后下,后上,前上）
    sb.face([out[0], out[1], out[2], out[3]], GU)          # 外面
    sb.quad(m_in[0], out[0], out[1], m_in[1], GU)          # 前立边
    sb.quad(m_in[3], m_in[2], out[2], out[3], GU)          # 后立边
    sb.quad(m_in[0], m_in[3], out[3], out[0], GU)          # 底面
    sb.quad(m_in[1], out[1], out[2], m_in[2], GU)          # 顶面
    # B 柱侧法兰板 + 4 颗螺栓（朝向座舱内侧）
    for z in (2.05, 2.70, 3.35):
        x = side_x(yf3, z) + 0.0015 - 0.010
        m = _m4((0, 1, 0), (0, 0, 1), (-1, 0, 0), (x, yf3 - 0.010, z))
        kit.lbox(sb, -0.045, 0.045, -0.070, 0.070, -0.002, 0.010, LG, m)
        _bolt(sb, m @ Matrix.Translation((0.0, 0.0, 0.010)), 0.040, 0.012, LG)

    # ---- 后横梁（上 / 下）：贴后隔墙，左右贯通到 B 柱
    _prism_x(sb, kit.chamfer_rect(-17.800, -17.660, 4.020, 4.192, 0.024), 0.0, 3.500, GU)
    _prism_x(sb, kit.chamfer_rect(-17.800, -17.660, 1.710, 1.870, 0.024), 0.0, 2.990, GU)
    # 上横梁正面 3 颗检修螺栓
    for x in (0.35, 2.40):
        m = _m4((1, 0, 0), (0, 0, 1), (0, -1, 0), (x, -17.800, 4.105))
        _bolt(sb, m, 0.040, 0.012, LG)

    ob = _finish("CPK_frame_01", sb, col, bevel=0.008, seg=1, angle=42.0)
    return ob


# ============================================================ 2. 玻璃
def build_glass(col, mats):
    sb = kit.SB()
    _slab(sb, FRONT_QUAD, FRONT_N, GLASS_T, GL)
    _slab(sb, SIDE_QUAD, SIDE_N, GLASS_T, GL)
    ob = _finish("CPK_glass_01", sb, col, bevel=0.004, seg=1, angle=35.0)
    _swap_slot(ob, "M_Glass", mats["glass"])
    return ob


# ============================================================ 3. 内衬壳
def build_interior(col, mats):
    sb = kit.SB()

    # ---- 地板：Z 1.72..1.82，边缘插进窗台压条
    floor = [(0.0, -21.000), (2.300, -21.000), (2.895, -17.720), (0.0, -17.720)]
    _prism_z(sb, floor, 1.720, 1.822, GU)
    # 中央防滑走道（黑色，带 4 道横向压槽）
    _prism_z(sb, [(0.0, -20.560), (0.520, -20.560), (0.520, -18.060), (0.0, -18.060)],
             1.822, 1.836, BK)
    for y in (-20.30, -19.82, -19.34):
        _box(sb, 0.030, 0.490, y - 0.016, y + 0.016, 1.834, 1.844, LG)
    # 座椅安装地脚（两条横向承力梁）
    _box(sb, 0.560, 1.300, -19.260, -19.130, 1.822, 1.860, GU)
    _box(sb, 0.560, 1.300, -18.650, -18.520, 1.822, 1.860, GU)

    # ---- 顶棚防眩内衬：Z 4.08..4.18，边缘藏进上压条
    ceil = [(0.0, -22.120), (2.580, -22.120), (3.400, -17.720), (0.0, -17.720)]
    _prism_z(sb, ceil, 4.080, 4.180, GU)
    # 3 道横向加强肋（朝下的浅肋）
    for y in (-21.380, -19.720, -18.120):
        _box(sb, 0.0, 2.660 + (3.420 - 2.660) * (y + 22.120) / 4.400, y - 0.032, y + 0.032, 4.058, 4.080, GU)
    # 中央顶部仪表盒（防眩罩 + 开关排 + 两处黑格栅）
    _prism_x(sb, kit.chamfer_rect(-20.320, -18.920, 4.000, 4.082, 0.030), 0.0, 0.360, GU)
    _box(sb, 0.020, 0.340, -20.330, -20.310, 4.020, 4.070, BK)
    for x in (0.090, 0.230):
        _box(sb, x - 0.018, x + 0.018, -20.335, -20.320, 4.030, 4.058, LG)
    for x in (0.080, 0.270):
        _box(sb, x - 0.020, x + 0.020, -19.250, -19.180, 3.994, 4.004, LG)
    _box(sb, 0.040, 0.320, -19.720, -19.470, 3.996, 4.004, BK)
    for i in range(2):
        _box(sb, 0.090 + i * 0.100, 0.106 + i * 0.100, -19.700, -19.490, 4.000, 4.006, BK)
    # 顶部仪表盒两侧小斜撑
    _prism_y(sb, [(0.360, 4.020), (0.430, 4.080), (0.360, 4.080)], -19.700, -19.640, GU)
    _prism_y(sb, [(0.360, 4.020), (0.430, 4.080), (0.360, 4.080)], -19.300, -19.240, GU)

    # ---- 后隔舱壁：Y -17.75..-17.62，带竖肋 / 气密门 / 防滚支架
    _prism_y(sb, [(0.0, 1.720), (2.900, 1.720), (3.380, 4.180), (0.0, 4.180)],
             -17.750, -17.620, GU)
    # 侧缝黑色密封条（封住壁板与 B 柱之间 20-35 mm 的暗缝，沿 B 柱内表面斜置）
    _prism_y(sb, [(2.882, 1.720), (2.950, 1.720), (3.392, 4.180), (3.324, 4.180)],
             -17.760, -17.700, BK)

    # 竖肋 ×3（朝座舱 40 mm 凸出）
    for x in (0.700, 1.560, 2.480):
        _box(sb, x - 0.046, x + 0.046, -17.790, -17.750, 1.790, 4.090, GU)
        _box(sb, x - 0.060, x + 0.060, -17.786, -17.750, 1.790, 1.830, BK)
        _box(sb, x - 0.060, x + 0.060, -17.786, -17.750, 4.050, 4.090, BK)
        m = _m4((1, 0, 0), (0, 0, 1), (0, -1, 0), (x, -17.790, 3.800))
        _bolt(sb, m, 0.038, 0.011, LG)

    # 中央气密门：右半（X 0..0.56），镜像后为对开双扇
    # 门框：外立梃 + 上/下横框；各框相互压 10-50 mm，避免共面共棱产生非流形
    _box(sb, 0.500, 0.565, -17.870, -17.780, 1.860, 3.580, GU)
    _box(sb, 0.000, 0.570, -17.875, -17.775, 1.820, 1.895, GU)
    _box(sb, 0.000, 0.570, -17.875, -17.775, 3.545, 3.580, GU)
    _box(sb, 0.000, 0.505, -17.865, -17.795, 1.885, 3.552, GU)
    # 门扇内凹黑面板 + 中缝 + 上下两道压条（都压进实心门扇）
    _box(sb, 0.024, 0.476, -17.872, -17.858, 1.930, 3.450, BK)
    _box(sb, 0.000, 0.014, -17.876, -17.856, 1.900, 3.480, LG)
    _box(sb, 0.024, 0.476, -17.878, -17.858, 2.640, 2.670, BK)
    _box(sb, 0.024, 0.476, -17.878, -17.858, 3.060, 3.090, BK)
    # 门铭牌（黑底 + 亮灰框，几何铭牌，无文字）
    _box(sb, 0.180, 0.330, -17.882, -17.866, 2.930, 3.010, LG)
    _box(sb, 0.196, 0.314, -17.888, -17.880, 2.944, 2.996, BK)
    # 门锁手轮（八角轮毂 + 3 根辐条，装在门扇前面 Y=-17.85 之外）
    wheel = [(-17.880 + u, 2.300 + v) for u, v in _oct_section(0.190)]
    _prism_x(sb, wheel, 0.360, 0.420, GU)
    for a in (0.0, 2.094, 4.189):
        ca, sa = math.cos(a), math.sin(a)
        px, pz = -sa * 0.014, ca * 0.014
        _prism_x(sb, [(-17.890 + px, 2.300 + pz),
                      (-17.890 + 0.095 * ca + px, 2.300 + 0.095 * sa + pz),
                      (-17.890 + 0.095 * ca - px, 2.300 + 0.095 * sa - pz),
                      (-17.890 - px, 2.300 - pz)],
                  0.372, 0.408, LG)
    _box(sb, 0.372, 0.408, -17.915, -17.885, 2.276, 2.324, BK)

    # 门右控制面板（厚 50 mm，背面贴实隔舱壁 Y=-17.75）
    _box(sb, 0.640, 0.880, -17.800, -17.750, 2.560, 3.020, BK)
    _box(sb, 0.628, 0.892, -17.806, -17.790, 2.548, 2.572, LG)
    _box(sb, 0.628, 0.892, -17.806, -17.790, 3.008, 3.032, LG)
    for i in range(4):
        _box(sb, 0.664 + i * 0.054, 0.700 + i * 0.054, -17.812, -17.800, 2.640, 2.780, LG)
        _box(sb, 0.670 + i * 0.054, 0.694 + i * 0.054, -17.818, -17.812, 2.660, 2.760, BK)
    _box(sb, 0.660, 0.860, -17.814, -17.800, 2.880, 2.900, RL)

    # 防滚支架：右侧斜撑 + 横向顶梁 + 端部座板
    _prism_y(sb, _bar_xz((0.640, 1.980), (2.980, 4.000), 0.090), -17.800, -17.752, GU)
    _box(sb, 0.580, 0.740, -17.806, -17.744, 1.930, 2.070, GU)
    _box(sb, 2.900, 3.060, -17.806, -17.744, 3.930, 4.070, GU)
    _box(sb, 0.000, 3.260, -17.800, -17.752, 3.960, 4.050, GU)
    m = _m4((1, 0, 0), (0, 0, 1), (0, -1, 0), (0.660, -17.806, 2.000))
    _bolt(sb, m, 0.040, 0.012, LG)
    m = _m4((1, 0, 0), (0, 0, 1), (0, -1, 0), (2.980, -17.806, 4.000))
    _bolt(sb, m, 0.040, 0.012, LG)

    ob = _finish("CPK_interior_01", sb, col, bevel=0.0025, seg=1, angle=40.0)
    _swap_slot(ob, "M_RedLamp", mats["emissive"])
    return ob


def _bar_xz(a, b, w):
    """XZ 平面内沿 a->b 的矩形条带（多用于隔舱壁加强筋）。"""
    ax, az = a
    bx, bz = b
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz) or 1e-9
    px, pz = -dz / L * (w * 0.5), dx / L * (w * 0.5)
    return [(ax + px, az + pz), (bx + px, bz + pz), (bx - px, bz - pz), (ax - px, az - pz)]


# ============================================================ 4a. 控制台
def build_console(col, mats):
    sb = kit.SB()

    # ---- 主台体：YZ 截面沿 X 0..2.10（下沿 1.82，前脸 -21.00，屏幕斜 32.5°）
    prof = [(-21.000, 1.820), (-20.300, 1.820), (-20.300, 2.140),
            (-20.600, 2.200), (-20.920, 2.460), (-21.000, 2.460)]
    _prism_x(sb, prof, 0.0, 2.100, GU)
    # 台体下部收脚（避免整块落地，形成检修踢脚）
    _prism_x(sb, [(-20.980, 1.820), (-20.360, 1.820), (-20.380, 1.900), (-20.960, 1.900)],
             0.0, 2.070, BK)

    # ---- 防眩遮光檐：台体顶前缘向前挑 110 mm
    _prism_x(sb, kit.chamfer_rect(-21.030, -20.900, 2.444, 2.500, 0.016), 0.0, 2.120, GU)
    _prism_x(sb, kit.chamfer_rect(-21.042, -21.030, 2.452, 2.494, 0.010), 0.0, 2.100, BK)

    # ---- 屏幕斜面标架（斜面中心 -20.76, 2.33；外法向朝上/后）
    dz = math.hypot(0.320, 0.260)
    ey = Vector((0.0, 0.320, -0.260)) / dz          # 下坡/向后
    ez = Vector((0.0, 0.260, 0.320)) / dz           # 朝上/后
    ex = Vector((1.0, 0.0, 0.0))
    face_o = Vector((0.0, -20.760, 2.330))

    # 2 块内凹微发光显示屏 + 深炭防眩罩（各盒体互相压 5-35 mm，禁止共面共棱）
    for uc in (0.600, 1.500):
        mc = _m4(ex, ey, ez, face_o + ex * uc)
        # 防眩罩底板（比边框大 2 mm，压进台面 2 mm）
        kit.lbox(sb, -0.342, 0.342, -0.200, 0.200, -0.002, 0.008, BK, mc)
        # 屏幕（12 mm 实体，落在罩底上并嵌入边框开口）
        kit.lbox(sb, -0.298, 0.298, -0.148, 0.148, 0.007, 0.020, RL, mc)
        # 左右框
        kit.lbox(sb, -0.340, -0.300, -0.196, 0.196, 0.008, 0.044, GU, mc)
        kit.lbox(sb, 0.300, 0.340, -0.196, 0.196, 0.008, 0.044, GU, mc)
        # 上下框向左右各压 35 mm
        kit.lbox(sb, -0.335, 0.335, 0.148, 0.198, 0.008, 0.044, GU, mc)
        kit.lbox(sb, -0.335, 0.335, -0.198, -0.148, 0.008, 0.044, GU, mc)
        # 下框面 2 个功能键（不悬空）
        for du in (-0.070, 0.070):
            kit.lbox(sb, du - 0.026, du + 0.026, -0.186, -0.160, 0.044, 0.058, LG, mc)
            kit.lbox(sb, du - 0.018, du + 0.018, -0.180, -0.166, 0.058, 0.068, BK, mc)
        # 屏罩右侧 5 道散热槽（贴台面，-2 mm 起）
        for dv in (-0.110, -0.055, 0.000, 0.055, 0.110):
            kit.lbox(sb, 0.346, 0.362, dv - 0.008, dv + 0.008, -0.002, 0.012, BK, mc)

    # 中央状态条（跨中轴，镜像成 200 mm 宽）
    mc0 = _m4(ex, ey, ez, face_o)
    kit.lbox(sb, 0.000, 0.100, -0.055, 0.055, 0.010, 0.021, RL, mc0)
    kit.lbox(sb, 0.000, 0.110, -0.075, 0.075, -0.002, 0.012, GU, mc0)

    # ---- 前脸：黑色散热格栅 + 两排开关（板厚 ≥ 12 mm，倒角 2.5 mm）
    _box(sb, 0.180, 1.920, -21.006, -20.994, 1.900, 2.060, BK)
    for i in range(5):
        x = 0.320 + i * 0.340
        _box(sb, x, x + 0.070, -21.008, -20.996, 1.910, 2.050, GU)
    for row in (2.160, 2.300):
        _box(sb, 0.180, 1.920, -21.006, -20.994, row - 0.048, row + 0.048, BK)
        for i in range(5):
            x = 0.270 + i * 0.330
            _box(sb, x, x + 0.120, -21.010, -20.998, row - 0.026, row + 0.026, LG)
            _box(sb, x + 0.028, x + 0.092, -21.018, -21.006, row - 0.014, row + 0.014, BK)
    # 左/右膝盖护板（前凸 40 mm，下缘 45° 切；镜像后为对称双护板）
    knee = [(-21.040, 1.815), (-20.980, 1.815), (-20.980, 1.940), (-21.000, 1.980), (-21.040, 1.980)]
    _prism_x(sb, knee, 0.0, 0.150, GU)
    _prism_x(sb, knee, 1.950, 2.115, GU)

    # ---- 后部平台（节流阀基座 / 中央脊 / 扶手条）
    # 平台各面均与台体错开 5-20 mm，避免与台体棱线共面
    _box(sb, 0.000, 2.100, -20.620, -20.280, 2.130, 2.205, GU)
    _prism_x(sb, kit.chamfer_rect(-20.615, -20.285, 2.203, 2.230, 0.016), 0.0, 2.100, BK)
    # 中央脊（镜像后 180 mm 宽）
    _prism_x(sb, kit.chamfer_rect(-20.585, -20.325, 2.229, 2.300, 0.020), 0.0, 0.090, GU)
    for y in (-20.520, -20.450, -20.380):
        _box(sb, 0.020, 0.080, y - 0.012, y + 0.012, 2.300, 2.306, BK)

    # ---- 节流阀组（右侧，X 1.32..1.78）
    _prism_x(sb, kit.chamfer_rect(-20.560, -20.320, 2.170, 2.300, 0.026), 1.320, 1.780, GU)
    _box(sb, 1.360, 1.740, -20.530, -20.360, 2.300, 2.312, BK)
    for x, ang in ((1.430, -0.20), (1.610, 0.18)):
        base = Vector((x, -20.455, 2.306))
        tip = base + Vector((0.0, 0.070 + ang * 0.10, 0.190))
        _tube(sb, base, tip, 0.036, GU)
        _box(sb, x - 0.040, x + 0.040, tip.y - 0.045, tip.y + 0.045, tip.z, tip.z + 0.052, BK)
        _box(sb, x - 0.024, x + 0.024, tip.y - 0.020, tip.y + 0.020, tip.z + 0.052, tip.z + 0.060, LG)
    for x in (1.380, 1.500, 1.620, 1.740):
        _box(sb, x - 0.014, x + 0.014, -20.545, -20.520, 2.306, 2.318, LG)

    # ---- 操纵杆（X 0.92，Y -19.82；橡胶波纹罩 + 杆身 + 手柄）
    sx, sy = 0.920, -19.820
    _box(sb, sx - 0.105, sx + 0.105, sy - 0.105, sy + 0.105, 1.822, 1.840, BK)
    for i, (r, h0, h1) in enumerate(((0.086, 1.840, 1.885), (0.070, 1.885, 1.930),
                                     (0.056, 1.930, 1.975), (0.046, 1.975, 2.010))):
        kit.cyl_z(sb, sx, sy, h0, h1, r, 16, BK)
        kit.cyl_z(sb, sx, sy, h1 - 0.007, h1 + 0.007, r * 0.92, 16, GU)
    kit.cyl_z(sb, sx, sy, 2.000, 2.320, 0.026, 12, GU)
    _tube(sb, (sx, sy, 2.320), (sx, sy - 0.030, 2.400), 0.090, BK)
    _tube(sb, (sx, sy - 0.030, 2.400), (sx, sy - 0.052, 2.470), 0.080, BK)
    _box(sb, sx - 0.048, sx + 0.048, sy - 0.080, sy - 0.020, 2.400, 2.448, BK)
    _box(sb, sx - 0.038, sx + 0.038, sy - 0.060, sy - 0.030, 2.448, 2.458, LG)
    _box(sb, sx - 0.020, sx + 0.020, sy - 0.075, sy - 0.045, 2.358, 2.380, RL)
    _box(sb, sx - 0.020, sx + 0.020, sy + 0.030, sy + 0.060, 2.350, 2.372, RL)

    ob = _finish("CPK_console_01", sb, col, bevel=0.004, seg=1, angle=40.0, weld=0.0016)
    _swap_slot(ob, "M_RedLamp", mats["emissive"])
    return ob


# ============================================================ 4b. 座椅
def build_seat(col, mats):
    sb = kit.SB()
    cx = 0.920

    # ---- 底轨：两根纵向滑轨 + 前后横梁 + 端部挡块 + 地脚螺栓
    for x0, x1 in ((cx - 0.280, cx - 0.180), (cx + 0.180, cx + 0.280)):
        _prism_z(sb, kit.chamfer_rect(x0, x1, -19.200, -18.500, 0.030), 1.820, 1.925, GU)
        _box(sb, x0 - 0.014, x1 + 0.014, -19.230, -19.170, 1.820, 1.968, GU)
        _box(sb, x0 - 0.014, x1 + 0.014, -18.530, -18.470, 1.820, 1.968, GU)
        _box(sb, x0 + 0.012, x1 - 0.012, -19.100, -18.600, 1.925, 1.945, BK)
        for y in (-19.200, -18.500):
            m = _m4((1, 0, 0), (0, 1, 0), (0, 0, 1), ((x0 + x1) * 0.5, y, 1.968))
            _bolt(sb, m, 0.040, 0.012, LG)
    for y0, y1 in ((-19.230, -19.120), (-18.610, -18.500)):
        _box(sb, cx - 0.300, cx + 0.300, y0, y1, 1.820, 1.900, GU)

    # ---- 立柱底座：锥形铸件 + 前排线缆盒
    _prism_z(sb, kit.chamfer_rect(cx - 0.145, cx + 0.145, -19.000, -18.570, 0.055),
             1.900, 2.285, GU)
    _prism_z(sb, kit.chamfer_rect(cx - 0.180, cx + 0.180, -19.020, -18.930, 0.040),
             1.950, 2.080, BK)
    _box(sb, cx - 0.100, cx + 0.100, -18.610, -18.570, 1.940, 2.240, BK)
    _box(sb, cx - 0.090, cx + 0.090, -18.994, -18.986, 2.100, 2.180, LG)

    # ---- 座盆：切角厚板 + 黑色座垫 + 前抬腿托
    _prism_z(sb, kit.chamfer_rect(cx - 0.320, cx + 0.320, -19.160, -18.500, 0.080),
             2.260, 2.365, GU)
    _prism_z(sb, kit.chamfer_rect(cx - 0.285, cx + 0.285, -19.135, -18.520, 0.070),
             2.365, 2.430, BK)
    _prism_z(sb, kit.chamfer_rect(cx - 0.270, cx + 0.270, -19.205, -19.090, 0.050),
             2.380, 2.475, GU)
    _prism_z(sb, kit.chamfer_rect(cx - 0.235, cx + 0.235, -19.190, -19.100, 0.040),
             2.475, 2.492, BK)

    # ---- 靠背后倾 9.2°：局部 X=世界 X，局部 Y=后上，局部 Z=前上
    beta = math.radians(9.2)
    by = Vector((0.0, math.sin(beta), math.cos(beta)))
    bz = Vector((0.0, -math.cos(beta), math.sin(beta)))
    bx = Vector((1.0, 0.0, 0.0))
    o = Vector((cx, -18.545, 2.360))
    mb = _m4(bx, by, bz, o)
    # 主装甲背板（0.64 宽 × 0.88 高 × 0.115 厚）
    kit.lbox(sb, -0.320, 0.320, 0.000, 0.880, -0.060, 0.055, GU, mb)
    # 靠背软垫（黑色，略内凹）
    kit.lbox(sb, -0.255, 0.255, 0.055, 0.800, 0.055, 0.115, BK, mb)
    # 侧护翼（左右各 55 mm 宽，前伸 110 mm，上沿斜切）
    for x0, x1 in ((-0.380, -0.305), (0.305, 0.380)):
        kit.lbox(sb, x0, x1, 0.100, 0.740, -0.030, 0.160, GU, mb)
        kit.lbox(sb, x0 + 0.010, x1 - 0.010, 0.120, 0.210, -0.026, 0.150, BK, mb)
    # 腰托横梁（深炭）
    kit.lbox(sb, -0.250, 0.250, 0.330, 0.390, 0.115, 0.145, GU, mb)
    # 头枕 + 两根立柱
    kit.lbox(sb, -0.170, 0.170, 0.895, 1.020, -0.055, 0.045, GU, mb)
    kit.lbox(sb, -0.135, 0.135, 0.910, 1.000, 0.045, 0.085, BK, mb)
    for x in (-0.090, 0.090):
        kit.lbox(sb, x - 0.018, x + 0.018, 0.800, 0.930, -0.050, -0.012, GU, mb)
    # 肩部安全带（两条，压在软垫上）
    for x0, x1 in ((-0.185, -0.135), (0.135, 0.185)):
        kit.lbox(sb, x0, x1, 0.300, 0.800, 0.112, 0.130, BK, mb)
    kit.lbox(sb, -0.050, 0.050, 0.420, 0.500, 0.115, 0.140, LG, mb)
    # 头枕下方铭牌
    kit.lbox(sb, -0.085, 0.085, 0.790, 0.860, 0.115, 0.128, LG, mb)

    # ---- 双扶手 + 控制板 + 发光指示
    for x0, x1 in ((cx - 0.420, cx - 0.305), (cx + 0.305, cx + 0.420)):
        _prism_z(sb, kit.chamfer_rect(x0, x1, -19.020, -18.520, 0.045), 2.500, 2.572, GU)
        _prism_z(sb, kit.chamfer_rect(x0 + 0.016, x1 - 0.016, -19.000, -18.540, 0.040),
                 2.572, 2.602, BK)
        _box(sb, x0 + 0.020, x1 - 0.020, -19.028, -18.976, 2.456, 2.500, GU)
    # 外侧扶手控制板（黑底 + 4 键 + 2 指示灯）
    ax0, ax1 = cx + 0.305, cx + 0.420
    _box(sb, ax0 + 0.012, ax1 - 0.012, -18.930, -18.640, 2.602, 2.616, BK)
    for i in range(3):
        y = -18.900 + i * 0.080
        _box(sb, ax0 + 0.030, ax1 - 0.030, y, y + 0.034, 2.616, 2.626, LG)
    _box(sb, ax0 + 0.026, ax0 + 0.052, -18.700, -18.674, 2.614, 2.626, RL)
    _box(sb, ax1 - 0.052, ax1 - 0.026, -18.700, -18.674, 2.614, 2.626, RL)

    # ---- 靠背侧翼紧固件（沿 ±X 外法向，避开扶手）
    for x, nx in ((cx - 0.348, -1.0), (cx + 0.348, 1.0)):
        m = _m4((0, 1, 0), (0, 0, 1), (nx, 0, 0), (x, -18.640, 2.760))
        _bolt(sb, m, 0.040, 0.012, LG)
    ob = _finish("CPK_seat_01", sb, col, bevel=0.003, seg=1, angle=40.0)
    _swap_slot(ob, "M_RedLamp", mats["emissive"])
    return ob


# ============================================================ 5. 防撞护杠
JAW_AF = 0.150
JAW_PATH = [
    Vector((0.000, -21.550, 1.180)),
    Vector((2.270, -21.550, 1.180)),
    Vector((2.360, -21.050, 0.720)),
    Vector((3.140, -17.350, 0.720)),
    Vector((3.360, -16.650, 1.450)),
    Vector((3.440, -16.530, 1.600)),
]


def build_jaw(col):
    sb = kit.SB()
    P = JAW_PATH
    dirs = [(P[i + 1] - P[i]).normalized() for i in range(len(P) - 1)]

    # ---- 主八角管：5 段 + 端盖
    for i in range(len(P) - 1):
        _tube(sb, P[i], P[i + 1], JAW_AF, OR)
    # ---- 中央拼接抱箍（X=0 处的双半环，镜像后 360 mm 宽）
    _tube(sb, Vector((0.000, -21.550, 1.180)), Vector((0.180, -21.550, 1.180)), 0.196, GU)
    for y in (-21.602, -21.498):
        m = _m4((1, 0, 0), (0, 1, 0), (0, 0, 1), (0.090, y, 1.274))
        _bolt(sb, m, 0.040, 0.012, LG)
    for z in (1.232, 1.128):
        m = _m4((1, 0, 0), (0, 0, 1), (0, -1, 0), (0.090, -21.646, z))
        _bolt(sb, m, 0.038, 0.011, LG)

    # ---- 拐点抱箍（加粗八角套管，机械节点感）
    for i, p in enumerate((P[1], P[2], P[3], P[4])):
        _tube_node(sb, p, dirs[i], 0.196, 0.240, GU)
    # 前拐点（P1）与侧向中段（P3）节点顶部各 2 颗亮钢螺栓
    for p in (P[1], P[3]):
        for dy in (-0.062, 0.062):
            m = _m4((1, 0, 0), (0, 1, 0), (0, 0, 1), (p.x, p.y + dy, p.z + 0.096))
            _bolt(sb, m, 0.040, 0.012, LG)

    # ---- 前护角柱：从 P1 竖直折起到 Z=1.50（管状，端部封帽 + 抱箍）
    _tube(sb, Vector((2.270, -21.550, 1.100)), Vector((2.270, -21.550, 1.500)), 0.132, OR)
    _tube(sb, Vector((2.270, -21.550, 1.500)), Vector((2.270, -21.550, 1.565)), 0.168, GU)
    _tube(sb, Vector((2.270, -21.550, 1.565)), Vector((2.270, -21.550, 1.585)), 0.120, LG)
    # 护角柱与主横管之间的三角肘板（YZ 三角，X 向 30 mm）
    _prism_x(sb, [(-21.610, 1.200), (-21.490, 1.200), (-21.550, 1.330)], 2.315, 2.345, GU)

    # ---- 3 组下窗台支座（抱箍 + 立板 + 顶板 + 45° 肘板 + 2 螺栓）
    for y in (-20.350, -19.000, -17.800):
        t = (y - P[2].y) / (P[3].y - P[2].y)
        c = P[2].lerp(P[3], t)
        # 抱箍管套
        _tube_node(sb, c, dirs[2], 0.196, 0.200, GU)
        # 竖向立板（X 向 70 mm，Y 向 110 mm）
        _box(sb, c.x - 0.035, c.x + 0.035, y - 0.055, y + 0.055, 0.752, 1.135, GU)
        # 顶板（压进窗台底面 20 mm）
        _box(sb, c.x - 0.105, c.x + 0.105, y - 0.110, y + 0.110, 1.130, 1.162, GU)
        # 45° 肘板（YZ 三角，X 向 60 mm）
        _prism_x(sb, [(y - 0.100, 0.760), (y + 0.100, 0.760), (y, 1.120)], c.x - 0.030, c.x + 0.030, GU)
        # 抱箍外侧 2 颗螺栓
        m = _m4((0, 0, 1), (0, 1, 0), (1, 0, 0), (c.x + 0.098, y - 0.045, 0.720))
        _bolt(sb, m, 0.038, 0.011, LG)
        m = _m4((0, 0, 1), (0, 1, 0), (1, 0, 0), (c.x + 0.098, y + 0.045, 0.720))
        _bolt(sb, m, 0.038, 0.011, LG)

    # ---- 后部端座：45° 收头管已伸到 Y=-16.53/Z=1.60；抱箍 + 立板桥接进后隔墙
    end = P[5]
    _tube_node(sb, end - dirs[4] * 0.06, dirs[4], 0.198, 0.160, GU)
    _box(sb, 3.400, 3.480, -16.620, -16.470, 1.560, 1.700, GU)
    _prism_x(sb, [(-16.640, 1.430), (-16.500, 1.430), (-16.500, 1.590), (-16.640, 1.530)],
             3.390, 3.490, GU)
    # 插入后隔墙的楔形舌板（伸到 Z=1.78，隔墙底面在 Y=-16.55 为 1.705）
    _prism_x(sb, [(-16.640, 1.650), (-16.552, 1.650), (-16.552, 1.760), (-16.640, 1.780)],
             3.390, 3.490, GU)
    m = _m4((0, 0, 1), (0, 1, 0), (1, 0, 0), (3.500, -16.540, 1.615))
    _bolt(sb, m, 0.040, 0.012, LG)
    m = _m4((0, 0, 1), (0, 1, 0), (1, 0, 0), (3.500, -16.540, 1.700))
    _bolt(sb, m, 0.040, 0.012, LG)

    ob = _finish("FWD_jaw_01", sb, col, bevel=0.005, seg=1, angle=45.0)
    return ob


# ============================================================ 6. D037 v2 —— 顶檐双探照灯
ROOF_Z = 4.78                     # 顶檐顶面（fwd_wedge_v5 实测）
LT_CX, LT_CY, LT_PZ = 1.55, -19.30, 5.14
LT_TILT = math.radians(12.0)


def _lamp_m4():
    """探照灯局部标架：原点=俯仰轴心，+Y=灯尾（后），+Z=灯顶；绕世界 X 前倾 12°。"""
    return Matrix.Translation((LT_CX, LT_CY, LT_PZ)) @ Matrix.Rotation(LT_TILT, 4, "X")


def _face_m4(p, zd, xhint=(1.0, 0.0, 0.0)):
    """已知面上点与外法向，构造右手标架（局部 Z=外法向）。"""
    Z = Vector(zd).normalized()
    X = Vector(xhint)
    X = X - Z * X.dot(Z)
    if X.length < 1e-6:
        X = Vector((0.0, 1.0, 0.0))
        X = X - Z * X.dot(Z)
    X.normalize()
    Y = Z.cross(X).normalized()
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = Vector(p)
    return m


def build_roof_lights(col):
    sb = kit.SB()
    ml = _lamp_m4()

    # ---- 1 深炭底法兰座：嵌入顶檐 4 mm，出露 32 mm；四角亮钢螺栓
    _prism_z(sb, kit.chamfer_rect(1.200, 1.900, -19.840, -18.860, 0.055), 4.776, 4.812, GU)
    for x in (1.268, 1.832):
        for y in (-19.772, -18.928):
            _bolt(sb, _face_m4((x, y, 4.812), (0.0, 0.0, 1.0)), 0.044, 0.013, LG)

    # ---- 2 转台座（U 型双耳落座面）+ 顶面暗槽 + 前脸紧固栓
    _prism_z(sb, kit.chamfer_rect(1.340, 1.760, -19.460, -19.140, 0.040), 4.812, 4.874, GU)
    _prism_z(sb, kit.chamfer_rect(1.372, 1.728, -19.428, -19.172, 0.024), 4.874, 4.879, BK)
    for x in (1.400, 1.700):
        _bolt(sb, _face_m4((x, -19.140, 4.845), (0.0, -1.0, 0.0)), 0.036, 0.010, LG)

    # ---- 3 U 型双耳俯仰支架（左右各 100 mm 厚，顶部 45° 削角）
    arm = [(-19.470, 4.806), (-19.010, 4.806), (-19.010, 5.060), (-19.100, 5.200),
           (-19.300, 5.260), (-19.420, 5.200), (-19.470, 5.060)]
    for x0, x1 in ((1.200, 1.300), (1.800, 1.900)):
        _prism_x(sb, arm, x0, x1, GU)
    # 外侧面加强环 + 销轴六角头
    kit.cyl_x(sb, -19.300, 5.140, 1.190, 1.202, 0.095, 12, GU)
    _bolt(sb, _face_m4((1.202, -19.300, 5.140), (1.0, 0.0, 0.0)), 0.058, 0.014, LG)
    kit.cyl_x(sb, -19.300, 5.140, 1.898, 1.910, 0.095, 12, GU)
    _bolt(sb, _face_m4((1.910, -19.300, 5.140), (1.0, 0.0, 0.0)), 0.058, 0.014, LG)
    # 支架下部黑色检修小盖
    _prism_x(sb, [(-19.400, 4.842), (-19.180, 4.842), (-19.180, 4.936), (-19.400, 4.936)],
             1.2005, 1.2045, BK)
    _prism_x(sb, [(-19.400, 4.842), (-19.180, 4.842), (-19.180, 4.936), (-19.400, 4.936)],
             1.8955, 1.8995, BK)
    # 耳轴衬套（连接支架与灯体）
    kit.cyl_x(sb, -19.300, 5.140, 1.290, 1.380, 0.072, 12, GU)
    kit.cyl_x(sb, -19.300, 5.140, 1.720, 1.810, 0.072, 12, GU)

    # ---- 4 矩形大倒角装甲灯壳（外橙）+ 顶面吊装垫 + 两侧紧固栓
    kit.local_prism(sb, ml, kit.chamfer_rect(-0.240, 0.240, -0.170, 0.170, 0.050), -0.300, 0.300, OR)
    for y0, y1 in ((-0.190, -0.020), (0.030, 0.200)):
        kit.lbox(sb, -0.150, 0.150, y0, y1, 0.170, 0.191, GU, ml)
        _bolt(sb, ml @ Matrix.Translation((0.0, (y0 + y1) * 0.5, 0.191)), 0.040, 0.011, LG)
    for y in (-0.170, 0.150):
        mR = ml @ _m4((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.2405, y, 0.0))
        _bolt(sb, mR, 0.038, 0.010, LG)
        mL = ml @ _m4((0.0, -1.0, 0.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0), (-0.2405, y, 0.0))
        _bolt(sb, mL, 0.038, 0.010, LG)

    # ---- 5 前框（深炭）+ 黑色内衬环 + 内凹发光透镜（凹进前框 52 mm）
    kit.lbox(sb, -0.238, 0.238, -0.370, -0.318, 0.112, 0.170, GU, ml)
    kit.lbox(sb, -0.238, 0.238, -0.370, -0.318, -0.170, -0.112, GU, ml)
    kit.lbox(sb, -0.238, -0.176, -0.370, -0.318, -0.118, 0.118, GU, ml)
    kit.lbox(sb, 0.176, 0.238, -0.370, -0.318, -0.118, 0.118, GU, ml)
    kit.lbox(sb, -0.180, 0.180, -0.324, -0.296, 0.094, 0.118, BK, ml)
    kit.lbox(sb, -0.180, 0.180, -0.324, -0.296, -0.118, -0.094, BK, ml)
    kit.lbox(sb, -0.182, -0.160, -0.324, -0.296, -0.096, 0.096, BK, ml)
    kit.lbox(sb, 0.160, 0.182, -0.324, -0.296, -0.096, 0.096, BK, ml)
    kit.lbox(sb, -0.156, 0.156, -0.312, -0.296, -0.092, 0.092, EM, ml)

    # ---- 6 灯尾封板 + 出线法兰
    kit.local_prism(sb, ml, kit.chamfer_rect(-0.200, 0.200, -0.140, 0.140, 0.045), 0.298, 0.312, GU)
    kit.lbox(sb, -0.052, 0.052, 0.312, 0.332, -0.052, 0.052, LG, ml)

    # ---- 7 接线盒（法兰后缘）+ 灯尾短接保护软管
    _box(sb, 1.600, 1.840, -18.992, -18.892, 4.812, 4.958, GU)
    _box(sb, 1.612, 1.828, -18.984, -18.900, 4.958, 4.962, BK)
    _box(sb, 1.700, 1.760, -18.998, -18.990, 4.842, 4.930, LG)
    h0 = Vector((1.720, -18.940, 4.958))
    h1 = Vector((1.662, -18.962, 5.088))
    h2 = Vector((1.566, -18.986, 5.198))
    _tube(sb, h0, h1, 0.048, BK)
    _tube(sb, h1, h2, 0.048, BK)
    _tube(sb, h0 - Vector((0.0, 0.0, 0.020)), h0 + Vector((0.0, 0.0, 0.014)), 0.064, LG)
    _tube(sb, h2 + (h2 - h1).normalized() * 0.020, h2 + (h2 - h1).normalized() * 0.060, 0.058, LG)

    ob = _finish("CPK_roof_lights_01", sb, col, bevel=0.0)
    return ob


# ============================================================ 7. D037 v2 —— 顶檐护栏 / 前唇压条 / 角灯
RAIL_TOP_Z = 5.022
RAIL_YS = (-22.10, -20.80, -19.45, -18.00)


def rail_x(y):
    """护栏中心线：顶檐顶面外沿（实测 brow_x(y)-0.118）再内缩，留出法兰边。"""
    return brow_x(y) - 0.190


def build_roof_rails(col):
    sb = kit.SB()

    # ---- 1 前唇台阶式防撞压条（GU 上/下两级 + BK 暗槽 + 竖向防撞棱）
    _prism_z(sb, [(0.0, -22.588), (2.500, -22.588), (2.580, -22.545), (2.580, -22.520),
                  (0.0, -22.520)], 4.737, 4.784, GU)
    _prism_z(sb, [(0.0, -22.556), (2.440, -22.556), (2.512, -22.518), (2.512, -22.496),
                  (0.0, -22.496)], 4.697, 4.739, BK)
    _prism_z(sb, [(0.0, -22.572), (2.360, -22.572), (2.440, -22.512), (2.440, -22.470),
                  (0.0, -22.470)], 4.616, 4.701, GU)
    for xc in (0.50, 1.10, 1.70, 2.25):
        _box(sb, xc - 0.050, xc + 0.050, -22.580, -22.570, 4.626, 4.694, GU)

    # ---- 2 低矮安全护栏：4 根立柱（带法兰/斜撑/双螺栓）+ 3 段八角管
    path = [Vector((rail_x(y), y, RAIL_TOP_Z)) for y in RAIL_YS]
    for i, y in enumerate(RAIL_YS):
        rx = rail_x(y)
        _prism_z(sb, kit.chamfer_rect(rx - 0.115, rx + 0.045, y - 0.075, y + 0.075, 0.022),
                 4.774, 4.810, GU)
        _tube(sb, (rx, y, 4.800), (rx, y, RAIL_TOP_Z), 0.062, GU)
        # 沿船方向的 45° 三角肘板
        _prism_x(sb, [(y - 0.058, 4.810), (y + 0.058, 4.810), (y, 4.900)],
                 rx - 0.028, rx + 0.028, GU)
        for dy in (-0.045, 0.045):
            _bolt(sb, _face_m4((rx - 0.075, y + dy, 4.810), (0.0, 0.0, 1.0)), 0.036, 0.010, LG)
        # 节点抱箍
        if i == 0:
            d = (path[1] - path[0]).normalized()
        elif i == len(path) - 1:
            d = (path[-1] - path[-2]).normalized()
        else:
            d = ((path[i] - path[i - 1]).normalized() + (path[i + 1] - path[i]).normalized()).normalized()
        _tube_node(sb, path[i], d, 0.080, 0.110, LG)
    _tube(sb, path[0], path[-1], 0.055, GU)
    # 前/后端头封帽
    d0 = (path[1] - path[0]).normalized()
    _tube(sb, path[0] - d0 * 0.075, path[0] - d0 * 0.010, 0.070, LG)
    d1 = (path[-1] - path[-2]).normalized()
    _tube(sb, path[-1] + d1 * 0.010, path[-1] + d1 * 0.075, 0.070, LG)

    # ---- 3 外前角示廓/对接小灯（GU 座 + EM 前透镜 + RL 顶灯）
    _prism_z(sb, kit.chamfer_rect(2.430, 2.630, -22.400, -22.220, 0.028), 4.774, 4.802, GU)
    _prism_z(sb, [(2.452, -22.372), (2.548, -22.372), (2.604, -22.316), (2.604, -22.252),
                  (2.452, -22.252)], 4.802, 4.874, GU)
    _box(sb, 2.468, 2.538, -22.378, -22.366, 4.816, 4.862, EM)
    kit.cyl_z(sb, 2.545, -22.290, 4.874, 4.884, 0.030, 12, GU)
    kit.cyl_z(sb, 2.545, -22.290, 4.884, 4.890, 0.022, 12, RL)

    ob = _finish("CPK_roof_rails_01", sb, col, bevel=0.0)
    return ob


# ============================================================ 8. D037 v2 —— 侧后外挂工具杆 / 肩顶传感盒 / RCS 簇
def block_x(y):
    """舰首后段橙壁外侧 X（Y -17.60..-15.50 线性 3.55->4.55，fwd_wedge_v5 实测）。"""
    return 3.55 + (y + 17.60) * (4.55 - 3.55) / 2.10


def beam_out_x(y):
    return 4.55 + (6.65 - 4.55) * (y + 15.47) / 5.251


def beam_top_z(y):
    return 5.05 - 0.23 * (y + 15.47) / 11.185


def beam_bot_z(y):
    return 3.35 - 0.30 * (y + 15.47) / 11.185


def sill_x(y):
    return 2.45 + 0.80 * (y + 21.15) / 3.60


ROD_A = Vector((block_x(-17.15) + 0.130, -17.15, 3.245))   # 前端让开 B 柱外 RCS 簇（-17.64..-17.24）
ROD_B = Vector((block_x(-15.56) + 0.130, -15.56, 3.245))
ROD_C = Vector((4.700, -12.83, 3.245))


def _wall_m4(y, z, xoff=0.0):
    """舰首后段橙壁标架：局部 X=沿船（斜向），Y=世界 +Z，Z=壁外法向。"""
    n = Vector((2.10, -1.00, 0.0)).normalized()
    X = Vector((0.0, 0.0, 1.0)).cross(n).normalized()
    m = Matrix((X, Vector((0.0, 0.0, 1.0)), n)).transposed().to_4x4()
    m.translation = Vector((block_x(y), y, z)) + n * xoff
    return m


def _sill_m4(y, z, xoff=0.0):
    """下窗台外侧面标架（12.5° 收分）。"""
    n = Vector((3.60, -0.80, 0.0)).normalized()
    X = Vector((0.0, 0.0, 1.0)).cross(n).normalized()
    m = Matrix((X, Vector((0.0, 0.0, 1.0)), n)).transposed().to_4x4()
    m.translation = Vector((sill_x(y), y, z)) + n * xoff
    return m


def build_ext_tools(col):
    sb = kit.SB()
    da = (ROD_B - ROD_A).normalized()
    db = (ROD_C - ROD_B).normalized()

    # ---- 1 液压传感长杆：前段裸钢 + 后段深炭 + 中段接头抱箍 + 两端端头
    _tube(sb, ROD_A, ROD_B, 0.100, LG)
    _tube(sb, ROD_B, ROD_C, 0.100, GU)
    _tube_node(sb, ROD_B, db, 0.152, 0.170, GU)
    _tube_node(sb, ROD_A + da * 0.020, da, 0.148, 0.160, GU)
    _bolt(sb, _face_m4((ROD_A.x + 0.078, ROD_A.y, ROD_A.z), (1.0, 0.0, 0.0)), 0.046, 0.012, LG)
    _bolt(sb, _face_m4((ROD_A.x - 0.078, ROD_A.y, ROD_A.z), (-1.0, 0.0, 0.0)), 0.046, 0.012, LG)
    _tube_node(sb, ROD_C, db, 0.140, 0.120, GU)
    _tube(sb, ROD_C - db * 0.020, ROD_C + db * 0.110, 0.058, LG)
    _bolt(sb, _face_m4(ROD_C + db * 0.110, db), 0.062, 0.016, LG)

    # ---- 2 卡箍吊耳 A（Y=-16.95）：橙壁垫板 + 横向托臂 + 抱箍
    mc = _wall_m4(-16.950, 3.300)
    kit.lbox(sb, -0.090, 0.090, -0.110, 0.110, -0.030, 0.018, GU, mc)
    for dv in (-0.070, 0.070):
        _bolt(sb, mc @ Matrix.Translation((0.0, dv, 0.018)), 0.038, 0.010, LG)
    _box(sb, 3.840, 4.030, -17.000, -16.900, 3.285, 3.385, GU)
    _prism_y(sb, [(3.870, 3.190), (4.030, 3.285), (3.870, 3.285)], -16.986, -16.914, GU)
    _tube_node(sb, Vector((4.021, -16.950, 3.245)), da, 0.140, 0.130, LG)

    # ---- 3 卡箍吊耳 B（Y=-15.53）：橙壁横向凸耳 + 竖向托板 + 抱箍
    _box(sb, 4.490, 4.700, -15.600, -15.460, 3.420, 3.540, GU)
    _box(sb, 4.590, 4.700, -15.600, -15.460, 3.200, 3.450, GU)
    _tube_node(sb, Vector((ROD_B.x + 0.002, -15.530, 3.245)), db, 0.140, 0.130, LG)
    for dy in (-0.040, 0.040):
        _bolt(sb, _face_m4((4.700, -15.530 + dy, 3.500), (1.0, 0.0, 0.0)), 0.036, 0.010, LG)

    # ---- 4 卡箍吊耳 C（Y=-13.55）：自肩梁斜面底面下垂的重工吊耳
    _prism_y(sb, [(4.600, 3.200), (4.740, 3.200), (4.740, 4.005), (4.600, 4.235)],
             -13.620, -13.480, GU)
    _tube_node(sb, Vector((4.699, -13.550, 3.245)), db, 0.140, 0.130, LG)
    for dz in (3.430, 3.720):
        _bolt(sb, _face_m4((4.740, -13.550, dz), (1.0, 0.0, 0.0)), 0.036, 0.010, LG)

    # ---- 5 接线盒 + 短接护线管（橙壁暗装，栓接）
    _box(sb, 3.940, 4.140, -16.780, -16.560, 2.960, 3.140, GU)
    _box(sb, 3.952, 4.128, -16.772, -16.568, 3.140, 3.144, BK)
    _box(sb, 4.142, 4.148, -16.730, -16.600, 3.010, 3.100, LG)
    _tube(sb, (4.100, -16.670, 3.140), (4.100, -16.670, 3.212), 0.042, BK)
    _box(sb, 4.058, 4.142, -16.700, -16.640, 3.196, 3.232, GU)

    # ---- 6 前肩外缘齐平多边形传感盒（沿肩梁顶面 1.18° 坡度局部坐标，绝对不埋进橙甲）
    # 实测肩梁顶面 Y=-15.1 -> 5.042、Y=-13.6 -> 5.012；局部原点取 (Y=-14.35, Z=5.0272)
    mtop = Matrix.Translation((0.0, -14.350, 5.0272)) @ Matrix.Rotation(math.radians(-1.18), 4, "X")
    kit.local_plate_z(sb, mtop, [(3.620, -0.700), (4.220, -0.700), (4.340, -0.580),
                                 (4.340, 0.560), (4.220, 0.680), (3.620, 0.680)], -0.036, 0.008, GU)
    kit.local_plate_z(sb, mtop, [(3.700, -0.620), (4.140, -0.620), (4.240, -0.520),
                                 (4.240, 0.500), (4.140, 0.600), (3.700, 0.600)], 0.008, 0.020, BK)
    kit.local_plate_z(sb, mtop, [(3.660, -0.696), (3.868, -0.696), (3.868, 0.596), (3.660, 0.596)],
                      0.006, 0.054, GU)
    kit.local_plate_z(sb, mtop, [(4.092, -0.696), (4.216, -0.696), (4.316, -0.596),
                                 (4.316, 0.504), (4.216, 0.604), (4.092, 0.604)], 0.006, 0.054, GU)
    kit.local_plate_z(sb, mtop, [(3.872, -0.696), (4.088, -0.696), (4.088, -0.604), (3.872, -0.604)],
                      0.006, 0.054, GU)
    kit.local_plate_z(sb, mtop, [(3.872, 0.504), (4.088, 0.504), (4.088, 0.596), (3.872, 0.596)],
                      0.006, 0.054, GU)
    kit.lbox(sb, 3.848, 3.902, -0.600, 0.500, 0.052, 0.066, LG, mtop)
    kit.lbox(sb, 4.058, 4.112, -0.600, 0.500, 0.052, 0.066, LG, mtop)
    kit.lbox(sb, 3.856, 4.104, -0.596, -0.552, 0.052, 0.066, LG, mtop)
    kit.lbox(sb, 3.856, 4.104, 0.452, 0.496, 0.052, 0.066, LG, mtop)
    for x, y in ((3.720, -0.640), (4.180, -0.640), (3.720, 0.540), (4.180, 0.540)):
        _bolt(sb, mtop @ Matrix.Translation((x, y, 0.052)), 0.038, 0.010, LG)

    # ---- 7 B 柱外侧前角 RCS/对接喷口簇（2 组叠加深凹方口）
    _prism_y(sb, [(3.460, 3.200), (3.720, 3.200), (3.800, 3.280), (3.800, 3.800),
                  (3.720, 3.880), (3.460, 3.880)], -17.640, -17.240, GU)
    for z0, z1 in ((3.220, 3.500), (3.580, 3.860)):
        _box(sb, 3.780, 3.900, -17.600, -17.280, z1 - 0.056, z1, GU)
        _box(sb, 3.780, 3.900, -17.600, -17.280, z0, z0 + 0.056, GU)
        _box(sb, 3.784, 3.896, -17.596, -17.544, z0 + 0.062, z1 - 0.062, GU)
        _box(sb, 3.784, 3.896, -17.336, -17.284, z0 + 0.062, z1 - 0.062, GU)
        _box(sb, 3.760, 3.798, -17.540, -17.340, z0 + 0.060, z1 - 0.060, BK)
    _box(sb, 3.800, 3.884, -17.600, -17.280, 3.492, 3.572, GU)
    for x in (3.560, 3.720):
        _bolt(sb, _face_m4((x, -17.641, 3.860), (0.0, -1.0, 0.0)), 0.036, 0.010, LG)
        _bolt(sb, _face_m4((x, -17.641, 3.230), (0.0, -1.0, 0.0)), 0.036, 0.010, LG)

    # ---- 8 下窗台外侧精细拉手 + 3 处防滑踩踏点
    mh = _sill_m4(-18.100, 1.440)
    for u in (-0.160, 0.160):
        kit.lbox(sb, u - 0.032, u + 0.032, -0.050, 0.050, -0.030, 0.014, GU, mh)
        kit.lbox(sb, u - 0.020, u + 0.020, -0.020, 0.020, 0.010, 0.090, GU, mh)
        _bolt(sb, mh @ Matrix.Translation((u, -0.078, 0.014)), 0.030, 0.009, LG)
        _bolt(sb, mh @ Matrix.Translation((u, 0.078, 0.014)), 0.030, 0.009, LG)
    kit.lbox(sb, -0.225, 0.225, -0.020, 0.020, 0.086, 0.128, LG, mh)
    kit.lbox(sb, -0.100, 0.100, -0.022, 0.022, 0.084, 0.130, BK, mh)
    for y in (-20.900, -20.300, -19.900):
        mt = _sill_m4(y, 1.300)
        kit.lbox(sb, -0.105, 0.105, -0.045, 0.045, -0.020, 0.018, LG, mt)
        for dv in (-0.022, 0.0, 0.022):
            kit.lbox(sb, -0.088, 0.088, dv - 0.009, dv + 0.009, 0.018, 0.032, LG, mt)

    ob = _finish("CPK_ext_tools_01", sb, col, bevel=0.0)
    return ob


# ============================================================ 9. D037 v2 —— 下颌光电/机炮传感舱
FWD_SENSOR_SECS = [
    (-20.550, [(0.0, -0.260), (0.920, -0.260), (1.240, 0.060), (1.360, 0.620), (1.360, 1.148), (0.0, 1.148)]),
    (-19.900, [(0.0, -0.500), (1.220, -0.500), (1.760, -0.140), (1.940, 0.520), (1.940, 1.148), (0.0, 1.148)]),
    (-18.600, [(0.0, -0.550), (1.460, -0.550), (2.000, -0.160), (2.140, 0.550), (2.140, 1.148), (0.0, 1.148)]),
    (-17.655, [(0.0, -0.420), (1.380, -0.420), (1.940, -0.040), (2.080, 0.560), (2.080, 1.148), (0.0, 1.148)]),
]


def _loft_y(sb, secs, mat):
    n = len(secs[0][1])
    for (ya, pa), (yb, pb) in zip(secs, secs[1:]):
        A = [(x, ya, z) for x, z in pa]
        B = [(x, yb, z) for x, z in pb]
        for i in range(n):
            j = (i + 1) % n
            sb.quad(A[i], A[j], B[j], B[i], mat)
    for y, pts in (secs[0], secs[-1]):
        P = [(x, y, z) for x, z in pts]
        sb.tri_cap(P, mat, plane="xz")


def build_fwd_sensor(col):
    sb = kit.SB()
    _loft_y(sb, FWD_SENSOR_SECS, GU)

    # ---- 1 前脸台阶装甲板（45° 切角，嵌入舱壳 2 mm）
    _prism_y(sb, [(0.0, -0.220), (0.860, -0.220), (1.140, 0.060), (1.260, 0.620),
                  (1.260, 1.148), (0.0, 1.148)], -20.600, -20.548, GU)

    # ---- 2 深凹光学传感腔：深炭框 + BK 腔底 + 亮钢圆形镜头环 + 内凹发光镜
    _prism_y(sb, [(0.400, 0.400), (1.200, 0.400), (1.200, 0.760), (0.400, 0.760)],
             -20.612, -20.560, BK)
    _box(sb, 0.320, 1.280, -20.700, -20.560, 0.716, 0.840, GU)
    _box(sb, 0.320, 1.280, -20.700, -20.560, 0.340, 0.444, GU)
    _box(sb, 0.324, 0.448, -20.698, -20.562, 0.438, 0.722, GU)
    _box(sb, 1.152, 1.276, -20.698, -20.562, 0.438, 0.722, GU)
    mring = _m4((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0), (0.800, -20.665, 0.600))
    kit.revolve_z(sb, mring, [(0.130, 0.000), (0.205, 0.000), (0.205, 0.065), (0.130, 0.065)], 20, LG)
    kit.cyl_y(sb, 0.800, 0.600, -20.620, -20.598, 0.132, 20, EM)
    maux = _m4((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0), (1.070, -20.640, 0.465))
    kit.revolve_z(sb, maux, [(0.030, 0.000), (0.062, 0.000), (0.062, 0.040), (0.030, 0.040)], 14, LG)
    kit.cyl_y(sb, 1.070, 0.465, -20.610, -20.598, 0.033, 14, BK)
    for x, z in ((0.380, 0.380), (1.220, 0.380), (0.380, 0.800), (1.220, 0.800)):
        _bolt(sb, _face_m4((x, -20.562, z), (0.0, -1.0, 0.0)), 0.034, 0.010, LG)

    # ---- 3 双联细长传感/机炮短管（Y -21.06..-20.45，带消焰/校准环）
    _prism_y(sb, [(0.480, 0.020), (0.980, 0.020), (1.020, 0.060), (1.020, 0.260),
                  (0.980, 0.300), (0.480, 0.300), (0.440, 0.260), (0.440, 0.060)],
             -20.640, -20.380, GU)
    for xc in (0.620, 0.880):
        kit.cyl_y(sb, xc, 0.155, -21.052, -20.450, 0.058, 12, GU)
        kit.cyl_y(sb, xc, 0.155, -21.070, -20.985, 0.076, 12, GU)
        kit.cyl_y(sb, xc, 0.155, -20.860, -20.812, 0.073, 12, LG)
        kit.cyl_y(sb, xc, 0.155, -20.664, -20.620, 0.073, 12, LG)
        kit.cyl_y(sb, xc, 0.155, -21.076, -21.068, 0.040, 12, BK)

    # ---- 4 下颌装甲龙骨压条（45° 切角，凸出腹甲 50 mm）
    _prism_y(sb, [(0.520, -0.580), (1.180, -0.580), (1.320, -0.500), (1.320, -0.400),
                  (0.520, -0.400)], -19.700, -18.150, GU)

    # ---- 5 侧面三级紧固扣块（贴合锥形侧颊）
    for y in (-18.950, -18.550, -18.160):
        _box(sb, 2.020, 2.180, y - 0.055, y + 0.055, 0.360, 0.560, GU)
        _box(sb, 2.176, 2.184, y - 0.030, y + 0.030, 0.400, 0.520, BK)
        _bolt(sb, _face_m4((2.184, y, 0.460), (1.0, 0.0, 0.0)), 0.030, 0.009, LG)

    # ---- 6 后端栓接耳板（跨过后隔墙 155 mm 暗缝，埋入 fwd_core 前壁）
    for x0, x1 in ((0.240, 0.720), (1.300, 1.780)):
        _box(sb, x0, x1, -17.680, -17.400, 0.020, 0.980, GU)
        _box(sb, x0 - 0.010, x1 + 0.010, -17.690, -17.640, 0.560, 0.580, BK)

    ob = _finish("FWD_sensor_01", sb, col, bevel=0.0)
    return ob


# ============================================================ 自检
def _eval_stats(objs):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    per = []
    xs = []
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        dgn = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        tri = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
        degen_faces = []
        if dgn:
            for f in bm.faces:
                a = f.calc_area()
                if a < 1e-5:
                    c = f.calc_center_median()
                    vs = [[round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)] for v in f.verts]
                    degen_faces.append([round(c.x, 4), round(c.y, 4), round(c.z, 4), round(a, 10), vs])
            degen_faces = degen_faces[:10]
        bm.free()
        mw = obe.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if vs:
            xs.extend(v.x for v in vs)
        bbox = None
        if vs:
            bbox = [[round(min(v[i] for v in vs), 4) for i in range(3)],
                    [round(max(v[i] for v in vs), 4) for i in range(3)]]
        per.append({"name": ob.name, "tris": tri, "nonmanifold": nm, "degenerate": dgn,
                    "degen_faces": degen_faces, "bbox": bbox,
                    "mats": [s.material.name for s in ob.material_slots if s.material]})
        obe.to_mesh_clear()
    return per, (min(xs) if xs else None, max(xs) if xs else None)


def _planarity(quad):
    n = _plane_n(quad[0], quad[1], quad[2])
    p0 = Vector(quad[0])
    return max(abs(n.dot(Vector(q) - p0)) for q in quad)


def _report(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    per, xr = _eval_stats(objs)
    dg = bpy.context.evaluated_depsgraph_get()

    out = dict(a)
    out.update({
        "min_x": None if xr[0] is None else round(xr[0], 6),
        "max_x": None if xr[1] is None else round(xr[1], 6),
        "per_object": per,
        "glass": {
            "front_planarity": _planarity(FRONT_QUAD),
            "side_planarity": _planarity(SIDE_QUAD),
            "side_corner_D": [round(q, 5) for q in SIDE_QUAD[2]],
            "thickness": GLASS_T,
            "front_normal": [round(v, 5) for v in FRONT_N],
            "side_normal": [round(v, 5) for v in SIDE_N],
        },
        "jaw": {
            "path": [[round(v, 3) for v in p] for p in JAW_PATH],
            "sill_bottom": SILL_BOT_Z,
            "block_bottom_at_16_65": BLOCK_BOT_AT[-16.65],
            "bracket_tops": [1.162, 1.162, 1.162, 1.780],
        },
        "interfaces": {
            "header_top_embed": 4.190 - BROW_BOT_Z,
            "sill_embed": SILL_TOP_Z - 1.710,
            "brow_side_at_17_71": round(brow_x(-17.71), 4),
            "header_side_outer_at_17_71": round(brow_x(-17.71) - 0.030, 4),
            "bpillar_outer_top": round(side_x(-17.66, 4.190) + 0.0015 + 0.065, 4),
            "seat_design_top_z": 3.352,
            "console_design_top_z": 2.500,
            "glass_top_z": 4.100,
            "glass_bottom_z": 1.800,
        },
    })
    print("DSH_CPK_AUDIT " + json.dumps(out, ensure_ascii=False))

    # 交付硬门禁：不通过就让无头进程以非零码退出（--python-exit-code 1）
    hard = []
    if a["nonmanifold"] != 0:
        hard.append("nonmanifold=%d" % a["nonmanifold"])
    if a["degenerate"] != 0:
        hard.append("degenerate=%d" % a["degenerate"])
    if a["tris"] > 28000:
        hard.append("tris=%d>28000" % a["tris"])
    if a["bad_slots"]:
        hard.append("bad_slots=%r" % a["bad_slots"])
    if xr[0] is None or abs(xr[0]) > 1e-6:
        hard.append("min_x=%r" % xr[0])
    if hard:
        raise RuntimeError("CPK hard gate FAILED: " + "; ".join(hard))
    return out


# ============================================================ 入口
def build(ctx):
    col = ctx["collection"]
    glass_mat, emis_mat = _ensure_special_mats()
    mats = {"glass": glass_mat, "emissive": emis_mat}
    made = [
        build_frame(col),
        build_glass(col, mats),
        build_interior(col, mats),
        build_console(col, mats),
        build_seat(col, mats),
        build_jaw(col),
        build_roof_lights(col),
        build_roof_rails(col),
        build_ext_tools(col),
        build_fwd_sensor(col),
    ]
    names = [o.name for o in made]
    _report(names)
    return names