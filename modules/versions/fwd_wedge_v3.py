# -*- coding: utf-8 -*-
"""B1 FWD_wedge —— 舰首主楔形与中段上肩甲板 v3（D033 反同质化 + 退化面清零 + 25° 驾驶舱前倾接口）

对象清单（11 件，全部只建 +X 右舷，无 MIRROR；合龙时由主控镜像）：
  1  FWD_core_fwd_01      前段承力深灰舰体芯（不挂倒角）
  2  FWD_core_mid_01      中段承力深灰舰体芯（不挂倒角，X<=6.90 让开 08 内舱）
  3  FWD_bow_wedge_01     舰首前楔形橙色主壳（顶斜 / 外收分 / 45° 斜肩 / 25° 前倾前脸 + 驾驶舱窗凹腔）
  4  FWD_shoulder_front_01 中前宽肩上甲板前段（跨全宽，止于 SPD_keel 前端之前）
  5  FWD_shoulder_aft_01  脊柱两侧前肩上甲板（X>=3.02，让开脊柱）
  6  FWD_deck_mid_01      中段上肩过渡甲板（30 mm 横向结构分缝 => 单对象双壳）
  7  FWD_seam_baffle_01   三条 30 mm 主缝内侧深黑隔框挡板（不挂倒角）
  8  FWD_armor_plates_01  3 块互不重复的大折面装甲阶台（检修舱盖 / 梯形护肩甲板 / 斜面薄检修板）
  9  FWD_waist_truss_01   腰舱 X=4.35 外壁 7 道工字肋 + 2 道主桁梁 + 3 组 45° 斜撑 + 冷却主管
 10  FWD_bow_hardware_01  舰首拖曳耳座 / 嵌装航行红灯 / 1 条系留槽口 / 顶甲板 1 处 4 槽散热孔
 11  FWD_bolts_01         盖板四角 / 护肩甲板边缘 / 腰舱主肋端头的克制的六角螺栓

v3 相对 v2 的改动：
  - D033：删掉 v2 顶甲板 4 处百叶窗与 4 处雷同切角盖板（避免同质化印章感），改为按功能语义分化的
    「3 块非对称装甲阶台 + 外露桁架 + 舰首硬点」；全船只保留 1 处 4 槽小散热孔（参考图 2B 明确可见）。
  - 新增 FWD_bow_wedge_01 前脸 25° 前倾切角（过 (0, y_nose, bow_z_top0)，法向 (0,-cos25,-sin25)），
    承接 B2/B3 前倾 CPK_frame / 平面 CPK_glass。
  - 每次 chamfer_plane / cut 后 dissolve_degenerate(2e-3) + remove_doubles(1e-3) + 重算法线；
    斜切壳体 BEVEL 统一 segments=2 / angle_deg=45。

规范：坐标/尺寸取 spec.FWD_WEDGE 与 spec.FWD_WEDGE_L25；沿 Y 变化的外形一律
「恒定截面 + kit.chamfer_plane 平面切」（D023）；几何原语复用 modules/ship_kit.py。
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
CUT_X0 = -0.02                   # 布尔 cutter 越过对称面的余量
D45 = math.sqrt(0.5)
SHOULDER_CH = 0.45               # 舰首顶外沿 45° 斜肩切距（派活单 §2.3）
DECK_CORNER_CH = 0.35            # 中段甲板前端外角 45° 切距（派活单 §2.6）
DECK_EDGE_BOT = 4.21             # 中段甲板外立沿下沿

# ---- 25° 前倾前脸（派活单 §1.2）
FRONT_LEAN_DEG = 25.0
FRONT_N = Vector((0.0, -math.cos(math.radians(FRONT_LEAN_DEG)),
                  -math.sin(math.radians(FRONT_LEAN_DEG))))
FRONT_P0 = Vector((0.0, F["y_nose"], F["bow_z_top0"]))

# ---- 舰首外收分斜面 / 顶斜面标架
SDX = F["bow_x1"] - F["bow_x0"]
SDY = F["y_fwd_mid"] - F["y_nose"]
SIDE_DIR = Vector((SDX, SDY, 0.0)).normalized()
SIDE_N = Vector((SIDE_DIR.y, -SIDE_DIR.x, 0.0)).normalized()
BOW_TOP_N = Vector((0.0, -(F["bow_z_top1"] - F["bow_z_top0"]), SDY)).normalized()
BOW_TOP_Y = BOW_TOP_N.cross(Vector((1.0, 0.0, 0.0))).normalized()
BOW_TOP_M4 = Matrix((Vector((1.0, 0.0, 0.0)), BOW_TOP_Y, BOW_TOP_N)).transposed().to_4x4()
BOW_TOP_M4.translation = FRONT_P0.copy()

# ---- 装甲阶台尺度（派活单 §2.1）
HATCH_X0, HATCH_X1 = 0.40, 2.35
HATCH_Y0, HATCH_Y1 = -14.40, -11.20
HATCH_BASE_Z0, HATCH_BASE_Z1 = 5.140, 5.196
HATCH_TOP = 5.220
HATCH_SPLIT = -11.36
HATCH_HINGE_Y0, HATCH_HINGE_Y1 = -11.29, -11.22
SH2_X0, SH2_X1 = 3.40, 5.45
SH2_Y0, SH2_Y1 = -9.40, -5.20
SH2_Z0, SH2_Z1 = 4.748, 4.830
PLATE_EMB = -0.012
PLATE_TOP = 0.033

# ---- 紧固件（派活单 §2.4）
BOLT_AF = 0.048
BOLT_RISE = 0.015
BOLTS = []

BEVELS = []                      # (ob, width, segments, angle) 收尾统一挂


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
    """D023 平面切 + v3 统一清退化。"""
    kit.chamfer_plane(ob, co, no)
    return _clean(ob)


def _cut(ob, cutter):
    """EXACT 布尔减 + v3 统一清退化。"""
    kit.cut(ob, cutter)
    return _clean(ob)


def _keep_bevel(ob, w, segments=2, angle_deg=45.0):
    """登记收尾统一挂倒角：所有布尔/平面切完成后再挂，修改器留在最终拓扑上不塌陷。"""
    BEVELS.append((ob, w, segments, angle_deg))
    return ob


def _cut_box(name, col, x0, x1, y0, y1, z0, z1):
    """布尔 cutter 实体：kit.cut 后即删，不进最终资产。"""
    sb = kit.SB()
    kit.box(sb, x0, x1, y0, y1, z0, z1, GU)
    return kit.finish(name, sb, col, bevel=0.0, seal=False)


def _flat_x0(ob):
    """对称面切平：清掉 x<0 的一切并封口，保证 X=0 严格平齐（D023 平面切）。"""
    return _plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))


def _vplane(a, b):
    """过 a、b 两点的垂直平面（法向 = (+X,-Y) 一侧，即朝外前）。"""
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    return Vector((dy, -dx, 0.0)).normalized()


def _rect(r):
    """(x0, x1, y0, y1) -> 逆时针矩形四点。"""
    x0, x1, y0, y1 = r
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _chamfer_ring_pts(u0, u1, v0, v1, c, d):
    """chamfer_rect 轮廓按各边法向内缩 d（切角也随之缩短 d(2+sqrt2)）。"""
    cc = max(0.0, c - d * (2.0 + math.sqrt(2.0)))
    return kit.chamfer_rect(u0 + d, u1 - d, v0 + d, v1 - d, cc)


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


def _ring_cells(outer, inner):
    """环带单元：外 8 点(45° 切角) -> 内 4 点矩形，或外/内点数相同 -> 逐边四边形。"""
    if len(outer) == 8 and len(inner) == 4:
        a, b, c, d = inner
        o = outer
        return [
            [o[0], o[1], b, a],
            [o[1], o[2], b],
            [o[2], o[3], c, b],
            [o[3], o[4], c],
            [o[4], o[5], d, c],
            [o[5], o[6], d],
            [o[6], o[7], a, d],
            [o[7], o[0], a],
        ]
    if len(outer) == len(inner):
        n = len(outer)
        return [[outer[i], outer[(i + 1) % n], inner[(i + 1) % n], inner[i]] for i in range(n)]
    raise RuntimeError("ring band: %d/%d" % (len(outer), len(inner)))


def _ring_prism_z(sb, m4, outer, hole, z0, z1, mat):
    """45° 切角环框：外轮廓 + 单孔，沿局部 Z 拉伸成封闭环体。"""
    for cell in _ring_cells(outer, hole):
        sb.face([m4 @ Vector((p[0], p[1], z1)) for p in cell], mat)
        sb.face([m4 @ Vector((p[0], p[1], z0)) for p in cell][::-1], mat)
    _side_wall(sb, m4, outer, z0, z1, mat)
    _side_wall(sb, m4, hole, z0, z1, mat)


def _lprism_z(sb, m4, poly, z0, z1, mat):
    """局部 XY 多边形沿局部 Z 拉伸成封闭棱柱（v3 新增，供所有贴面件使用）。"""
    _plate_face(sb, m4, poly, [], z0, mat, flip=True)
    _plate_face(sb, m4, poly, [], z1, mat)
    _side_wall(sb, m4, poly, z0, z1, mat)


def _cyl_local_z(sb, m4, r, z0, z1, seg, mat):
    """局部 Z 轴圆柱（v3 新增，航行灯座 / 镜片）。"""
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


def _cheek_m4(y, z):
    """舰首外侧 15.7° 收分斜面上的贴面标架：Z=外法向，X=沿船体向后，Y=世界 +Z。"""
    x = F["bow_x0"] + SDX * (y - F["y_nose"]) / SDY
    m = Matrix((SIDE_DIR, Vector((0.0, 0.0, 1.0)), SIDE_N)).transposed().to_4x4()
    m.translation = Vector((x, y, z))
    return m


# ---------------------------------------------------------------- 截面（恒定 XZ）
def _bow_base():
    z_bot = F["bow_z_bot"]
    x1 = F["bow_x1"]
    c = 0.55
    z_top = F["bow_z_top1"] + 0.05
    return [(0.0, z_top), (x1, z_top), (x1, z_bot + c), (x1 - c, z_bot), (0.0, z_bot)]


BOW_BASE = _bow_base()

SH_FRONT_TOP = F["bow_z_top1"] + 0.10
SH_FRONT_X = 6.20
SH_FRONT_XZ = [
    (0.0, SH_FRONT_TOP), (SH_FRONT_X - 0.65, SH_FRONT_TOP), (SH_FRONT_X, 4.50),
    (SH_FRONT_X, 3.05), (SH_FRONT_X - 0.40, F["sh_z_bot"]), (0.0, F["sh_z_bot"]),
]

DECK_X0 = F["deck_mid_xz"][0][0]
SH_AFT_XZ = [
    (DECK_X0, F["sh_z_spd"]), (F["sh_x1"] - 0.80, F["sh_z_spd"]),
    (F["sh_x1"], F["sh_z_spd"] - 0.80), (F["sh_x1"], F["sh_z_bot"] + 0.40),
    (F["sh_x1"] - 0.40, F["sh_z_bot"]), (DECK_X0, F["sh_z_bot"]),
]

DECK_MID_XZ = [
    tuple(F["deck_mid_xz"][0]), tuple(F["deck_mid_xz"][1]), tuple(F["deck_mid_xz"][2]),
    (F["deck_mid_xz"][2][0], DECK_EDGE_BOT), tuple(F["deck_mid_xz"][4]),
]

BAF_FWD_MID = [(0.0, 1.06), (3.975, 1.06), (4.49, 1.575), (4.49, 5.09), (0.0, 5.09)]
BAF_SPD_FRONT = [(0.0, 2.71), (6.14, 2.71), (6.14, 4.475), (5.525, 5.09),
                 (3.12, 5.09), (3.12, 4.54), (0.0, 4.54)]
BAF_MID_FRONT = [(3.08, 2.71), (6.225, 2.71), (6.59, 3.075), (6.59, 3.935),
                 (5.825, 4.70), (3.08, 4.70)]


# ---------------------------------------------------------------- 1/2. 承力芯
def build_core_fwd(col):
    y0 = F["y_cpk_back"] + 0.10
    y1 = F["y_mid_front"] - 0.05
    ob = kit.extrude_y("FWD_core_fwd_01", col, F["core_fwd_xz"], y0, y1, GU, bevel=0.0, seal=True)
    x_core = max(x for x, z in F["core_fwd_xz"])
    _plane(ob, (F["bow_x0"], F["y_nose"], 0.0),
           _vplane((F["bow_x0"], F["y_nose"]), (x_core, F["y_fwd_mid"])))
    return ob


def build_core_mid(col):
    y0 = F["y_mid_front"] - 0.10
    y1 = F["y_mid_rear"] - 0.10
    return kit.extrude_y("FWD_core_mid_01", col, F["core_mid_xz"], y0, y1, GU, bevel=0.0, seal=True)


# ---------------------------------------------------------------- 3. 舰首前楔形
def build_bow_wedge(col):
    """舰首前楔形橙色主壳 | 恒定截面拉伸 + 顶斜 / 外收分 / 45° 斜肩 / 25° 前倾前脸 + 驾驶舱窗凹腔。"""
    y0 = F["y_nose"]
    y1 = F["y_fwd_mid"] - HS
    ob = kit.extrude_y("FWD_bow_wedge_01", col, BOW_BASE, y0, y1, OR, bevel=0.0, seal=True)

    # 顶斜面 4.1°
    p0 = Vector((0.0, F["y_nose"], F["bow_z_top0"]))
    p1 = Vector((0.0, F["y_fwd_mid"], F["bow_z_top1"]))
    dy_top, dz_top = p1.y - p0.y, p1.z - p0.z
    n_top = Vector((0.0, -dz_top, dy_top)).normalized()
    _plane(ob, p0, n_top)

    # 外收分垂直平面 15.7°
    a = Vector((F["bow_x0"], F["y_nose"], 3.0))
    b = Vector((F["bow_x1"], F["y_fwd_mid"], 3.0))
    n_side = _vplane(a, b)
    _plane(ob, a, n_side)

    # 上外肩 45° 斜肩
    e = n_top.cross(n_side).normalized()
    n0 = Vector((1.0, 0.0, 1.0)).normalized()
    n_ch = (n0 - e * n0.dot(e)).normalized()
    t = (0.5 * (y0 + F["y_fwd_mid"]) - y0) / (F["y_fwd_mid"] - y0)
    q = Vector((F["bow_x0"] + (F["bow_x1"] - F["bow_x0"]) * t,
                0.5 * (y0 + F["y_fwd_mid"]),
                F["bow_z_top0"] + (F["bow_z_top1"] - F["bow_z_top0"]) * t))
    _plane(ob, q - n_ch * (SHOULDER_CH * D45), n_ch)

    # v3 核心：25° 前倾前脸（上檐前探、下巴后收），供 B2/B3 CPK_frame / CPK_glass 嵌套
    _plane(ob, FRONT_P0, FRONT_N)

    # 驾驶舱窗凹腔预留
    c = F["cpk_cut"]
    _cut(ob, _cut_box("_CUT_cpk_window", col, CUT_X0, c["x_half"],
                      c["y0"], c["y1"], c["z0"], c["z1"]))
    _flat_x0(ob)
    return _keep_bevel(ob, BT["small"], segments=2, angle_deg=45.0)


# ---------------------------------------------------------------- 4/5. 中前宽肩甲板
def build_shoulder_front(col):
    y0 = F["y_fwd_mid"] + HS
    y1 = F["y_spd_front"] - HS
    ob = kit.extrude_y("FWD_shoulder_front_01", col, SH_FRONT_XZ, y0, y1, OR, bevel=0.0, seal=True)
    _plane(ob, (F["bow_x1"], F["y_fwd_mid"], 4.0),
           _vplane((F["bow_x1"], F["y_fwd_mid"]), (SH_FRONT_X + 0.06, F["y_spd_front"])))
    return _keep_bevel(ob, BT["small"], segments=2, angle_deg=45.0)


def build_shoulder_aft(col):
    y0 = F["y_spd_front"] + HS
    y1 = F["y_mid_front"] - HS
    ob = kit.extrude_y("FWD_shoulder_aft_01", col, SH_AFT_XZ, y0, y1, OR, bevel=0.0, seal=True)
    _plane(ob, (SH_FRONT_X, F["y_spd_front"], 3.5),
           _vplane((SH_FRONT_X, F["y_spd_front"]), (F["sh_x1"] + 0.07, F["y_mid_front"])))
    return _keep_bevel(ob, BT["small"], segments=2, angle_deg=45.0)


# ---------------------------------------------------------------- 6. 中段过渡甲板
def build_deck_mid(col):
    y0 = F["y_mid_front"] + HS
    y1 = F["y_mid_rear"]
    ym = F["y_mid_front"] + 0.5 * (y1 - F["y_mid_front"])
    sb = kit.SB()
    for (ya, yb) in ((y0, ym - HS), (ym + HS, y1)):
        kit.prism_y(sb, DECK_MID_XZ, ya, yb, OR)
    ob = kit.finish("FWD_deck_mid_01", sb, col, bevel=0.0, seal=False)
    _plane(ob, (F["deck_mid_xz"][2][0] - DECK_CORNER_CH, y0, 0.0), Vector((D45, -D45, 0.0)))
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=45.0)


# ---------------------------------------------------------------- 7. 主缝封光挡板
def build_seam_baffles(col):
    hy = 0.04
    sb = kit.SB()
    for y, sec in ((F["y_fwd_mid"], BAF_FWD_MID),
                   (F["y_spd_front"], BAF_SPD_FRONT),
                   (F["y_mid_front"], BAF_MID_FRONT)):
        kit.prism_y(sb, sec, y - hy, y + hy, BK)
    return kit.finish("FWD_seam_baffle_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 8. 大折面装甲阶台
def _deck_mid_m4():
    """deck_mid 顶斜面局部标架：X=沿斜面，Y=世界 +Y，Z=外法向。"""
    p0 = Vector((3.60, 0.0, 4.76))
    p1 = Vector((7.15, 0.0, 4.24))
    x = (p1 - p0).normalized()
    z = Vector((-x.z, 0.0, x.x)).normalized()
    y = z.cross(x).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = p0
    return m


DM4 = _deck_mid_m4()


def _dmu(x):
    """世界 X -> deck_mid 斜面局部 u。"""
    return (x - 3.60) / DM4.col[0].x


def build_armor_plates(col):
    """3 块互不重复的装甲阶台：检修舱盖 / 梯形护肩甲板 / 斜面薄检修板（D033：守 75% 干净大面）。"""
    sb = kit.SB()

    # --- 1 前宽肩重工检修舱盖：非对称 45° 切角 + 深黑铰链槽 + 3 道亮钢铰链压条 + 2 个锁扣
    base = _rect((HATCH_X0 + 0.018, HATCH_X1 - 0.018, HATCH_Y0 + 0.018, HATCH_Y1 - 0.018))
    kit.prism_z(sb, base, HATCH_BASE_Z0, HATCH_BASE_Z1, BK)
    lid = [(HATCH_X0 + 0.10, HATCH_Y0), (HATCH_X1 - 0.30, HATCH_Y0),
           (HATCH_X1, HATCH_Y0 + 0.30), (HATCH_X1, HATCH_SPLIT), (HATCH_X0, HATCH_SPLIT)]
    kit.prism_z(sb, lid, HATCH_BASE_Z1 - 0.008, HATCH_TOP, OR)
    hinge = _rect((HATCH_X0 + 0.10, HATCH_X1 - 0.10, HATCH_HINGE_Y0, HATCH_HINGE_Y1))
    kit.prism_z(sb, hinge, HATCH_BASE_Z1 - 0.008, HATCH_TOP, OR)
    for xc in (0.80, 1.42, 2.04):
        kit.box(sb, xc - 0.08, xc + 0.08, HATCH_HINGE_Y0 - 0.02, HATCH_HINGE_Y1 + 0.02,
                HATCH_TOP - 0.006, HATCH_TOP + 0.024, LG)
    for xc in (0.81, 2.01):
        kit.box(sb, xc - 0.15, xc + 0.15, HATCH_Y0 - 0.07, HATCH_Y0 + 0.04,
                HATCH_TOP - 0.012, HATCH_TOP + 0.030, LG)

    # --- 2 脊柱前侧肩长条梯形加厚护肩甲板：前外角 45° 大切 0.55 + 外缘纵向亮钢压条
    sh2 = [(SH2_X0, SH2_Y0), (SH2_X1 - 0.55, SH2_Y0),
           (SH2_X1, SH2_Y0 + 0.55), (SH2_X1, SH2_Y1), (SH2_X0, SH2_Y1)]
    kit.prism_z(sb, sh2, SH2_Z0, SH2_Z1, OR)
    kit.box(sb, SH2_X1 - 0.15, SH2_X1 - 0.09, SH2_Y0 + 0.55, SH2_Y1 - 0.15,
            SH2_Z1 - 0.012, SH2_Z1 + 0.022, LG)

    # --- 3 中段上肩斜甲板：2 块不对称长度薄装甲检修板，按真实斜面法向贴合（嵌入 12 mm，零悬空）
    ua0, ua1 = _dmu(3.82), _dmu(6.22)
    pa = [(ua0 + 0.10, -3.20), (ua1 - 0.22, -3.20), (ua1, -2.98),
          (ua1, 1.60), (ua0, 1.60)]
    _lprism_z(sb, DM4, pa, PLATE_EMB, PLATE_TOP, OR)
    kit.lbox(sb, ua0 + 0.05, ua0 + 0.11, -2.95, 1.35, 0.010, 0.058, LG, DM4)
    ub0, ub1 = _dmu(3.88), _dmu(6.18)
    pb = [(ub0, 4.20), (ub1, 4.20), (ub1, 8.80),
          (ub0 + 0.18, 8.80), (ub0, 8.62)]
    _lprism_z(sb, DM4, pb, PLATE_EMB, PLATE_TOP, OR)
    kit.lbox(sb, ub1 - 0.11, ub1 - 0.05, 4.45, 8.55, 0.010, 0.058, LG, DM4)

    ob = kit.finish("FWD_armor_plates_01", sb, col, bevel=0.0, seal=False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 9. 腰舱重工桁架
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
        kit.box(sb, x_out - 0.006, x_out + 0.024, yc - 0.070, yc + 0.070,
                z0 + 0.10, z1 - 0.10, LG)

    for zc in (-1.25, 2.15):
        kit.box(sb, xw - 0.020, xw + 0.150, ribs[0], ribs[-1], zc - 0.080, zc + 0.080, GU)

    def strut(ya, za, zb):
        """YZ 平面内严格 45° 斜撑，沿 X 拉伸 10 cm。"""
        yb = ya + (zb - za)
        dy, dz = yb - ya, zb - za
        ln = math.hypot(dy, dz)
        py, pz = -dz / ln, dy / ln
        h = 0.045
        pts = [(ya + py * h, za + pz * h), (yb + py * h, zb + pz * h),
               (yb - py * h, zb - pz * h), (ya - py * h, za - pz * h)]
        kit.prism_x(sb, pts, xw - 0.005, xw + 0.095, GU)

    # 3 组 45° 斜撑：下梁上撑 / 上梁下撑交替，全部避开 Z=0.40 冷却主管
    strut(ribs[0], -1.25, 0.20)
    strut(ribs[3], 2.15, 0.70)
    strut(ribs[4], -1.25, 0.20)
    kit.box(sb, x_in, xw + 0.110, -12.80, -12.64, 0.06, 0.26, GU)
    kit.box(sb, x_in, xw + 0.110, -10.94, -10.78, 0.56, 0.84, GU)
    kit.box(sb, x_in, xw + 0.110, -6.40, -6.24, 0.06, 0.26, GU)

    # 纵向主冷却硬管 + 4 个亮钢法兰环 + 两端承托鞍座（零悬空）
    kit.cyl_y(sb, 4.48, 0.40, -14.00, -4.90, 0.14, 24, GU)
    for yf in (-13.20, -11.10, -8.90, -6.60):
        kit.cyl_y(sb, 4.48, 0.40, yf - 0.035, yf + 0.035, 0.178, 24, LG)
    kit.box(sb, x_in, 4.64, -14.18, -13.96, 0.20, 0.60, GU)
    kit.box(sb, x_in, 4.64, -4.96, -4.74, 0.20, 0.60, GU)

    ob = kit.finish("FWD_waist_truss_01", sb, col, bevel=0.0, seal=False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 10. 舰首硬点
def build_bow_hardware(col):
    """舰首专属功能件：拖曳耳座 / 航行红灯 / 1 条系留槽口 / 顶甲板 1 处 4 槽散热孔。"""
    sb = kit.SB()

    # 拖曳 / 系留耳座：贴合 15.7° 斜颊的 GU 底座 + 双耳 + 亮钢粗销轴
    mc = _cheek_m4(-18.60, 2.10)
    _lprism_z(sb, mc, kit.chamfer_rect(-0.40, 0.40, -0.17, 0.17, 0.08), -0.16, 0.05, GU)
    for uc in (-0.11, 0.11):
        kit.lbox(sb, uc - 0.03, uc + 0.03, -0.13, 0.13, 0.02, 0.28, GU, mc)
    kit.cyl_local_x(sb, mc @ Matrix.Translation((0.0, 0.09, 0.20)), 0.05, -0.18, 0.18, 20, LG)

    # 嵌装航行红灯（对齐侧视 2A 驾驶舱后下方小红灯）
    ml = _cheek_m4(-17.35, 2.34)
    _cyl_local_z(sb, ml, 0.105, -0.060, 0.028, 24, GU)
    _cyl_local_z(sb, ml, 0.086, 0.024, 0.044, 24, LG)
    _cyl_local_z(sb, ml, 0.062, 0.040, 0.062, 20, RL)

    # 1 条细长系留槽口（俯视 2B 明确存在的一对，+X 侧只建 1 条）
    ms = _cheek_m4(-19.10, 2.92)
    _lprism_z(sb, ms, _rect((-0.298, 0.298, -0.033, 0.033)), -0.014, 0.004, BK)
    _ring_prism_z(sb, ms, _rect((-0.34, 0.34, -0.075, 0.075)),
                  _rect((-0.30, 0.30, -0.035, 0.035)), -0.004, 0.026, LG)

    # 顶甲板仅 1 处紧凑 4 槽小型散热孔（俯视 2B x140..158；深黑底 + 4 道细槽）
    vv = (-18.30 - F["y_nose"]) / BOW_TOP_Y.y
    m4 = BOW_TOP_M4 @ Matrix.Translation((2.15, vv, 0.0))
    _lprism_z(sb, m4, _rect((-0.296, 0.296, -0.496, 0.496)), -0.012, 0.006, BK)
    _ring_prism_z(sb, m4, _rect((-0.30, 0.30, -0.50, 0.50)),
                  _rect((-0.245, 0.245, -0.445, 0.445)), 0.004, 0.030, GU)
    for dv in (-0.2225, 0.0, 0.2225):
        kit.lbox(sb, -0.243, 0.243, dv - 0.0225, dv + 0.0225, 0.000, 0.026, GU, m4)

    ob = kit.finish("FWD_bow_hardware_01", sb, col, bevel=0.0, seal=False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 11. 六角螺栓
def _bolt(sb, m4, tag):
    kit.hex_frustum(sb, m4, BOLT_AF, -0.002, BOLT_RISE, 0.004, LG)
    BOLTS.append(tag)


def build_bolts(col):
    """克制的接缝与盖板角部六角螺栓（af=48 mm / rise=15 mm，不挂 BEVEL）。"""
    sb = kit.SB()

    def top(x, y, z, tag):
        m = Matrix.Identity(4)
        m.translation = Vector((x, y, z))
        _bolt(sb, m, tag)

    # 前宽肩盖板四周
    for x in (0.62, 1.00, 1.38, 1.76, 2.14):
        top(x, HATCH_Y0 + 0.16, HATCH_TOP, "hatch")
    for y in (-13.85, -13.15, -12.45, -11.80):
        top(0.56, y, HATCH_TOP, "hatch")
        top(2.19, y, HATCH_TOP, "hatch")
    for x in (1.20, 1.80, 2.20):
        top(x, HATCH_HINGE_Y1 - 0.03, HATCH_TOP, "hatch")

    # 护肩甲板边缘
    for y in (-9.05, -8.30, -7.55, -6.80, -6.05, -5.40):
        top(3.52, y, SH2_Z1, "shoulder")
    for y in (-8.70, -7.95, -7.20, -6.45, -5.50):
        top(5.32, y, SH2_Z1, "shoulder")
    for x in (3.60, 4.05, 4.50):
        top(x, SH2_Y0 + 0.12, SH2_Z1, "shoulder")
    for x in (3.66, 4.24, 4.82, 5.28):
        top(x, SH2_Y1 - 0.12, SH2_Z1, "shoulder")

    # 腰舱主肋端头（外翼缘亮钢压条上端，侧视可见）
    mx = Matrix(((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))).transposed().to_4x4()
    for yc in sorted(L25["waist_rib_ys"]):
        m = mx.copy()
        m.translation = Vector((4.594, yc, L25["waist_z"][1] - 0.20))
        _bolt(sb, m, "rib")

    # 顶甲板 4 槽散热孔外框四角
    vv = (-18.30 - F["y_nose"]) / BOW_TOP_Y.y
    for (du, dv) in ((0.27, 0.47), (-0.27, 0.47), (0.27, -0.47), (-0.27, -0.47)):
        m = BOW_TOP_M4 @ Matrix.Translation((2.15 + du, vv + dv, 0.030))
        _bolt(sb, m, "vent")

    ob = kit.finish("FWD_bolts_01", sb, col, bevel=0.0, seal=False)
    return ob


# ---------------------------------------------------------------- 自检
def _report(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    xr = []
    k_spd = None
    k_mid = None
    spd_n = mid_n = 0
    boxes = {}
    per = []
    slope_d = []
    front = {}
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
        dg_n = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        tri = sum(max(len(f.verts) - 2, 0) for f in bm.faces)
        bm.free()
        mw = obe.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        if vs:
            xr.append((min(v.x for v in vs), max(v.x for v in vs)))
            boxes[ob.name] = [[round(min(v[i] for v in vs), 4) for i in range(3)],
                              [round(max(v[i] for v in vs), 4) for i in range(3)]]
            for v in vs:
                if v.y >= -10.20 and v.x <= 3.00:
                    spd_n += 1
                    k_spd = v.z if k_spd is None else max(k_spd, v.z)
                if v.y >= -4.25 and v.z <= 4.20:
                    mid_n += 1
                    k_mid = v.x if k_mid is None else max(k_mid, v.x)
        if ob.name == "FWD_armor_plates_01":
            p0 = Vector((3.60, 0.0, 4.76))
            for v in vs:
                if -3.25 < v.y < 8.85 and v.x > 3.70:
                    slope_d.append(round(DM4.col[2].xyz.dot(v - p0), 4))
        if ob.name == "FWD_bow_wedge_01":
            fs = [f for f in me.polygons if f.normal.dot(FRONT_N) > 0.9999]
            fs.sort(key=lambda f: -f.area)
            area = sum(f.area for f in fs)
            nref = fs[0].normal.copy() if fs else Vector((0.0, 0.0, 0.0))
            dev = 0.0
            if fs:
                cco = fs[0].center.copy()
                for f in fs:
                    for vi in f.vertices:
                        dev = max(dev, abs(FRONT_N.dot(me.vertices[vi].co - cco)))
            h_top, hl_top, hn_top, hi_top = ob.ray_cast(Vector((1.20, -30.0, 4.30)), Vector((0.0, 1.0, 0.0)))
            h_mid, hl_mid, hn_mid, hi_mid = ob.ray_cast(Vector((1.20, -30.0, 3.00)), Vector((0.0, 1.0, 0.0)))
            front = {
                "faces": len(fs),
                "area": round(area, 4),
                "lean_deg": round(math.degrees(math.atan2(-nref.z, -nref.y)), 3) if fs else None,
                "plane_dev": round(dev, 6),
                "y_min_all": round(min(v.y for v in vs), 4),
                "y_chin_z1": round(min((v.y for v in vs if v.z < 1.05), default=0.0), 4),
                "ray_z4_30": None if hl_top is None else round(hl_top.y, 3),
                "ray_z3_00": None if hl_mid is None else round(hl_mid.y, 3),
                "y_at_z4_18": round(FRONT_P0.y + (F["bow_z_top0"] - 4.18) * math.tan(math.radians(25.0)), 4),
                "analytical_lean_from_vertical_deg": 25.0,
            }
        per.append({"name": ob.name, "tris": tri, "nonmanifold": nm, "degenerate": dg_n,
                    "mods": [m.type for m in ob.modifiers]})
        obe.to_mesh_clear()
    out = dict(a)
    out.update({
        "min_x": round(min(x[0] for x in xr), 5),
        "max_x": round(max(x[1] for x in xr), 5),
        "mirror": [o.name for o in objs if any(m.type == "MIRROR" for m in o.modifiers)],
        "per_object": per,
        "keepout_spd": {"verts": spd_n, "max_z": None if k_spd is None else round(k_spd, 4), "limit": 4.55},
        "keepout_mid08": {"verts": mid_n, "max_x": None if k_mid is None else round(k_mid, 4), "limit": 6.95},
        "front_face_25deg": front,
        "bolts": len(BOLTS),
        "armor_slope_fit": {
            "verts": len(slope_d),
            "d_min": min(slope_d) if slope_d else None,
            "d_max": max(slope_d) if slope_d else None,
        },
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
        build_bolts(col),
    ]
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
