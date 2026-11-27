# -*- coding: utf-8 -*-
"""B1 FWD_wedge —— 舰首主楔形 + 连续悬挑橙肩梁 v6（B3 阶段 L3 细节收口）

对象清单（12 件，全部只建 +X 右舷，无 MIRROR；合龙时由主控镜像）：
  1  FWD_core_fwd_01     前段承力深灰舰体芯（顶高微降至 4.49，与肩梁底 4.52 留 30 mm 暗缝）
  2  FWD_core_mid_01     中段承力深灰舰体芯（收窄至 X<=4.45，顶面顺 08 肩梁底斜率，留 25-40 mm 暗缝）
  3  FWD_bow_wedge_01    舰首主楔：全景开放驾驶舱（薄顶檐 + 薄下窗台 + 后隔墙，无布尔隧道）
  4  FWD_shoulder_front_01 中前段全宽纤长悬挑橙肩梁（Y -15.47..-10.219）
  5  FWD_shoulder_aft_01 中后段外侧橙肩梁（Y -10.189..-4.285，后端 45° 斜切收分贴 08 前上斜切）
  6  FWD_deck_mid_01     08 上方细长橙色背肩带（Y -4.255..+11.40，末段斜切收尖）
  7  FWD_seam_baffle_01  三道横向主缝深黑内衬挡板（不挂倒角）
  8  FWD_armor_plates_01 顶甲铰链检修盖 + 传感盒 + 4 处三级快拆盖板 + 2 组排气狭缝 + 长条维护盖 + 舰首压筋/天线
  9  FWD_waist_truss_01  腰舱 X=4.35 外壁 7 道工字肋 + 2 道主桁梁 + 3 组 45° 斜撑 + 冷却主管
 10  FWD_bow_hardware_01 系留耳座 / 嵌装航行红灯 / 1 条系留槽口 / 1 组 5 道极窄排气狭缝
 11  FWD_shoulder_trim_01 肩梁外棱 3 系留挂点 + 3 防撞护块 + 3 悬挑底承力肋
 12  FWD_bolts_01        盖板 / 传感盒 / B 柱 / 肩梁 / 腰肋端头 / 分缝两侧规整六角螺栓

v5 相对 v3 的结构改动（D035 / D036 / D034）：
  - D035：上橙甲由三块厚阶梯方块改为连续纤长悬挑肩梁。肩梁外侧下沿 3.35 -> 3.05，
    内侧底面抬到 4.52，形成外侧深悬挑、内侧 30 mm 暗缝的倒 L 截面；Y≈-5.2..-4.285
    底面顺 08 前上斜切抬起 3.05 -> 4.18；背肩带 X 3.48..7.05、Z 4.22..4.98，贯通到 Y=+11.40。
  - D034：取消后三段顶甲重复矩形框；肩梁顶面做 1 条带 45° 错位的 38 mm 造型宽（顶口约 30 mm）、
    22 mm 深长贯通暗槽（BK 槽底/槽壁），只在舰首顶甲保留 1 组 5 道 12 mm 排气狭缝、1 处传感盒、
    1 处铰链检修盖与极克制压筋；70% 以上橙甲保持干净大折面。
  - D036：驾驶舱区 Y -22.45..-17.60 左右两侧完全敞开；取消 cpk_cut 布尔隧道。
    薄顶檐 Z 4.18..4.78 / 薄下窗台 Z 1.15..1.72 / Y=-17.60 后的实心过渡隔墙，
    中间 Z 1.72..4.18 前后左右留空，供 B2 全景玻璃与内构嵌入。
  - 退化面：所有板/压条厚 >= 0.028 m，切角 >= 0.06 m；每次布尔/平面切后
    dissolve_degenerate(2e-3) + remove_doubles(1e-3)；单侧与镜像后均要求 degenerate == 0。

v6 相对 v5 的 L3 细节（D033 反同质化 / D034 三级缝隙，几何深化不改 9 件冻结主壳）：
  - 二级 45° 折段主分缝两侧 4 处 26 mm 厚齐平快拆盖板（GU 沉台 + 6-8 mm 黑缝 + OR 斜棱盖 + LG
    沉头十字锁扣），两端分缝 Y=-4.285/-4.255 各 1 处，形成可拆检修口语言；
  - FWD_deck_mid 中段外肩 Y 3.30 / 6.40 两组 5 道 11 mm 短排气狭缝（BK 暗腔 + OR 桥条，非百叶），
    Y 4.55..7.15 一条齐平嵌入式长条维护盖（10 mm 沉缝 + 2 只 LG 提手）；
  - FWD_bow_wedge 顶檐前中段 2 条低矮工艺压筋（两端 GU 栓接垫）+ 齐平天线贴片（避开 B2 顶灯
    X 1.05..2.05 / Y -20.0..-18.7 与外缘护栏）；
  - 新增 FWD_shoulder_trim_01：外颊 3 处齐平系留挂点（BK 凹腔 + 平躺 LG D 环 + 通销）、
    3 处微突防撞护块（GU 45° 锥台 + LG 耐磨条）、08 前端斜切上方 3 道承力肋（顶部嵌入梁底
    12 mm，下缘加宽法兰 + LG 端封）；
  - 螺栓沿线：两道横向主分缝两侧各 2 排、盖板四周、长条盖两侧+两端、狭缝端头、压筋垫、
    天线四角、系留挂点/护块/肋端；单侧总面数 14.8k，70%+ 橙甲仍为干净大折面。

规范：坐标/尺寸取 spec.FWD_WEDGE 与 spec.FWD_WEDGE_L25；沿 Y 变化的外形用
「分段截面放样 + kit.chamfer_plane 平面切」（D023）；几何原语复用 modules/ship_kit.py。
"""
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

import spec
from modules import ship_kit as kit

F = spec.FWD_WEDGE
L25 = spec.FWD_WEDGE_L25
BT = spec.BEVEL_TIERS
OR, GU, BK, WH, LG, RL = kit.OR, kit.GU, kit.BK, kit.WH, kit.LG, kit.RL

HS = F["seam_w"] * 0.5           # 15 mm 主缝半宽
D45 = math.sqrt(0.5)
GROOVE_W = 0.038                 # D034 二级主分缝：38 mm 造型宽（4 mm 倒角后顶口约 30 mm）
GROOVE_D = 0.022                 # 槽深 22 mm

# ---- 25° 前倾前脸（B2 全景玻璃安装基准）
FRONT_LEAN_DEG = 25.0
FRONT_N = Vector((0.0, -math.cos(math.radians(FRONT_LEAN_DEG)),
                  -math.sin(math.radians(FRONT_LEAN_DEG))))
FRONT_P0 = Vector((0.0, F["y_nose"], F["bow_z_top0"]))

# ---- 肩梁/背肩带站位（D035 给定值）
SH_FRONT_Y0 = -15.470
SH_FRONT_Y1 = F["y_spd_front"] - HS          # -10.219
SH_AFT_Y0 = F["y_spd_front"] + HS            # -10.189
SH_AFT_Y1 = -4.285
DECK_Y0 = -4.255
DECK_Y1 = 11.400
SHIN_TOP0, SHIN_TOP1 = 5.050, 4.820          # 肩梁顶面 -Y -> +Y
SHIN_BOT0, SHIN_BOT1 = 3.350, 3.050          # 肩梁外侧底沿 -Y -> +Y
DECK_TOP0, DECK_TOP1 = 4.860, 4.980
DECK_BOT0, DECK_BOT1 = 4.220, 4.500
UNDER_Z = 4.520                              # 肩梁内侧悬挑底面
CORE_FWD_TOP = 4.490                         # 与 UNDER_Z 留 30 mm
CORE_MID_X = 4.450

BEVELS = []                      # (ob, width, segments, angle) 收尾统一挂
BOLTS = []
MAX_CORE_FWD_X = 4.35


# ---------------------------------------------------------------- 公共小工具
def _clean(ob, dist=2e-3, merge=1e-3):
    """布尔/平面切后统一清退化：合并 <2mm 短边、<1mm 重合点，再重算法线。"""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=list(bm.edges))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=merge)
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=list(bm.edges))
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _plane(ob, co, no):
    """D023 平面切 + 统一清退化。"""
    kit.chamfer_plane(ob, co, no)
    return _clean(ob)


def _keep_bevel(ob, w, segments=2, angle_deg=45.0):
    """登记收尾统一挂倒角：所有平面切完成后再挂。"""
    BEVELS.append((ob, w, segments, angle_deg))
    return ob


def _vplane(a, b):
    """过 a、b 两点的垂直平面，法向朝 (+X, -Y) 外侧。"""
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    return Vector((dy, -dx, 0.0)).normalized()


def _rect(r):
    """(x0, x1, y0, y1) -> 逆时针矩形四点。"""
    x0, x1, y0, y1 = r
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _lprism_z(sb, m4, poly, z0, z1, mat):
    """局部 XY 多边形沿局部 Z 拉伸成封闭棱柱。"""
    _plate_face(sb, m4, poly, [], z0, mat, flip=True)
    _plate_face(sb, m4, poly, [], z1, mat)
    _side_wall(sb, m4, poly, z0, z1, mat)


def _plate_face(sb, m4, outer, holes, z, mat, flip=False):
    """局部 XY 平面上的带孔面（tessellate_polygon 处理嵌套环）。"""
    from mathutils.geometry import tessellate_polygon
    loops = [list(outer)]
    a_out = kit.area2(outer)
    for h in holes:
        hh = list(h)
        if kit.area2(hh) * a_out > 0:
            hh = hh[::-1]
        loops.append(hh)
    loops_v = [[Vector((float(q[0]), float(q[1]), 0.0)) for q in lp] for lp in loops]
    tris = tessellate_polygon(loops_v)
    flat = [v for lp in loops_v for v in lp]
    for t in tris:
        vs = [flat[q] if isinstance(q, int) else q for q in t]
        pts = [m4 @ Vector((v.x, v.y, z)) for v in vs]
        if flip:
            pts = pts[::-1]
        sb.face(pts, mat)


def _side_wall(sb, m4, poly, z0, z1, mat):
    """局部 XY 多边形沿局部 Z 的侧壁。"""
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        sb.quad(
            m4 @ Vector((a[0], a[1], z0)),
            m4 @ Vector((b[0], b[1], z0)),
            m4 @ Vector((b[0], b[1], z1)),
            m4 @ Vector((a[0], a[1], z1)),
            mat,
        )


def _ring_prism_z(sb, m4, outer, hole, z0, z1, mat):
    """局部 XY 环框：外轮廓 + 单孔，沿局部 Z 拉伸成封闭环体。"""
    n = len(outer)
    if len(outer) != len(hole):
        raise RuntimeError("ring: %d/%d" % (len(outer), len(hole)))
    for i in range(n):
        j = (i + 1) % n
        sb.face([m4 @ Vector((outer[i][0], outer[i][1], z1)), m4 @ Vector((outer[j][0], outer[j][1], z1)),
                 m4 @ Vector((hole[j][0], hole[j][1], z1)), m4 @ Vector((hole[i][0], hole[i][1], z1))], mat)
        sb.face([m4 @ Vector((hole[i][0], hole[i][1], z0)), m4 @ Vector((hole[j][0], hole[j][1], z0)),
                 m4 @ Vector((outer[j][0], outer[j][1], z0)), m4 @ Vector((outer[i][0], outer[i][1], z0))], mat)
    _side_wall(sb, m4, outer, z0, z1, mat)
    _side_wall(sb, m4, hole[::-1], z0, z1, mat)


def _cyl_local_z(sb, m4, r, z0, z1, seg, mat):
    """局部 Z 轴圆柱（航行灯座 / 镜片）。"""
    A, B = [], []
    for k in range(seg):
        a = 2.0 * math.pi * k / seg
        A.append(tuple(m4 @ Vector((r * math.cos(a), r * math.sin(a), z0))))
        B.append(tuple(m4 @ Vector((r * math.cos(a), r * math.sin(a), z1))))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        k2 = (k + 1) % seg
        sb.quad(A[k], A[k2], B[k2], B[k], mat)


def _join_objects(objs, name):
    """把多个封闭壳件并成 1 个对象（保留材质槽），返回合并后的对象。"""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = objs[0]
    ob.name = name
    ob.data.name = name
    ob.select_set(False)
    return ob


def _side_m4(x_out, y, z, nx, ny, sink=0.001):
    """竖直侧面板标架：X=沿船 +Y，Y=世界 +Z，Z=外法向。"""
    n = Vector((nx, ny, 0.0)).normalized()
    X = Vector((0.0, 0.0, 1.0)).cross(n).normalized()
    Y = Vector((0.0, 0.0, 1.0))
    m = Matrix((X, Y, n)).transposed().to_4x4()
    m.translation = Vector((x_out, y, z)) + n * sink
    return m


def _slope_top_m4(x, y, z, dzdy):
    """沿 Y 微斜的顶面标架：X=世界 +X，Y=沿坡向 +Y，Z=外法向。"""
    X = Vector((1.0, 0.0, 0.0))
    Y = Vector((0.0, 1.0, dzdy)).normalized()
    Z = X.cross(Y).normalized()
    m = Matrix((X, Y, Z)).transposed().to_4x4()
    m.translation = Vector((x, y, z))
    return m


def _bow_top_z(y):
    """舰首后段顶面高度（-17.60 -> -15.50，4.78 -> 5.05）。"""
    return 4.78 + (y + 17.60) * (5.05 - 4.78) / 2.10


def _bow_block_x(y):
    """舰首后段侧面 X（-17.60 -> -15.50，3.55 -> 4.55）。"""
    return 3.55 + (y + 17.60) * (4.55 - 3.55) / 2.10


def _wedge_shell(sb, y0, y1, xf, xb, z0, z1, mat):
    """前端窄、后端宽、Z 恒定的棱柱壳（用于舰首顶檐/窗台/后段）。"""
    A = [(0.0, y0, z0), (xf, y0, z0), (xf, y0, z1), (0.0, y0, z1)]
    B = [(0.0, y1, z0), (xb, y1, z0), (xb, y1, z1), (0.0, y1, z1)]
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for i in range(4):
        j = (i + 1) % 4
        sb.quad(A[i], A[j], B[j], B[i], mat)


# ---------------------------------------------------------------- 截面
# ---- 肩梁截面：外侧下沿 Z_bot / 内侧悬挑底 UNDER_Z，带 30x22 顶面暗槽
def _shoulder_pts(x_in, x_out, z_top, z_bot, xg):
    xu = min(4.400, x_out - 0.200)
    xu = max(x_in + 0.010, xu)
    top_ch, bot_ch = 0.28, 0.18
    pts = [
        (x_in, UNDER_Z),                 # 0 内侧底
        (xu, UNDER_Z),                   # 1 悬挑底内折点
        (x_out - bot_ch, z_bot),         # 2 外侧底倒棱
        (x_out, z_bot + bot_ch),         # 3 外立面下沿
        (x_out, z_top - top_ch),         # 4 外立面上沿
        (x_out - top_ch, z_top),         # 5 顶面外沿
        (xg + GROOVE_W * 0.5, z_top),    # 6 暗槽右唇
        (xg + GROOVE_W * 0.5, z_top - GROOVE_D),  # 7 槽底右
        (xg - GROOVE_W * 0.5, z_top - GROOVE_D),  # 8 槽底左
        (xg - GROOVE_W * 0.5, z_top),    # 9 暗槽左唇
        (x_in, z_top),                   # 10 内侧顶
    ]
    return pts, {6, 7, 8}


def _deck_pts(x_in, x_out, z_top, z_bot, xg):
    top_ch, bot_ch = 0.22, 0.15
    pts = [
        (x_in, z_bot),                   # 0 内侧底
        (x_out - bot_ch, z_bot),         # 1 外底倒棱
        (x_out, z_bot + bot_ch),         # 2 外立面下沿
        (x_out, z_top - top_ch),         # 3 外立面上沿
        (x_out - top_ch, z_top),         # 4 顶面外沿
        (xg + GROOVE_W * 0.5, z_top),    # 5 暗槽右唇
        (xg + GROOVE_W * 0.5, z_top - GROOVE_D),  # 6 槽底右
        (xg - GROOVE_W * 0.5, z_top - GROOVE_D),  # 7 槽底左
        (xg - GROOVE_W * 0.5, z_top),    # 8 暗槽左唇
        (x_in, z_top),                   # 9 内侧顶
    ]
    return pts, {5, 6, 7}


def _loft_y(sb, secs):
    """按 Y 放样：secs = [{'y':..., 'pts':[(x,z)...], 'bk':set(edge_idx)}...]，前后端封口。"""
    n = len(secs[0]["pts"])
    for k in range(len(secs) - 1):
        a = secs[k]
        b = secs[k + 1]
        A = [(x, a["y"], z) for x, z in a["pts"]]
        B = [(x, b["y"], z) for x, z in b["pts"]]
        bk = set(a["bk"]) | set(b["bk"])
        for i in range(n):
            j = (i + 1) % n
            mat = BK if i in bk else OR
            sb.quad(A[i], A[j], B[j], B[i], mat)
    for sec in (secs[0], secs[-1]):
        P = [(x, sec["y"], z) for x, z in sec["pts"]]
        sb.tri_cap(P, OR, plane="xz")


def _build_beam(name, col, secs):
    sb = kit.SB()
    _loft_y(sb, secs)
    ob = kit.finish(name, sb, col, bevel=0.0, seal=False)
    return _keep_bevel(ob, 0.004, segments=1, angle_deg=50.0)


# ---------------------------------------------------------------- 1/2. 承力芯
def build_core_fwd(col):
    y0 = F["y_cpk_back"] + 0.10
    y1 = F["y_mid_front"] - 0.10
    xz = [(0.0, CORE_FWD_TOP), (MAX_CORE_FWD_X, CORE_FWD_TOP),
          (MAX_CORE_FWD_X, -1.90), (3.10, -3.15), (0.0, -3.15)]
    ob = kit.extrude_y("FWD_core_fwd_01", col, xz, y0, y1, GU, bevel=0.0, seal=True)
    # 前段外角随舰首后段侧斜切收进（藏于 bow 后段壳体内）
    _plane(ob, (3.45, -17.60, 0.0), _vplane((3.45, -17.60), (MAX_CORE_FWD_X - 0.10, -15.50)))
    return ob


def build_core_mid(col):
    y0 = F["y_mid_front"] - 0.10
    y1 = F["y_mid_rear"] - 0.10
    xz = [(0.0, 4.500), (CORE_MID_X, 4.500),
          (CORE_MID_X, -2.10), (3.60, -3.30), (0.0, -3.30)]
    ob = kit.extrude_y("FWD_core_mid_01", col, xz, y0, y1, GU, bevel=0.0, seal=True)
    # 顶面顺背肩带底斜率：-4.346 (4.18) -> +10.104 (4.436)，留 25-40 mm 暗缝
    p0 = Vector((0.0, y0, DECK_BOT0 - 0.040))
    p1 = Vector((0.0, y1, DECK_BOT0 + (DECK_BOT1 - DECK_BOT0) * (y1 - DECK_Y0) / (DECK_Y1 - DECK_Y0) - 0.040))
    dz, dy = p1.z - p0.z, p1.y - p0.y
    _plane(ob, p0, Vector((0.0, -dz, dy)).normalized())
    return ob


# ---------------------------------------------------------------- 3. 舰首主楔（D036 全景开放）
def _brow_shell(col):
    """薄悬挑顶檐：Y -22.62..-17.55，Z 4.18..4.78，X 随舰首收窄 2.72..3.55。"""
    sb = kit.SB()
    _wedge_shell(sb, -22.62, -17.55, 2.95, 3.75, 4.18, 4.78, OR)
    ob = kit.finish("_TMP_brow", sb, col, bevel=0.0, seal=False)
    # 外侧 15.7° 收分
    _plane(ob, (2.75, -22.45, 0.0), _vplane((2.75, -22.45), (3.55, -17.55)))
    # 25° 前倾前脸（前檐前探、下沿 4.18 在 y=-22.28）
    _plane(ob, FRONT_P0, FRONT_N)
    # 顶外沿 45° 斜肩（12 mm 级倒角之外的大折面）
    ns = _vplane((2.75, -22.45), (3.55, -17.55))
    nch = (ns + Vector((0.0, 0.0, 1.0))).normalized()
    q = Vector((2.75 + 0.8 * ((-20.00 + 22.45) / 4.90), -20.00, 4.78))
    _plane(ob, q - nch * (0.12 * D45), nch)
    return ob


def _sill_shell(col):
    """薄下窗台裙板：Y -21.15..-17.55，Z 1.15..1.72，X 2.45..3.25（D037：去顶外沿大斜切，保留利落窗框装配台面）。"""
    sb = kit.SB()
    _wedge_shell(sb, -21.15, -17.55, 2.70, 3.40, 1.15, 1.72, OR)
    ob = kit.finish("_TMP_sill", sb, col, bevel=0.0, seal=False)
    _plane(ob, (2.45, -21.15, 0.0), _vplane((2.45, -21.15), (3.25, -17.55)))
    return ob


def _block_shell(col):
    """后部实心过渡隔墙：Y -17.60..-15.50，顶 4.78->5.05，侧 3.55->4.55，下沿收利到 3.35。"""
    sb = kit.SB()
    _wedge_shell(sb, -17.60, -15.50, 3.75, 4.75, 1.00, 5.05, OR)
    ob = kit.finish("_TMP_block", sb, col, bevel=0.0, seal=False)
    ns = _vplane((3.55, -17.60), (4.55, -15.50))
    _plane(ob, (3.55, -17.60, 0.0), ns)
    # 顶面 4.78 -> 5.05
    _plane(ob, (0.0, -17.60, 4.78), Vector((0.0, -(5.05 - 4.78), 2.10)).normalized())
    # 顶外沿 45° 斜肩
    nch = (ns + Vector((0.0, -(5.05 - 4.78), 2.10)).normalized()).normalized()
    q = Vector((_bow_block_x(-16.50), -16.50, _bow_top_z(-16.50)))
    _plane(ob, q - nch * (0.18 * D45), nch)
    # 底沿收利：-17.00 以下 1.0，之后 45° 抬到 -15.50 的 3.35
    _plane(ob, (0.0, -17.00, 1.00), Vector((0.0, 2.35, -1.50)).normalized())
    return ob


def build_bow_wedge(col):
    parts = [_brow_shell(col), _sill_shell(col), _block_shell(col)]
    ob = _join_objects(parts, "FWD_bow_wedge_01")
    return _keep_bevel(ob, 0.012, segments=2, angle_deg=45.0)


# ---------------------------------------------------------------- 4/5. 连续悬挑肩梁
def build_shoulder_front(col):
    secs = []
    y0, y1 = SH_FRONT_Y0, SH_FRONT_Y1
    xg_map = [(-15.470, 2.950), (-13.500, 2.950), (-12.900, 3.550), (-10.219, 4.150)]
    for y in (-15.470, -14.300, -13.500, -12.900, -11.700, -10.219):
        t = (y - y0) / (y1 - y0)
        x_out = 4.55 + (6.65 - 4.55) * t
        z_top = SHIN_TOP0 + (SHIN_TOP1 - SHIN_TOP0) * (y + 15.470) / 11.185
        z_bot = SHIN_BOT0 + (SHIN_BOT1 - SHIN_BOT0) * (y + 15.470) / 11.185
        xg = _piecewise(y, xg_map)
        pts, bk = _shoulder_pts(0.0, x_out, z_top, z_bot, xg)
        secs.append({"y": y, "pts": pts, "bk": bk})
    return _build_beam("FWD_shoulder_front_01", col, secs)


def _piecewise(y, pairs):
    if y <= pairs[0][0]:
        return pairs[0][1]
    for (ya, va), (yb, vb) in zip(pairs, pairs[1:]):
        if ya <= y <= yb:
            if abs(yb - ya) < 1e-9:
                return vb
            return va + (vb - va) * (y - ya) / (yb - ya)
    return pairs[-1][1]


def build_shoulder_aft(col):
    secs = []
    y0, y1 = SH_AFT_Y0, SH_AFT_Y1
    xg_map = [(-10.189, 4.150), (-7.000, 4.150), (-6.400, 4.750), (-4.285, 5.350)]
    for y in (-10.189, -8.400, -7.000, -6.400, -5.800, -5.200, -4.900, -4.600, -4.285):
        t = (y - y0) / (y1 - y0)
        x_out = 6.65 + (7.05 - 6.65) * t
        z_top = 4.9419 + (4.820 - 4.9419) * (y + 10.189) / 5.904
        if y >= -5.200:
            z_bot = 3.050 + (4.180 - 3.050) * (y + 5.200) / 0.915
        else:
            z_bot = 3.2089 + (3.050 - 3.2089) * (y + 10.189) / 4.989
        xg = _piecewise(y, xg_map)
        pts, bk = _shoulder_pts(3.480, x_out, z_top, z_bot, xg)
        secs.append({"y": y, "pts": pts, "bk": bk})
    return _build_beam("FWD_shoulder_aft_01", col, secs)


def build_deck_mid(col):
    secs = []
    y0, y1 = DECK_Y0, DECK_Y1
    xg_map = [(-4.255, 5.350), (0.200, 5.350), (0.800, 5.850), (10.400, 5.850), (11.400, 5.300)]
    for y in (-4.255, -2.000, 0.200, 0.800, 3.000, 6.000, 9.000, 10.400, 11.400):
        t = (y - y0) / (y1 - y0)
        if y <= 10.400:
            x_in = 3.480
            x_out = 7.05
        else:
            x_in = 3.480 + (5.000 - 3.480) * (y - 10.400) / 1.000
            x_out = 7.05 + (5.70 - 7.05) * (y - 10.400) / 1.000
        z_top = DECK_TOP0 + (DECK_TOP1 - DECK_TOP0) * t
        z_bot = DECK_BOT0 + (DECK_BOT1 - DECK_BOT0) * t
        xg = _piecewise(y, xg_map)
        pts, bk = _deck_pts(x_in, x_out, z_top, z_bot, xg)
        secs.append({"y": y, "pts": pts, "bk": bk})
    return _build_beam("FWD_deck_mid_01", col, secs)


# ---------------------------------------------------------------- 7. 主缝深黑内衬
def build_seam_baffles(col):
    sb = kit.SB()
    # 舰首后段 -> 全宽肩梁：Y=-15.50 / -15.47
    kit.prism_y(sb, [(0.0, 3.45), (4.35, 3.45), (4.35, 4.95), (0.0, 4.95)],
                -15.525, -15.445, BK)
    # 全宽肩梁 -> 外侧肩梁：Y=-10.219 / -10.189（只填 X>=3.48 的肩梁断面，中央让给 SPD_keel 前端面）
    kit.prism_y(sb, [(3.48, 3.30), (6.50, 3.30), (6.50, 4.88), (3.48, 4.88)],
                -10.244, -10.164, BK)
    # 外侧肩梁 -> 背肩带：Y=-4.285 / -4.255
    kit.prism_y(sb, [(3.48, 4.25), (6.90, 4.25), (6.90, 4.82), (3.48, 4.82)],
                -4.310, -4.230, BK)
    return kit.finish("FWD_seam_baffle_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 8. 舰首顶甲细节
def _top_block_m4(x, y):
    return _slope_top_m4(x, y, _bow_top_z(y), 0.27 / 2.10)


# ---------------------------------------------------------------- v6 三级细节覆层工具
SH_AFT_DZDY = (4.820 - 4.9419) / 5.904           # 外侧肩梁顶面 dZ/dY
DECK_DZDY = (DECK_TOP1 - DECK_TOP0) / (DECK_Y1 - DECK_Y0)
SH_AFT_N = Vector((5.904, -0.400, 0.0)).normalized()   # 外侧斜颊（Y -10.189..-4.285）平面法向
BROW_TOP_Z = 4.780                               # 舰首薄顶檐顶面


def _sh_aft_top_z(y):
    return 4.9419 + SH_AFT_DZDY * (y + 10.189)


def _deck_top_z(y):
    return DECK_TOP0 + DECK_DZDY * (y - DECK_Y0)


def _sh_aft_out_x(y):
    return 6.650 + 0.400 * (y + 10.189) / 5.904


def _sh_aft_m4(x, y):
    return _slope_top_m4(x, y, _sh_aft_top_z(y), SH_AFT_DZDY)


def _deck_m4(x, y):
    return _slope_top_m4(x, y, _deck_top_z(y), DECK_DZDY)


def _brow_m4(x, y):
    return _slope_top_m4(x, y, BROW_TOP_Z, 0.0)


def _rib_z0(y):
    """悬挑底面承力肋底沿：Y -5.200..-4.285 底面从 3.050 抬到 4.180。"""
    zt = 3.050 + (4.180 - 3.050) * (y + 5.200) / 0.915 if y >= -5.200 else 3.050
    return zt + 0.012 - 0.130


def _taper_prism_z(sb, m4, lo, hi, z0, z1, mat, cap_lo=True):
    """局部 XY 上下不同轮廓（同顶点数）沿局部 Z 拉伸：给盖板/护块做真实 45° 倒棱。"""
    if len(lo) != len(hi):
        raise RuntimeError("taper: %d/%d" % (len(lo), len(hi)))
    if cap_lo:
        _plate_face(sb, m4, lo, [], z0, mat, flip=True)
    _plate_face(sb, m4, hi, [], z1, mat)
    n = len(lo)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(m4 @ Vector((lo[i][0], lo[i][1], z0)),
                m4 @ Vector((lo[j][0], lo[j][1], z0)),
                m4 @ Vector((hi[j][0], hi[j][1], z1)),
                m4 @ Vector((hi[i][0], hi[i][1], z1)), mat)


def _lid_prism_z(sb, m4, lo, hi, z0, z_mid, z1, mat):
    """直身段 + 顶部 45° 倒棱一体的封闭盖板（避免两段棱柱共面重复封口）。"""
    if len(lo) != len(hi):
        raise RuntimeError("lid: %d/%d" % (len(lo), len(hi)))
    _plate_face(sb, m4, lo, [], z0, mat, flip=True)
    _plate_face(sb, m4, hi, [], z1, mat)
    n = len(lo)
    for i in range(n):
        j = (i + 1) % n
        sb.quad(m4 @ Vector((lo[i][0], lo[i][1], z0)),
                m4 @ Vector((lo[j][0], lo[j][1], z0)),
                m4 @ Vector((lo[j][0], lo[j][1], z_mid)),
                m4 @ Vector((lo[i][0], lo[i][1], z_mid)), mat)
        sb.quad(m4 @ Vector((lo[i][0], lo[i][1], z_mid)),
                m4 @ Vector((lo[j][0], lo[j][1], z_mid)),
                m4 @ Vector((hi[j][0], hi[j][1], z1)),
                m4 @ Vector((hi[i][0], hi[i][1], z1)), mat)


def _qr_latch(sb, m4, u, v, top=0.033):
    """沉头快拆锁扣 | 盖板四角便于徒手操作 | GU 沉环 + BK 内凹 + LG 十字拨片。"""
    m = m4 @ Matrix.Translation((u, v, top))
    _cyl_local_z(sb, m, 0.060, -0.008, 0.006, 16, GU)
    _cyl_local_z(sb, m, 0.046, 0.002, 0.007, 16, BK)
    kit.lbox(sb, -0.090, 0.090, -0.018, 0.018, 0.004, 0.015, LG, m)
    kit.lbox(sb, -0.018, 0.018, -0.056, 0.056, 0.004, 0.011, LG, m)


def _flush_hatch(sb, m4, hu, hv, latches):
    """三级细工艺齐平快拆盖板 | 二级主分缝两侧检修口 | GU 沉台 + BK 6 mm 黑缝 + OR 斜棱盖。"""
    _lprism_z(sb, m4, kit.chamfer_rect(-hu - 0.034, hu + 0.034, -hv - 0.034, hv + 0.034, 0.045),
              -0.012, 0.007, GU)
    _lprism_z(sb, m4, kit.chamfer_rect(-hu - 0.008, hu + 0.008, -hv - 0.008, hv + 0.008, 0.040),
              -0.002, 0.0085, BK)
    lid_lo = kit.chamfer_rect(-hu, hu, -hv, hv, 0.040)
    lid_hi = kit.chamfer_rect(-hu + 0.012, hu - 0.012, -hv + 0.012, hv - 0.012, 0.034)
    _lid_prism_z(sb, m4, lid_lo, lid_hi, 0.007, 0.021, 0.033, OR)
    for (u, v) in latches:
        _qr_latch(sb, m4, u, v)


def _vent_group(sb, m4, hu, hv, n=5, slit=0.011):
    """2 组 5 道极窄短排气狭缝 | 外肩顶甲散热 | BK 暗腔 + 6 道 OR 桥条形成 11 mm 缝。"""
    _lprism_z(sb, m4, kit.chamfer_rect(-hu, hu, -hv, hv, 0.020), -0.008, 0.0005, BK)
    span = 2.0 * hv - 0.008
    bw = (span - n * slit) / (n + 1)
    v = -hv + 0.004
    for _ in range(n + 1):
        _lprism_z(sb, m4, kit.chamfer_rect(-hu + 0.008, hu - 0.008, v, v + bw, 0.012),
                  0.0005, 0.0055, OR)
        v += bw + slit


def _long_hatch(sb, m4, hu, hv):
    """齐平嵌入长条维护盖板 | 背肩带中段纵向检修 | BK 10 mm 沉缝 + OR 盖 + 2 LG 提手。"""
    _lprism_z(sb, m4, kit.chamfer_rect(-hu - 0.014, hu + 0.014, -hv - 0.014, hv + 0.014, 0.030),
              -0.010, 0.002, BK)
    lid_lo = kit.chamfer_rect(-hu, hu, -hv, hv, 0.030)
    lid_hi = kit.chamfer_rect(-hu + 0.007, hu - 0.007, -hv + 0.007, hv - 0.007, 0.026)
    _lid_prism_z(sb, m4, lid_lo, lid_hi, 0.002, 0.004, 0.011, OR)
    for vv in (-hv + 0.240, hv - 0.240):
        kit.lbox(sb, -0.075, 0.075, vv - 0.022, vv + 0.022, 0.011, 0.021, LG, m4)
        kit.lbox(sb, -0.055, 0.055, vv - 0.006, vv + 0.006, 0.021, 0.027, LG, m4)


def _brow_rib(sb, m4, hl):
    """细长低矮工艺压筋 | 顶檐前中段加强 | 45° 收头 + 两端 GU 栓接垫 + 嵌入 4 mm。"""
    lo = kit.chamfer_rect(-0.045, 0.045, -hl, hl, 0.030)
    hi = kit.chamfer_rect(-0.033, 0.033, -hl + 0.012, hl - 0.012, 0.026)
    _taper_prism_z(sb, m4, lo, hi, -0.004, 0.016, OR)
    for vv in (-(hl + 0.050), hl + 0.050):
        _taper_prism_z(sb, m4 @ Matrix.Translation((0.0, vv, 0.0)),
                       kit.chamfer_rect(-0.080, 0.080, -0.065, 0.065, 0.020),
                       kit.chamfer_rect(-0.068, 0.068, -0.053, 0.053, 0.016), -0.004, 0.012, GU)


def _antenna_tile(sb, m4):
    """齐平天线贴片 | 顶檐后中段通信阵面 | GU 沉座 + LG 斜棱贴片 + 2 道 BK 调谐槽。"""
    _lprism_z(sb, m4, kit.chamfer_rect(-0.180, 0.180, -0.220, 0.220, 0.050), -0.010, 0.004, GU)
    _ring_prism_z(sb, m4, kit.chamfer_rect(-0.154, 0.154, -0.192, 0.192, 0.040),
                  kit.chamfer_rect(-0.128, 0.128, -0.166, 0.166, 0.032), 0.004, 0.006, BK)
    _taper_prism_z(sb, m4, kit.chamfer_rect(-0.134, 0.134, -0.172, 0.172, 0.034),
                   kit.chamfer_rect(-0.122, 0.122, -0.160, 0.160, 0.030), 0.006, 0.012, LG)
    for vv in (-0.130, 0.130):
        kit.lbox(sb, -0.080, 0.080, vv - 0.006, vv + 0.006, 0.012, 0.0135, BK, m4)
    _lprism_z(sb, m4, kit.chamfer_rect(-0.028, 0.028, -0.060, 0.060, 0.012), 0.012, 0.024, GU)


def _moor_pad(sb, m4):
    """齐平系留挂点耳座 | 外侧斜颊集中受力位 | GU 沉台 + BK 凹腔 + 平躺 LG 折叠 D 环 + 通销。"""
    _taper_prism_z(sb, m4, kit.chamfer_rect(-0.210, 0.210, -0.150, 0.150, 0.045),
                   kit.chamfer_rect(-0.192, 0.192, -0.132, 0.132, 0.040), -0.010, 0.010, GU)
    _lprism_z(sb, m4, kit.chamfer_rect(-0.158, 0.158, -0.098, 0.098, 0.030), 0.010, 0.012, BK)
    _ring_prism_z(sb, m4, kit.chamfer_rect(-0.086, 0.086, -0.056, 0.056, 0.022),
                  kit.chamfer_rect(-0.058, 0.058, -0.028, 0.028, 0.016), 0.012, 0.020, LG)
    for u in (-0.100, 0.100):
        kit.lbox(sb, u - 0.042, u + 0.042, -0.086, 0.086, 0.012, 0.028, GU, m4)
    kit.cyl_local_x(sb, m4 @ Matrix.Translation((0.0, 0.0, 0.024)), 0.008, -0.142, 0.142, 10, LG)


def _bumper(sb, m4):
    """微突角标防撞护块 | 肩梁外棱角部 | GU 45° 锥台 + LG 耐磨条 + BK 橡胶垫。"""
    _lprism_z(sb, m4, kit.chamfer_rect(-0.190, 0.190, -0.130, 0.130, 0.040), -0.008, 0.004, GU)
    _taper_prism_z(sb, m4, kit.chamfer_rect(-0.160, 0.160, -0.097, 0.097, 0.045),
                   kit.chamfer_rect(-0.128, 0.128, -0.066, 0.066, 0.040), 0.004, 0.030, GU)
    kit.lbox(sb, -0.105, 0.105, 0.014, 0.048, 0.030, 0.036, LG, m4)
    kit.lbox(sb, -0.098, 0.098, -0.056, -0.030, 0.030, 0.033, BK, m4)


def _under_rib(sb, x0, x1, y):
    """重工承力加强肋 | 08 前端斜切上方悬挑底面 | 顶部嵌入梁底 12 mm + 下缘加宽法兰。"""
    z1 = (3.050 + (4.180 - 3.050) * (y + 5.200) / 0.915 if y >= -5.200 else 3.050) + 0.012
    z0 = z1 - 0.130
    t = 0.100
    c = 0.030
    poly = [(y - t * 0.5 + c, z1), (y + t * 0.5 - c, z1), (y + t * 0.5, z1 - c),
            (y + t * 0.5, z0 + c), (y + t * 0.5 - c, z0), (y - t * 0.5 + c, z0),
            (y - t * 0.5, z0 + c), (y - t * 0.5, z1 - c)]
    kit.prism_x(sb, poly, x0, x1, GU)
    kit.box(sb, x0, x1, y - 0.090, y + 0.090, z0 - 0.026, z0 + 0.004, GU)
    kit.prism_x(sb, [(y - t * 0.42, z1 - 0.020), (y + t * 0.42, z1 - 0.020),
                     (y + t * 0.42, z0 + 0.045), (y - t * 0.42, z0 + 0.045)],
                x1 - 0.018, x1 + 0.002, LG)


def build_armor_plates(col):
    """D034 三级纹：1 处铰链检修盖 + 1 处齐平多边形传感盒（守 70% 干净大面）。"""
    sb = kit.SB()
    # --- 1 铰链检修盖（后段顶甲，Y -16.85..-15.85）
    m4 = _top_block_m4(1.45, -16.35)
    base = kit.chamfer_rect(-0.980, 0.980, -0.530, 0.530, 0.100)
    _lprism_z(sb, m4, base, -0.022, 0.006, GU)
    leaf = kit.chamfer_rect(-0.950, 0.950, -0.500, -0.400, 0.050)
    _lprism_z(sb, m4, leaf, 0.006, 0.036, OR)
    lid = kit.chamfer_rect(-0.950, 0.950, -0.360, 0.500, 0.100)
    _lprism_z(sb, m4, lid, 0.006, 0.036, OR)
    # 铰链槽深黑底（可见 4 mm 缝宽）
    kit.lbox(sb, -0.930, 0.930, -0.400, -0.360, 0.006, 0.014, BK, m4)
    for xc in (-0.700, 0.000, 0.700):
        kit.lbox(sb, xc - 0.060, xc + 0.060, -0.470, -0.290, 0.036, 0.064, LG, m4)
    for xc in (-0.560, 0.560):
        kit.lbox(sb, xc - 0.080, xc + 0.080, 0.440, 0.530, 0.012, 0.050, LG, m4)

    # --- 2 齐平多边形传感盒（外侧顶甲）
    m5 = _top_block_m4(3.18, -16.30)
    _lprism_z(sb, m5, kit.chamfer_rect(-0.170, 0.170, -0.120, 0.120, 0.060), -0.008, 0.004, GU)
    _ring_prism_z(sb, m5, kit.chamfer_rect(-0.200, 0.200, -0.145, 0.145, 0.070),
                  kit.chamfer_rect(-0.155, 0.155, -0.105, 0.105, 0.050), 0.004, 0.013, LG)
    _lprism_z(sb, m5, kit.chamfer_rect(-0.090, 0.090, -0.060, 0.060, 0.030), 0.004, 0.014, BK)

    # --- 3 v6 二级 45° 折段主分缝两侧：三级细工艺齐平快拆盖板（26 mm 厚，LG 沉头锁扣）
    # 功能：主分缝旁的可拆检修口 | 位置：45° 折段两侧、避开 30 mm 主缝本体 | 装配：GU 沉台埋入橙甲
    _flush_hatch(sb, _sh_aft_m4(5.900, -7.050), 0.350, 0.500, ((-0.200, -0.360), (0.200, 0.360)))
    _flush_hatch(sb, _sh_aft_m4(6.250, -4.730), 0.300, 0.220, ((0.000, -0.140),))
    _flush_hatch(sb, _deck_m4(6.250, -3.800), 0.300, 0.220, ((0.000, 0.140),))
    _flush_hatch(sb, _deck_m4(4.625, 1.250), 0.325, 0.300, ((-0.180, -0.200), (0.180, 0.200)))

    # --- 4 v6 中段外肩 2 组 5 道极窄短排气狭缝（缝宽 11 mm，非百叶）
    for yc in (3.300, 6.400):
        _vent_group(sb, _deck_m4(6.330, yc), 0.230, 0.220)

    # --- 5 v6 齐平嵌入式长条维护盖板（Y 4.55..7.15，背肩带中段）
    _long_hatch(sb, _deck_m4(4.675, 5.850), 0.375, 1.300)

    # --- 6 v6 舰首顶檐前中段 2 条细长低矮工艺压筋（避开 X 1.05..2.05 / Y -20.0..-18.7 探照灯）
    for xc in (0.325, 0.725):
        _brow_rib(sb, _brow_m4(xc, -20.100), 1.400)

    # --- 7 v6 顶檐齐平天线贴片（探照灯后外侧、护栏内）
    _antenna_tile(sb, _brow_m4(2.460, -18.400))

    return kit.finish("FWD_armor_plates_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 9. 腰舱桁架
def build_waist_truss(col):
    """暴露腰舱 X=4.35 外壁：7 道工字肋 + 2 道主桁梁 + 3 组 45° 斜撑 + 纵向冷却主管。"""
    xw = 4.35
    z0, z1 = L25["waist_z"]
    d = L25["waist_rib_d"]
    rw = L25["waist_rib_w"]
    fl, wb = 0.030, 0.022
    x_in = xw - 0.020
    x_out = xw + d
    ribs = sorted(L25["waist_rib_ys"])
    sb = kit.SB()

    for yc in ribs:
        sec = [
            (x_in, yc - rw * 0.5), (x_in + fl, yc - rw * 0.5),
            (x_in + fl, yc - wb), (x_out - fl, yc - wb),
            (x_out - fl, yc - rw * 0.5), (x_out, yc - rw * 0.5),
            (x_out, yc + rw * 0.5), (x_out - fl, yc + rw * 0.5),
            (x_out - fl, yc + wb), (x_in + fl, yc + wb),
            (x_in + fl, yc + rw * 0.5), (x_in, yc + rw * 0.5),
        ]
        kit.prism_z(sb, sec, z0, z1, GU)
        kit.box(sb, x_out - 0.006, x_out + 0.020, yc - 0.052, yc + 0.052,
                z0 + 0.10, z1 - 0.10, LG)

    for zc in (-1.25, 2.15):
        kit.box(sb, xw - 0.020, 4.700, ribs[0], ribs[-1], zc - 0.080, zc + 0.080, GU)

    def strut(ya, za, zb):
        yb = ya + (zb - za)
        dy, dz = yb - ya, zb - za
        ln = math.hypot(dy, dz)
        py, pz = -dz / ln, dy / ln
        h = 0.045
        pts = [(ya + py * h, za + pz * h), (yb + py * h, zb + pz * h),
               (yb - py * h, zb - pz * h), (ya - py * h, za - pz * h)]
        kit.prism_x(sb, pts, 4.580, 4.700, GU)

    strut(ribs[0], -1.25, 0.20)
    strut(ribs[3], 2.15, 0.70)
    strut(ribs[4], -1.25, 0.20)
    kit.box(sb, x_in, 4.700, -12.80, -12.64, 0.06, 0.26, GU)
    kit.box(sb, x_in, 4.700, -10.94, -10.78, 0.56, 0.84, GU)
    kit.box(sb, x_in, 4.700, -6.40, -6.24, 0.06, 0.26, GU)

    kit.cyl_y(sb, 4.48, 0.40, -14.00, -4.90, 0.14, 24, GU)
    for yf in (-13.20, -11.10, -8.90, -6.60):
        kit.cyl_y(sb, 4.48, 0.40, yf - 0.035, yf + 0.035, 0.178, 24, LG)
    kit.box(sb, x_in, 4.64, -14.18, -13.96, 0.20, 0.60, GU)
    kit.box(sb, x_in, 4.64, -4.96, -4.74, 0.20, 0.60, GU)

    ob = kit.finish("FWD_waist_truss_01", sb, col, bevel=0.0, seal=False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 10. 舰首硬点
def _cheek_m4_sill(y, z):
    """下窗台侧面标架（外法向沿 12.5° 收分线）。"""
    x = 2.45 + 0.8 * (y + 21.15) / 3.60
    n = Vector((3.60, -0.8, 0.0)).normalized()
    return _side_m4(x, y, z, n.x, n.y)


def _cheek_m4_block(y, z):
    """后段隔墙侧面标架。"""
    x = _bow_block_x(y)
    n = Vector((2.10, -1.00, 0.0)).normalized()
    return _side_m4(x, y, z, n.x, n.y)


def build_bow_hardware(col):
    """舰首专属功能件：系留耳座 / 航行红灯 / 系留槽口 / 5 道极窄排气狭缝。"""
    sb = kit.SB()

    # 拖曳/系留耳座：贴下窗台外侧，GU 底座 + 双耳 + 亮钢粗销轴
    mc = _cheek_m4_sill(-19.45, 1.440)
    _lprism_z(sb, mc, kit.chamfer_rect(-0.420, 0.420, -0.180, 0.180, 0.080), -0.060, 0.040, GU)
    for u in (-0.240, 0.240):
        _lprism_z(sb, mc, kit.chamfer_rect(u - 0.055, u + 0.055, -0.140, 0.140, 0.035), 0.040, 0.200, GU)
    # 耳座之间粗销轴（局部 X 轴圆柱）
    A, B = [], []
    for k in range(20):
        a = 2.0 * math.pi * k / 20
        A.append(tuple(mc @ Vector((-0.300, 0.052 * math.cos(a), 0.160 + 0.052 * math.sin(a)))))
        B.append(tuple(mc @ Vector((0.300, 0.052 * math.cos(a), 0.160 + 0.052 * math.sin(a)))))
    sb.face(A[::-1], LG)
    sb.face(B, LG)
    for k in range(20):
        k2 = (k + 1) % 20
        sb.quad(A[k], A[k2], B[k2], B[k], LG)

    # 嵌装航行红灯：后段隔墙侧面，窗后 B 柱下缘
    ml = _cheek_m4_block(-17.30, 2.550)
    _cyl_local_z(sb, ml, 0.100, -0.050, 0.028, 24, GU)
    _cyl_local_z(sb, ml, 0.082, 0.024, 0.044, 24, LG)
    _cyl_local_z(sb, ml, 0.058, 0.040, 0.062, 20, RL)

    # 系留槽口：下窗台外侧面（侧视可见，位于耳座后方）
    ms = _cheek_m4_sill(-18.650, 1.440)
    _lprism_z(sb, ms, _rect((-0.252, 0.252, -0.050, 0.050)), -0.020, 0.001, BK)
    _ring_prism_z(sb, ms, kit.chamfer_rect(-0.290, 0.290, -0.078, 0.078, 0.040),
                  kit.chamfer_rect(-0.252, 0.252, -0.050, 0.050, 0.030), -0.002, 0.010, LG)

    # 1 组 5 道极窄短排气狭缝（缝宽 12 mm，非百叶；嵌入顶甲 1 mm 齐平）
    m5 = _top_block_m4(3.18, -16.72)
    for dv in (-0.140, -0.070, 0.000, 0.070, 0.140):
        kit.lbox(sb, -0.210, 0.210, dv - 0.006, dv + 0.006, -0.020, 0.001, BK, m5)

    return kit.finish("FWD_bow_hardware_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 10b. 肩梁外棱与下沿暗腔结构件
def build_shoulder_trim(col):
    """v6：沿连续橙肩梁外侧斜颊的齐平系留挂点 / 微突防撞护块 / 悬挑底承力肋。"""
    sb = kit.SB()

    # 1 齐平系留挂点耳座 ×3 | 外颊集中受力位（Z 4.41，高于 08 顶 4.23 不被遮） | GU 沉台 + 通销
    for (y, xf, nx, ny) in ((-8.350, _sh_aft_out_x(-8.350), SH_AFT_N.x, SH_AFT_N.y),
                            (-0.550, 7.050, 1.0, 0.0),
                            (5.550, 7.050, 1.0, 0.0)):
        _moor_pad(sb, _side_m4(xf, y, 4.410, nx, ny, sink=0.002))

    # 2 微突角标防撞护块 ×3 | 肩梁外棱角部 | GU 45° 锥台，微突 ≤ 46 mm
    for (y, xf, nx, ny, zc) in ((-9.550, _sh_aft_out_x(-9.550), SH_AFT_N.x, SH_AFT_N.y, 4.500),
                                (-4.550, _sh_aft_out_x(-4.550), SH_AFT_N.x, SH_AFT_N.y, 4.500),
                                (9.550, 7.050, 1.0, 0.0, 4.580)):
        _bumper(sb, _side_m4(xf, y, zc, nx, ny, sink=0.002))

    # 3 重工承力加强肋条 ×3 | 08 前端斜切上方悬挑底面 | 顶部嵌入梁底、下缘法兰
    for y in (-5.100, -4.750, -4.440):
        _under_rib(sb, 4.550, 6.600, y)

    return kit.finish("FWD_shoulder_trim_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 11. 六角螺栓
def _bolt(sb, m4, tag, af=0.048, rise=0.015, c=0.004):
    kit.hex_frustum(sb, m4, af, -0.002, rise, c, LG)
    BOLTS.append(tag)


def build_bolts(col):
    """盖板 / 传感盒 / B 柱 / 肩梁 / 腰肋端头的克制六角螺栓（af=48 mm）。"""
    sb = kit.SB()

    def top(m4, tag, af=0.048):
        _bolt(sb, m4, tag, af)

    # 铰链检修盖
    m4 = _top_block_m4(1.45, -16.35)
    for (u, v) in ((-0.760, -0.300), (-0.760, 0.330), (0.760, -0.300), (0.760, 0.330),
                   (-0.280, 0.490), (0.280, 0.490)):
        top(m4 @ Matrix.Translation((u, v, 0.036)), "hatch")

    # 传感盒四角
    m5 = _top_block_m4(3.18, -16.30)
    for (u, v) in ((-0.230, -0.170), (0.230, -0.170), (-0.230, 0.170), (0.230, 0.170)):
        top(m5 @ Matrix.Translation((u, v, 0.013)), "sensor")

    # B 柱侧面 4 颗
    mb = _cheek_m4_block(-17.48, 2.000)
    for v in (1.650, 2.300, 2.950, 3.600):
        top(mb @ Matrix.Translation((0.0, v - 2.000, 0.002)), "bpillar")

    # 全宽肩梁前段顶面 3 颗
    msh = _slope_top_m4(4.600, -14.800, SHIN_TOP0 + (SHIN_TOP1 - SHIN_TOP0) * (-14.800 + 15.470) / 11.185, 0.0206)
    for u in (-1.100, 0.000, 1.100):
        top(msh @ Matrix.Translation((u, 0.0, 0.0)), "shoulder")

    # 腰舱主肋端头
    mx = Matrix(((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))).transposed().to_4x4()
    for yc in sorted(L25["waist_rib_ys"]):
        m = mx.copy()
        m.translation = Vector((4.590, yc, L25["waist_z"][1] - 0.20))
        _bolt(sb, m, "rib")

    # ---- v6 主结构分缝两侧规整沉头螺栓排（Y=-10.204 / -4.270 各两排）
    for y, xs in ((-10.600, (3.900, 4.500, 5.100, 5.700, 6.280)),
                  (-9.800, (3.900, 4.500, 5.100, 5.700, 6.360))):
        for x in xs:
            top(_sh_aft_m4(x, y), "seam_fwd")
    for y, frame in ((-4.620, _sh_aft_m4), (-3.800, _deck_m4)):
        for x in (3.900, 4.600, 5.200, 5.700, 6.720):
            top(frame(x, y), "seam_aft")

    def seat_bolts(frame, us, vs, tag, af=0.044):
        for u in us:
            for v in vs:
                _bolt(sb, frame @ Matrix.Translation((u, v, 0.0)), tag, af)

    # ---- v6 快拆盖板四角（8 mm 沉台外侧，不压黑缝）
    seat_bolts(_sh_aft_m4(5.900, -7.050), (-0.450, 0.450), (-0.610, 0.610), "hatch_v6")
    seat_bolts(_sh_aft_m4(6.250, -4.730), (-0.400, 0.400), (-0.300, 0.300), "hatch_v6")
    seat_bolts(_deck_m4(6.250, -3.800), (-0.400, 0.400), (-0.300, 0.300), "hatch_v6")
    seat_bolts(_deck_m4(4.625, 1.250), (-0.420, 0.420), (-0.390, 0.390), "hatch_v6")
    # 每个盖板长边中点各补 1 颗，形成 6 颗规整闭环
    for m4, hv in ((_sh_aft_m4(5.900, -7.050), 0.610),
                   (_sh_aft_m4(6.250, -4.730), 0.300),
                   (_deck_m4(6.250, -3.800), 0.300),
                   (_deck_m4(4.625, 1.250), 0.390)):
        for v in (-hv, hv):
            top(m4 @ Matrix.Translation((0.0, v, 0.0)), "hatch_v6")

    # ---- v6 长条维护盖板两侧 5+5 颗 + 两端各 2 颗
    seat_bolts(_deck_m4(4.675, 5.850), (-0.460, 0.460),
               (-1.100, -0.550, 0.000, 0.550, 1.100), "long_hatch", 0.042)
    for u in (-0.220, 0.220):
        for v in (-1.420, 1.420):
            top(_deck_m4(4.675, 5.850) @ Matrix.Translation((u, v, 0.0)), "long_hatch", 0.042)

    # ---- v6 2 组排气狭缝两端
    for yc in (3.300, 6.400):
        seat_bolts(_deck_m4(6.330, yc), (-0.290, 0.290), (-0.250, 0.250), "vent", 0.038)

    # ---- v6 舰首顶檐压筋端头 / 天线贴片四角
    for xc in (0.325, 0.725):
        for y in (-21.550, -18.650):
            top(_brow_m4(xc, y) @ Matrix.Translation((0.0, 0.0, 0.012)), "brow_rib", 0.038)
    seat_bolts(_brow_m4(2.460, -18.400), (-0.200, 0.200), (-0.240, 0.240), "antenna", 0.034)

    # ---- v6 系留挂点 4×3 / 防撞护块 2×3 / 承力肋端封 1×3
    for (y, xf, nx, ny) in ((-8.350, _sh_aft_out_x(-8.350), SH_AFT_N.x, SH_AFT_N.y),
                            (-0.550, 7.050, 1.0, 0.0),
                            (5.550, 7.050, 1.0, 0.0)):
        m = _side_m4(xf, y, 4.410, nx, ny, sink=0.002)
        for u in (-0.178, 0.178):
            for v in (-0.118, 0.118):
                _bolt(sb, m @ Matrix.Translation((u, v, 0.010)), "moor_pad", 0.036)
    for (y, xf, nx, ny, zc) in ((-9.550, _sh_aft_out_x(-9.550), SH_AFT_N.x, SH_AFT_N.y, 4.500),
                                (-4.550, _sh_aft_out_x(-4.550), SH_AFT_N.x, SH_AFT_N.y, 4.500),
                                (9.550, 7.050, 1.0, 0.0, 4.580)):
        m = _side_m4(xf, y, zc, nx, ny, sink=0.002)
        for u in (-0.216, 0.216):
            _bolt(sb, m @ Matrix.Translation((u, 0.0, 0.004)), "bumper", 0.036)
    for y in (-5.100, -4.750, -4.440):
        m = _side_m4(6.601, y, _rib_z0(y) + 0.060, 1.0, 0.0, sink=0.002)
        _bolt(sb, m, "under_rib", 0.040)

    ob = kit.finish("FWD_bolts_01", sb, col, bevel=0.0, seal=False)
    return ob


# ---------------------------------------------------------------- 自检
def _ray(ob, origin, direction):
    hit, loc, nor, idx = ob.ray_cast(Vector(origin), Vector(direction))
    return None if not hit else (loc, nor, idx)


def _report(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    xr = []
    boxes = {}
    per = []
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        dgn = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        tri = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
        bm.free()
        mw = obe.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if vs:
            xr.append((min(v.x for v in vs), max(v.x for v in vs)))
            boxes[ob.name] = [[round(min(v[i] for v in vs), 4) for i in range(3)],
                              [round(max(v[i] for v in vs), 4) for i in range(3)]]
        per.append({"name": ob.name, "tris": tri, "nonmanifold": nm, "degenerate": dgn,
                    "mods": [m.type for m in ob.modifiers]})
        obe.to_mesh_clear()

    bow = bpy.data.objects["FWD_bow_wedge_01"]
    open_side = _ray(bow, (8.0, -19.00, 3.00), (-1.0, 0.0, 0.0))
    front_first = _ray(bow, (1.20, -30.00, 3.00), (0.0, 1.0, 0.0))
    brow_side = _ray(bow, (8.0, -19.00, 4.50), (-1.0, 0.0, 0.0))
    sill_top = _ray(bow, (1.20, -19.00, 2.50), (0.0, 0.0, -1.0))
    brow_top = _ray(bow, (1.20, -19.00, 6.00), (0.0, 0.0, -1.0))
    brow_bot = _ray(bow, (1.20, -19.00, 3.00), (0.0, 0.0, 1.0))

    # 25° 前倾前脸
    bowe = bow.evaluated_get(dg)
    me = bowe.to_mesh()
    fs = [f for f in me.polygons if f.normal.dot(FRONT_N) > 0.9999]
    fs.sort(key=lambda f: -f.area)
    front = {}
    if fs:
        nref = fs[0].normal.copy()
        cco = fs[0].center.copy()
        dev = 0.0
        for f in fs:
            for vi in f.vertices:
                dev = max(dev, abs(FRONT_N.dot(me.vertices[vi].co - cco)))
        front = {
            "faces": len(fs),
            "area": round(sum(f.area for f in fs), 4),
            "lean_deg": round(math.degrees(math.atan2(-nref.z, -nref.y)), 3),
            "plane_dev": round(dev, 6),
            "y_at_z4_18": round(FRONT_P0.y + (F["bow_z_top0"] - 4.18) * math.tan(math.radians(25.0)), 4),
            "y_at_z1_72": round(FRONT_P0.y + (F["bow_z_top0"] - 1.72) * math.tan(math.radians(25.0)), 4),
        }
    bowe.to_mesh_clear()

    def z_surface(obj_name, x, y, top=True):
        ob = bpy.data.objects[obj_name]
        if top:
            h = _ray(ob, (x, y, 8.0), (0.0, 0.0, -1.0))
        else:
            h = _ray(ob, (x, y, 1.00), (0.0, 0.0, 1.0))
        return None if h is None else round(h[0].z, 4)

    gaps = {
        "fwd_under_mm": None,
        "mid_under_mm": None,
        "core_fwd_top": z_surface("FWD_core_fwd_01", 3.90, -12.0, top=True),
        "beam_under_y-12": z_surface("FWD_shoulder_front_01", 3.90, -12.0, top=False),
        "core_mid_top": z_surface("FWD_core_mid_01", 3.90, 2.0, top=True),
        "deck_bot_y2": z_surface("FWD_deck_mid_01", 3.90, 2.0, top=False),
    }
    if gaps["core_fwd_top"] is not None and gaps["beam_under_y-12"] is not None:
        gaps["fwd_under_mm"] = round((gaps["beam_under_y-12"] - gaps["core_fwd_top"]) * 1000.0, 1)
    if gaps["core_mid_top"] is not None and gaps["deck_bot_y2"] is not None:
        gaps["mid_under_mm"] = round((gaps["deck_bot_y2"] - gaps["core_mid_top"]) * 1000.0, 1)

    out = dict(a)
    out.update({
        "min_x": round(min(x[0] for x in xr), 5),
        "max_x": round(max(x[1] for x in xr), 5),
        "mirror": [o.name for o in objs if any(m.type == "MIRROR" for m in o.modifiers)],
        "per_object": per,
        "cockpit_open": {
            "side_ray_hit_z3_0": open_side is not None,
            "front_first_hit_y": None if front_first is None else round(front_first[0].y, 4),
            "brow_side_hit_z4_5": brow_side is not None,
            "sill_top_z": None if sill_top is None else round(sill_top[0].z, 4),
            "brow_top_z": None if brow_top is None else round(brow_top[0].z, 4),
            "brow_bottom_z": None if brow_bot is None else round(brow_bot[0].z, 4),
        },
        "front_face_25deg": front,
        "core_gaps": gaps,
        "boxes": boxes,
    })
    print("DSH_FWD_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- 入口
def build(ctx):
    col = ctx["collection"]
    BOLTS.clear()
    made = [
        build_core_fwd(col),
        build_core_mid(col),
        build_bow_wedge(col),
        build_shoulder_front(col),
        build_shoulder_aft(col),
        build_deck_mid(col),
        build_seam_baffles(col),
        build_armor_plates(col),
        build_waist_truss(col),
        build_bow_hardware(col),
        build_shoulder_trim(col),
        build_bolts(col),
    ]
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
