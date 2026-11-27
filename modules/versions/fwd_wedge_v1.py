# -*- coding: utf-8 -*-
"""B1 FWD_wedge —— 舰首主楔形与中段上肩甲板 v1（L1/L2 规整主体壳体）

对象清单（7 件，全部只建 +X 右舷，无 MIRROR；合龙时由主控镜像）：
  1 FWD_core_fwd_01       前段承力深灰舰体芯（不挂倒角）
  2 FWD_core_mid_01       中段承力深灰舰体芯（不挂倒角，X<=6.90 让开 08 内舱）
  3 FWD_bow_wedge_01      Zone 1 舰首前楔形橙色主壳（顶斜 / 外收分 / 45° 斜肩 + 驾驶舱窗凹腔）
  4 FWD_shoulder_front_01 Zone 2A 中前宽肩上甲板前段（跨全宽，止于 SPD_keel 前端之前）
  5 FWD_shoulder_aft_01   Zone 2B 脊柱两侧前肩上甲板（X>=3.02，让开脊柱）
  6 FWD_deck_mid_01       Zone 3 中段上肩过渡甲板（30 mm 横向结构分缝 => 单对象双壳）
  7 FWD_seam_baffle_01    三条 30 mm 主缝内侧深黑隔框挡板（不挂倒角）

规范：
  - 坐标/尺寸取 spec.FWD_WEDGE；派活单 §2 追加的扫掠截面点集中声明在本段并注明出处。
  - 沿 Y 变化的外形一律「恒定截面 + kit.chamfer_plane 平面切」（D023），不做逐站缩放 loft。
  - 可见橙色主体在全部布尔/平面切完成后统一挂未塌陷 BEVEL + WEIGHTED_NORMAL（BT["small"]）。
  - 几何原语复用 modules/ship_kit.py（D020–D025 / D032）。
"""
import json
import math

import bpy
from mathutils import Vector

import spec
from modules import ship_kit as kit

F = spec.FWD_WEDGE
BT = spec.BEVEL_TIERS
OR, GU, BK = kit.OR, kit.GU, kit.BK

HS = F["seam_w"] * 0.5           # 15 mm 主缝半宽
CUT_X0 = -0.02                   # 布尔 cutter 越过对称面的余量
D45 = math.sqrt(0.5)
SHOULDER_CH = 0.45               # 舰首顶外沿 45° 斜肩切距（派活单 §2.3）
DECK_CORNER_CH = 0.35            # 中段甲板前端外角 45° 切距（派活单 §2.6）
DECK_EDGE_BOT = 4.21             # 中段甲板外立沿下沿（见下方说明）

BEVELS = []                      # (ob, width, segments, angle) 收尾统一挂


# ---------------------------------------------------------------- 公共小工具
def _keep_bevel(ob, w, segments=None, angle_deg=40.0):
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
    kit.chamfer_plane(ob, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0))
    return ob


def _vplane(a, b):
    """过 a、b 两点的垂直平面（法向 = (+X,-Y) 一侧，即朝外前）。"""
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    return Vector((dy, -dx, 0.0)).normalized()


# ---------------------------------------------------------------- 截面（恒定 XZ）
def _bow_base():
    """舰首基础截面：矩形 + 45° 外下切角（派活单 §2.3）。

    顶面取 bow_z_top1+0.05 = 5.10（高于最终顶斜面 5.05，留刀量给顶斜切）；外下切角
    取 0.55 m，使 (bow_z_bot) 处外缘落在 bow_x1-0.55。
    """
    z_bot = F["bow_z_bot"]
    x1 = F["bow_x1"]
    c = 0.55
    z_top = F["bow_z_top1"] + 0.05
    return [(0.0, z_top), (x1, z_top), (x1, z_bot + c), (x1 - c, z_bot), (0.0, z_bot)]


BOW_BASE = _bow_base()

# Zone 2A：中前宽肩上甲板前段（派活单 §2.4 给定截面；顶 5.15 = 楔形后端 5.05 抬 10 cm 形成板面差）
SH_FRONT_TOP = F["bow_z_top1"] + 0.10
SH_FRONT_X = 6.20
SH_FRONT_XZ = [
    (0.0, SH_FRONT_TOP), (SH_FRONT_X - 0.65, SH_FRONT_TOP), (SH_FRONT_X, 4.50),
    (SH_FRONT_X, 3.05), (SH_FRONT_X - 0.40, F["sh_z_bot"]), (0.0, F["sh_z_bot"]),
]

# Zone 2B：脊柱两侧前肩上甲板（派活单 §2.5 给定截面；内缘 = deck_mid 起步 3.02）
DECK_X0 = F["deck_mid_xz"][0][0]
SH_AFT_XZ = [
    (DECK_X0, F["sh_z_spd"]), (F["sh_x1"] - 0.80, F["sh_z_spd"]),
    (F["sh_x1"], F["sh_z_spd"] - 0.80), (F["sh_x1"], F["sh_z_bot"] + 0.40),
    (F["sh_x1"] - 0.40, F["sh_z_bot"]), (DECK_X0, F["sh_z_bot"]),
]

# Zone 3：中段上肩过渡甲板
# 唯一偏离 spec 的点：外底点 (7.15, 3.85) -> (7.15, 4.21)。
#   spec 的 3.85 会钻进 MID_08 顶部内唇倒棱（x=7.09 处 z=4.02、7.53 处 4.229），
#   且违反派活单 §1「上肩过渡甲板外缘 Z >= 4.24」与 §3.3「Z <= 4.20 区域 max_x <= 6.95」。
#   上抬后外挑 3 cm 骑在 08 顶面倒棱之上（08 顶 4.229 / 7.15 处内唇 4.05），零穿插、留 1.5 m 净空带。
DECK_MID_XZ = [
    tuple(F["deck_mid_xz"][0]), tuple(F["deck_mid_xz"][1]), tuple(F["deck_mid_xz"][2]),
    (F["deck_mid_xz"][2][0], DECK_EDGE_BOT), tuple(F["deck_mid_xz"][4]),
]

# 三条主缝隔框挡板截面：相邻两壳截面并集外包络各边内缩 60 mm（X=0 / 内缘边不外缩）
#   缝1 (y_fwd_mid)：楔形后端 (x<=4.55, z 1.00..5.05) 与 shoulder_front 前端 (z 2.65..5.15) 的并集
#   缝2 (y_spd_front)：shoulder_front 后端与 shoulder_aft 前端的并集；x<=3.12 段压到 4.54 让开 SPD_keel 底 4.55
#   缝3 (y_mid_front)：shoulder_aft 后端与 deck_mid 前端的并集；内缘 3.02 外缩到 3.08
BAF_FWD_MID = [(0.0, 1.06), (3.975, 1.06), (4.49, 1.575), (4.49, 5.09), (0.0, 5.09)]
BAF_SPD_FRONT = [(0.0, 2.71), (6.14, 2.71), (6.14, 4.475), (5.525, 5.09),
                 (3.12, 5.09), (3.12, 4.54), (0.0, 4.54)]
BAF_MID_FRONT = [(3.08, 2.71), (6.225, 2.71), (6.59, 3.075), (6.59, 3.935),
                 (5.825, 4.70), (3.08, 4.70)]


# ---------------------------------------------------------------- 1/2. 承力芯
def build_core_fwd(col):
    # 前段承力深灰舰体芯 | y_cpk_back+0.10 .. y_mid_front-0.05，垫在橙壳下方做腹甲/腰舱承力 |
    # 前端外侧按舰首楔形 15.7° 收分一刀垂直平面切，保证深灰芯绝不冒出橙色前楔外缘
    y0 = F["y_cpk_back"] + 0.10
    y1 = F["y_mid_front"] - 0.05
    ob = kit.extrude_y("FWD_core_fwd_01", col, F["core_fwd_xz"], y0, y1, GU, bevel=0.0, seal=True)
    x_core = max(x for x, z in F["core_fwd_xz"])
    kit.chamfer_plane(ob, (F["bow_x0"], F["y_nose"], 0.0),
                      _vplane((F["bow_x0"], F["y_nose"]), (x_core, F["y_fwd_mid"])))
    return ob                                   # 内部结构芯不挂倒角


def build_core_mid(col):
    # 中段承力深灰舰体芯 | y_mid_front-0.10 .. y_mid_rear-0.10，与前段搭接 5 cm 保证骨架连续 |
    # 外缘严格取 spec.core_mid_xz 的 6.90，让开 MID_08 内舱 7.10
    y0 = F["y_mid_front"] - 0.10
    y1 = F["y_mid_rear"] - 0.10
    return kit.extrude_y("FWD_core_mid_01", col, F["core_mid_xz"], y0, y1, GU, bevel=0.0, seal=True)


# ---------------------------------------------------------------- 3. 舰首前楔形
def build_bow_wedge(col):
    # 舰首前楔形橙色主壳 | y_nose .. y_fwd_mid-hs，承 CPK 驾驶舱前窗框与 FWD_sensor 上盖 |
    # 恒定截面拉伸后三刀平面切（顶斜 / 外收分 / 45° 斜肩），再挖驾驶舱窗凹腔，最后切平对称面
    y0 = F["y_nose"]
    y1 = F["y_fwd_mid"] - HS
    ob = kit.extrude_y("FWD_bow_wedge_01", col, BOW_BASE, y0, y1, OR, bevel=0.0, seal=True)

    p0 = Vector((0.0, F["y_nose"], F["bow_z_top0"]))
    p1 = Vector((0.0, F["y_fwd_mid"], F["bow_z_top1"]))
    dy_top, dz_top = p1.y - p0.y, p1.z - p0.z
    n_top = Vector((0.0, -dz_top, dy_top)).normalized()
    kit.chamfer_plane(ob, p0, n_top)                     # 顶斜面 4.1°

    a = Vector((F["bow_x0"], F["y_nose"], 3.0))
    b = Vector((F["bow_x1"], F["y_fwd_mid"], 3.0))
    n_side = _vplane(a, b)                               # 外收分垂直平面 15.7°
    kit.chamfer_plane(ob, a, n_side)

    # 上外肩 45° 斜肩：法向 = (1,0,1) 投影到垂直于顶外棱方向，沿法向内推 0.45/sqrt2，
    # 使顶面与外侧面上各切出 0.45 m 的 45° 规整斜肩（单一平面，不随 Y 变）
    e = n_top.cross(n_side).normalized()
    n0 = Vector((1.0, 0.0, 1.0)).normalized()
    n_ch = (n0 - e * n0.dot(e)).normalized()
    t = (0.5 * (y0 + F["y_fwd_mid"]) - y0) / (F["y_fwd_mid"] - y0)
    q = Vector((F["bow_x0"] + (F["bow_x1"] - F["bow_x0"]) * t,
                0.5 * (y0 + F["y_fwd_mid"]),
                F["bow_z_top0"] + (F["bow_z_top1"] - F["bow_z_top0"]) * t))
    kit.chamfer_plane(ob, q - n_ch * (SHOULDER_CH * D45), n_ch)

    # 驾驶舱窗凹腔预留（供 B2/B3 CPK_frame / CPK_glass 落位）：前脸与中轴面开口，顶/底/外/后四壁封闭
    c = F["cpk_cut"]
    kit.cut(ob, _cut_box("_CUT_cpk_window", col, CUT_X0, c["x_half"],
                         c["y0"], c["y1"], c["z0"], c["z1"]))
    _flat_x0(ob)
    return _keep_bevel(ob, BT["small"])


# ---------------------------------------------------------------- 4/5. 中前宽肩甲板
def build_shoulder_front(col):
    # 中前宽肩上甲板前段 | y_fwd_mid+hs .. y_spd_front-hs（整段在脊柱前端之前，可跨全宽）|
    # 恒定截面拉伸，外侧一刀平面切出前窄后宽的梯形收分，与舰首楔形外缘平顺衔接
    y0 = F["y_fwd_mid"] + HS
    y1 = F["y_spd_front"] - HS
    ob = kit.extrude_y("FWD_shoulder_front_01", col, SH_FRONT_XZ, y0, y1, OR, bevel=0.0, seal=True)
    kit.chamfer_plane(ob, (F["bow_x1"], F["y_fwd_mid"], 4.0),
                      _vplane((F["bow_x1"], F["y_fwd_mid"]), (SH_FRONT_X, F["y_spd_front"])))
    return _keep_bevel(ob, BT["small"])


def build_shoulder_aft(col):
    # 脊柱两侧前肩上甲板 | y_spd_front+hs .. y_mid_front-hs，只建 X>=3.02 外侧肩甲，绝不侵入脊柱 |
    # 外侧一刀平面把前缘 6.20 平顺过渡到后缘 6.65，承托 SPD_keel 两侧并给 08 让出 0.45 m 净空
    y0 = F["y_spd_front"] + HS
    y1 = F["y_mid_front"] - HS
    ob = kit.extrude_y("FWD_shoulder_aft_01", col, SH_AFT_XZ, y0, y1, OR, bevel=0.0, seal=True)
    kit.chamfer_plane(ob, (SH_FRONT_X, F["y_spd_front"], 3.5),
                      _vplane((SH_FRONT_X, F["y_spd_front"]), (F["sh_x1"], F["y_mid_front"])))
    return _keep_bevel(ob, BT["small"])


# ---------------------------------------------------------------- 6. 中段过渡甲板
def build_deck_mid(col):
    # 中段上肩过渡甲板 | y_mid_front+hs .. y_mid_rear，连接 SPD_keel 裙边 (3.02) 与 MID_08 顶部 (7.15) |
    # 中点切 30 mm 横向结构分缝 => 单对象双壳；前端外角 45° 0.35 m 平面切过渡到 shoulder_aft
    y0 = F["y_mid_front"] + HS
    y1 = F["y_mid_rear"]
    ym = F["y_mid_front"] + 0.5 * (y1 - F["y_mid_front"])
    sb = kit.SB()
    for (ya, yb) in ((y0, ym - HS), (ym + HS, y1)):
        kit.prism_y(sb, DECK_MID_XZ, ya, yb, OR)
    ob = kit.finish("FWD_deck_mid_01", sb, col, bevel=0.0, seal=False)
    kit.chamfer_plane(ob, (F["deck_mid_xz"][2][0] - DECK_CORNER_CH, y0, 0.0),
                      Vector((D45, -D45, 0.0)))
    return _keep_bevel(ob, BT["small"])


# ---------------------------------------------------------------- 7. 主缝封光挡板
def build_seam_baffles(col):
    # 三条主缝内侧深黑隔框 | 内缩 60 mm、沿 Y 厚 80 mm，跨缝 ±40 mm 嵌进相邻壳体内 |
    # 正侧视从 30 mm 缝口只看见深黑背板，杜绝任何角度透光
    hy = 0.04
    sb = kit.SB()
    for y, sec in ((F["y_fwd_mid"], BAF_FWD_MID),
                   (F["y_spd_front"], BAF_SPD_FRONT),
                   (F["y_mid_front"], BAF_MID_FRONT)):
        kit.prism_y(sb, sec, y - hy, y + hy, BK)
    return kit.finish("FWD_seam_baffle_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 自检
def _report(names):
    """交付前自检：网格缺陷 / 三角面 / 材质槽 / 求值后 X 范围 / 两条避让红线 / 修改器清单。"""
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    xr = []
    k_spd = None      # Y>=-10.20 且 X<=3.00 区域的最大 Z（限 4.55）
    k_mid = None      # Y>=-4.25 且 Z<=4.20 区域的最大 X（限 6.95）
    spd_n = mid_n = 0
    boxes = {}
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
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
        obe.to_mesh_clear()
    out = dict(a)
    out.update({
        "min_x": round(min(x[0] for x in xr), 5),
        "max_x": round(max(x[1] for x in xr), 5),
        "mirror": [o.name for o in objs if any(m.type == "MIRROR" for m in o.modifiers)],
        "mods": {o.name: [m.type for m in o.modifiers] for o in objs},
        "keepout_spd": {"verts": spd_n, "max_z": None if k_spd is None else round(k_spd, 4), "limit": 4.55},
        "keepout_mid08": {"verts": mid_n, "max_x": None if k_mid is None else round(k_mid, 4), "limit": 6.95},
        "boxes": boxes,
    })
    print("DSH_FWD_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- 入口
def build(ctx):
    col = ctx["collection"]
    made = [
        build_core_fwd(col),
        build_core_mid(col),
        build_bow_wedge(col),
        build_shoulder_front(col),
        build_shoulder_aft(col),
        build_deck_mid(col),
        build_seam_baffles(col),
    ]
    # 倒角最后统一挂：保证修改器作用在布尔/平面切后的最终拓扑上，且不塌陷
    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names
