# -*- coding: utf-8 -*-
"""B1 SPD_keel —— 中轴脊柱主龙骨 v3（v1/v2 冻结 + L3 重工细节层）

对象清单（v1 主壳 11 件 + v2 L2.5 结构 5 件 + v3 L3 细节 4 件）：
  1 SPD_core_01          内部通长承力龙骨芯（垫主缝，防透空）
  2 SPD_cradle_01        前部圆环舱座平台（45° 前肩 + 圆井）
  3 SPD_cradle_rim_01    圆环舱座独立半圆低矮护圈（顶内外棱 45° 倒棱）
  4 SPD_deck_fwd_01      前脊柱平台（缝 1 缝 2 之间）
  5 SPD_deck_ramp_01     爬坡过渡 + 散热仓前段（恒定截面 + 单斜平面切 D023）
  6 SPD_deck_mid_01      中后高位主脊（缝 3 缝 4 之间）
  7 SPD_ribs_01          中后主脊中央凹槽两道横向浅加强肋
  8 SPD_deck_aft_01      尾管束仓主脊（缝 4 到主脊后壁，45° 后上收口）
  9 SPD_cheek_01         前外扩阶梯侧颊
 10 SPD_cheek_02         后外扩阶梯侧颊
 11 SPD_tail_01          尾部降阶机匣收口块
 --- v2 增量（L2.5 结构深化；v1 十一件外廓一字不动，D018 冻结）---
 12 SPD_seam_baffle_01   4 条主缝内侧深黑隔框挡板（封死正侧视透光）
 13 SPD_rad_fins_01      散热仓黑背衬 + 10 道纵鳍 + 3 道横压条（总高 <= 5.86）
 14 SPD_conduit_01       尾管束仓 3 根主管 + 6 道法兰 + 3 组卡箍座与钢压片
 15 SPD_cradle_detail_01 圆环护圈 4 处承力耳座 + 井底承力阶台环与中央底盘
 16 SPD_deck_hatches_01  前平台 2 块 + 尾降阶 1 块嵌入式检修盖
  --- v3 增量（L3 重工细节；v1/v2 十六件外廓一字不动，D018 冻结）---
 17 SPD_flank_armor_01    侧壁 5 块 45° 切角叠板 + 3 处深黑百叶窗 + 窄亮钢压条
 18 SPD_side_pipes_01     前单管 / 后双管液压管线 + 9 处马鞍卡箍 + 端头接入座与法兰
 19 SPD_top_details_01    主脊检修盖 + 3 组 U 型扶手 + 尾舱接口板与航行红灯
 20 SPD_bolts_01          49 颗六角螺栓（护栏 / 护圈 / 叠板四角；不挂倒角）

规范：
  - 只建 +X 右舷，X=0 对称面封闭成独立流形体；镜像由 tools/build_ship.py 统一完成，本模块无 MIRROR。
  - 全部坐标/尺寸/截面点取自 spec.SPD_KEEL 与 spec.SPD_KEEL_L25；沿 Y 变化一律「恒定截面 + kit.chamfer_plane 平面切」（D023）。
  - 几何原语复用 modules/ship_kit.py（D020–D025 / D032），不重抄基础网格工具。
  - 倒角在全部布尔/平面切之后统一挂，修改器不塌陷（BEVEL + WEIGHTED_NORMAL）。
  - v3 微件倒角取 2 段 / 角限 50°：8 mm 倒角宽度不变，45° 切角边不再二次倒圆，
    在保留 BEVEL + WEIGHTED_NORMAL 的前提下把单侧总面数压进 29k。
"""
import json
import math

import bpy
from mathutils import Matrix, Vector

import spec
from modules import ship_kit as kit

K = spec.SPD_KEEL
L25 = spec.SPD_KEEL_L25
L3 = spec.SPD_KEEL_L3
BT = spec.BEVEL_TIERS
GU, BK, LG, RL = kit.GU, kit.BK, kit.LG, kit.RL

HS = K["seam_w"] * 0.5          # 主缝半宽 15 mm：相邻段各退一步，缝里见深色龙骨芯
CUT_X0 = -0.02                  # 仓位 cutter 越过对称面的余量，保证 X=0 处开口干净
CUT_TOP = 7.20                  # 仓位 cutter 上界（高于最高截面 z_crest 6.76）
D45 = 0.70710678                # 45° 平面法向分量
FRONT_SHOULDER = 0.85           # 圆环座前外角 45° 前肩切距（派单给定，非规格覆盖）
CHEEK_TOP_CH = 0.12             # 侧颊顶外棱 45° 切距

BEVELS = []                     # 收尾统一挂倒角：(ob, width)


# ---------------------------------------------------------------- 公共小工具
def _keep_bevel(ob, w, segments=None, angle_deg=40.0):
    """登记收尾统一挂倒角：所有布尔/平面切完成后再挂，修改器留在最终拓扑上不塌陷。"""
    BEVELS.append((ob, w, segments, angle_deg))
    return ob


def _cut_box(name, col, x0, x1, y0, y1, z0, z1):
    """仓位 cutter 实体：kit.cut 后即删，不进最终资产。"""
    sb = kit.SB()
    kit.box(sb, x0, x1, y0, y1, z0, z1, GU)
    return kit.finish(name, sb, col, bevel=0.0, seal=False)


def _flat_x0(ob):
    """对称面切平：清掉 x<0 的一切并封口，保证 X=0 严格平齐（D023 平面切）。"""
    kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    return ob


# ---------------------------------------------------------------- 1. 内部龙骨芯
def build_core(col):
    # 通长承力龙骨芯 | 垫在 4 条 30 mm 主结构缝下方防透空，顶面严格低于圆井底 5.30 / 散热槽底 5.60 / 
    # 尾管槽底 5.95 | 整体被外壳与凹槽背衬包住，不冒出任何可见面
    y0 = K["core_y0"]
    y_mid = K["y_main_rear"] - 0.20
    y_end = K["y_tail_rear"] - 0.15
    z0, z_fwd, z_aft = K["core_z0"], K["core_z_fwd"], K["core_z_aft"]
    x_core = K["core_x"]
    # 尾段宽度取 sec_tail 顶面平台内缘 1.35 m（规格函数：尾段 X <= 1.35）
    x_tail = min(x for x, z in K["sec_tail_xz"] if abs(z - K["z_tail_top"]) < 1e-6)

    # 全长主芯（侧视 YZ 轮廓沿 X 拉伸）：前段低顶 5.22 -> 缝 2 抬到 5.52 -> 尾段保持 5.52
    sb = kit.SB()
    kit.prism_x(sb, [(y0, z0), (y0, z_fwd), (K["y_seam_2"], z_fwd), (K["y_seam_2"], z_aft),
                     (y_end, z_aft), (y_end, z0)], CUT_X0, x_tail, BK)
    main = kit.finish("_TMP_core_main", sb, col, 0.0, False)

    # 中后段加宽块：x 到 core_x，与主芯相交 5 cm 后布尔并成单一流形体
    sb = kit.SB()
    kit.prism_x(sb, [(y0, z0), (y0, z_fwd), (K["y_seam_2"], z_fwd), (K["y_seam_2"], z_aft),
                     (y_mid, z_aft), (y_mid, z0)], x_tail - 0.05, x_core, BK)
    wide = kit.finish("_TMP_core_wide", sb, col, 0.0, False)

    core = kit.union_objects([main, wide], "SPD_core_01")
    _flat_x0(core)
    return core                # 内部件不挂倒角（不可见，倒角只烧面数）


# ---------------------------------------------------------------- 2. 圆环舱座平台
def build_cradle(col):
    # 圆环舱座平台 | y_front..y_seam_1（圆心 y_ring_c 落在段内），承 B10 的 SPD_ring / SPD_dome | 
    # 前段截面沿 Y 拉伸，前外角 45° 前肩，中央挖圆井（井底 5.30），最后切平对称面
    y0 = K["y_front"]
    y1 = K["y_seam_1"] - HS
    x_out = max(x for x, z in K["sec_fwd_xz"])
    ob = kit.extrude_y("SPD_cradle_01", col, K["sec_fwd_xz"], y0, y1, GU, bevel=0.0, seal=True)
    # 前肩 45°：平面过 (x_out-0.85, y_front)，法向 (+X,-Y)，切出规整斜肩
    kit.chamfer_plane(ob, (x_out - FRONT_SHOULDER, y0, K["z_base"]), (D45, -D45, 0.0))
    # 圆井：半径 ring_r_well、圆心 (0, y_ring_c)，井底 z_cradle_well；cutter 半径 +1.5 mm 避免与护圈内壁共面
    sb = kit.SB()
    kit.cyl_z(sb, 0.0, K["y_ring_c"], K["z_cradle_well"], CUT_TOP,
              K["ring_r_well"] + kit.WELD, int(K["ring_segs"]) * 2, GU)
    cutter = kit.finish("_CUT_cradle_well", sb, col, 0.0, False)
    kit.cut(ob, cutter)
    _flat_x0(ob)
    return _keep_bevel(ob, BT["small"])


def build_cradle_rim(col):
    # 半圆低矮护圈 | 同心 (0, y_ring_c)，套在圆井外缘 2.12..2.48，露出 0.30 m 提示舱口 | 
    # 独立流形对象（不上底座做曲面布尔，避免碎三角）：θ∈[0,π] 扫 24 段，端头落 X=0 封口
    yc = K["y_ring_c"]
    r_out = K["ring_r_out"]
    r_in = K["ring_r_well"]
    z0 = K["z_fwd_deck"] - 0.05        # 嵌入底座 5 cm 零悬空
    z1 = K["z_cradle_rim"]
    c = BT["large"]                     # 顶外棱 / 顶内棱各 45° 倒棱 0.06
    prof = [(r_out, z0), (r_out, z1 - c), (r_out - c, z1), (r_in + c, z1), (r_in, z1 - c), (r_in, z0)]
    segs = int(K["ring_segs"])
    rings = []
    for i in range(segs + 1):
        th = math.pi * i / segs
        st, ct = math.sin(th), math.cos(th)
        rings.append([(r * st, yc + r * ct, z) for r, z in prof])
    sb = kit.SB()
    for a, b in zip(rings, rings[1:]):
        for k in range(len(prof)):
            j = (k + 1) % len(prof)
            sb.quad(a[k], a[j], b[j], b[k], GU)
    sb.tri_cap(rings[0], GU, "yz")      # θ=0 端头（位于 X=0）
    sb.tri_cap(rings[-1], GU, "yz")     # θ=π 端头（位于 X=0）
    ob = kit.finish("SPD_cradle_rim_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["small"])


# ---------------------------------------------------------------- 3. 主脊各段
def build_deck_fwd(col):
    # 前脊柱平台 | 缝 1 与缝 2 之间（两端各退 15 mm 留主缝）| 前段恒定截面沿 Y 拉伸，两端平接
    ob = kit.extrude_y("SPD_deck_fwd_01", col, K["sec_fwd_xz"],
                       K["y_seam_1"] + HS, K["y_seam_2"] - HS, GU, bevel=0.0, seal=True)
    return _keep_bevel(ob, BT["small"])


def build_deck_ramp(col):
    # 爬坡过渡段 + 散热仓前段 | 缝 2 到缝 3，坡顶落在 y_ramp_top | 高位截面拉伸后单斜平面一次切出 16° 斜坡，
    # 再挖散热仓位（x<=1.32 / 槽底 5.60），最后切平对称面
    ob = kit.extrude_y("SPD_deck_ramp_01", col, K["sec_aft_xz"],
                       K["y_seam_2"] + HS, K["y_seam_3"] - HS, GU, bevel=0.0, seal=True)
    p0 = Vector((0.0, K["y_seam_2"], K["z_fwd_top"]))
    p1 = Vector((0.0, K["y_ramp_top"], K["z_crest"]))
    dy, dz = p1.y - p0.y, p1.z - p0.z
    no = Vector((0.0, -dz, dy)).normalized()
    kit.chamfer_plane(ob, tuple(p0), tuple(no))
    bay = K["bay_rad"]
    kit.cut(ob, _cut_box("_CUT_bay_rad", col, CUT_X0, bay["x_half"],
                         bay["y0"], bay["y1"], bay["z_floor"], CUT_TOP))
    _flat_x0(ob)
    return _keep_bevel(ob, BT["small"])


def build_deck_mid(col):
    # 中后高位主脊 | 缝 3 到缝 4 | 高位恒定截面沿 Y 拉伸；4.8 m 长顶面靠 SPD_ribs_01 分格
    ob = kit.extrude_y("SPD_deck_mid_01", col, K["sec_aft_xz"],
                       K["y_seam_3"] + HS, K["y_seam_4"] - HS, GU, bevel=0.0, seal=True)
    return _keep_bevel(ob, BT["small"])


def build_ribs(col):
    # 横向浅加强肋 x2 | 落在中后主脊中央凹槽（X<=1.50、顶面 z_crest_deck），沿缝 3-缝 4 均分 | 
    # 肋底压进壳面 10 mm，与主壳紧贴（不共面），凸起 60 mm 仍低于双护栏 6.76
    y0 = K["y_seam_3"] + HS
    y1 = K["y_seam_4"] - HS
    span = y1 - y0
    z_top = K["z_crest_deck"]
    sb = kit.SB()
    for f in (1.0 / 3.0, 2.0 / 3.0):
        yc = y0 + span * f
        kit.box(sb, 0.0, 1.50, yc - 0.07, yc + 0.07, z_top - 0.01, z_top + 0.06, GU)
    ob = kit.finish("SPD_ribs_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"])


def build_deck_aft(col):
    # 尾管束仓主脊 | 缝 4 之后到主脊后壁 y_main_rear | 高位截面拉伸，中央挖尾管束仓（槽底 5.95），
    # 后端顶棱一刀 45° 后上切角（切点 y_main_rear-0.24），最后切平对称面
    ob = kit.extrude_y("SPD_deck_aft_01", col, K["sec_aft_xz"],
                       K["y_seam_4"] + HS, K["y_main_rear"], GU, bevel=0.0, seal=True)
    bay = K["bay_conduit"]
    kit.cut(ob, _cut_box("_CUT_bay_conduit", col, CUT_X0, bay["x_half"],
                         bay["y0"], bay["y1"], bay["z_floor"], CUT_TOP))
    kit.chamfer_plane(ob, (0.0, K["y_main_rear"] - 0.24, K["z_crest"]), (0.0, D45, D45))
    _flat_x0(ob)
    return _keep_bevel(ob, BT["small"])


# ---------------------------------------------------------------- 4. 侧颊 / 尾部
def build_cheek(name, col, d):
    # 外扩阶梯侧颊 | 俯视实测外肩 X=3.45，x0=3.04 搭进主脊侧壁 0.06 防悬空缝 | 
    # 方块落位后前后外立棱 + 顶外棱各切 45°，与主脊侧壁形成阶梯
    sb = kit.SB()
    kit.box(sb, d["x0"], d["x1"], d["y0"], d["y1"], d["z0"], d["z1"], GU)
    ob = kit.finish(name, sb, col, 0.0, False)
    # 前后外立棱 45° 切距：钳制到侧颊宽度 70%，保底留 >= 0.12 m 侧边实体（主控口径）。
    # 不钳制时 ch=0.38 / 0.45 会越过 x0（0.41 m 宽）并与顶棱 45° 切面交出三面尖点，BEVEL 出退化碎面
    ch = min(d["ch"], (d["x1"] - d["x0"]) * 0.70)
    zc = 0.5 * (d["z0"] + d["z1"])
    kit.chamfer_plane(ob, (d["x1"] - ch, d["y0"], zc), (D45, -D45, 0.0))      # 前外立棱
    kit.chamfer_plane(ob, (d["x1"] - ch, d["y1"], zc), (D45, D45, 0.0))       # 后外立棱
    kit.chamfer_plane(ob, (d["x1"], 0.5 * (d["y0"] + d["y1"]), d["z1"] - CHEEK_TOP_CH),
                      (D45, 0.0, D45))                                        # 顶外棱
    return _keep_bevel(ob, BT["small"])


def build_tail(col):
    # 尾部降阶机匣收口 | 前端搭进主脊后壁 50 mm，末端 y_tail_rear（在喷口面之前）| 
    # 尾部恒定截面沿 Y 拉伸，后上棱 0.35 与后立棱 0.25 各切 45° 收口
    ob = kit.extrude_y("SPD_tail_01", col, K["sec_tail_xz"],
                       K["y_main_rear"] - 0.05, K["y_tail_rear"], GU, bevel=0.0, seal=True)
    kit.chamfer_plane(ob, (0.0, K["y_tail_rear"] - 0.35, K["z_tail_top"]), (0.0, D45, D45))
    x_out = max(x for x, z in K["sec_tail_xz"])
    kit.chamfer_plane(ob, (x_out - 0.25, K["y_tail_rear"], 0.5 * (K["z_skirt"] + K["z_tail_top"])),
                      (D45, D45, 0.0))
    return _keep_bevel(ob, BT["small"])



# ---------------------------------------------------------------- 5. v2 L2.5 结构深化
def build_seam_baffles(col):
    # 主缝封光隔框 | 4 条主缝：缝 1/2 用前段内缩截面、缝 3/4 用中后段内缩截面，沿 Y 跨缝 ±40 mm | 
    # 嵌死在相邻两段壳体内部（比外壳内缩 60 mm），正侧视只从 30 mm 缝口看见一条深黑背板
    hy = L25["baffle_half_y"]
    sb = kit.SB()
    for y_seam, sec in ((K["y_seam_1"], L25["baffle_fwd_xz"]),
                        (K["y_seam_2"], L25["baffle_fwd_xz"]),
                        (K["y_seam_3"], L25["baffle_aft_xz"]),
                        (K["y_seam_4"], L25["baffle_aft_xz"])):
        kit.prism_y(sb, sec, y_seam - hy, y_seam + hy, BK)
    return kit.finish("SPD_seam_baffle_01", sb, col, 0.0, False)


def build_rad_fins(col):
    # 散热仓鳍片阵列与压紧框 | bay_rad 槽内（X<=1.30），总高 5.86 严格低于斜坡前缘 5.90 | 
    # 黑背衬 + 10 道纵鳍 + 3 道横压条同 SB 三层装配：互不布尔、互不共面，鳍与压条一起压住背衬
    bay = K["bay_rad"]
    x_lim = bay["x_half"] - 0.02
    sb = kit.SB()
    kit.box(sb, 0.0, x_lim, bay["y0"] + 0.03, bay["y1"] - 0.03,
            L25["rad_liner_z"][0], L25["rad_liner_z"][1], BK)
    fz0, fz1 = L25["rad_fin_z"]
    fy0, fy1 = bay["y0"] + 0.14, bay["y1"] - 0.14
    w = L25["rad_fin_w"]
    for i in range(int(L25["rad_fin_count"])):
        xc = L25["rad_fin_x0"] + i * L25["rad_fin_pitch"]
        kit.box(sb, xc - w * 0.5, xc + w * 0.5, fy0, fy1, fz0, fz1, GU)
    bz0, bz1 = L25["rad_bar_z"]
    bw = L25["rad_bar_w"]
    ymid = 0.5 * (bay["y0"] + bay["y1"])
    for yc in (bay["y0"] + 0.10, ymid, bay["y1"] - 0.10):
        kit.box(sb, 0.0, x_lim, yc - bw * 0.5, yc + bw * 0.5, bz0, bz1, LG)
    ob = kit.finish("SPD_rad_fins_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"])


def build_conduit(col):
    # 尾管束 | bay_conduit 槽内（X<=1.24）：3 根纵向高压主管 + 6 道法兰 + 3 组横向卡箍座 | 
    # 管子两端由法兰压紧、中部被 3 组卡箍座穿过夹住，卡箍顶面亮钢压片锁死（不进槽壁）
    bay = K["bay_conduit"]
    x_lim = bay["x_half"] - 0.01
    y0, y1 = bay["y0"] + 0.02, bay["y1"] - 0.02
    sb = kit.SB()
    kit.box(sb, 0.0, x_lim, y0, y1, L25["conduit_liner_z"][0], L25["conduit_liner_z"][1], BK)
    mats = {"GU": GU, "LG": LG}
    dl = L25["conduit_flange_len"]
    dr = L25["conduit_flange_dr"]
    for (xc, zc, r, mk) in L25["conduit_pipes"]:
        kit.cyl_y(sb, xc, zc, y0, y1, r, 16, mats[mk])
        # 法兰内端让开 1.5 mm，避免与管口端面共面
        kit.cyl_y(sb, xc, zc, y0 + kit.WELD, y0 + dl, r + dr, 16, LG)
        kit.cyl_y(sb, xc, zc, y1 - dl, y1 - kit.WELD, r + dr, 16, LG)
    cz0, cz1 = L25["conduit_clamp_z"]
    cw = L25["conduit_clamp_w"]
    for f in L25["conduit_clamp_fracs"]:
        yc = bay["y0"] + (bay["y1"] - bay["y0"]) * f
        kit.box(sb, 0.0, x_lim, yc - cw * 0.5, yc + cw * 0.5, cz0, cz1, GU)
        kit.box(sb, 0.0, x_lim, yc - cw * 0.25, yc + cw * 0.25, cz1 - kit.WELD, cz1 + 0.03, LG)
    ob = kit.finish("SPD_conduit_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"])


def _polar_m4(deg, yc):
    """绕 (0, yc) 的极坐标局部系：局部 X=径向、Y=切向、Z=向上（右手系）。"""
    th = math.radians(deg)
    u = Vector((math.sin(th), math.cos(th), 0.0))
    v = Vector((-math.cos(th), math.sin(th), 0.0))
    m = Matrix((u, v, Vector((0.0, 0.0, 1.0)))).transposed().to_4x4()
    m.translation = Vector((0.0, yc, 0.0))
    return m


def build_cradle_detail(col):
    # 护圈承力耳座 + 井底阶台 | 耳座沿护圈外缘 r 2.42..2.60（<= 2.62 平台顶缘，零悬挑）+X 半周 4 处均布；
    # 井底 1.25..1.85 承力环台托住中央底盘 | 耳座骑在护圈外壁上、阶台与底盘嵌进井底 10~20 mm
    yc = K["y_ring_c"]
    sb = kit.SB()
    r0, r1 = L25["cradle_lug_r"]
    z0, z1 = L25["cradle_lug_z"]
    w = L25["cradle_lug_w"]
    plate_t = 0.03
    for deg in L25["cradle_lug_degs"]:
        m4 = _polar_m4(deg, yc)
        kit.lbox(sb, r0, r1, -w * 0.5, w * 0.5, z0, z1, GU, m4)
        # 亮钢锁片：径向 / 切向各内收 30 mm，底面下沉 1.5 mm 防共面
        kit.lbox(sb, r0 + 0.03, r1 - 0.03, -w * 0.5 + 0.03, w * 0.5 - 0.03,
                 z1 - kit.WELD, z1 + plate_t, LG, m4)
    # 井底承力阶台环：θ∈[0,π] 24 段，两端落 X=0 封口，顶外棱 45° 倒棱 0.04
    ri, ro = L25["well_ring_r"]
    wz0, wz1 = L25["well_ring_z"]
    c = 0.04
    prof = [(ri, wz0), (ro, wz0), (ro, wz1 - c), (ro - c, wz1), (ri, wz1)]
    segs = int(K["ring_segs"])
    rings = []
    for i in range(segs + 1):
        th = math.pi * i / segs
        st, ct = math.sin(th), math.cos(th)
        rings.append([(r * st, yc + r * ct, z) for r, z in prof])
    for a, b in zip(rings, rings[1:]):
        for k in range(len(prof)):
            j = (k + 1) % len(prof)
            sb.quad(a[k], a[j], b[j], b[k], GU)
    sb.tri_cap(rings[0], GU, "yz")
    sb.tri_cap(rings[-1], GU, "yz")
    # 中央深黑底盘：半圆盘半径 = 阶台内径，X=0 弦边封闭
    dz0, dz1 = L25["well_disc_z"]
    poly = [(ri * math.sin(math.pi * i / 24.0), yc + ri * math.cos(math.pi * i / 24.0))
            for i in range(25)]
    kit.prism_z(sb, poly, dz0, dz1, BK)
    ob = kit.finish("SPD_cradle_detail_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"])


def build_hatches(col):
    # 嵌入式检修盖 | 前平台中央浅槽（顶面 5.45）2 块 + 尾降阶中央（顶面 5.85）1 块 | 
    # 盖板压进甲板 10 mm、45° 切角收边；亮钢标识压条贴后缘，深黑拉手条贴前缘供勾拉
    sb = kit.SB()
    for h in L25["fwd_hatches"]:
        kit.prism_z(sb, kit.chamfer_rect(h["x0"], h["x1"], h["y0"], h["y1"], h["ch"]),
                    h["z0"], h["z1"], GU)
        ins = (h["x1"] - h["x0"]) * 0.12
        # 亮钢标识压条（靠后缘，厚 15 mm，底面下沉 1.5 mm 防共面）
        kit.box(sb, h["x0"] + ins, h["x1"] - ins, h["y1"] - 0.24, h["y1"] - 0.12,
                h["z1"] - kit.WELD, h["z1"] + 0.015, LG)
        # 深黑拉手条（靠前缘，凸出 10 mm 供手指勾拉）
        kit.box(sb, h["x0"] + ins, h["x1"] - ins, h["y0"] + 0.16, h["y0"] + 0.24,
                h["z1"] - 0.02, h["z1"] + 0.010, BK)
    th = L25["tail_hatch"]
    ch = th["ch"]
    # 右键外两角 45°，左侧 X=0 保持平直封闭
    kit.prism_z(sb, [(th["x0"], th["y0"]), (th["x1"] - ch, th["y0"]), (th["x1"], th["y0"] + ch),
                     (th["x1"], th["y1"] - ch), (th["x1"] - ch, th["y1"]), (th["x0"], th["y1"])],
                th["z0"], th["z1"], GU)
    ymid = 0.5 * (th["y0"] + th["y1"])
    kit.box(sb, 0.0, 0.35, ymid - 0.30, ymid + 0.30, th["z1"] - kit.WELD, th["z1"] + 0.015, LG)
    ob = kit.finish("SPD_deck_hatches_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"])

# ---------------------------------------------------------------- 6. v3 L3 重工细节层
def _m_top(x, y, z):
    """朝 +Z 的螺栓基座矩阵（局部 Z = 世界 +Z）。"""
    m = Matrix.Identity(4)
    m.translation = Vector((x, y, z))
    return m


def _m_side(x, y, z):
    """朝 +X 的螺栓基座矩阵（局部 Z = 世界 +X，局部 X = +Y，局部 Y = +Z）。"""
    return Matrix(((0.0, 0.0, 1.0, x),
                   (1.0, 0.0, 0.0, y),
                   (0.0, 1.0, 0.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def _ring_solid(sb, outer, inner, mat, axis, a0, a1):
    """矩形环实体：outer/inner 为平面内 4 点，axis='z' 时平面为 (x,y)、'y' 时平面为 (x,z)。"""
    def P(q, a):
        if axis == "z":
            return (q[0], q[1], a)
        return (q[0], a, q[1])
    for k in range(4):
        k2 = (k + 1) % 4
        sb.quad(P(outer[k], a0), P(outer[k2], a0), P(inner[k2], a0), P(inner[k], a0), mat)
        sb.quad(P(outer[k], a1), P(inner[k], a1), P(inner[k2], a1), P(outer[k2], a1), mat)
        sb.quad(P(outer[k2], a0), P(outer[k2], a1), P(outer[k], a1), P(outer[k], a0), mat)
        sb.quad(P(inner[k], a0), P(inner[k], a1), P(inner[k2], a1), P(inner[k2], a0), mat)


def _bolt_row(y0, y1, seams, rails_y):
    """沿 Y 按 bolt_pitch 排点；避开主缝 ±0.18 与扶手 ±0.35（D022 keepout）。"""
    pitch = L3["bolt_pitch"]
    n = int(math.floor((y1 - y0) / pitch + 1e-9))
    out = []
    for k in range(n + 1):
        y = y0 + pitch * k
        if any(abs(y - s) < 0.18 for s in seams):
            continue
        if any(abs(y - r) < 0.35 for r in rails_y):
            continue
        out.append(y)
    return out


def build_flank_armor(col):
    # 侧壁次级装甲叠板 + 内凹百叶 | 叠板嵌入侧壁 10 mm、只凸 30/45 mm；
    # 百叶 = 深黑底框 + 4 道下倾钢叶片（叶片后缘埋进底框 2 mm，不与板面共面）；每板两条窄钢压条
    sb = kit.SB()
    for (xw, thick, y0, y1, z0, z1, ch, has_louver) in L3["flank_plates"]:
        xf = xw + thick
        kit.prism_x(sb, kit.chamfer_rect(y0, y1, z0, z1, ch), xw - 0.01, xf, GU)
        yc = 0.5 * (y0 + y1)
        sy0, sy1 = yc - 0.18 * (y1 - y0), yc + 0.18 * (y1 - y0)
        for (tz0, tz1) in ((z0 + 0.031, z0 + 0.055), (z1 - 0.055, z1 - 0.031)):
            # 压条取 20 mm 厚（8 mm 倒角两侧各留 10 mm），避免薄板倒角相撞退化
            kit.box(sb, xf - 0.002, xf + 0.018, sy0, sy1, tz0, tz1, LG)
        if not has_louver:
            continue
        ly0, ly1 = y0 + 0.22 * (y1 - y0), y1 - 0.22 * (y1 - y0)
        lz0, lz1 = z0 + 0.24 * (z1 - z0), z1 - 0.24 * (z1 - z0)
        # 黑底框取 20 mm 厚（8 mm 倒角两侧各留 10 mm），叶片再往外凸出 14 mm
        kit.box(sb, xf - 0.004, xf + 0.016, ly0, ly1, lz0, lz1, BK)
        hh = lz1 - lz0
        t = hh * 0.165
        for i in range(4):
            zb = lz0 + hh * (i + 0.5) / 4.0 - t * 0.5
            kit.prism_y(sb, [(xf + 0.006, zb), (xf + 0.030, zb - 0.008),
                             (xf + 0.030, zb + t - 0.008), (xf + 0.006, zb + t)],
                        ly0 + 0.02, ly1 - 0.02, LG)
    ob = kit.finish("SPD_flank_armor_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


def build_side_pipes(col):
    # 侧颊顶面纵向液压管束 | 前单管 / 后双管，管子两端插进接入座、法兰环压住管口；
    # 9 处马鞍卡箍座按表布置，管子全程有支承，端头收进结构不悬空
    sb = kit.SB()
    blk, fl = 0.12, 0.04
    for d in L3["side_pipes"]:
        y0, y1 = d["y0"], d["y1"]
        zb, xin, xout = d["z_base"], d["x_in"], d["x_out"]
        for (xp, zp, r, mk) in d["pipes"]:
            kit.cyl_y(sb, xp, zp, y0, y1, r, 14, GU if mk == "GU" else LG)
            kit.cyl_y(sb, xp, zp, y0 + blk, y0 + blk + fl, r + 0.015, 14, LG)
            kit.cyl_y(sb, xp, zp, y1 - blk - fl, y1 - blk, r + 0.015, 14, LG)
        for (ya, yb) in ((y0, y0 + blk), (y1 - blk, y1)):
            kit.box(sb, xin, xout, ya, yb, zb - 0.02, zb + 0.13, GU)
        for yc in d["clamps_y"]:
            kit.box(sb, xin, xout, yc - 0.05, yc + 0.05, zb - 0.01, zb + 0.12, LG)
    ob = kit.finish("SPD_side_pipes_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


def build_top_details(col):
    # 主脊检修盖 + 3 组 U 型扶手 + 尾舱后立面接口板/红灯 | 盖板压进甲板 10 mm、外框条凸 12 mm；
    # 扶手支腿穿进护栏顶面 10 mm，横杆轴线落在 lift 高度；尾板嵌入后壁 10 mm，法兰/灯座全部贴实
    sb = kit.SB()
    h = L3["mid_hatch"]
    kit.prism_z(sb, kit.chamfer_rect(h["x0"], h["x1"], h["y0"], h["y1"], h["ch"]),
                h["z0"], h["z1"], GU)
    fi = h["ch"] + 0.030
    fw = 0.045
    _ring_solid(sb,
                ((h["x0"] + fi, h["y0"] + fi), (h["x1"] - fi, h["y0"] + fi),
                 (h["x1"] - fi, h["y1"] - fi), (h["x0"] + fi, h["y1"] - fi)),
                ((h["x0"] + fi + fw, h["y0"] + fi + fw), (h["x1"] - fi - fw, h["y0"] + fi + fw),
                 (h["x1"] - fi - fw, h["y1"] - fi - fw), (h["x0"] + fi + fw, h["y1"] - fi - fw)),
                LG, "z", h["z1"] - 0.010, h["z1"] + 0.010)  # 20 mm 厚：8 mm 倒角两侧各留 10 mm
    hx0 = h["x0"] + 0.30 * (h["x1"] - h["x0"])
    hx1 = h["x1"] - 0.30 * (h["x1"] - h["x0"])
    hy0 = h["y0"] + 0.22 * (h["y1"] - h["y0"])
    # 拉手槽取 20 mm 厚（只露 2 mm 在盖面上，其余埋进盖板），避免 9 mm 薄片倒角退化
    kit.box(sb, hx0, hx1, hy0, hy0 + 0.14, h["z1"] - 0.018, h["z1"] + 0.002, BK)
    for g in L3["grab_rails"]:
        gx, gyc, gs = g["x"], g["yc"], g["span"]
        gz, lift, gr = g["z_base"], g["lift"], g["r"]
        for s in (-0.5, 0.5):
            yy = gyc + s * gs
            kit.cyl_z(sb, gx, yy, gz - 0.01, gz + lift, gr, 12, LG)
            kit.box(sb, gx - 0.055, gx + 0.055, yy - 0.055, yy + 0.055,
                    gz - 0.006, gz + 0.022, GU)
        # 横杆两端包到支腿外缘（span/2 + r），端面与支腿相切：避免与支腿顶点重合导致倒角非流形
        kit.cyl_y(sb, gx, gz + lift, gyc - 0.5 * gs - gr, gyc + 0.5 * gs + gr, gr, 12, LG)
    yt = K["y_tail_rear"]
    tp = L3["tail_panel"]
    yb0 = yt - 0.01
    yb1 = yb0 + tp["depth"]
    kit.box(sb, tp["x0"], tp["x1"], yb0, yb1, tp["z0"], tp["z1"], BK)
    tfi, tfw = 0.060, 0.035
    _ring_solid(sb,
                ((tp["x0"] + tfi, tp["z0"] + tfi), (tp["x1"] - tfi, tp["z0"] + tfi),
                 (tp["x1"] - tfi, tp["z1"] - tfi), (tp["x0"] + tfi, tp["z1"] - tfi)),
                ((tp["x0"] + tfi + tfw, tp["z0"] + tfi + tfw), (tp["x1"] - tfi - tfw, tp["z0"] + tfi + tfw),
                 (tp["x1"] - tfi - tfw, tp["z1"] - tfi - tfw), (tp["x0"] + tfi + tfw, tp["z1"] - tfi - tfw)),
                LG, "y", yb1 - 0.010, yb1 + 0.010)  # 20 mm 厚：8 mm 倒角两侧各留 10 mm
    fxc = 0.5 * (tp["x0"] + tp["x1"])
    fzc = 0.5 * (tp["z0"] + tp["z1"])
    for dx in (-0.23, 0.23):
        kit.cyl_y(sb, fxc + dx, fzc, yb1 - 0.002, yb1 + 0.026, 0.075, 14, LG)
    lp = L3["tail_lamp"]
    kit.cyl_y(sb, lp["x"], lp["z"], yt - 0.006, yt + 0.026, lp["r"], 14, GU)
    # 红灯芯往灯座里多埋 15 mm（轴向 >= 20 mm），避免 9 mm 短圆柱两端倒角相撞
    kit.cyl_y(sb, lp["x"], lp["z"], yt + 0.010, yt + 0.025 + lp["len"] * 0.22,
              lp["r"] - 0.011, 14, RL)
    ob = kit.finish("SPD_top_details_01", sb, col, 0.0, False)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


def build_bolts(col):
    # 全脊柱六角螺栓阵列 | 高位/前段护栏顶面、圆环护圈顶面、5 块叠板四角；
    # 全部 x >= 0.45、避开分缝 ±0.18 与扶手 ±0.35；螺栓不挂 BEVEL（49 颗倒角只会烧面数）
    sb = kit.SB()
    af, rise = L3["bolt_af"], L3["bolt_rise"]
    seams = (K["y_seam_1"], K["y_seam_2"], K["y_seam_3"], K["y_seam_4"])
    rails_y = [g["yc"] for g in L3["grab_rails"]]
    for y in _bolt_row(K["y_seam_3"] + 0.30, K["y_main_rear"] - 0.45, seams, rails_y):
        kit.hex_head(sb, _m_top(2.26, y, 6.758), af, rise, LG)
    for y in _bolt_row(K["y_seam_1"] + 0.30, K["y_seam_2"] - 0.30, seams, ()):
        kit.hex_head(sb, _m_top(2.36, y, 5.648), af, rise, LG)
    n = int(L3["rim_bolts"])
    for i in range(n):
        deg = 12.0 + (168.0 - 12.0) * i / (n - 1)
        m = _polar_m4(deg, K["y_ring_c"]) @ Matrix.Translation((2.30, 0.0, 5.948))
        kit.hex_head(sb, m, af, rise, LG)
    for (xw, thick, y0, y1, z0, z1, ch, _lv) in L3["flank_plates"]:
        iy = ch + 0.10
        iz = min(0.12, 0.25 * (z1 - z0))
        for y in (y0 + iy, y1 - iy):
            for z in (z0 + iz, z1 - iz):
                kit.hex_head(sb, _m_side(xw + thick - 0.002, y, z), af, rise, LG)
    return kit.finish("SPD_bolts_01", sb, col, 0.0, False)


# ---------------------------------------------------------------- 自检
def _report(names):
    """交付前自检：网格缺陷 / 三角面 / 材质槽 / 求值后 X 范围 / 修改器清单。"""
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    xr = []
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        if len(me.vertices):
            xr.append((min(v.co.x for v in me.vertices), max(v.co.x for v in me.vertices)))
        obe.to_mesh_clear()
    boxes = {}
    degen = {}
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        if len(me.vertices):
            vs = [obe.matrix_world @ v.co for v in me.vertices]
            boxes[ob.name] = [[round(min(v[i] for v in vs), 4) for i in range(3)],
                              [round(max(v[i] for v in vs), 4) for i in range(3)]]
        bad = []
        for f in me.polygons:
            if f.area < 1e-6:
                bad.append([[round(c, 4) for c in (obe.matrix_world @ me.vertices[i].co)] for i in f.vertices])
        if bad:
            degen[ob.name] = bad[:4]
        obe.to_mesh_clear()
    out = dict(a)
    out.update({
        "min_x": round(min(x[0] for x in xr), 5),
        "max_x": round(max(x[1] for x in xr), 5),
        "mirror": [o.name for o in objs if any(m.type == "MIRROR" for m in o.modifiers)],
        "mods": {o.name: [m.type for m in o.modifiers] for o in objs},
        "boxes": boxes,
        "degen": degen,
    })
    print("DSH_SPD_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- 入口
def build(ctx):
    col = ctx["collection"]
    made = []
    made.append(build_core(col))
    made.append(build_cradle(col))
    made.append(build_cradle_rim(col))
    made.append(build_deck_fwd(col))
    made.append(build_deck_ramp(col))
    made.append(build_deck_mid(col))
    made.append(build_ribs(col))
    made.append(build_deck_aft(col))
    made.append(build_cheek("SPD_cheek_01", col, K["cheek_fwd"]))
    made.append(build_cheek("SPD_cheek_02", col, K["cheek_aft"]))
    made.append(build_tail(col))
    # ---- v2 L2.5 结构深化（v1 十一件已冻结，以下只新增，不动既有外廓）----
    made.append(build_seam_baffles(col))
    made.append(build_rad_fins(col))
    made.append(build_conduit(col))
    made.append(build_cradle_detail(col))
    made.append(build_hatches(col))
    # ---- v3 L3 重工细节（v1/v2 十六件已冻结，以下只新增）----
    made.append(build_flank_armor(col))
    made.append(build_side_pipes(col))
    made.append(build_top_details(col))
    made.append(build_bolts(col))
    # 倒角最后统一挂：保证修改器作用在布尔/平面切后的最终拓扑上，且不塌陷
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
