# -*- coding: utf-8 -*-
"""B1 FWD_wedge —— 舰首主楔形 v7c（R8b 下颌重雕：橙色围裙 + 深凹设备舱 + 检修门 + 竖护肋）

对象清单（v7b 共 15 件，全部只建 +X 右舷，无 MIRROR；合龙时由主控镜像）：
  1  FWD_core_wall_01    L1 空心芯壁（外面 X=4.35 严格保持；0.25 m 薄壁分 7 段 + 前段随舰首侧切）
  2  FWD_core_deck_01    L1 顶部承台（Z 3.95..4.50，3 段 Y × 4 条 X 分块，每块实心 < 8 m³）
  3  FWD_core_floor_01   L1 腹底板（3 块底板 + 2 道纵筋 + 横框 + 外下角 45° 斜切 0.70）
  4  FWD_ring_frames_01  L0 内部八角环框（1.5 m 间距 15 道，内孔八角走廊）
  5  FWD_chin_front_01   L1 下颌橙色装甲围裙 + 深凹公用设备舱 + 检修门 + 竖护肋（v7c）
  6  FWD_aux_pod_01      L2 前辅助推进舱「001」（11 片横向百叶 + 深炭机械舱）
  7  FWD_bow_wedge_01    舰首主楔：全景开放驾驶舱（冻结）
  8  FWD_deck_fwd_01     前高甲板（补齐 27° 边切斜板 X 2.90..3.60）
  9  FWD_deck_fwd_02     前高甲板后段（同上补板）
 10  FWD_deck_aft_01/02  后低肩带（冻结）
 11  FWD_cheek_01        侧颊（冻结）
 12  FWD_shell_details_01 表层细节（冻结）
 13  FWD_waist_truss_01  腰舱主桁梁 / 45° 斜撑 / 冷却主管（竖肋并入芯壁）
 14  FWD_bow_hardware_01 系留耳座 / 航行红灯 / 系留槽口
 15  FWD_bolts_01        预留（v7b 不派发，保留函数）

v7c 相对 v7b（R8b 老大截图实指：下颌中央 |X|<=2.20 是一整块扁平灰黑大方盒）：
  - FWD_chin_front_01 彻底重构：删掉原 X 0..2.20 / Y -17.495..-17.245 / Z -3.18..1.15 的
    单块 Gunmetal 平板，改为三层立体下颌——① 橙色装甲围裙 X 0..2.12 / Y -17.65..-17.05 /
    Z -2.85..-1.95，外下角 45° 大切角 0.35 + 中部水平凹槽饰条，底面 -2.85 与 LDG_fwd 保险杠台
    平接；② 设备舱口 Z -1.95..-0.60 内凹 0.25 到 Y=-17.40 深炭背板，中央 X 0..0.95 凸橙检修门
    （45° 四角切 + 双沉头锁扣），X 1.00..1.58 两根 Ø64 裸钢竖管 + 传感器盒；③ 双侧橙色竖护肋
    X 1.65..2.08 上下 45° 斜切，与 FWD_aux_pod 之间自然形成清晰暗缝。
  - FWD_sensor_01 生根面不动：|X|<=2.12 / Z -0.56..1.15 仍守住 Y=-17.495 实心面，耳板埋深 95 mm。
  - FWD_core_floor_01 最前端收至 Y=-16.80（原 -17.49）+ 板厚 45° 上斜切前缘，正视图下颌下方
    不再露出平板灰砖；纵筋同步收短。
  - FWD_aux_pod_01 外下角与前下棱各补 0.28 m 45° 切角（平面让开百叶口，11 片百叶尺寸不变）。
  - 冻结件全部未动：FWD_bow_wedge_01 / deck_fwd·aft / cheek / core_wall(X=4.35) / core_deck /
    ring_frames。

v7b 相对 v7a 的结构改动（D040 R4 / spec.FWD_CORE_V2 / spec.AUX_POD）：
  - 删除旧实心 FWD_core_fwd_01 / FWD_core_mid_01（约 250 m3 大黑砖），改空心骨架：
    芯壁（X 4.10..4.35 薄壁分 7 段，前段随舰首侧切）+ 顶部承台（3x4 分块）+ 腹底板
    （3 底板 + 2 纵筋 + 横框 + 舭部 45° 斜切 0.70）+ L0 八角环框 15 道 + 下颌 L 形前壁；
    逐个闭合壳体积均 < 8 m3，最大 5.85 m3。
  - 芯壁外面严格保持 X=4.35：POD_a1a 前端 Y=-15.95 侵入颌部让位区，补 2 块生根垫板
    （Z -2.92..0.27 / 0.25..2.66），304 点网格自检全部落在实体内。
  - 下颌前壁 |X|<=2.20 保持 Y=-17.495（FWD_sensor 耳板埋入 95 mm）；|X|>2.20 后退 -14.65。
  - 新增 FWD_aux_pod_01「001」：C 形壳 + 前脸 11 片横向斜百叶（槽深 0.30）+ 外侧机械舱 + 2 吊座。
  - FWD_deck_fwd_01/02 补齐 27° 边切斜板（X 2.9125..3.5875，两侧各留 25 mm 二级缝），
    消除顶视 X 2.90..3.60 的宽黑空槽。
  - 冻结件仅做“消灭 >8 m3 实心块”的结构分带：舰首顶檐 Y=-20.10 一分为二、过渡隔墙按 4 条
    结构带拆块，均加 20 mm 二级缝 + BK 深衬；外廓、驾驶舱开口、25° 前脸、窗台/顶檐高度全部不变。
  - 腰舱竖肋并入芯壁（1.5 m 肋距，只留露空带），腰舱桁架只保留主桁梁 / 斜撑 / 冷却主管；
    冷却主管与端座收至 POD_a1a 后端 Y=-9.86 之后，避免与冻结 POD 干涉。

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

规范：坐标/尺寸取 spec.FWD_WEDGE、spec.FWD_WEDGE_L25、spec.FWD_CORE_V2、spec.AUX_POD；沿 Y 变化的外形用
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

# ---- D040 FWD_shell v7a 外蒙皮站位（spec.FWD_SHELL_V2）
S7 = spec.FWD_SHELL_V2
DECK_T = S7["deck_thick"]                    # 0.32
Y_SHELL0 = S7["y_start"]                     # -17.55
Y_SPD_F = spec.SPD_KEEL_V4["y_front"]        # -10.20
Y_SHELL_STEP = S7["y_step"]                  # -6.20
Y_SHELL1 = S7["y_end"]                       # 7.90
TH27 = math.tan(math.radians(27.0))
TH20 = math.tan(math.radians(20.0))
TH15 = math.tan(math.radians(15.0))
TH11 = math.tan(math.radians(11.0))
ROOF_X, EDGE_X, LEDGE_X = 2.90, 3.60, 3.95
LEDGE_DZ = (EDGE_X - ROOF_X) * TH27          # 0.3567
SLOPE_X0 = S7["deck_aft"]["outer_slope_x_start"]   # 5.10
GX_EDGE = 0.025                              # 冠/27°边切 二级缝
GX_LEDGE = 0.020                             # 边切/平台 二级缝
GY_SPD = S7["seam_gap_spd"]                  # Y=-10.20 二级缝 30 mm
GY_AFT = 0.025                               # 后低肩带凹角块缝 25 mm
CHEEK_T = 0.060
CHEEK_LIP = 3.25

# ---- R4 FWD_core 空心化（spec.FWD_CORE_V2 / spec.AUX_POD）
CORE = spec.FWD_CORE_V2
AUX = spec.AUX_POD
WALL_X = CORE["wall_x"]                  # 4.35 — POD_a1a / 货舱块 / POD_mounts 生根面，严格保持
WALL_XI = WALL_X - CORE["wall_t"]        # 4.10
CORE_Y0 = CORE["y_front"]                # -17.495
CORE_Y1 = CORE["y_rear"]                 # +10.20
WALL_Z0, WALL_Z1 = -2.60, 3.95
CAP_Z0, CAP_Z1 = CORE["deck_z"]          # 3.95 / 4.50
FLR_Z0, FLR_Z1 = CORE["floor_z"]         # -3.30 / -2.60
CHIN_X = CORE["chin_keep_x_max"]         # 2.20（FWD_sensor 耳板埋入 95 mm）
CHIN_STEP_Y = -14.65                     # |X| > 2.20 颌前壁后退面
# ---- R8b 下颌中央重构（老大截图实指：|X|<=2.20 平灰大方盒）
CHIN_W = 2.12                            # 围裙/设备舱外缘（护肋 X 1.65..2.08）
CHIN_Y_FACE = -17.65                     # 围裙前脸（较原 -17.495 前凸 155 mm）
CHIN_Y_REAR = -17.05                     # 围裙后缘
CHIN_Y_BACK = -17.40                     # 设备舱深炭背板面（内凹 0.25）
CHIN_Z_BOT = -2.85                       # 围裙底（与 LDG_fwd 保险杠台顶 -2.85 平接）
CHIN_Z_HOLE0, CHIN_Z_HOLE1 = -1.95, -0.60  # 设备舱口 Z 区间
EXT_Z0 = 0.25                            # 前段薄壁下沿（FWD_aux_pod 顶 0.10 + 0.15 暗缝）
RIB_YS = (-8.50, -7.00, -5.50)           # 1.50 m 肋距，只落在露空腰舱带（与腰舱工字肋合一）
RING_YS = [round(-16.0 + 1.50 * k, 3) for k in range(17)]   # -16.0 .. +8.0
CAP_YS = ((-17.55, -8.31), (-8.29, 1.02), (1.04, CORE_Y1))
FLR_YS = ((-17.49, -8.31), (-8.29, 1.02), (1.04, CORE_Y1))
CAP_XS = (0.0, 1.0775, 1.0975, 2.165, 2.185, 3.2525, 3.2725, 4.348)
LOUVER_Z0 = [round(-2.55 + 0.235 * k, 3) for k in range(AUX["louver_n"])]

# ---- 旧肩梁 / 甲板站位（螺栓与细节件沿用）
DECK_Y0 = -4.255
DECK_Y1 = 11.400
SHIN_TOP0, SHIN_TOP1 = 5.050, 4.820
DECK_TOP0, DECK_TOP1 = 4.860, 4.980
DECK_BOT0, DECK_BOT1 = 4.220, 4.500
UNDER_Z = 4.520

BEVELS = []                      # (ob, width, segments, angle) 收尾统一挂
BOLTS = []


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


def _baked_bevel(ob, w, segments=1, angle_deg=50.0, dist=2e-4):
    """立即应用倒角并清 <0.2 mm 退化面（芯体薄壁/多壳对象用，避免求值网格残留零面积面）。"""
    kit.add_bevel(ob, w, segments=segments, angle_deg=angle_deg)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    for m in [m for m in list(ob.modifiers) if m.type == "BEVEL"]:
        bpy.ops.object.modifier_apply(modifier=m.name)
    ob.select_set(False)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _weighted_bevel(ob, seam_ys=(), hard_w=0.060, soft_w=0.035, seam_w=0.020, flat_ys=()):
    """D040 三级折脊倒角：WEIGHT 模式，软 35 / 硬 60 / 缝边 20 mm + WEIGHTED_NORMAL。"""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    lay = bm.edges.layers.float.get("bevel_weight_edge")
    if lay is None:
        lay = bm.edges.layers.float.new("bevel_weight_edge")
    for e in bm.edges:
        if len(e.link_faces) != 2:
            e[lay] = 0.0
            continue
        y0, y1 = e.verts[0].co.y, e.verts[1].co.y
        is_seam = False
        is_flat = False
        if abs(y0 - y1) < 1e-4:
            for s in seam_ys:
                if abs(y0 - s) < 0.02:
                    is_seam = True
                    break
            for s in flat_ys:
                if abs(y0 - s) < 0.02:
                    is_flat = True
                    break
        if is_seam:
            e[lay] = seam_w / hard_w
        elif is_flat:
            e[lay] = 0.0
        else:
            ang = math.degrees(e.calc_face_angle(0.0))
            e[lay] = (soft_w / hard_w) if ang <= 8.0 else 1.0
    bm.to_mesh(me)
    bm.free()
    b = ob.modifiers.new("BEVEL", "BEVEL")
    b.width = hard_w
    b.segments = 1
    b.limit_method = "WEIGHT"
    b.use_clamp_overlap = True
    wn = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    # 立即应用倒角并清退化，避免求值网格残留零面积面
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=b.name)
    ob.select_set(False)
    bm2 = bmesh.new()
    bm2.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm2, dist=2e-4, edges=list(bm2.edges))
    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    bm2.to_mesh(ob.data)
    bm2.free()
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


# ---------------------------------------------------------------- R4. FWD_core 空心骨架
def _box_cut(name, col, x0, x1, y0, y1, z0, z1, cuts, mat=GU):
    """box 种子 + 局部平面切（颌前壁倒棱）。"""
    ob = kit.extrude_z(name, col, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat,
                       bevel=0.0, seal=True)
    for (co, no) in cuts:
        kit.chamfer_plane(ob, co, no)
    return _clean(ob, 1e-3, 5e-4)


def build_core_wall(col):
    """L1 空心芯壁：X 4.10..4.35 薄壁分 7 段；前段随舰首侧切；露空带 3 道工字竖肋。"""
    sb = kit.SB()
    # 前段薄壁（Z 0.25..3.95，外缘随舰首侧切内缩，避开冻结块壳）
    poly = [(3.555, CORE_Y0), (4.348, -15.413), (4.348, CHIN_STEP_Y + 0.02),
            (4.098, CHIN_STEP_Y + 0.02), (4.098, -15.413), (3.305, CORE_Y0)]
    kit.prism_z(sb, poly, EXT_Z0, WALL_Z1 + 0.02, GU)
    # 主墙 7 段（20 mm 缝；首段与薄壁重叠 20 mm）
    ys = [CHIN_STEP_Y + 3.55 * k for k in range(8)]
    for i in range(7):
        y0 = ys[i] + (0.0 if i == 0 else 0.01)
        y1 = ys[i + 1] - (0.0 if i == 6 else 0.01)
        kit.box(sb, WALL_XI, WALL_X, y0, y1, WALL_Z0 - 0.02, WALL_Z1 + 0.02, GU)
    # POD_a1a 生根面补板：颌部让位区，保证 X=4.30 埋入面连续（POD 前端 Y=-15.95）
    kit.box(sb, 4.29, WALL_X, -15.97, CHIN_STEP_Y + 0.02, -2.92, EXT_Z0 + 0.02, GU)
    kit.box(sb, WALL_XI, WALL_X, -15.97, -15.40, EXT_Z0, 2.66, GU)
    # 竖缝内 BK 深衬
    for i in range(1, 7):
        kit.box(sb, WALL_XI - 0.045, WALL_XI + 0.005, ys[i] - 0.03, ys[i] + 0.03,
                WALL_Z0 - 0.02, WALL_Z1 + 0.02, BK)
    # 露空腰舱带工字竖肋（0.18 宽，X 4.33..4.57，与腰舱主桁梁/斜撑合一）
    z0, z1 = L25["waist_z"]
    fl, wb = 0.030, 0.022
    xi, xo = WALL_X - 0.020, WALL_X + L25["waist_rib_d"]
    for yc in RIB_YS:
        sec = [(xi, yc - 0.09), (xi + fl, yc - 0.09), (xi + fl, yc - wb),
               (xo - fl, yc - wb), (xo - fl, yc - 0.09), (xo, yc - 0.09),
               (xo, yc + 0.09), (xo - fl, yc + 0.09), (xo - fl, yc + wb),
               (xi + fl, yc + wb), (xi + fl, yc + 0.09), (xi, yc + 0.09)]
        kit.prism_z(sb, sec, z0, z1, GU)
        kit.box(sb, xo - 0.006, xo + 0.020, yc - 0.052, yc + 0.052, z0 + 0.10, z1 - 0.10, LG)
    ob = kit.finish("FWD_core_wall_01", sb, col, bevel=0.0, seal=False)
    return _baked_bevel(ob, 0.004, segments=1, angle_deg=50.0)


def build_core_deck(col):
    """L1 顶部承台：Z 3.95..4.50，3 段 Y x 4 条 X 分块（每块 < 8 m3），缝内 BK 深衬。"""
    sb = kit.SB()
    for (y0, y1) in CAP_YS:
        for k in range(4):
            kit.box(sb, CAP_XS[2 * k], CAP_XS[2 * k + 1], y0, y1, CAP_Z0, CAP_Z1, GU)
    for yc in (-8.30, 1.03):
        kit.box(sb, 0.0, CAP_XS[-1], yc - 0.030, yc + 0.030, 4.20, 4.47, BK)
    for xc in (1.0875, 2.175, 3.2625):
        kit.box(sb, xc - 0.030, xc + 0.030, CAP_YS[0][0], CAP_YS[-1][1], 4.20, 4.47, BK)
    ob = kit.finish("FWD_core_deck_01", sb, col, bevel=0.0, seal=False)
    return _baked_bevel(ob, 0.004, segments=1, angle_deg=50.0)


def build_core_floor(col):
    """L1 腹底板：3 块底板 + 2 道纵筋 + 横框 + 舭部 45° 斜切 0.70；吊舱区前缘 -14.78 让位。

    R8b：最前端收至 Y=-16.80 并做板厚 45° 上斜切前缘，正视图下颌下方不再露出一截平板灰砖。
    """
    sb = kit.SB()
    y1_0 = FLR_YS[0][1]
    # 首块 + 板厚 45° 上斜切前缘（Y -16.80 底 → -16.66 顶）一体化棱柱，无重叠壳
    kit.prism_x(sb, [(-16.80, FLR_Z0), (y1_0, FLR_Z0), (y1_0, -3.16), (-16.66, -3.16)],
                0.0, 3.42, GU)
    flr = ((-16.66, y1_0),) + FLR_YS[1:]
    for (y0, y1) in flr[1:]:
        kit.box(sb, 0.0, 3.42, y0, y1, FLR_Z0, -3.16, GU)
    cham = [(3.40, FLR_Z0), (4.35, FLR_Z0), (4.35, FLR_Z1), (WALL_XI, FLR_Z1)]
    for (y0, y1) in ((-14.78, -8.31), (-8.29, 1.02), (1.04, CORE_Y1)):
        kit.prism_y(sb, cham, y0, y1, GU)
    for gx in (1.45, 2.90):
        for (y0, y1) in flr:
            if gx > 2.0 and y0 < -14.78:
                y0 = -14.78
            if y1 - y0 < 0.05:
                continue
            kit.box(sb, gx - 0.09, gx + 0.09, y0, y1, -3.17, FLR_Z1, GU)
    for yc in RING_YS:
        if yc < -13.9:
            continue
        kit.box(sb, 0.0, WALL_XI + 0.01, yc - 0.09, yc + 0.09, -3.17, FLR_Z1, GU)
    ob = kit.finish("FWD_core_floor_01", sb, col, bevel=0.0, seal=False)
    return _baked_bevel(ob, 0.003, segments=1, angle_deg=50.0)


def build_ring_frames(col):
    """L0 内部八角环框：C 形舱壁，外缘嵌芯壁/承台/底板 5 mm，内孔 X<=3.50 / Z -1.60..2.20。"""
    sb = kit.SB()
    cpoly = [(0.0, -3.17), (3.54, -3.17), (4.105, -2.605), (4.105, 3.955), (0.0, 3.955),
             (0.0, 2.20), (2.90, 2.20), (3.50, 1.60), (3.50, -1.00), (2.90, -1.60), (0.0, -1.60)]
    for yc in RING_YS:
        if yc < -13.9:
            continue
        kit.prism_y(sb, cpoly, yc - 0.10, yc + 0.10, GU)
    ob = kit.finish("FWD_ring_frames_01", sb, col, bevel=0.0, seal=False)
    return ob


def build_chin_front(col):
    """L1 下颌（R8b 重构）：橙色装甲围裙 + 深凹公用设备舱 + 中央检修门 + 双侧竖护肋。

    - 围裙 X 0..2.12 / Y -17.65..-17.05 / Z -2.85..-1.95：外下角 45° 大切角 0.35，
      中部水平凹槽饰条；底面 -2.85 与 LDG_fwd 保险杠台顶平接。
    - 设备舱口 Z -1.95..-0.60 内凹 0.25 到 Y=-17.40 深炭背板；中央 X 0..0.95 凸橙检修门
      （45° 切角 + 双沉头锁扣），X 1.00..1.58 两根裸钢竖管 + 传感器盒。
    - 竖护肋 X 1.65..2.08 上下 45° 斜切，与 FWD_aux_pod 之间形成清晰暗缝。
    - sensor 承托面守住 Y=-17.495（|X|<=2.12, Z -0.56..1.15 实心），耳板埋深仍 95 mm。
    """
    YF, YR, YB = CHIN_Y_FACE, CHIN_Y_REAR, CHIN_Y_BACK
    sb = kit.SB()

    # ---- 1 橙色装甲围裙：上段 / 水平凹槽饰条（前脸内缩 50）/ 下段 45° 大切角 0.35
    kit.box(sb, 0.0, CHIN_W, YF, YR, -2.36, -1.93, OR)
    kit.box(sb, 0.0, CHIN_W, YF + 0.05, YR, -2.48, -2.32, BK)
    kit.prism_y(sb, [(0.0, -2.85), (1.77, -2.85), (2.12, -2.50),
                     (2.12, -2.46), (0.0, -2.46)], YF, YR, OR)

    # ---- 2 深凹设备舱：上/下梁 + 中/外竖框 + 深炭背板（凹深 0.25）
    kit.box(sb, 0.0, CHIN_W, YF, YB + 0.02, -1.97, -1.89, OR)      # 上梁
    kit.box(sb, 0.0, CHIN_W, YF, YB + 0.02, -0.66, -0.44, OR)      # 下梁
    kit.box(sb, 0.0, 0.07, YF, YB + 0.02, -1.91, -0.64, OR)        # 中框（镜像后成中线竖条）
    kit.box(sb, 2.05, CHIN_W, YF, YB + 0.02, -1.91, -0.64, OR)     # 外框
    kit.box(sb, 0.0, CHIN_W, YB, YR, -1.97, -0.44, BK)             # 深炭机械背板
    for (xb, zb) in ((0.99, -1.80), (2.00, -1.80), (0.99, -0.74), (2.00, -0.74)):
        kit.box(sb, xb - 0.034, xb + 0.034, YB - 0.010, YB + 0.03, zb - 0.034, zb + 0.034, GU)

    # ---- 3 中央橙色检修门（八边形 45° 切角，凸出背板 70 mm，双沉头锁扣）
    kit.prism_y(sb, [(0.10, -1.85), (0.85, -1.85), (0.95, -1.75), (0.95, -0.85),
                     (0.85, -0.75), (0.10, -0.75), (0.0, -0.85), (0.0, -1.75)],
                -17.47, YB + 0.02, OR)
    kit.box(sb, 0.06, 0.89, -17.478, -17.462, -1.32, -1.28, GU)            # 横向压筋
    for xc in (0.26, 0.69):
        kit.box(sb, xc - 0.045, xc + 0.045, -17.481, -17.462, -1.44, -1.35, GU)   # 沉台
        kit.cyl_y(sb, xc, -1.395, -17.484, -17.470, 0.020, 10, BK)                # 沉头孔
        kit.cyl_y(sb, xc, -1.395, -17.482, -17.474, 0.009, 8, LG)                 # 锁销头

    # ---- 4 竖管 + 传感器盒（设备舱右半，X 1.00..1.58）
    for xc in (1.09, 1.27):
        kit.cyl_z(sb, xc, YB - 0.032, -1.80, -0.78, 0.032, 10, LG)
        for zc in (-1.56, -1.08):
            kit.box(sb, xc - 0.048, xc + 0.048, YB - 0.060, YB + 0.02, zc - 0.030, zc + 0.030, GU)
    kit.box(sb, 1.33, 1.57, -17.505, YB + 0.03, -1.60, -1.22, GU)
    kit.box(sb, 1.36, 1.54, -17.512, -17.496, -1.55, -1.27, BK)
    kit.box(sb, 1.40, 1.50, -17.518, -17.508, -1.48, -1.34, LG)
    kit.cyl_y(sb, 1.45, -1.41, -17.520, -17.512, 0.026, 12, BK)

    # ---- 5 双侧橙色竖向护肋（上下 45° 斜切，前凸 30 mm）
    kit.prism_y(sb, [(1.77, -1.95), (1.96, -1.95), (2.08, -1.83), (2.08, -0.64),
                     (1.96, -0.52), (1.77, -0.52), (1.65, -0.64), (1.65, -1.83)],
                -17.68, YB + 0.02, OR)

    # ---- 6 上段 sensor 承托板（前面严格 Y=-17.495；压筋外凸不改承托面）
    kit.box(sb, 0.0, CHIN_W, CORE_Y0, YR, -0.56, 1.15, OR)
    for xc in (0.90, 1.20, 1.95):
        kit.box(sb, xc - 0.030, xc + 0.030, CORE_Y0 - 0.012, CORE_Y0 + 0.05, -0.42, 1.05, GU)
    kit.box(sb, 0.0, CHIN_W, CORE_Y0 - 0.010, CORE_Y0 + 0.05, 0.34, 0.40, GU)

    main = kit.finish("_TMP_chin_main", sb, col, bevel=0.0, seal=False)
    # ---- 7 侧退面 / 外段（保留 v7b 形态）：s 前段底收至 -2.85，后段补生根板埋 floor
    s = _box_cut("_chin_s", col, 1.95, CHIN_X, CORE_Y0 + 0.24, CHIN_STEP_Y + 0.02, CHIN_Z_BOT, 1.15,
                 [((CHIN_X - 0.06, 0.0, 1.09), Vector((1.0, 0.0, 1.0)).normalized())])
    sb2 = kit.SB()
    kit.box(sb2, 1.95, CHIN_X, -16.80, CHIN_STEP_Y + 0.02, -3.18, -2.84, GU)
    reg = kit.finish("_TMP_chin_reg", sb2, col, bevel=0.0, seal=False)
    o = _box_cut("_chin_o", col, 2.19, WALL_XI + 0.01, CHIN_STEP_Y, CHIN_STEP_Y + 0.25, -3.18, 1.15,
                 [((0.0, CHIN_STEP_Y, 1.09), Vector((0.0, -1.0, 1.0)).normalized())])
    ob = _join_objects([main, s, reg, o], "FWD_chin_front_01")
    return _baked_bevel(ob, 0.006, segments=2, angle_deg=45.0)


def build_aux_pod(col):
    """L2 前辅助推进舱「001」：C 形壳 + 前脸 11 片横向斜百叶（槽 0.30 深）+ 外侧机械舱 + 2 吊座。"""
    x0, x1 = AUX["x0"] + 0.16, AUX["x1"]     # 2.36..4.25（与颌侧 2.20 留 0.16 暗缝）
    y0, y1 = AUX["y0"], AUX["y1"]            # -18.10..-14.80
    z0, z1 = AUX["z0"], AUX["z1"]            # -2.80..0.10
    lx0, lx1 = AUX["louver_x"]               # 3.35..4.15
    lz0, lz1 = AUX["louver_z"]               # -2.60..0.00
    yb = y0 + AUX["louver_depth"]            # -17.80 槽底
    sb = kit.SB()
    # C 形壳体（前脸中部开百叶口，壁厚 0.10）
    cpoly = [(lx0, y0), (x0, y0), (x0, y1), (x1 - 0.12, y1), (x1, y1 - 0.12),
             (x1, y0 + 0.12), (lx1, y0), (lx1, y0 + 0.10), (4.15, y1 - 0.10),
             (x0 + 0.10, y1 - 0.10), (x0 + 0.10, y0 + 0.10), (lx0, y0 + 0.10)]
    kit.prism_z(sb, cpoly, z0, z1, OR)
    # 顶/底盖（内缩 2 cm，顶面低 1 mm，形成凹边板缝）
    kit.box(sb, x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, z1 - 0.10, z1 - 0.001, OR)
    kit.box(sb, x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, z0 + 0.001, z0 + 0.10, OR)
    # 百叶口上下框（0.30 m 深）
    kit.box(sb, lx0 - 0.01, lx1 + 0.01, y0 - 0.005, yb + 0.01, lz1, z1 + 0.001, OR)
    kit.box(sb, lx0 - 0.01, lx1 + 0.01, y0 - 0.005, yb + 0.01, z0 - 0.001, lz0, OR)
    # 槽内壁：内侧竖墙 + BK 槽底
    kit.box(sb, lx0 - 0.10, lx0, y0 + 0.09, yb + 0.01, lz0, lz1, OR)
    kit.box(sb, lx0 - 0.02, lx1 + 0.02, yb - 0.01, yb + 0.10, lz0 - 0.01, lz1 + 0.01, BK)
    # 11 片横向斜叶（YZ 平行四边形，X 3.37..4.13）
    for zc in LOUVER_Z0:
        pts = [(y0 + 0.08, zc), (y0 + 0.20, zc + 0.04),
               (y0 + 0.20, zc + 0.19), (y0 + 0.08, zc + 0.15)]
        kit.prism_x(sb, pts, lx0 + 0.02, lx1 - 0.02, GU)
    # GU 百叶口外框（整体环框，凸出 0.04）
    m_rim = Matrix(((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, -1.0, y0 + 0.01),
                    (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    _ring_prism_z(sb, m_rim, _rect((lx0 - 0.05, lx1 + 0.05, lz0 - 0.06, lz1 + 0.06)),
                  _rect((lx0, lx1, lz0, lz1)), 0.0, 0.055, GU)
    # 外侧深炭机械舱（BK 暗板 + GU 竖框/横肋 + 冷却管）
    kit.box(sb, x1 - 0.005, x1 + 0.025, -17.45, -16.05, -2.10, -0.70, BK)
    kit.box(sb, x1 - 0.005, x1 + 0.045, -17.50, -17.45, -2.15, -0.65, GU)
    kit.box(sb, x1 - 0.005, x1 + 0.045, -16.10, -16.05, -2.15, -0.65, GU)
    for zc in (-1.72, -1.10):
        kit.box(sb, x1 + 0.02, x1 + 0.05, -17.42, -16.08, zc - 0.035, zc + 0.035, GU)
    kit.cyl_y(sb, x1 + 0.055, -0.86, -17.40, -16.10, 0.042, 10, GU)
    # 顶盖检修板
    kit.box(sb, 2.82, 3.58, -16.86, -15.98, z1 - 0.010, z1 + 0.032, GU)
    kit.box(sb, 2.88, 3.52, -16.80, -16.04, z1 + 0.030, z1 + 0.050, BK)
    kit.box(sb, 3.02, 3.38, -16.70, -16.14, z1 + 0.048, z1 + 0.062, OR)
    # 2 吊座：A 接入前段芯壁底，B 接入腹底板
    kit.box(sb, 4.05, 4.30, -15.58, -15.52, z1 - 0.02, 0.31, GU)
    kit.box(sb, 4.03, 4.31, -15.66, -15.44, z1 - 0.02, z1 + 0.03, GU)
    kit.box(sb, 3.28, 3.42, -16.63, -16.57, -3.18, -2.71, GU)
    kit.box(sb, 3.20, 3.50, -16.72, -16.48, -2.79, -2.71, GU)
    ob = kit.finish("FWD_aux_pod_01", sb, col, bevel=0.0, seal=False)
    # R8b 轮廓精修：外下角 / 前下棱各补 0.28 m 45° 切角（平面严格让开百叶口）
    kit.chamfer_plane(ob, (x1 - 0.28, 0.0, z0), Vector((1.0, 0.0, -1.0)).normalized())
    kit.chamfer_plane(ob, (0.0, y0 + 0.28, z0), Vector((0.0, -1.0, -1.0)).normalized())
    return _baked_bevel(ob, 0.004, segments=1, angle_deg=50.0)


# ---------------------------------------------------------------- 3. 舰首主楔（D036 全景开放）
BROW_X0, BROW_X1 = 2.95, 3.75
BROW_SPLIT = -20.10


def _brow_x(y):
    return BROW_X0 + (BROW_X1 - BROW_X0) * (y + 22.62) / 5.07


def _brow_cuts():
    ns = _vplane((2.75, -22.45), (3.55, -17.55))
    nch = (ns + Vector((0.0, 0.0, 1.0))).normalized()
    q = Vector((2.75 + 0.8 * ((-20.00 + 22.45) / 4.90), -20.00, 4.78))
    return [((2.75, -22.45, 0.0), ns), (FRONT_P0, FRONT_N),
            (q - nch * (0.12 * D45), nch)]


def _wedge_piece(name, col, y0, y1, xa, xb, z0, z1, mat, cuts, bevel=0.0):
    sb = kit.SB()
    _wedge_shell(sb, y0, y1, xa, xb, z0, z1, mat)
    ob = kit.finish(name, sb, col, bevel=0.0, seal=False)
    for (co, no) in cuts:
        kit.chamfer_plane(ob, co, no)
    ob = _clean(ob, 1e-3, 5e-4)
    if bevel:
        _baked_bevel(ob, bevel, segments=2, angle_deg=45.0)
    return ob


def _brow_shell(col):
    """薄悬挑顶檐：Y -22.62..-17.55，Z 4.18..4.78；Y=-20.10 处 20 mm 二级缝 + BK 深衬（单体 < 8 m3）。"""
    y_s = BROW_SPLIT
    cuts = _brow_cuts()
    parts = [
        _wedge_piece("_TMP_brow", col, -22.62, y_s - 0.011, _brow_x(-22.62), _brow_x(y_s - 0.011),
                     4.18, 4.78, OR, cuts, 0.012),
        _wedge_piece("_TMP_brow", col, y_s - 0.010, y_s + 0.010, _brow_x(y_s - 0.010),
                     _brow_x(y_s + 0.010), 4.18, 4.78, BK, cuts),
        _wedge_piece("_TMP_brow", col, y_s + 0.011, -17.55, _brow_x(y_s + 0.011), _brow_x(-17.55),
                     4.18, 4.78, OR, cuts, 0.012),
    ]
    return _join_objects(parts, "_TMP_brow")


def _sill_shell(col):
    """薄下窗台裙板：Y -21.15..-17.55，Z 1.15..1.72，X 2.45..3.25（D037：去顶外沿大斜切，保留利落窗框装配台面）。"""
    sb = kit.SB()
    _wedge_shell(sb, -21.15, -17.55, 2.70, 3.40, 1.15, 1.72, OR)
    ob = kit.finish("_TMP_sill", sb, col, bevel=0.0, seal=False)
    _plane(ob, (2.45, -21.15, 0.0), _vplane((2.45, -21.15), (3.25, -17.55)))
    return _baked_bevel(ob, 0.012, segments=2, angle_deg=45.0)


BLOCK_BANDS = ((-17.60, -17.36), (-17.34, -16.94), (-16.92, -16.52), (-16.50, -16.14), (-16.12, -15.50))


def _block_cuts():
    ns = _vplane((3.55, -17.60), (4.55, -15.50))
    nch = (ns + Vector((0.0, -(5.05 - 4.78), 2.10)).normalized()).normalized()
    q = Vector((_bow_block_x(-16.50), -16.50, _bow_top_z(-16.50)))
    return [((3.55, -17.60, 0.0), ns),
            ((0.0, -17.60, 4.78), Vector((0.0, -(5.05 - 4.78), 2.10)).normalized()),
            (q - nch * (0.18 * D45), nch),
            ((0.0, -17.00, 1.00), Vector((0.0, 2.35, -1.50)).normalized()),
            ((0.0, -17.55, 4.7864), Vector((0.0, 0.04215, 1.0)).normalized())]


def _block_shell(col):
    """后部过渡隔墙：Y -17.60..-15.50，顶 4.78->5.05，侧 3.55->4.55；按 4 条结构带拆块 + BK 深衬（单体 < 8 m3）。"""
    cuts = _block_cuts()
    parts = []
    for i, (ya, yb) in enumerate(BLOCK_BANDS):
        if i:
            pa, pb = BLOCK_BANDS[i - 1][1], ya
            parts.append(_wedge_piece("_TMP_block", col, pa + 0.001, pb - 0.001,
                                      _bow_block_x(pa + 0.001) + 0.25, _bow_block_x(pb - 0.001) + 0.25,
                                      1.00, 5.05, BK, cuts))
        parts.append(_wedge_piece("_TMP_block", col, ya, yb, _bow_block_x(ya) + 0.25,
                                  _bow_block_x(yb) + 0.25, 1.00, 5.05, OR, cuts, 0.012))
    return _join_objects(parts, "_TMP_block")


def build_bow_wedge(col):
    parts = [_brow_shell(col), _sill_shell(col), _block_shell(col)]
    return _join_objects(parts, "FWD_bow_wedge_01")


# ---------------------------------------------------------------- D040 保角折面板工具
def _hplane(co, no):
    return (Vector(co), Vector(no).normalized())


def _cut_top(A, b, c=0.0):
    """z <= A + b*y + c*x 的上界半空间（切除 +Z 侧）。"""
    return _hplane((0.0, 0.0, A), (-c, -b, 1.0))


def _cut_bot(A, b, c=0.0, t=None):
    """z >= A + b*y + c*x - t 的下界半空间（切除 -Z 侧）。"""
    if t is None:
        t = DECK_T
    return _hplane((0.0, 0.0, A - t), (c, b, -1.0))


def _rect_plan(y0, y1, x0, x1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _pw(pts, y):
    """(y, x) 折线插值。"""
    if y <= pts[0][0]:
        return pts[0][1]
    for (ya, xa), (yb, xb) in zip(pts, pts[1:]):
        if ya <= y <= yb:
            if abs(yb - ya) < 1e-12:
                return xb
            return xa + (xb - xa) * (y - ya) / (yb - ya)
    return pts[-1][1]


def _poly_plan(y0, y1, xin_pts, xout_pts):
    """俯视多边形：内沿折线（允许同 Y 台阶两点）+ 外廓折线。"""
    xo = [(y, x) for y, x in xout_pts if y0 - 1e-9 <= y <= y1 + 1e-9]
    if not xo or xo[0][0] > y0 + 1e-9:
        xo.insert(0, (y0, _pw(xout_pts, y0)))
    if xo[-1][0] < y1 - 1e-9:
        xo.append((y1, _pw(xout_pts, y1)))
    xi = [(y, x) for y, x in xin_pts if y0 - 1e-9 <= y <= y1 + 1e-9]
    if not xi or xi[0][0] > y0 + 1e-9:
        xi.insert(0, (y0, _pw(xin_pts, y0)))
    if xi[-1][0] < y1 - 1e-9:
        xi.append((y1, _pw(xin_pts, y1)))
    pts = [(xi[0][1], xi[0][0])]
    pts += [(x, y) for y, x in xo]
    pts += [(x, y) for y, x in reversed(xi)]
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-7:
            out.append(p)
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-7:
        out.pop()
    if kit.area2(out) < 0.0:
        out = out[::-1]
    return out


def _slab(name, col, poly, z0, z1, cuts):
    """俯视多边形种子 extrude_z + polytope_from_planes（D040 全平面切）。"""
    ob = kit.extrude_z(name, col, poly, z0, z1, OR, bevel=0.0, seal=True)
    kit.polytope_from_planes(ob, cuts)
    return _clean(ob, 1e-3, 5e-4)


# ---- 顶面纵向折线（D1/D2 软折脊）
B_D1 = (5.17 - 5.00) / 4.0
A_D1 = 5.00 + B_D1 * 18.0
B_D2 = (5.44 - 5.17) / 3.8
A_D2 = 5.17 + B_D2 * 14.0
B_F2 = (5.28 - 5.44) / 4.0
A_F2 = 5.44 + B_F2 * 10.20
B_A1 = (4.72 - 4.81) / 10.70
A_A1 = 4.81 + B_A1 * 6.20
B_A2 = (4.86 - 4.72) / 3.40
A_A2 = 4.72 - B_A2 * 4.50


def _z_fwd01(y):
    return A_D1 + B_D1 * y if y <= -14.0 else A_D2 + B_D2 * y


def _z_fwd02(y):
    return A_F2 + B_F2 * y


def _z_aft01(y):
    return A_A1 + B_A1 * y


def _z_aft02(y):
    return A_A2 + B_A2 * y


# ---- 保角外廓 (Y, X)
OUT_FWD1 = [(-17.55, 3.50), (-17.10, 3.80), (-17.00, 4.08), (-16.70, 4.17), (-10.20, 5.15)]
OUT_FWD2 = [(-10.20, 5.15), (-6.20, 5.82)]
OUT_AFT1 = [(-6.20, 5.82), (-3.73, 6.40), (-2.40, 6.12), (-1.02, 5.57),
            (1.46, 4.80), (3.00, 4.74), (4.50, 4.74)]
OUT_AFT2 = [(4.50, 4.74), (7.26, 4.74), (7.90, 3.34)]
# 带截断（外廓 < 边切线）
X_EDGE_STOP = EDGE_X - GX_EDGE * 0.5            # 3.5875
X_LEDGE_START = EDGE_X + GX_LEDGE * 0.5         # 3.6125
Y_EDGE_CROSS = -17.55 + (X_EDGE_STOP - 3.50) / ((3.80 - 3.50) / (-17.10 + 17.55))
Y_LEDGE_CROSS = -17.55 + (X_LEDGE_START - 3.50) / ((3.80 - 3.50) / (-17.10 + 17.55))
Y_PLAT_CROSS = -17.10 + (LEDGE_X - 3.80) / 2.80
OUT_EDGE_STOP = [(-17.55, 3.50), (Y_EDGE_CROSS, X_EDGE_STOP), (-10.20, X_EDGE_STOP)]

# ---- 前端底面斜切（避让 B2 檐顶 4.78）
CUT_BOW_A = 4.78 - 0.16 * 17.55
CUT_BOW_B = -0.16


def _fwd01_bands():
    """fwd_01 四带：冠 / 边切 / 平台 / 外坡（D1/D2 两段软折脊贴合）。"""
    bands = []
    xc = ROOF_X - GX_EDGE * 0.5
    xr = ROOF_X + GX_EDGE * 0.5          # R4 补板内缘（与冠部外缘留 25 mm 二级缝）
    xe1 = EDGE_X - GX_EDGE * 0.5         # 补板外缘（与平台内缘留 25 mm 二级缝）
    bow = _cut_bot(CUT_BOW_A, CUT_BOW_B, 0.0, 0.0)
    # 冠板
    bands.append(("_f1c1", -17.55, -14.0, [(-17.55, 0.0)], [(-17.55, xc), (-14.0, xc)],
                  [_cut_top(A_D1, B_D1), _cut_bot(A_D1, B_D1), bow]))
    bands.append(("_f1c2", -14.0, -10.20, [(-14.0, 0.0)], [(-14.0, xc), (-10.20, xc)],
                  [_cut_top(A_D2, B_D2), _cut_bot(A_D2, B_D2), bow]))
    # 边切板（前段外廓 < 3.5875 用截断折线）
    e1 = [_cut_top(A_D1 + ROOF_X * TH27, B_D1, -TH27),
          _cut_bot(A_D1 + ROOF_X * TH27, B_D1, -TH27)]
    bands.append(("_f1e1", -17.55, -14.0, [(-17.55, xr)], OUT_EDGE_STOP, e1))
    e2 = [_cut_top(A_D2 + ROOF_X * TH27, B_D2, -TH27),
          _cut_bot(A_D2 + ROOF_X * TH27, B_D2, -TH27)]
    bands.append(("_f1e2", -14.0, -10.20, [(-14.0, xr)],
                  [(-14.0, xe1), (-10.20, xe1)], e2))
    # 平台板（外边界 min(3.95, 外廓)）
    p1 = [_cut_top(A_D1 - LEDGE_DZ, B_D1, 0.0), _cut_bot(A_D1 - LEDGE_DZ, B_D1, 0.0)]
    bands.append(("_f1p1", Y_LEDGE_CROSS, -14.0, [(Y_LEDGE_CROSS, X_LEDGE_START), (-14.0, X_LEDGE_START)],
                  [(Y_LEDGE_CROSS, X_LEDGE_START), (-17.10, 3.80), (Y_PLAT_CROSS, LEDGE_X), (-14.0, LEDGE_X)], p1))
    p2 = [_cut_top(A_D2 - LEDGE_DZ, B_D2, 0.0), _cut_bot(A_D2 - LEDGE_DZ, B_D2, 0.0)]
    bands.append(("_f1p2", -14.0, -10.20, [(-14.0, X_LEDGE_START), (-10.20, X_LEDGE_START)],
                  [(-14.0, LEDGE_X), (-10.20, LEDGE_X)], p2))
    # 外坡板（内 3.95，外保角折线）
    s1 = [_cut_top(A_D1 - LEDGE_DZ + LEDGE_X * TH20, B_D1, -TH20),
          _cut_bot(A_D1 - LEDGE_DZ + LEDGE_X * TH20, B_D1, -TH20)]
    bands.append(("_f1s1", Y_PLAT_CROSS, -14.0, [(Y_PLAT_CROSS, LEDGE_X), (-14.0, LEDGE_X)],
                  OUT_FWD1, s1))
    s2 = [_cut_top(A_D2 - LEDGE_DZ + LEDGE_X * TH20, B_D2, -TH20),
          _cut_bot(A_D2 - LEDGE_DZ + LEDGE_X * TH20, B_D2, -TH20)]
    bands.append(("_f1s2", -14.0, -10.20, [(-14.0, LEDGE_X), (-10.20, LEDGE_X)],
                  [(-14.0, 4.5769), (-10.20, 5.15)], s2))
    return bands


def build_deck_fwd_01(col):
    parts = []
    for (nm, y0, y1, xin, xout, cuts) in _fwd01_bands():
        parts.append(_slab(nm, col, _poly_plan(y0, y1, xin, xout), 3.90, 5.60, cuts))
    ob = _join_objects(parts, "FWD_deck_fwd_01")
    return _weighted_bevel(ob, seam_ys=(-10.20,))


def build_deck_fwd_02(col):
    xc = ROOF_X - GX_EDGE * 0.5
    xe0 = EDGE_X + GX_EDGE * 0.5
    xe1 = EDGE_X - GX_EDGE * 0.5
    cut15 = _hplane((0.0, -6.20, 5.28),
                    (0.0, math.cos(math.radians(15.0)), math.sin(math.radians(15.0))))
    parts = []
    parts.append(_slab("_f2c", col, _rect_plan(-10.20, -6.20, 2.68, xc), 4.60, 5.60,
                       [_cut_top(A_F2, B_F2), _cut_bot(A_F2, B_F2), cut15]))
    parts.append(_slab("_f2e", col, _rect_plan(-10.20, -6.20, ROOF_X + GX_EDGE * 0.5, xe1), 4.60, 5.60,
                       [_cut_top(A_F2 + ROOF_X * TH27, B_F2, -TH27),
                        _cut_bot(A_F2 + ROOF_X * TH27, B_F2, -TH27), cut15]))
    parts.append(_slab("_f2p", col, _rect_plan(-10.20, -6.20, X_LEDGE_START, LEDGE_X), 4.60, 5.60,
                       [_cut_top(A_F2 - LEDGE_DZ, B_F2, 0.0),
                        _cut_bot(A_F2 - LEDGE_DZ, B_F2, 0.0), cut15]))
    parts.append(_slab("_f2s", col, _poly_plan(-10.20, -6.20, [(-10.20, LEDGE_X)], OUT_FWD2),
                       4.10, 5.60,
                       [_cut_top(A_F2 - LEDGE_DZ + LEDGE_X * TH20, B_F2, -TH20),
                        _cut_bot(A_F2 - LEDGE_DZ + LEDGE_X * TH20, B_F2, -TH20), cut15]))
    ob = _join_objects(parts, "FWD_deck_fwd_02")
    return _weighted_bevel(ob, seam_ys=(-10.20,), flat_ys=(-6.20,))


def build_deck_aft_01(col):
    parts = []
    half = GY_AFT * 0.5
    yA1 = -1.02 - half
    yB0, yB1 = -1.02 + half, 1.46 - half
    yC0, yC1 = 1.46 + half, 4.50
    # 块 A：平顶带 + 外坡带（外廓 5.82..6.40..5.57）
    xin_a = [(-6.20, 2.68), (-4.69, 2.68), (-4.69, 2.33), (yA1, 2.33)]
    parts.append(_slab("_a1a_t", col,
                       _poly_plan(-6.20, yA1, xin_a,
                                  [(-6.20, SLOPE_X0), (yA1, SLOPE_X0)]),
                       4.30, 5.10, [_cut_top(A_A1, B_A1), _cut_bot(A_A1, B_A1)]))
    parts.append(_slab("_a1a_s", col,
                       _poly_plan(-6.20, yA1,
                                  [(-6.20, SLOPE_X0), (yA1, SLOPE_X0)], OUT_AFT1),
                       3.90, 5.10,
                       [_cut_top(A_A1 + SLOPE_X0 * TH20, B_A1, -TH20),
                        _cut_bot(A_A1 + SLOPE_X0 * TH20, B_A1, -TH20)]))
    # 块 B：平顶带（外廓 5.57..4.80，无外坡）
    xin_b = [(yB0, 2.33), (0.83, 2.33), (0.83, 2.28), (yB1, 2.28)]
    parts.append(_slab("_a1b", col, _poly_plan(yB0, yB1, xin_b, OUT_AFT1),
                       4.30, 5.10, [_cut_top(A_A1, B_A1), _cut_bot(A_A1, B_A1)]))
    # 块 C：平顶带（外廓 4.80..4.74）
    xin_c = [(yC0, 2.28), (yC1, 2.28)]
    parts.append(_slab("_a1c", col, _poly_plan(yC0, yC1, xin_c, OUT_AFT1),
                       4.30, 5.10, [_cut_top(A_A1, B_A1), _cut_bot(A_A1, B_A1)]))
    ob = _join_objects(parts, "FWD_deck_aft_01")
    return _weighted_bevel(ob, seam_ys=(-1.02, 1.46))


def build_deck_aft_02(col):
    poly = _poly_plan(4.50, 7.90, [(4.50, 2.28), (7.90, 2.28)], OUT_AFT2)
    ob = _slab("FWD_deck_aft_02", col, poly, 3.90, 5.10,
               [_cut_top(A_A2, B_A2), _cut_bot(A_A2, B_A2)])
    return _weighted_bevel(ob)


# ---- 侧颊：外折脊下方内倾 11° 落唇口 3.25
CHEEK_YS = [-17.20, -17.15, -16.30, -16.25, -13.78, -13.62, -13.48, -13.32, -10.20, -6.20]
CHEEK_LIP_HI = 3.95


def _cheek_lip(y):
    # lip: -17.20..-16.40 raised to 3.95 to clear ROD_A / clamp A
    if y <= -17.20:
        return CHEEK_LIP
    if y < -17.15:
        return CHEEK_LIP + (CHEEK_LIP_HI - CHEEK_LIP) * (y + 17.20) / 0.05
    if y <= -16.30:
        return CHEEK_LIP_HI
    if y < -16.25:
        return CHEEK_LIP_HI + (CHEEK_LIP - CHEEK_LIP_HI) * (-16.30 - y) / 0.05
    return CHEEK_LIP


def _cheek_ridge_z(y):
    if y <= Y_SPD_F:
        xo = _pw(OUT_FWD1, y)
        zr = _z_fwd01(y)
        if xo <= EDGE_X:
            return zr - (xo - ROOF_X) * TH27
        return zr - LEDGE_DZ - max(0.0, xo - LEDGE_X) * TH20
    xo = _pw(OUT_FWD2, y)
    return _z_fwd02(y) - LEDGE_DZ - max(0.0, xo - LEDGE_X) * TH20


def _cheek_xo(y):
    # 卡箍 C (Y -13.62..-13.48) 让位：局部内收 0.10 m
    xo = _pw(OUT_FWD1, y) if y <= Y_SPD_F else _pw(OUT_FWD2, y)
    if -13.78 < y < -13.32:
        d = min(y + 13.78, -13.32 - y)
        xo -= 0.10 * min(1.0, d / 0.10)
    return xo


def _cheek_sec(y):
    xo = _cheek_xo(y)
    z_top = _cheek_ridge_z(y) - DECK_T + 0.020
    lip = _cheek_lip(y)
    xin = xo - (z_top - lip) * TH11
    c11 = math.cos(math.radians(11.0))
    s11 = math.sin(math.radians(11.0))
    A = (xo, z_top)
    B = (xo - c11 * CHEEK_T, z_top - s11 * CHEEK_T)
    C = (xin - c11 * CHEEK_T, lip - s11 * CHEEK_T)
    D = (xin, lip)
    return [A, B, C, D]


def build_cheek(col):
    secs = [{"y": y, "pts": _cheek_sec(y), "bk": set()} for y in CHEEK_YS]
    sb = kit.SB()
    _loft_y(sb, secs)
    ob = kit.finish("FWD_cheek_01", sb, col, bevel=0.0, seal=False)
    return _weighted_bevel(ob, seam_ys=(-6.20,))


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


def build_shell_details(col):
    """v7a 表层细节：1 铰链检修盖 + 1 传感盒 + 2 齐平快拆盖 + 2 组短排气狭缝 + 1 长条维护盖。"""
    sb = kit.SB()

    def aft1_m4(x, y):
        return _slope_top_m4(x, y, _z_aft01(y), B_A1)

    def aft2_m4(x, y):
        return _slope_top_m4(x, y, _z_aft02(y), B_A2)

    # 1 铰链检修盖（fwd01 冠部 D2，避开 X=2.90 纵向缝与 D1/D2 折脊）
    m = _slope_top_m4(1.080, -12.550, _z_fwd01(-12.550), B_D2)
    _lprism_z(sb, m, kit.chamfer_rect(-0.860, 0.860, -0.470, 0.470, 0.085), -0.020, 0.006, GU)
    _lprism_z(sb, m, kit.chamfer_rect(-0.830, 0.830, -0.440, -0.360, 0.045), 0.006, 0.034, OR)
    _lprism_z(sb, m, kit.chamfer_rect(-0.830, 0.830, -0.320, 0.440, 0.085), 0.006, 0.034, OR)
    kit.lbox(sb, -0.812, 0.812, -0.360, -0.320, 0.006, 0.012, BK, m)
    for xc in (-0.610, 0.0, 0.610):
        kit.lbox(sb, xc - 0.055, xc + 0.055, -0.425, -0.255, 0.034, 0.058, LG, m)
    for (xc, vv) in ((-0.740, 0.380), (0.740, 0.380), (-0.740, -0.380), (0.740, -0.380)):
        kit.hex_frustum(sb, m @ Matrix.Translation((xc, vv, 0.034)), 0.042, -0.002, 0.012, 0.004, LG)

    # 2 齐平多边形传感盒（fwd01 冠部 D1）
    m5 = _slope_top_m4(1.720, -16.100, _z_fwd01(-16.100), B_D1)
    _lprism_z(sb, m5, kit.chamfer_rect(-0.170, 0.170, -0.120, 0.120, 0.060), -0.008, 0.004, GU)
    _ring_prism_z(sb, m5, kit.chamfer_rect(-0.200, 0.200, -0.145, 0.145, 0.070),
                  kit.chamfer_rect(-0.155, 0.155, -0.105, 0.105, 0.050), 0.004, 0.013, LG)
    _lprism_z(sb, m5, kit.chamfer_rect(-0.090, 0.090, -0.060, 0.060, 0.030), 0.004, 0.014, BK)

    # 3 齐平快拆盖 x2（aft01 平顶内段，避开折脊与块缝）
    _flush_hatch(sb, aft1_m4(3.550, -3.600), 0.360, 0.240, ((-0.200, -0.140), (0.200, 0.140)))
    _flush_hatch(sb, aft1_m4(4.250, 1.900), 0.340, 0.220, ((0.000, -0.120),))

    # 4 短排气狭缝 x2（aft01 内段平顶，缝 11 mm）
    _vent_group(sb, aft1_m4(2.980, -2.200), 0.220, 0.180)
    _vent_group(sb, aft1_m4(2.980, 1.000), 0.220, 0.180)

    # 5 齐平长条维护盖（aft02 中段）
    _long_hatch(sb, aft2_m4(3.560, 6.050), 0.360, 1.150)

    return kit.finish("FWD_shell_details_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 9. 腰舱桁架
def build_waist_truss(col):
    """暴露腰舱 X=4.35 外壁：2 道主桁梁 + 3 组 45° 斜撑 + 纵向冷却主管（竖肋并入芯壁，无冗余实心块）。"""
    xw = 4.35
    z0, z1 = L25["waist_z"]
    sb = kit.SB()
    y_a, y_b = RIB_YS[0] - 0.30, RIB_YS[-1] + 0.30

    for zc in (-1.25, 2.15):
        kit.box(sb, xw - 0.020, 4.700, y_a, y_b, zc - 0.080, zc + 0.080, GU)

    def strut(ya, za, zb):
        yb = ya + (zb - za)
        dy, dz = yb - ya, zb - za
        ln = math.hypot(dy, dz)
        py, pz = -dz / ln, dy / ln
        h = 0.045
        pts = [(ya + py * h, za + pz * h), (yb + py * h, zb + pz * h),
               (yb - py * h, zb - pz * h), (ya - py * h, za - pz * h)]
        kit.prism_x(sb, pts, 4.580, 4.700, GU)

    strut(RIB_YS[0], -1.25, 0.20)
    strut(RIB_YS[1], 2.15, 0.70)
    strut(RIB_YS[2], 2.15, 0.70)

    # 冷却主管只留在露空带（POD_a1a 后端 Y=-9.86 之后）
    kit.cyl_y(sb, 4.48, 0.40, -9.70, -4.95, 0.14, 24, GU)
    for yf in (-8.90, -6.60):
        kit.cyl_y(sb, 4.48, 0.40, yf - 0.035, yf + 0.035, 0.178, 24, LG)
    kit.box(sb, xw - 0.020, 4.64, -9.84, -9.62, 0.20, 0.60, GU)
    kit.box(sb, xw - 0.020, 4.64, -5.06, -4.84, 0.20, 0.60, GU)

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

    # 原舰首顶甲 5 道狭缝已由 FWD_deck_fwd_01 覆盖，R2 起不再重复

    return kit.finish("FWD_bow_hardware_01", sb, col, bevel=0.0, seal=False)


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
    for yc in RIB_YS:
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


def _islands(ob, dg):
    """逐连通壳统计闭合体积（世界坐标）与 AABB。"""
    obe = ob.evaluated_get(dg)
    me = obe.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    mw = obe.matrix_world
    seen = set()
    out = []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack = [f0]
        seen.add(f0.index)
        faces = []
        while stack:
            f = stack.pop()
            faces.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        vol = 0.0
        lo = [1e9, 1e9, 1e9]
        hi = [-1e9, -1e9, -1e9]
        for f in faces:
            vs = [mw @ v.co for v in f.verts]
            for p in vs:
                for i in range(3):
                    lo[i] = min(lo[i], p[i])
                    hi[i] = max(hi[i], p[i])
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        out.append({"vol": abs(vol), "bb": [lo, hi]})
    bm.free()
    obe.to_mesh_clear()
    return out


def _core_probe(dg):
    """R4 硬指标：逐网格体积 / 生根面 / 百叶 / 27° 补板。"""
    res = {}
    vols = []
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        for it in _islands(ob, dg):
            vols.append((ob.name, it["vol"], it["bb"]))
    big = [r for r in vols if r[1] > 8.0]
    res["n_islands_over_8"] = len(big)
    res["max_island_vol"] = round(max(v for _, v, _ in vols), 3) if vols else None
    res["top5_vol"] = sorted([[n, round(v, 3)] for n, v, _ in vols], key=lambda r: -r[1])[:5]
    res["over_8"] = [[n, round(v, 3), [[round(q, 3) for q in bb[0]], [round(q, 3) for q in bb[1]]]]
                     for n, v, bb in big]
    if "FWD_core_wall_01" in bpy.data.objects:
        wall = bpy.data.objects["FWD_core_wall_01"]
        h5 = _ray(wall, (8.0, 5.0, 1.0), (-1.0, 0.0, 0.0))
        h12 = _ray(wall, (8.0, -12.0, 1.0), (-1.0, 0.0, 0.0))
        res["wall_x_y5"] = None if h5 is None else round(h5[0].x, 4)
        res["wall_x_y12"] = None if h12 is None else round(h12[0].x, 4)
    if "FWD_chin_front_01" in bpy.data.objects:
        chin = bpy.data.objects["FWD_chin_front_01"]
        c1 = _ray(chin, (1.00, -25.0, 0.20), (0.0, 1.0, 0.0))
        c2 = _ray(chin, (1.90, -25.0, 0.60), (0.0, 1.0, 0.0))
        c3 = _ray(chin, (1.00, -25.0, -2.00), (0.0, 1.0, 0.0))
        c4 = _ray(chin, (1.00, -25.0, -2.20), (0.0, 1.0, 0.0))      # 围裙前脸
        c5 = _ray(chin, (1.20, -25.0, -1.30), (0.0, 1.0, 0.0))      # 设备舱背板
        c6 = _ray(chin, (0.50, -25.0, -1.30), (0.0, 1.0, 0.0))      # 检修门面
        c7 = _ray(chin, (1.90, -25.0, -1.30), (0.0, 1.0, 0.0))      # 竖护肋前面
        res["chin_y_x1"] = None if c1 is None else round(c1[0].y, 4)
        res["chin_y_x1_9"] = None if c2 is None else round(c2[0].y, 4)
        res["chin_y_x1_z-2"] = None if c3 is None else round(c3[0].y, 4)
        res["chin_skirt_y"] = None if c4 is None else round(c4[0].y, 4)
        res["chin_cavity_back_y"] = None if c5 is None else round(c5[0].y, 4)
        res["chin_door_y"] = None if c6 is None else round(c6[0].y, 4)
        res["chin_rib_y"] = None if c7 is None else round(c7[0].y, 4)
    if "FWD_aux_pod_01" in bpy.data.objects:
        pod = bpy.data.objects["FWD_aux_pod_01"]
        pf = _ray(pod, (3.00, -20.0, -1.20), (0.0, 1.0, 0.0))
        pi = _ray(pod, (2.00, -16.0, -0.60), (1.0, 0.0, 0.0))
        res["pod_front_y"] = None if pf is None else round(pf[0].y, 4)
        res["pod_inboard_x"] = None if pi is None else round(pi[0].x, 4)
        hits = []
        for zc in LOUVER_Z0:
            h = _ray(pod, (3.75, -20.0, zc + 0.075), (0.0, 1.0, 0.0))
            hits.append(None if h is None else round(h[0].y, 3))
        res["louver_ys"] = hits
        res["louver_n"] = sum(1 for y in hits if y is not None and -18.06 < y < -17.96)
    # POD_a1a 生根面在 X=4.32 的实体覆盖（POD 内面 4.30 埋入 50 mm）
    if "FWD_core_wall_01" in bpy.data.objects:
        wall = bpy.data.objects["FWD_core_wall_01"]
        floor = bpy.data.objects.get("FWD_core_floor_01")
        dirs6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))

        def _solid(ob, p):
            return ob is not None and all(_ray(ob, p, d) is not None for d in dirs6)

        miss = []
        for yi in range(16):
            yy = -15.85 + 0.40 * yi
            for zi in range(18):
                zz = -2.70 + 0.30 * zi
                p = (4.32, yy, zz)
                if not (_solid(wall, p) or _solid(floor, p)):
                    miss.append([round(yy, 2), round(zz, 2)])
        res["pod_seat_samples"] = 16 * 19
        res["pod_seat_miss"] = len(miss)
        res["pod_seat_miss_first"] = miss[:8]
    if "FWD_chin_front_01" in bpy.data.objects:
        chin = bpy.data.objects["FWD_chin_front_01"]
        seat = []
        for (xx, yy, zz) in ((0.50, -17.46, 0.50), (1.50, -17.46, 0.50),
                             (0.50, -17.46, 0.90), (1.50, -17.46, 0.90)):
            if not all(_ray(chin, (xx, yy, zz), d) is not None for d in
                       ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                seat.append([xx, yy, zz])
        res["sensor_seat_miss"] = seat
    if "FWD_deck_fwd_01" in bpy.data.objects:
        deck = bpy.data.objects["FWD_deck_fwd_01"]
        dz = {}
        for x in (2.95, 3.20, 3.45, 3.55):
            h = _ray(deck, (x, -12.0, 9.0), (0.0, 0.0, -1.0))
            dz[str(x)] = None if h is None else round(h[0].z, 4)
        res["deck_edge_top_z"] = dz
    return res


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

    # D040 R2 外廓 / 台阶 / 后端实测（保角顶点最近点距离）
    outer_dev = []
    decks = [bpy.data.objects[n] for n in ("FWD_deck_fwd_01", "FWD_deck_fwd_02",
                                           "FWD_deck_aft_01", "FWD_deck_aft_02")
             if n in bpy.data.objects]
    pts = []
    for o in decks:
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        for v in me.vertices:
            pts.append((v.co.y, v.co.x))
        oe.to_mesh_clear()
    for (yp, xp) in S7["plan_outer_yx"]:
        d = min(math.hypot(y - yp, x - xp) for (y, x) in pts) if pts else None
        outer_dev.append([yp, xp, None if d is None else round(d, 4)])
    zf = z_surface("FWD_deck_fwd_02", 2.75, -6.220, top=True)
    za = z_surface("FWD_deck_aft_01", 2.75, -6.180, top=True)
    rear_y = max(boxes[nm][1][1] for nm in ("FWD_deck_fwd_01", "FWD_deck_fwd_02",
                                            "FWD_deck_aft_01", "FWD_deck_aft_02") if nm in boxes)
    devs = [abs(d[2]) for d in outer_dev if d[2] is not None]
    gaps = {
        "step_z_fwd": zf,
        "step_z_aft": za,
        "step_dz": None if (zf is None or za is None) else round(zf - za, 4),
        "step_dz_ok": None if (zf is None or za is None) else (abs((zf - za) - 0.47) <= 0.03),
        "rear_y": round(rear_y, 4),
        "outer_dev": outer_dev,
        "outer_dev_max": round(max(devs), 4) if devs else None,
        "outer_dev_ok": bool(devs) and max(devs) <= 0.10,
    }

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
        "shell_checks": gaps,
        "core_v7b": _core_probe(dg),
        "boxes": boxes,
    })
    print("DSH_FWD_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- 入口
def build(ctx):
    col = ctx["collection"]
    BOLTS.clear()
    made = [
        build_core_wall(col),
        build_core_deck(col),
        build_core_floor(col),
        build_ring_frames(col),
        build_chin_front(col),
        build_aux_pod(col),
        build_bow_wedge(col),
        build_deck_fwd_01(col),
        build_deck_fwd_02(col),
        build_deck_aft_01(col),
        build_deck_aft_02(col),
        build_cheek(col),
        build_shell_details(col),
        build_waist_truss(col),
        build_bow_hardware(col),
    ]
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
