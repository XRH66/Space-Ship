# -*- coding: utf-8 -*-
"""B1 ENG_housing —— 尾部主引擎舱总成 v9（R9b 双层阶梯外甲 / 独立尾箍暗颈）

v9（R9b，2026-11-28）：
  - ENG_pod_upper_01 / ENG_pod_lower_01：内层斜肩基体不变，外侧叠独立二级主装甲块
    （X 8.75..8.99 外凸 0.14 / Y 14.05..20.20 / 上下各内缩 0.35 露出内层大斜肩），
    四角 45° 切角 + 25 mm 暗缝边；上块对齐原 45 mm 分缝分成前后两段；
  - ENG_aft_collar_01：前端 20.62 -> 20.80（与主箱后壁 20.55 拉开 0.25 m 暗颈，
    内部为缩窄 0.30 m 的深黑连接颈），顶底 +-3.40 -> +-3.55（相对主箱 +0.80 / -0.30 包箍阶梯）；
  - 冻结：ENG_upper_fwd/aft_01、下推进器、三组喷口及挂点、X >= 3.55。

v8（R6a，D040-2/3，2026-11-27）：
  - ENG_upper_fwd_01：暗领口世界顶 6.77（Y 10.55..13.95 平顶），后斜面落到 Y 15.35 / V 口底 6.49；
  - ENG_upper_aft_01：橙罩世界顶 6.71（Y 16.05..20.85 平台），前倒角 15.45..16.05，
    尾端单一约 35° 切面到 Y 21.46 / 6.27，侧面同步内收 0.15；外侧 2 条错开纵向护条；
  - 上舱八角截面改不等倒角（外上 0.50 / 内上 0.20 / 下 0.30），世界顶高按 28° 外倾反算；
  - ENG_top_grille_01：唯一 1.20×1.20 方形格栅，Y 16.40..17.60，内凹 0.12；
  - ENG_upper_mech_01：三角护耳 + 销轴、顶面作动盒；前段机械框随领口收短到 15.30；
  - 冻结：28° X 型倾角、三喷口轴心、A1.A 尾舱、ENG_lower 下腿、X >= 3.55。

v7 尾部三喷口升级（参考《星际公民》Argo/Drake 重工推进器架构）：
  1 上斜置推进器：ENG_upper_aft_01 尾端深挖 1.10 m 喷腔，新增 ENG_upper_nozzle_01
    （8 片交叠矢量瓣 + 液压作动杆 + 2 道磁约束环 + 深部 M_Emissive_Core 等离子核）；
  2 下斜置推进器：ENG_lower_thruster_01 尾端深挖 0.90 m 钟形喷管 + 0.34 m 喉井，
    新增 ENG_lower_nozzle_01（BK 深喉 + 2 道隔热肋环 + EM 喷射锥芯 + 4 道 LG 撑杆）；
  3 外侧 A1.A 尾箍：ENG_aft_collar_01 喷腔加深至 1.15 m，新增 ENG_aft_nozzle_01
    （2 块 12° 2D 矢量导流板 + 4 片竖向散热鳍 + 深部 EM 等离子格栅）。

D035 三项根本结构修正：
  1 上/下外侧斜置推进器：绕 Y 轴外倾 28°（上组顶部朝 +X、下组底部朝 +X），正视构成 X 型；
  2 尾侧 A1.A 主舱改为上下分体夹心：上/下厚装甲块 + 中间向内深凹 0.50 m 的细肋腰槽 + 2 根竖向拉紧柱；
  3 高出主体的台阶尾箍 + 前端上下双叠深进气导流口 + 外侧 5 道斜向排气狭缝。

对象清单（+X 右舷独立引擎组）：
  ENG_upper_fwd_01      上斜置推进器前段（v8 暗领口 6.77 + V 口后斜面 + 前倾进气）
  ENG_upper_aft_01      上斜置推进器后段（v8 橙罩 6.71 + 1.20 方栅 + 35° 单切尾 + 侧护条）
  ENG_upper_nozzle_01   上推进器矢量喷口总成（8 瓣 / 液压作动杆 / 磁约束环 / EM 等离子核）
  ENG_upper_mech_01     上推进器非对称机械外构（外框 / 斜撑 / 蓄能罐 / 护檐 / 三角护耳 + 销轴 / 作动盒）
  ENG_intake_vanes_01   上推进器深喉导流叶
  ENG_top_grille_01     橙罩顶部 1.20×1.20 方形格栅（v8 唯一方栅）
  ENG_pod_upper_01      A1.A 上厚装甲块（内层斜肩 + 双层阶梯外甲 + 1 条二级分缝）
  ENG_pod_lower_01      A1.A 下厚装甲块（A1.A 标识留白区 + 双层阶梯外甲 + 下沿防撞棱边）
  ENG_pod_waist_core_01 中间向内深凹 0.50 m 的黑底细肋腰槽 + 2 根竖向拉紧柱
  ENG_front_ducts_01    前端上下双叠大倒角深进气/导流口（0.45 m 深喉 + 3 片倾斜导流叶）
  ENG_aft_collar_01     台阶厚尾箍（顶部 +0.80 m / 底部 -0.30 m）+ 独立暗颈 + 5 道斜向排气狭缝 + 1.15 m 深喷腔
  ENG_aft_nozzle_01     尾箍矩形 2D 矢量喷口总成（TVC 导流板 / 竖向散热鳍 / 深部 EM 格栅）
  ENG_lower_thruster_01 下斜置推进器（深凹圆柱喉腔 + 亮钢环唇 + 2 道抱箍 + 承力支臂 + 0.90 m 钟形尾腔）
  ENG_lower_nozzle_01   下推进器钟形喷口总成（BK 深喉 / 2 道隔热肋环 / EM 喷射锥芯 / 4 道撑杆）
  ENG_pylon_01          中轴脊柱 -> 上/下推进器与 A1.A 舱的刚性承力架
  ENG_pipes_01          主舱与上推进器沟槽间的双管束与卡箍
  ENG_aft_vents_01      尾箍外侧凹窗内 5 道斜向短排气狭缝（独立黑片嵌入件）
  ENG_seam_collar_01    上舱主缝内衬 / 进气道深黑底 / A1.A 与尾箍之间的缩窄深黑连接颈
  ENG_bolts_01          克制的结构螺栓（A1.A 分缝 / 腰槽拉紧柱 / 导流口罩 / 尾箍唇框 / 上外构 / 承力架 / 下环唇）

规范：
  - 只建 +X 右舷，所有顶点 x >= 3.55（硬守 SPD_keel 外侧颊），max_x <= 9.10；镜像由 build_ship.py 统一完成。
  - 斜置推进器：局部（未倾）截面先在 XZ 平面生成，再整体绕 Y 轴旋转通过 pivot（上 4.70/4.55、下 4.65/-3.10）外倾 28°；
    旋转矩阵与 tilt_up_xz / tilt_lo_xz 完全等价（build 时打印逐点校验）。
  - 上下推进器旋转后靠 X = 3.55 竖向平面裁掉侵入脊柱的内下角，留下贴 keel 的竖向安装面。
  - 薄件 >= 35 mm；全部布尔完成后统一挂倒角，避免修改器在中间拓扑上塌陷。
"""
import json
import math

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import spec
from modules import ship_kit as kit

E = spec.ENG_HOUSING
L25 = spec.ENG_HOUSING_L25
L3 = spec.ENG_HOUSING_L3
BT = spec.BEVEL_TIERS
GU, BK, OR, LG, WH, RL, EM = kit.GU, kit.BK, kit.OR, kit.LG, kit.WH, kit.RL, kit.EM

D45 = 0.70710678
HS = 0.020                       # 主缝半宽：40 mm 结构缝
TILT = math.radians(28.0)        # D035：绕 Y 轴外倾 28°
PIV_UP = (4.70, 4.55)
PIV_LO = (4.65, -3.10)
CLIP_X = 3.55                    # 竖向安装面 / 避让 SPD_keel


# ---------------------------------------------------------------- D035 倾斜坐标
def tilt_up_xz(lx, lz, px=PIV_UP[0], pz=PIV_UP[1], deg=28.0):
    """上外侧推进器：局部坐标 -> 世界 XZ，顶部向 +X 外倾。"""
    t = math.radians(deg)
    return (px + lx * math.cos(t) + lz * math.sin(t),
            pz - lx * math.sin(t) + lz * math.cos(t))


def tilt_lo_xz(lx, lz, px=PIV_LO[0], pz=PIV_LO[1], deg=28.0):
    """下外侧推进器：局部坐标 -> 世界 XZ，底部向 +X 外倾。"""
    t = math.radians(deg)
    return (px + lx * math.cos(t) - lz * math.sin(t),
            pz + lx * math.sin(t) + lz * math.cos(t))


M_UP = (Matrix.Translation((PIV_UP[0], 0.0, PIV_UP[1]))
        @ Matrix.Rotation(TILT, 4, "Y")
        @ Matrix.Translation((-PIV_UP[0], 0.0, -PIV_UP[1])))
M_LO = (Matrix.Translation((PIV_LO[0], 0.0, PIV_LO[1]))
        @ Matrix.Rotation(-TILT, 4, "Y")
        @ Matrix.Translation((-PIV_LO[0], 0.0, -PIV_LO[1])))

BEVELS = []                      # 收尾统一挂倒角：(ob, width, segments, angle)


# ---------------------------------------------------------------- 公共小工具
def _keep_bevel(ob, w, segments=None, angle_deg=40.0):
    BEVELS.append((ob, w, segments, angle_deg))
    return ob


def _oct(x0, x1, z0, z1, c):
    """XZ 平面八角截面，顺序：下左 -> 下右 -> 上右 -> 上左（与 ship_kit.prism_y 一致）。"""
    return [(x0, z0 + c), (x0 + c, z0), (x1 - c, z0), (x1, z0 + c),
            (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c)]


def _cut_box(name, col, x0, x1, y0, y1, z0, z1):
    sb = kit.SB()
    kit.box(sb, x0, x1, y0, y1, z0, z1, GU)
    return kit.finish(name, sb, col, bevel=0.0, seal=False)


def _cut_prism_y(name, col, pts_xz, y0, y1):
    sb = kit.SB()
    kit.prism_y(sb, pts_xz, y0, y1, GU)
    return kit.finish(name, sb, col, bevel=0.0, seal=False)


def _plate_holes_y(sb, outer_xz, holes_xz, y0, y1, mat):
    """带孔 (x, z) 多边形沿 Y 拉伸成闭合板：孔洞用耳切三角化，避免布尔在薄罩面上留退化面。"""
    hs = [h[::-1] if kit.area2(h) * kit.area2(outer_xz) > 0 else list(h) for h in holes_xz]
    loops = [list(outer_xz)] + hs
    loops_v = [[Vector((q[0], 0.0, q[1])) for q in lp] for lp in loops]
    tris = tessellate_polygon(loops_v)
    flat = [v for lp in loops_v for v in lp]
    for t in tris:
        vs = [flat[q] if isinstance(q, int) else q for q in t]
        A = [(v.x, y0, v.z) for v in vs]
        B = [(v.x, y1, v.z) for v in vs]
        sb.face(B, mat)
        sb.face(A[::-1], mat)
    for lp in loops:
        n = len(lp)
        for i in range(n):
            a = lp[i]
            b = lp[(i + 1) % n]
            sb.quad((a[0], y0, a[1]), (a[0], y1, a[1]),
                    (b[0], y1, b[1]), (b[0], y0, b[1]), mat)


def _tilt(ob, m):
    """把已建好的局部网格整体旋转到外倾姿态（旋转绕 Y 轴，不改 Y 坐标）。"""
    ob.data.transform(m)
    ob.data.update()
    return ob


def _join_objects(objs, name):
    """把多个封闭壳件并成 1 个对象（保留材质槽）。"""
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


def _ring_poly_y(sb, outer, inner, y0, y1, mat):
    """两个同点数 XZ 闭环沿 Y 拉伸成封闭环管（前后面为环带）。"""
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
    outer = [(cx + r_out * math.cos(2 * math.pi * k / seg),
              cz + r_out * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    inner = [(cx + r_in * math.cos(2 * math.pi * k / seg),
              cz + r_in * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    _ring_poly_y(sb, outer, inner, y0, y1, mat)


def _m_side(x, y, z):
    """朝 +X 的螺栓基座矩阵：局部 Z = 世界 +X。"""
    return Matrix(((0.0, 0.0, 1.0, x),
                   (1.0, 0.0, 0.0, y),
                   (0.0, 1.0, 0.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def _m_back(x, y, z):
    """朝 +Y 的螺栓基座矩阵：局部 Z = 世界 +Y。"""
    return Matrix(((1.0, 0.0, 0.0, x),
                   (0.0, 0.0, 1.0, y),
                   (0.0, -1.0, 0.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def _m_top(x, y, z):
    """朝 +Z 的螺栓基座矩阵。"""
    m = Matrix.Identity(4)
    m.translation = Vector((x, y, z))
    return m


def _m_front(x, y, z):
    """朝 -Y 的螺栓基座矩阵：局部 Z = 世界 -Y。"""
    return Matrix(((1.0, 0.0, 0.0, x),
                   (0.0, 0.0, -1.0, y),
                   (0.0, 1.0, 0.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def _bar_yz(sb, y0, z0, y1, z1, w, x0, x1, mat):
    """YZ 平面内沿两点连线的矩形斜撑（宽 w，X 向厚 x1-x0）。"""
    dy, dz = y1 - y0, z1 - z0
    ln = math.hypot(dy, dz)
    if ln < 1e-9:
        return
    py, pz = -dz / ln * w * 0.5, dy / ln * w * 0.5
    pts = [(y0 + py, z0 + pz), (y1 + py, z1 + pz),
           (y1 - py, z1 - pz), (y0 - py, z0 - pz)]
    kit.prism_x(sb, pts, x0, x1, mat)


# ---------------------------------------------------------------- v7 喷口通用原语
def _cut_cyl_y(name, col, cx, cz, r, y0, y1, seg=20):
    """Y 轴向圆柱切割体（布尔减后由独立 BK 衬套覆盖内壁，保证深喉黑底）。"""
    sb = kit.SB()
    kit.cyl_y(sb, cx, cz, y0, y1, r, seg, BK)
    return kit.finish(name, sb, col, bevel=0.0, seal=False)


def _lathe_solid_y(sb, cx, cz, prof, seg, mat):
    """沿 Y 轴回转实心体：prof = [(r, y), ...]，两端封口。"""
    loops = []
    for r, y in prof:
        loops.append([(cx + r * math.cos(2 * math.pi * k / seg), y,
                       cz + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)])
    sb.face(loops[0][::-1], mat)
    sb.face(loops[-1], mat)
    for a, b in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            sb.quad(a[i], a[j], b[j], b[i], mat)


def _lathe_ring_y(sb, cx, cz, prof, seg, mat):
    """闭合 (r, y) 截面绕 Y 轴回转（喷口法兰面 / 等壁厚钟形内衬）。"""
    loops = []
    for r, y in prof:
        loops.append([(cx + r * math.cos(2 * math.pi * k / seg), y,
                       cz + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)])
    n = len(loops)
    for i in range(n):
        a = loops[i]
        b = loops[(i + 1) % n]
        for k in range(seg):
            k2 = (k + 1) % seg
            sb.quad(a[k], a[k2], b[k2], b[k], mat)


def _cone_y(sb, cx, cz, y0, r0, y1, r1, seg, mat):
    """Y 轴向圆锥/锥台：y0 端 r0，y1 端 r1，两端封口。"""
    A, B = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        A.append((cx + r0 * math.cos(a), y0, cz + r0 * math.sin(a)))
        B.append((cx + r1 * math.cos(a), y1, cz + r1 * math.sin(a)))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        j = (k + 1) % seg
        sb.quad(A[k], A[j], B[j], B[k], mat)


def _rod(sb, p0, p1, r, seg, mat):
    """两点之间的细圆柱（液压作动连杆/活塞杆）。"""
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    if L < 1e-6:
        return
    d = d / L
    ref = Vector((0.0, 0.0, 1.0))
    if abs(d.dot(ref)) > 0.9:
        ref = Vector((1.0, 0.0, 0.0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    A, B = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        off = u * (r * math.cos(a)) + v * (r * math.sin(a))
        A.append(tuple(p0 + off))
        B.append(tuple(p1 + off))
    sb.face(A[::-1], mat)
    sb.face(B, mat)
    for k in range(seg):
        j = (k + 1) % seg
        sb.quad(A[k], A[j], B[j], B[k], mat)


# ---------------------------------------------------------------- 上斜置推进器截面（局部未倾）
# D035：局部 8 点截面绕 pivot(4.70, 4.55) 旋转 28°。旋转后内下角越过 X=3.55，由竖向平面裁平。
UP_SEC = [(3.60, 3.25), (4.05, 2.75), (5.75, 2.75), (6.20, 3.25),
          (6.20, 6.00), (5.70, 6.50), (4.10, 6.50), (3.60, 6.00)]
UP_Z0, UP_Z1 = 2.75, 6.50
UP_Y0 = 10.55                    # 进气面前端（顶部前倾后）
UP_Y_SPLIT = 16.02               # 深炭前领口 / 橙罩分界（冻结缝内衬用）
UP_FRONT_DY = 0.95               # 前脸上下前倾量
UP_INTAKE = {"x0": 4.08, "x1": 5.88, "z0": 3.40, "z1": 6.15, "depth": 0.95}
UP_NOZ_C = (4.90, 4.58)          # 上喷口轴心（局部 XZ，随 28° 上外倾；冻结）
UP_NOZ_R = 0.94                  # 喷腔半径（冻结）


def _up_face_y(z):
    """前倾进气面在局部 z 处的 Y（与 chamfer_plane 同一平面）。"""
    return UP_Y0 + UP_FRONT_DY - (z - UP_Z0) / (UP_Z1 - UP_Z0) * UP_FRONT_DY


def _up_pts(pts):
    """局部 XZ 点 -> 世界 XZ（直接调用 tilt_up_xz，用于跨帧装配件）。"""
    return [tilt_up_xz(x - PIV_UP[0], z - PIV_UP[1]) for (x, z) in pts]

# ---------------------------------------------------------------- v8 上舱（D040 / R6a）
# 世界顶高由 spec.ENG_UPPER_V8 给出；截面顶按 28° 外倾反算，保证侧视最高点命中。
V8 = spec.ENG_UPPER_V8
UP_V8_X0, UP_V8_X1 = 3.60, 6.20
UP_V8_Z0 = 2.75
UP_V8_C_IN, UP_V8_C_OUT, UP_V8_C_BOT = 0.20, 0.50, 0.30
UP_V8_IN_EDGE = UP_V8_X0 + UP_V8_C_IN


def _v8_local_z_at_world(x, z_world):
    """给定局部 X 与世界 Z，反求局部 Z。"""
    return (PIV_UP[1]
            + (z_world - (PIV_UP[1] - (x - PIV_UP[0]) * math.sin(TILT)))
            / math.cos(TILT))


UP_V8_COLLAR_TOP = _v8_local_z_at_world(UP_V8_IN_EDGE, V8["z_collar"])
UP_V8_COWL_TOP = _v8_local_z_at_world(UP_V8_IN_EDGE, V8["z_cowl"])


def _v8_sec(top_z):
    """v8 不等倒角八角截面：外上 0.50 / 内上 0.20 / 下 0.30。"""
    x0, x1, z0 = UP_V8_X0, UP_V8_X1, UP_V8_Z0
    cin, cout, cbot = UP_V8_C_IN, UP_V8_C_OUT, UP_V8_C_BOT
    return [(x0, z0 + cbot), (x0 + cbot, z0), (x1 - cbot, z0), (x1, z0 + cbot),
            (x1, top_z - cout), (x1 - cout, top_z), (x0 + cin, top_z), (x0, top_z - cin)]


# ---------------------------------------------------------------- 1. 上推进器前段（v8 暗领口）
def build_upper_fwd(col):
    # 暗领口 | 局部 Y 10.40..15.35 | 世界顶 6.77（Y 10.55..13.95 平顶）
    # 后端单一斜面：Y 13.95 (6.77) -> Y 15.35 (V 口底 6.49)，落差 0.28 m
    y0 = UP_Y0 - 0.15
    y1 = V8["y_collar_drop"][1]
    ob = kit.extrude_y("ENG_upper_fwd_01", col, _v8_sec(UP_V8_COLLAR_TOP),
                       y0, y1, GU, bevel=0.0, seal=True)
    # 前倾进气面：顶缘仍守 Y=10.55，底缘 Y=11.50；斜率随新顶高微调
    dz = UP_V8_COLLAR_TOP - UP_V8_Z0
    kit.chamfer_plane(ob, (4.90, UP_Y0 + UP_FRONT_DY, UP_V8_Z0),
                      Vector((0.0, -dz, -UP_FRONT_DY)))
    # 深凹进气口 0.95 m：槽底由 ENG_seam_collar_01 深黑内衬封住
    ic = UP_INTAKE
    cut = _cut_box("_CUT_eng_intake", col, ic["x0"], ic["x1"],
                   10.25, UP_Y0 + UP_FRONT_DY + ic["depth"], ic["z0"], ic["z1"])
    kit.cut(ob, cut)
    _tilt(ob, M_UP)
    # 裁掉侵入中轴脊柱的内下角，留下 X = 3.55 竖向安装面
    kit.chamfer_plane(ob, (CLIP_X, 12.0, 4.0), Vector((-1.0, 0.0, 0.0)))
    # V 口后斜面：世界平面独立于 X，侧视最高点严格落在 6.77 -> 6.49
    ya, yb = V8["y_collar_drop"]
    za, zb = V8["z_collar"], V8["z_vnotch"]
    kit.chamfer_plane(ob, (0.0, ya, za), Vector((0.0, -(zb - za), yb - ya)))
    _keep_bevel(ob, BT["small"])
    return ob


# ---------------------------------------------------------------- 2. 上推进器后段（v8 橙罩）
RAIL_X0, RAIL_X1 = 6.28, 6.53


def _cowl_rail(col, y0, y1, z0, z1):
    """橙罩外侧纵向台阶护条：0.25 宽 × 0.08 高，外上/外下 45° 小倒棱。"""
    sb = kit.SB()
    kit.box(sb, RAIL_X0, RAIL_X1, y0, y1, z0, z1, OR)
    ob = kit.finish("_ENG_cowl_rail", sb, col, bevel=0.0, seal=True)
    kit.chamfer_plane(ob, (RAIL_X1, 0.0, z1 - 0.02), Vector((1.0, 0.0, 1.0)))
    kit.chamfer_plane(ob, (RAIL_X1, 0.0, z0 + 0.02), Vector((1.0, 0.0, -1.0)))
    _tilt(ob, M_UP)
    return ob


def build_upper_aft(col):
    # 橙罩 | 局部 Y 15.45..21.46 | 世界顶 6.71（Y 16.05..20.85 平台）
    y0 = V8["y_cowl_front_chamfer"][0]
    y1 = V8["y_cowl_rear_cut"][1]
    sec = _v8_sec(UP_V8_COWL_TOP)
    ob = kit.extrude_y("ENG_upper_aft_01", col, sec, y0, y1, OR, bevel=0.0, seal=True)
    # 唯一方形格栅凹坑：1.20×1.20，深 0.12（开口留 4 mm 暗缝给格栅框）
    gb = V8["top_grille"]
    gx0, gx1 = 4.15, 5.35
    gy0, gy1 = gb["y0"], gb["y1"]
    gz = UP_V8_COWL_TOP - gb["depth"]
    cut = _cut_box("_CUT_eng_grille", col, gx0 - 0.004, gx1 + 0.004,
                   gy0 - 0.004, gy1 + 0.004, gz, UP_V8_COWL_TOP + 0.30)
    kit.cut(ob, cut)
    # 喷腔与冻结的 ENG_upper_nozzle_01 同心：半径/深度保持 v7 口径不动
    cut = _cut_cyl_y("_CUT_upper_nozzle", col, UP_NOZ_C[0], UP_NOZ_C[1],
                     UP_NOZ_R, 21.00, 22.13, 20)
    kit.cut(ob, cut)
    _tilt(ob, M_UP)
    kit.chamfer_plane(ob, (CLIP_X, 18.0, 5.0), Vector((-1.0, 0.0, 0.0)))
    # 前上倒角：Y 15.45 (6.49) -> Y 16.05 (6.71)，与暗领口后斜面夹出真实 V 口
    fy0 = V8["y_cowl_front_chamfer"][0]
    fy1 = V8["y_cowl_flat"][0]
    fz0, fz1 = V8["z_vnotch"], V8["z_cowl"]
    kit.chamfer_plane(ob, (0.0, fy0, fz0), Vector((0.0, -(fz1 - fz0), fy1 - fy0)))
    # 尾端单一约 35° 切面：Y 20.85 (6.71) -> Y 21.46 (6.27)
    ty0, ty1 = V8["y_cowl_rear_cut"]
    tz0, tz1 = V8["z_cowl"], V8["z_cowl_rear_end"]
    kit.chamfer_plane(ob, (0.0, ty0, tz0), Vector((0.0, -(tz1 - tz0), ty1 - ty0)))
    # 侧面同步内收 0.15 m：只收尾段（Y 20.85 -> 21.46），前段平台不动
    inset = 0.15 / (ty1 - ty0)
    x_out = max(tilt_up_xz(x - PIV_UP[0], z - PIV_UP[1])[0] for (x, z) in sec)
    kit.chamfer_plane(ob, (x_out + 0.002, ty0, 0.0), Vector((1.0, inset, 0.0)))
    kit.chamfer_plane(ob, (CLIP_X, ty0, 0.0), Vector((-1.0, inset, 0.0)))
    # V 口底黑色衬板：填住暗领口 15.35 与橙罩 15.45 之间的 0.10 m 竖缝，顶面 6.49 形成 V 底
    vsec = _v8_sec(_v8_local_z_at_world(UP_V8_IN_EDGE, V8["z_vnotch"]))
    filler = kit.extrude_y("_ENG_vnotch_fill", col, vsec, 15.335, 15.455, BK,
                           bevel=0.0, seal=True)
    _tilt(filler, M_UP)
    kit.chamfer_plane(filler, (CLIP_X, 15.0, 3.0), Vector((-1.0, 0.0, 0.0)))
    # 2 条纵向台阶护条：前后起止各错开 0.60 m
    rails = [_cowl_rail(col, 17.00, 20.30, 4.60, 4.68),
             _cowl_rail(col, 17.60, 20.90, 5.28, 5.36)]
    ob = _join_objects([ob, filler] + rails, "ENG_upper_aft_01")
    _keep_bevel(ob, BT["small"])
    return ob


# ---------------------------------------------------------------- 2b. 上推进器矢量喷口总成
def _up_petal(sb, ang, y0, y1, r0, r1, h0, h1, th, c):
    """单片收拢式矢量喷口瓣：八边形截面（四角 45° 倒角）从根部向尾端收拢。"""
    ca, sa = math.cos(ang), math.sin(ang)

    def loop(y, rr, hh):
        sec = [(-hh + c, -th), (hh - c, -th), (hh, -th + c), (hh, th - c),
               (hh - c, th), (-hh + c, th), (-hh, th - c), (-hh, -th + c)]
        return [(UP_NOZ_C[0] + (rr + w) * ca - u * sa, y,
                 UP_NOZ_C[1] + (rr + w) * sa + u * ca) for (u, w) in sec]

    A = loop(y0, r0, h0)
    B = loop(y1, r1, h1)
    sb.face(A[::-1], GU)
    sb.face(B, GU)
    for i in range(8):
        j = (i + 1) % 8
        sb.quad(A[i], A[j], B[j], B[i], GU)


def build_upper_nozzle(col):
    # 上斜置推进器矢量喷口总成 | 局部 XZ 构建后随 28° 上外倾轴旋转
    cx, cz = UP_NOZ_C
    sb = kit.SB()
    # 1) BK 深腔衬套 + BK 腔底：尾视读出 1.10 m 深喉，遮住橙色布尔面
    _lathe_ring_y(sb, cx, cz,
                  [(0.912, 21.02), (0.912, 22.105), (0.948, 22.105), (0.948, 21.02)],
                  20, BK)
    kit.cyl_y(sb, cx, cz, 21.00, 21.06, 0.948, 20, BK)
    # 2) 深部发光等离子核：EM 中心盘 + EM 环 + GU 压环（尾视/斜后视一眼可见）
    kit.cyl_y(sb, cx, cz, 21.07, 21.15, 0.70, 20, EM)
    _ring_circ_y(sb, cx, cz, 0.72, 0.86, 21.09, 21.17, 20, EM)
    _ring_circ_y(sb, cx, cz, 0.86, 0.948, 21.12, 21.20, 20, GU)
    # 3) 2 道同心磁约束耐热环（咬入 BK 衬套，深喉内形成双层环箍）
    _ring_circ_y(sb, cx, cz, 0.84, 0.952, 21.54, 21.63, 20, GU)
    _ring_circ_y(sb, cx, cz, 0.80, 0.952, 21.79, 21.88, 20, GU)
    # 4) 喷口外作动环 / 安装法兰：外侧 45° 倒角，内侧咬入腔口
    _lathe_ring_y(sb, cx, cz,
                  [(0.945, 22.08), (1.18, 22.08), (1.18, 22.18),
                   (1.14, 22.24), (0.945, 22.24)], 20, GU)
    # 5) 8 片交叠矢量喷口瓣 + 8 根亮钢液压作动连杆（杆端接瓣背，根部接作动环）
    for k in range(8):
        a = math.radians(22.5 + 45.0 * k)
        _up_petal(sb, a, 22.16, 22.66, 1.00, 0.90, 0.430, 0.390, 0.050, 0.030)
        ca, sa = math.cos(a), math.sin(a)
        p0 = (cx + 1.120 * ca, 22.240, cz + 1.120 * sa)
        p1 = (cx + 1.005 * ca, 22.430, cz + 1.005 * sa)
        _rod(sb, p0, p1, 0.030, 8, LG)
        _rod(sb, (cx + 1.118 * ca, 22.232, cz + 1.118 * sa),
             (cx + 1.110 * ca, 22.322, cz + 1.110 * sa), 0.048, 8, LG)
    # 6) 法兰面 8 颗压紧螺栓（位于两瓣之间的作动环面上）
    for k in range(8):
        a = math.radians(45.0 * k)
        kit.hex_head(sb, _m_back(cx + 1.075 * math.cos(a), 22.242,
                                 cz + 1.075 * math.sin(a)), 0.046, 0.012, LG)
    ob = kit.finish("ENG_upper_nozzle_01", sb, col, bevel=0.0, seal=True)
    _tilt(ob, M_UP)
    return ob


# ---------------------------------------------------------------- 3. 上推进器深喉导流叶
def build_intake_vanes(col):
    # 进气深腔内 4 道横向导流叶 | 两端插入腔壁 10 mm | 前缘随 14° 前倾面后退
    ic = UP_INTAKE
    n = L25["intake_vane_n"]
    t = L25["intake_vane_t"]
    ln = L25["intake_vane_len"]
    x0, x1 = ic["x0"] - 0.010, ic["x1"] + 0.010
    sb = kit.SB()
    for i in range(n):
        zc = ic["z0"] + (i + 0.5) * (ic["z1"] - ic["z0"]) / n
        yf = _up_face_y(zc) + 0.15
        # 倾斜导流叶（前高后低，绕局部 X 下压 8°）
        kit.prism_x(sb, [(yf, zc + 0.050), (yf + ln, zc - 0.030),
                         (yf + ln, zc - 0.105), (yf, zc - 0.025)], x0, x1, GU)
        # 亮钢前缘包条
        kit.prism_x(sb, [(yf - 0.010, zc + 0.058), (yf + 0.045, zc + 0.048),
                         (yf + 0.045, zc - 0.040), (yf - 0.010, zc - 0.030)], x0, x1, LG)
    ob = kit.finish("ENG_intake_vanes_01", sb, col, bevel=0.0, seal=True)
    _tilt(ob, M_UP)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 4. 橙罩顶部方形格栅
def build_top_grille(col):
    # v8 唯一方形格栅：1.20×1.20，Y 16.40..17.60，内凹 0.12；凹框 + 7 叶 + 中央亮钢压条
    gb = V8["top_grille"]
    x0, x1 = 4.15, 5.35
    y0, y1 = gb["y0"], gb["y1"]
    zt = UP_V8_COWL_TOP
    zf = zt - gb["depth"]
    fw = 0.080
    sb = kit.SB()
    # 四周凹框：外沿 1.20 见方，顶面与罩顶齐平；四角微搭接，避免焊接后共边非流形
    kit.box(sb, x0, x1, y0, y0 + fw + 0.002, zf, zt, GU)
    kit.box(sb, x0, x1, y1 - fw - 0.002, y1, zf, zt, GU)
    kit.box(sb, x0, x0 + fw + 0.002, y0 + fw - 0.002, y1 - fw + 0.002, zf, zt, GU)
    kit.box(sb, x1 - fw - 0.002, x1, y0 + fw - 0.002, y1 - fw + 0.002, zf, zt, GU)
    # 深黑底衬（加厚到 0.024，避开 8 mm 倒角压塌）
    kit.box(sb, x0 + 0.004, x1 - 0.004, y0 + 0.004, y1 - 0.004,
            zf, zf + 0.024, BK)
    # 7 片横向散热叶（低于框顶 20 mm；根部埋进底板 8 mm 防共面）
    n = 7
    t = 0.030
    bx0, bx1 = x0 + fw + 0.010, x1 - fw - 0.010
    by0, by1 = y0 + fw + 0.010, y1 - fw - 0.010
    for i in range(n):
        yc = by0 + (i + 0.5) * (by1 - by0) / n
        kit.box(sb, bx0, bx1, yc - t * 0.5, yc + t * 0.5,
                zf + 0.004, zt - 0.020, GU)
    # 中央纵向亮钢压条
    kit.box(sb, 4.72, 4.78, by0, by1, zt - 0.040, zt - 0.015, LG)
    ob = kit.finish("ENG_top_grille_01", sb, col, bevel=0.0, seal=True)
    _tilt(ob, M_UP)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 5. 上推进器非对称机械外构
def build_upper_mech(col):
    # 前段：深黑内凹结构框 + 上下 GU 护梁 + 2 斜撑 + LG 蓄能圆筒
    sb = kit.SB()
    kit.box(sb, 6.170, 6.205, 11.90, 15.30, 3.55, 5.85, BK)
    kit.box(sb, 6.200, 6.270, 11.85, 15.30, 5.70, 5.88, GU)
    kit.box(sb, 6.200, 6.270, 11.85, 15.30, 3.50, 3.68, GU)
    _bar_yz(sb, 11.98, 3.60, 13.55, 5.75, 0.10, 6.205, 6.265, GU)
    _bar_yz(sb, 15.00, 3.60, 13.62, 5.75, 0.10, 6.205, 6.265, GU)
    kit.cyl_y(sb, 6.260, 4.62, 12.15, 14.85, 0.170, 20, LG)
    for yc in (12.240, 14.760):
        kit.cyl_y(sb, 6.260, 4.62, yc - 0.040, yc + 0.040, 0.195, 20, LG)
        kit.box(sb, 6.205, 6.295, yc - 0.070, yc + 0.070, 4.39, 4.50, GU)
    kit.cyl_y(sb, 6.260, 4.62, 12.08, 12.15, 0.090, 12, BK)
    # 后段：台阶橙罩错落外护檐（止于 21.00）+ 檐下深黑维护槽 + 2 根液压硬管 + 3 组双管卡箍
    kit.prism_x(sb, kit.chamfer_rect(16.95, 21.00, 4.55, 5.95, 0.30), 6.200, 6.330, OR)
    kit.box(sb, 6.260, 6.350, 16.80, 20.95, 4.42, 4.56, GU)
    kit.box(sb, 6.170, 6.210, 17.10, 20.55, 3.45, 4.45, BK)
    kit.box(sb, 6.200, 6.280, 17.05, 20.60, 4.33, 4.47, GU)
    kit.box(sb, 6.200, 6.280, 17.05, 20.60, 3.36, 3.50, GU)
    for zc in (3.78, 4.06):
        kit.cyl_y(sb, 6.255, zc, 17.15, 20.45, 0.060, 14, LG)
    for yc in (17.55, 18.85, 20.05):
        for zc in (3.78, 4.06):
            kit.cyl_y(sb, 6.255, zc, yc - 0.030, yc + 0.030, 0.075, 14, LG)
            kit.box(sb, 6.200, 6.300, yc - 0.045, yc + 0.045,
                    zc - 0.070, zc + 0.070, GU)
    # v8 暗领口外侧三角护耳 0.50×0.60 + 销轴（避开后段机械框）
    guard = [(11.05, 4.20), (11.55, 4.20), (11.55, 4.80)]
    kit.prism_x(sb, guard, 6.200, 6.300, GU)
    kit.prism_x(sb, [(11.10, 4.26), (11.50, 4.26), (11.50, 4.74)], 6.300, 6.330, BK)
    kit.cyl_x(sb, 11.30, 4.50, 6.285, 6.425, 0.032, 14, LG)
    # v8 暗领口顶面作动盒 0.80×0.50×0.30（底座 + 主体 + BK 顶盖 + LG 铰轴）
    az = UP_V8_COLLAR_TOP
    kit.box(sb, 4.66, 5.54, 12.01, 12.59, az - 0.030, az + 0.010, GU)
    kit.box(sb, 4.70, 5.50, 12.05, 12.55, az + 0.010, az + 0.300, GU)
    kit.box(sb, 4.74, 5.46, 12.09, 12.51, az + 0.300, az + 0.324, BK)
    kit.cyl_y(sb, 5.505, az + 0.270, 12.08, 12.52, 0.025, 10, LG)
    # 前舱顶面嵌入式检修盖（随外倾面一起倾斜）
    kit.prism_z(sb, kit.chamfer_rect(4.30, 5.50, 12.70, 13.85, 0.12), 6.590, 6.635, GU)
    kit.prism_z(sb, kit.chamfer_rect(4.42, 5.38, 12.82, 13.73, 0.09), 6.633, 6.677, GU)
    kit.box(sb, 4.62, 5.18, 13.30, 13.42, 6.673, 6.697, BK)
    ob = kit.finish("ENG_upper_mech_01", sb, col, bevel=0.0, seal=True)
    _tilt(ob, M_UP)
    return _keep_bevel(ob, BT["tiny"], segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- A1.A 尾舱（上下分体夹心）
POD_X0, POD_X1 = 6.15, 8.85
POD_Y0, POD_Y1 = 13.70, 20.55
POD_U_Z0, POD_U_Z1 = 0.65, 2.75
POD_L_Z0, POD_L_Z1 = -3.25, -0.75
POD_CH = 0.42                     # 上下装甲块 45° 大切角
WAIST_Y0, WAIST_Y1 = 13.85, 20.45
WAIST_X1 = 8.35                   # 相对上下块 8.85 深退 0.50 m

# v9（R9b）：主箱外侧面二级外凸装甲块 —— 双层阶梯
POD_STEP_X0 = 8.75                # 内嵌起面（咬进内基体 0.10）
POD_STEP_X1 = 8.99                # 外凸面（内基体 8.85 + 0.14）
POD_STEP_SEAM = 0.025             # 25 mm 暗缝边（缝宽 = 缝深）
POD_STEP_Y0, POD_STEP_Y1 = 14.05, 20.20
POD_STEP_ZIN = 0.35               # 上下缘相对内基体各内缩，露出内层大斜肩
POD_STEP_CH = 0.22                # 二级块 YZ 轮廓 45° 切角


def _pod_step_plate(sb, y0, y1, z0, z1):
    """二级外凸装甲块：BK 暗缝底板（全轮廓）+ 四周内缩 25 mm 的 GU 面板，四角 45° 切角。"""
    kit.prism_x(sb, kit.chamfer_rect(y0, y1, z0, z1, POD_STEP_CH),
                POD_STEP_X0, POD_STEP_X1 - POD_STEP_SEAM, BK)
    kit.prism_x(sb, kit.chamfer_rect(y0 + POD_STEP_SEAM, y1 - POD_STEP_SEAM,
                                     z0 + POD_STEP_SEAM, z1 - POD_STEP_SEAM,
                                     max(POD_STEP_CH - POD_STEP_SEAM, 0.02)),
                POD_STEP_X0, POD_STEP_X1, GU)


# ---------------------------------------------------------------- 6. A1.A 上厚装甲块
def build_pod_upper(col):
    # 上厚装甲块 | X 6.15..8.85, Z 0.65..2.75 | 只留 1 条利落二级分缝 + 沉头螺栓（70% 干净留白）
    sec = _oct(POD_X0, POD_X1, POD_U_Z0, POD_U_Z1, POD_CH)
    ob = kit.extrude_y("ENG_pod_upper_01", col, sec, POD_Y0, POD_Y1, GU, bevel=0.0, seal=True)
    # 二级结构分缝 45 mm 宽、70 mm 深 | 位置避开前 1/4 的警示区 | 不切穿上下 45° 大切角
    cut = _cut_box("_CUT_pod_seam", col, 8.780, 8.960, 17.2275, 17.2725, 0.98, 2.42)
    kit.cut(ob, cut)
    # v9 二级阶梯外甲：Y 14.05..20.20，上下各内缩 0.35 露出内层斜肩；对齐原分缝留 45 mm 断口
    sb = kit.SB()
    z0 = POD_U_Z0 + POD_STEP_ZIN
    z1 = POD_U_Z1 - POD_STEP_ZIN
    _pod_step_plate(sb, POD_STEP_Y0, 17.2275, z0, z1)
    _pod_step_plate(sb, 17.2725, POD_STEP_Y1, z0, z1)
    plates = kit.finish("_pod_upper_step", sb, col, bevel=0.0, seal=True)
    ob = _join_objects([ob, plates], "ENG_pod_upper_01")
    _keep_bevel(ob, 0.018, segments=2, angle_deg=40.0)
    return ob


# ---------------------------------------------------------------- 7. A1.A 下厚装甲块
def build_pod_lower(col):
    # 下厚装甲块（A1.A 标识所在块）| Z -3.25..-0.75 | 外立面大面积干净留白，仅下沿防撞棱边
    sb = kit.SB()
    kit.prism_y(sb, _oct(POD_X0, POD_X1, POD_L_Z0, POD_L_Z1, POD_CH), POD_Y0, POD_Y1, GU)
    # 细长防撞棱边：贴 45° 下外切角跨坐，外凸约 70 mm，全长连续
    rail = [(8.470, -3.170), (8.800, -2.840), (8.855, -2.895), (8.525, -3.225)]
    kit.prism_y(sb, rail, POD_Y0 + 0.15, POD_Y1 - 0.10, GU)
    # v9 二级阶梯外甲：整块 Y 14.05..20.20，上下各内缩 0.35；下沿防撞棱边嵌进装甲底缘
    _pod_step_plate(sb, POD_STEP_Y0, POD_STEP_Y1,
                    POD_L_Z0 + POD_STEP_ZIN, POD_L_Z1 - POD_STEP_ZIN)
    ob = kit.finish("ENG_pod_lower_01", sb, col, bevel=0.0, seal=True)
    _keep_bevel(ob, 0.018, segments=2, angle_deg=40.0)
    return ob


# ---------------------------------------------------------------- 8. 深凹细肋腰槽
def build_pod_waist(col):
    # 上下块之间的水平深凹腰槽 | 外表面退至 X 8.35（深 0.50 m）| 黑底 + 6 条水平重工肋 + 2 根竖向拉紧柱
    sb = kit.SB()
    kit.box(sb, POD_X0, WAIST_X1, WAIST_Y0, WAIST_Y1, -0.75, 0.65, BK)
    for zc in (-0.60, -0.40, -0.20, 0.00, 0.20, 0.40):
        z0, z1 = zc - 0.0375, zc + 0.0375
        kit.box(sb, 8.280, 8.430, WAIST_Y0 + 0.10, WAIST_Y1 - 0.10, z0, z1, GU)
        kit.box(sb, 8.430, 8.465, WAIST_Y0 + 0.10, WAIST_Y1 - 0.10,
                zc + 0.012, zc + 0.050, LG)
    for yc in (14.05, 20.25):
        # 竖向拉紧柱：横跨上下块的接缝，两端压进块体 0.13 m
        kit.box(sb, 8.260, 8.870, yc - 0.170, yc + 0.170, -0.88, 0.78, GU)
        kit.box(sb, 8.870, 8.898, yc - 0.055, yc + 0.055, -0.62, 0.52, BK)
        for zz in (-0.80, 0.70):
            kit.box(sb, 8.860, 8.900, yc - 0.170, yc + 0.170, zz - 0.060, zz + 0.060, LG)
    ob = kit.finish("ENG_pod_waist_core_01", sb, col, bevel=0.0, seal=True)
    return _keep_bevel(ob, 0.008, segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 9. 前端上下双叠深进气导流口
FD = {"y0": 13.05, "y1": 13.70, "x0": 6.35, "x1": 8.55, "z0": -3.24, "z1": 2.59, "ch": 0.22}
PORTS = [{"x0": 6.55, "x1": 8.35, "z0": -3.00, "z1": -0.70, "ch": 0.26},
         {"x0": 6.55, "x1": 8.35, "z0": -0.25, "z1": 2.35, "ch": 0.26}]


def build_front_ducts(col):
    # 前端面罩 | Y 13.05..13.70 | 上下两只独立大倒角深进气罩，中间留 0.45 m 清晰暗隙
    sb = kit.SB()
    _plate_holes_y(sb, _oct(FD["x0"], FD["x1"], FD["z0"], FD["z1"], FD["ch"]),
                   [_oct(p["x0"], p["x1"], p["z0"], p["z1"], p["ch"]) for p in PORTS],
                   FD["y0"], FD["y1"], GU)
    plate = kit.finish("ENG_front_ducts_01", sb, col, bevel=0.0, seal=True)

    sb = kit.SB()
    for p in PORTS:
        # 亮钢环唇：扣住罩口，向孔内探 3 mm
        lip_o = _oct(p["x0"] - 0.060, p["x1"] + 0.060,
                     p["z0"] - 0.060, p["z1"] + 0.060, p["ch"] + 0.020)
        lip_i = _oct(p["x0"] + 0.003, p["x1"] - 0.003,
                     p["z0"] + 0.003, p["z1"] - 0.003, p["ch"] - 0.003)
        _ring_poly_y(sb, lip_o, lip_i, 13.030, 13.100, LG)
        # 深黑喉腔套筒：外壁咬进罩体 4 mm，内壁缩 42 mm 形成 0.45 m 深喉
        sl_o = _oct(p["x0"] - 0.004, p["x1"] + 0.004,
                    p["z0"] - 0.004, p["z1"] + 0.004, p["ch"] + 0.004)
        sl_i = _oct(p["x0"] + 0.042, p["x1"] - 0.042,
                    p["z0"] + 0.042, p["z1"] - 0.042, p["ch"] - 0.042)
        _ring_poly_y(sb, sl_o, sl_i, 13.080, 13.560, BK)
        # 深喉底板
        kit.prism_y(sb, _oct(p["x0"] + 0.010, p["x1"] - 0.010,
                            p["z0"] + 0.010, p["z1"] - 0.010, p["ch"] - 0.010),
                    13.530, 13.600, BK)
        # 3 片倾斜导流叶：前高后低，两端埋入腔壁
        for i in range(3):
            zc = p["z0"] + (i + 1) * (p["z1"] - p["z0"]) / 4.0
            pts = [(13.100, zc + 0.160), (13.520, zc - 0.140),
                   (13.520, zc - 0.195), (13.100, zc + 0.105)]
            kit.prism_x(sb, pts, p["x0"] - 0.030, p["x1"] + 0.030, GU)
    detail = kit.finish("_duct_detail", sb, col, bevel=0.0, seal=True)
    ob = _join_objects([plate, detail], "ENG_front_ducts_01")
    return _keep_bevel(ob, 0.018, segments=2, angle_deg=40.0)


# ---------------------------------------------------------------- 10. 台阶厚尾箍
# v9：前端 20.62 -> 20.80（与主箱后壁 20.55 拉开 0.25 暗颈）；顶底 +-3.40 -> +-3.55 强化包箍阶梯
COL = {"y0": 20.80, "y1": 22.90, "x0": 6.15, "x1": 8.88, "z0": -3.55, "z1": 3.55, "ch": 0.45}
NOZ = {"x0": 6.65, "x1": 8.35, "z0": -2.55, "z1": 2.35, "ch": 0.30}


def build_aft_collar(col):
    # 高台阶厚尾箍 | Y 20.80..22.90 | 顶 3.55 高出上块 0.80 m、底 -3.55 | 尾端深凹喷口
    ob = kit.extrude_y("ENG_aft_collar_01", col,
                       _oct(COL["x0"], COL["x1"], COL["z0"], COL["z1"], COL["ch"]),
                       COL["y0"], COL["y1"], GU, bevel=0.0, seal=True)
    # 尾端喷口腔 1.15 m 深（v7 彻底告别浅封平板）
    cut = _cut_prism_y("_CUT_collar_nozzle", col,
                       _oct(NOZ["x0"], NOZ["x1"], NOZ["z0"], NOZ["z1"], NOZ["ch"]),
                       21.75, 22.98)
    kit.cut(ob, cut)
    # 外侧面上部浅浅的斜排气窗口（内部 5 道 30° 短狭缝由 ENG_aft_vents_01 独立嵌入）
    cut = _cut_box("_CUT_collar_vent", col, 8.830, 8.960, 21.15, 22.45, 1.30, 2.90)
    kit.cut(ob, cut)
    # 尾箍外立面 1 条利落竖向二级分缝（不与排气窗口相交）
    cut = _cut_box("_CUT_collar_seam", col, 8.800, 8.960, 20.980, 21.020, -2.88, 2.88)
    kit.cut(ob, cut)

    sb = kit.SB()
    # 2 道 GU 导流框 + 尾口亮钢唇环（深底/衬腔由 ENG_aft_nozzle_01 装配）
    for yy in (22.28, 22.62):
        _ring_poly_y(sb, _oct(NOZ["x0"] - 0.010, NOZ["x1"] + 0.010,
                              NOZ["z0"] - 0.010, NOZ["z1"] + 0.010, NOZ["ch"] + 0.010),
                      _oct(NOZ["x0"] + 0.090, NOZ["x1"] - 0.090,
                           NOZ["z0"] + 0.090, NOZ["z1"] - 0.090, NOZ["ch"] - 0.050),
                      yy, yy + 0.120, GU)
    _ring_poly_y(sb, _oct(NOZ["x0"] - 0.070, NOZ["x1"] + 0.070,
                          NOZ["z0"] - 0.070, NOZ["z1"] + 0.070, NOZ["ch"] + 0.020),
                  _oct(NOZ["x0"] + 0.003, NOZ["x1"] - 0.003,
                       NOZ["z0"] + 0.003, NOZ["z1"] - 0.003, NOZ["ch"] - 0.003),
                  22.860, 22.920, LG)
    # 尾航行红灯（收在台阶尾箍右后上角，随顶面抬升 0.15）
    kit.box(sb, 8.420, 8.680, 22.860, 22.905, 2.980, 3.220, GU)
    kit.cyl_y(sb, 8.550, 3.100, 22.880, 22.925, 0.050, 14, RL)
    detail = kit.finish("_collar_detail", sb, col, bevel=0.0, seal=True)
    ob = _join_objects([ob, detail], "ENG_aft_collar_01")
    return _keep_bevel(ob, 0.014, segments=2, angle_deg=40.0)


# ---------------------------------------------------------------- 10b. 尾箍矩形 2D 矢量喷口总成
def build_aft_nozzle(col):
    # A1.A 尾箍矩形喷口总成 | 1.15 m 深 BK 衬腔 + 上下 TVC 导流板 + 4 片竖向散热鳍 + 深部 EM 格栅
    nz = NOZ
    x0, x1, z0, z1, ch = nz["x0"], nz["x1"], nz["z0"], nz["z1"], nz["ch"]
    sb = kit.SB()
    # 1) BK 八边形衬腔套筒 + BK 深底面（布尔切面不直接外露）
    _ring_poly_y(sb, _oct(x0 - 0.010, x1 + 0.010, z0 - 0.010, z1 + 0.010, ch),
                 _oct(x0 + 0.040, x1 - 0.040, z0 + 0.040, z1 - 0.040, ch - 0.020),
                 21.760, 22.905, BK)
    kit.prism_y(sb, _oct(x0 + 0.012, x1 - 0.012, z0 + 0.012, z1 - 0.012, ch - 0.010),
                21.720, 21.780, BK)
    # 2) 深部发光等离子核心格栅：5 竖 + 3 横（EM，两端咬入衬腔壁）
    for xx in (6.96, 7.22, 7.48, 7.74, 8.00):
        kit.box(sb, xx - 0.040, xx + 0.040, 21.800, 21.880,
                z0 + 0.010, z1 - 0.010, EM)
    for zz in (-1.55, 0.05, 1.65):
        kit.box(sb, x0 + 0.020, x1 - 0.020, 21.800, 21.880,
                zz - 0.040, zz + 0.040, EM)
    # 3) 上下 2 块厚重 2D 矢量偏转导流板（GU，前棱 LG；绕铰轴向内微倾 12°）
    top = [(22.900, 2.360), (23.340, 2.268), (23.340, 2.368), (22.900, 2.460)]
    bot = [(22.900, -2.560), (23.340, -2.468), (23.340, -2.368), (22.900, -2.460)]
    kit.prism_x(sb, top, 6.730, 8.270, GU)
    kit.prism_x(sb, bot, 6.730, 8.270, GU)
    kit.prism_x(sb, [(22.900, 2.372), (22.955, 2.365), (22.955, 2.455), (22.900, 2.462)],
                6.730, 8.270, LG)
    kit.prism_x(sb, [(22.900, -2.462), (22.955, -2.455), (22.955, -2.365), (22.900, -2.372)],
                6.730, 8.270, LG)
    # 4) 4 片竖向重工散热导流鳍（GU，后缘斜切，上下端咬入衬腔壁）
    for xx in (7.09, 7.35, 7.61, 7.87):
        pts = [(22.120, -2.350), (22.120, 2.350), (22.470, 2.350),
               (22.600, 2.200), (22.600, -2.200), (22.470, -2.350)]
        kit.prism_x(sb, pts, xx - 0.026, xx + 0.026, GU)
    return kit.finish("ENG_aft_nozzle_01", sb, col, bevel=0.0, seal=True)


# ---------------------------------------------------------------- 11. 下斜置推进器
# 局部截面绕 pivot(4.65, -3.10) 旋转 28°（R_y(-28°)）：底部向 +X 外倾，与上组构成 X 型。
LO_SEC = [(3.45, -4.30), (3.75, -4.60), (5.55, -4.60), (5.85, -4.30),
          (5.85, -2.15), (5.55, -1.85), (3.75, -1.85), (3.45, -2.15)]
LO_Y0, LO_Y1 = 11.00, 20.60
LO_BORE = (4.65, -3.10)


def build_lower_thruster(col):
    # 下外侧斜置推进器 | Y 11.00..20.60 | 位于 A1.A 尾舱下方并向斜前下探出
    body = kit.extrude_y("ENG_lower_thruster_01", col, LO_SEC, LO_Y0, LO_Y1, GU,
                         bevel=0.0, seal=True)
    _tilt(body, M_LO)
    # 内下角裁掉，形成贴 keel 的竖向安装面（与上组同一 X = 3.55）
    kit.chamfer_plane(body, (CLIP_X, 15.0, -3.0), Vector((-1.0, 0.0, 0.0)))
    # 前低后高的斜底：Y 11.0 处 Z_bot = -4.85，Y 20.6 处收至约 -4.15
    kit.chamfer_plane(body, (3.0, LO_Y0, -4.847), Vector((0.0, 0.65, -9.6)))
    # 前端深凹圆柱喉腔：r 0.95，深 1.40 m
    sb = kit.SB()
    kit.cyl_y(sb, LO_BORE[0], LO_BORE[1], 10.85, 12.40, 0.950, 28, GU)
    cut = kit.finish("_CUT_lower_bore", sb, col, bevel=0.0, seal=False)
    kit.cut(body, cut)
    # v7 尾口：深挖 0.90 m 重工钟形喷腔 + 0.34 m 中央喉井
    # （BK 衬套、隔热肋环与 EM 锥芯由 ENG_lower_nozzle_01 装配，布尔面不直接外露）
    sb = kit.SB()
    _lathe_solid_y(sb, LO_BORE[0], LO_BORE[1],
                   [(0.47, 19.31), (0.47, 19.66), (0.58, 19.72),
                    (0.73, 20.00), (0.89, 20.28), (0.97, 20.72)], 16, BK)
    cut = kit.finish("_CUT_lower_nozzle", sb, col, bevel=0.0, seal=False)
    kit.cut(body, cut)

    # ---- 局部细节（与主体同角旋转）：2 道加强抱箍 + 亮钢环唇 + 深黑喉套 + 内导流环 -
    sb = kit.SB()
    for yc in (13.30, 17.65):
        _ring_poly_y(sb, kit.offset_path(LO_SEC, 0.070),
                     kit.offset_path(LO_SEC, -0.005),
                     yc, yc + 0.140, GU)
        # 抱箍外缘亮钢箍带（跟随主体一起被 X = 3.56 安装面裁平）
        _ring_poly_y(sb, kit.offset_path(LO_SEC, 0.095),
                     kit.offset_path(LO_SEC, 0.045),
                     yc, yc + 0.140, LG)
    _ring_circ_y(sb, LO_BORE[0], LO_BORE[1], 0.940, 1.080, 10.960, 11.100, 28, LG)
    # 喉腔上缘亮钢承力眉条：随下推进器 28° 外倾，正视可直接读出倾角
    kit.prism_x(sb, [(10.965, -1.870), (11.030, -1.870), (11.030, -1.970), (10.965, -1.970)],
                3.60, 5.55, LG)
    _ring_circ_y(sb, LO_BORE[0], LO_BORE[1], 0.875, 0.952, 11.020, 12.360, 28, BK)
    _ring_circ_y(sb, LO_BORE[0], LO_BORE[1], 0.855, 0.950, 11.520, 11.640, 28, GU)
    # 前端外露侧立面：深黑检修面板 + 2 根 GU 横肋 + 亮钢铭牌块（功能：推进器前端检修）
    kit.box(sb, 5.790, 5.870, 11.30, 12.95, -4.10, -2.60, BK)
    kit.box(sb, 5.870, 5.930, 11.35, 12.90, -3.90, -3.78, GU)
    kit.box(sb, 5.870, 5.930, 11.35, 12.90, -3.20, -3.08, GU)
    kit.box(sb, 5.870, 5.930, 11.55, 12.25, -2.95, -2.75, LG)
    kit.cyl_y(sb, LO_BORE[0], LO_BORE[1], 12.300, 12.370, 0.940, 28, BK)
    rings = kit.finish("_lower_detail", sb, col, bevel=0.0, seal=True)
    _tilt(rings, M_LO)
    # 抱箍外缘随主体内下角裁平，避免伸入 keel 包线（略高 10 mm，隐藏于安装面后）
    kit.chamfer_plane(rings, (3.56, 15.0, -3.0), Vector((-1.0, 0.0, 0.0)))

    # ---- 承力支臂（世界坐标）：前端嵌入推进器顶部，后端斜插 ENG_pylon_01 前下角
    sb = kit.SB()
    arm_pts = [(4.15, -2.45), (5.65, -2.45), (5.42, -1.62), (5.28, -0.92),
               (4.52, -0.92), (4.38, -1.62)]
    kit.prism_y(sb, arm_pts, 11.45, 13.20, GU)
    arm = kit.finish("_lower_arm", sb, col, bevel=0.0, seal=True)

    ob = _join_objects([body, rings, arm], "ENG_lower_thruster_01")
    return _keep_bevel(ob, 0.018, segments=2, angle_deg=40.0)


# ---------------------------------------------------------------- 11b. 下推进器钟形喷口总成
def build_lower_nozzle(col):
    # 下斜置推进器钟形喷口总成 | 局部 XZ 构建后随 28° 下外倾轴旋转
    cx, cz = LO_BORE
    # BK 等壁厚钟形衬套：外廓 0.90 m 钟形 -> 0.44 m 喉口 -> 0.34 m 中央喉井
    prof = [(0.440, 19.34), (0.440, 19.68), (0.550, 19.74), (0.700, 20.02),
            (0.860, 20.30), (0.945, 20.60),
            (0.915, 20.60), (0.830, 20.30), (0.670, 20.02),
            (0.520, 19.74), (0.410, 19.68), (0.410, 19.34)]
    sb = kit.SB()
    _lathe_ring_y(sb, cx, cz, prof, 16, BK)
    kit.cyl_y(sb, cx, cz, 19.32, 19.37, 0.470, 16, BK)
    # 2 道耐热隔热肋环（GU，咬入 BK 衬套）
    _ring_circ_y(sb, cx, cz, 0.690, 0.780, 20.08, 20.15, 16, GU)
    _ring_circ_y(sb, cx, cz, 0.820, 0.900, 20.35, 20.42, 16, GU)
    # 居中向前微凸的能量喷射锥芯（EM）+ GU 座环
    _ring_circ_y(sb, cx, cz, 0.400, 0.470, 19.94, 20.00, 16, GU)
    _cone_y(sb, cx, cz, 19.50, 0.060, 19.96, 0.400, 16, EM)
    # 4 道径向导流撑杆（LG）：锥芯座环 -> 钟形壁
    for k in range(4):
        a = math.radians(45.0 + 90.0 * k)
        ca, sa = math.cos(a), math.sin(a)
        w = 0.055
        tx, tz = -sa * w, ca * w
        pts = [(cx + 0.440 * ca + tx, cz + 0.440 * sa + tz),
               (cx + 0.730 * ca + tx, cz + 0.730 * sa + tz),
               (cx + 0.730 * ca - tx, cz + 0.730 * sa - tz),
               (cx + 0.440 * ca - tx, cz + 0.440 * sa - tz)]
        kit.prism_y(sb, pts, 19.95, 20.03, LG)
    # 尾部厚重 GU 外环（45° 外倒角）+ 6 颗唇口螺栓
    _lathe_ring_y(sb, cx, cz,
                  [(0.930, 20.56), (1.020, 20.56), (1.020, 20.66),
                   (0.990, 20.72), (0.930, 20.72)], 16, GU)
    for k in range(6):
        a = math.radians(30.0 + 60.0 * k)
        kit.hex_head(sb, _m_back(cx + 0.975 * math.cos(a), 20.718,
                                 cz + 0.975 * math.sin(a)), 0.044, 0.012, LG)
    ob = kit.finish("ENG_lower_nozzle_01", sb, col, bevel=0.0, seal=True)
    _tilt(ob, M_LO)
    return ob


# ---------------------------------------------------------------- 12. 承力挂架
PY = {"x0": 3.55, "x1": 6.25, "y0": 12.90, "y1": 20.62, "z0": -2.35, "z1": 2.95}


def build_pylon(col):
    # 承力架 | X 3.55..6.25 | 上接斜置推进器、下接斜置推进器、外侧咬进 A1.A 两装甲块
    ob = kit.extrude_y("ENG_pylon_01", col,
                       _oct(PY["x0"], PY["x1"], PY["z0"], PY["z1"], 0.35),
                       PY["y0"], PY["y1"], GU, bevel=0.0, seal=True)
    # 前下 45° 迎流切角 / 后下 45° 收口
    kit.chamfer_plane(ob, (PY["x0"], PY["y0"] + 0.45, PY["z0"] + 0.45),
                      Vector((0.0, -D45, -D45)))
    kit.chamfer_plane(ob, (PY["x0"], PY["y1"] - 0.35, PY["z0"] + 0.35),
                      Vector((0.0, D45, -D45)))
    # 前立面重工承力骨架：3 根 GU 竖肋（最前 12.870）+ 2 道连续亮钢横梁（再前 12.845）+ 2 条深黑格槽
    sb = kit.SB()
    for (x0, x1) in ((3.98, 4.16), (4.62, 4.80), (5.50, 5.68)):
        kit.box(sb, x0, x1, PY["y0"] - 0.030, PY["y0"] + 0.090, -1.62, 2.45, GU)
    for (z0, z1) in ((2.08, 2.30), (-1.52, -1.30)):
        kit.box(sb, 4.96, 5.44, PY["y0"] - 0.020, PY["y0"] + 0.060, z0, z1, BK)
    for (z0, z1) in ((0.10, 0.24), (1.60, 1.74)):
        kit.box(sb, 3.80, 6.00, PY["y0"] - 0.055, PY["y0"] + 0.055, z0, z1, LG)
    detail = kit.finish("_pylon_detail", sb, col, bevel=0.0, seal=True)
    ob = _join_objects([ob, detail], "ENG_pylon_01")
    return _keep_bevel(ob, 0.022, segments=2, angle_deg=40.0)


# ---------------------------------------------------------------- 13. 外露双管束
def build_pipes(col):
    # 主舱与上推进器沟槽间的双管液压/冷却管束 | 4 组鞍座 + 亮钢抱箍 | 两端 GU 接入块
    sb = kit.SB()
    y0, y1 = 13.95, 20.15
    kit.cyl_y(sb, 6.000, 3.280, y0 + 0.002, y1 - 0.002, 0.060, 14, GU)
    kit.cyl_y(sb, 6.000, 3.500, y0 + 0.002, y1 - 0.002, 0.042, 14, LG)
    for (ya, yb) in ((y0, y0 + 0.14), (y1 - 0.14, y1)):
        kit.box(sb, 5.860, 6.130, ya, yb, 3.15, 3.62, GU)
        kit.cyl_y(sb, 6.000, 3.280, ya + 0.02, yb - 0.02, 0.078, 14, LG)
    for yc in (14.60, 16.20, 17.80, 19.40):
        kit.box(sb, 5.880, 6.120, yc - 0.050, yc + 0.050, 2.600, 3.222, GU)
        kit.box(sb, 5.900, 6.100, yc - 0.045, yc + 0.045, 3.340, 3.458, GU)
        _ring_circ_y(sb, 6.000, 3.280, 0.058, 0.078, yc - 0.025, yc + 0.025, 14, LG)
        _ring_circ_y(sb, 6.000, 3.500, 0.040, 0.058, yc - 0.022, yc + 0.022, 14, LG)
    ob = kit.finish("ENG_pipes_01", sb, col, bevel=0.0, seal=True)
    return _keep_bevel(ob, 0.008, segments=2, angle_deg=50.0)


# ---------------------------------------------------------------- 14. 主缝内衬 / 深腔底衬
def build_seam_collar(col):
    # 三处深黑衬件：上舱 40 mm 主缝挡板 / 进气深腔底衬 / A1.A 与尾箍接缝黑衬
    sb = kit.SB()
    backer = kit.offset_path(UP_SEC, -0.070)
    kit.prism_y(sb, _up_pts(backer),
                UP_Y_SPLIT - HS - 0.005, UP_Y_SPLIT + HS + 0.005, BK)
    liner = [(4.02, 3.34), (5.94, 3.34), (5.94, 6.21), (4.02, 6.21)]
    kit.prism_y(sb, _up_pts(liner), 12.420, 12.520, BK)
    # v9 独立暗颈：主箱后壁 20.55 与尾箍前端 20.80 之间 0.25 m 深槽内缩 0.30 m 的深黑连接颈
    kit.box(sb, 6.300, 8.700, POD_Y1 - 0.010, COL["y0"] + 0.060,
            POD_L_Z0 + 0.005, POD_U_Z1 - 0.005, BK)
    ob = kit.finish("ENG_seam_collar_01", sb, col, bevel=0.0, seal=True)
    # 上舱内衬随主体一起在 X = 3.55 裁平，避免伸进 SPD_keel 包线
    kit.chamfer_plane(ob, (CLIP_X, 15.0, 4.0), Vector((-1.0, 0.0, 0.0)))
    return ob


# ---------------------------------------------------------------- 15. 尾箍斜排气狭缝嵌入件
def build_aft_vents(col):
    # 5 道 30° 斜向短排气狭缝 | 嵌在尾箍外侧凹窗底面上 | 纯黑薄片，不挂倒角
    sb = kit.SB()
    for k in range(5):
        zc = 1.50 + 0.17 * k
        pts = [(21.30, zc + 0.168), (21.92, zc - 0.168),
               (21.92, zc - 0.184), (21.30, zc + 0.152)]
        kit.prism_x(sb, pts, 8.826, 8.836, BK)
    return kit.finish("ENG_aft_vents_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 16. 克制的结构螺栓
def build_bolts(col):
    # 上块 6 / 下块 4 / 腰槽拉紧柱 8 / 导流口罩 4 / 承力架 4 / 上外构 8 / 下环唇 6 / 尾箍唇框 8 = 48 颗，全部 LG，不挂倒角
    sb = kit.SB()
    af, rise = L3["bolt_af"], L3["bolt_rise"]
    # v9：上下块外立面螺栓移到二级装甲外表面 8.99（20.20 -> 20.05 避开装甲端缘）
    for y in (14.30, 15.50, 16.70, 18.10, 19.20, 20.05):
        kit.hex_head(sb, _m_side(POD_STEP_X1, y, 2.15), af, rise, LG)
    for y in (14.60, 16.40, 18.20, 20.00):
        kit.hex_head(sb, _m_side(POD_STEP_X1, y, -2.55), af, rise, LG)
    for yc in (14.05, 20.25):
        for sy in (-0.090, 0.090):
            for zc in (0.70, -0.80):
                kit.hex_head(sb, _m_side(8.900, yc + sy, zc), af, rise, LG)
    for (x, z) in ((6.80, 2.50), (8.10, 2.50), (6.80, -3.15), (8.10, -3.15)):
        kit.hex_head(sb, _m_front(x, FD["y0"], z), af, rise, LG)
    # 承力架 3 根竖肋上的 4 颗结构螺栓（面朝 -Y）
    for (x, z) in ((4.07, 0.72), (4.07, -1.18), (5.59, 0.72), (5.59, -1.18)):
        kit.hex_head(sb, _m_front(x, PY["y0"] - 0.032, z), af, rise, LG)
    # 上推进器外构 8 颗（局部朝 +X，随 28° 外倾一起旋到世界）
    for (y, z) in ((17.45, 4.98), (17.45, 5.52), (20.75, 4.98), (20.75, 5.52)):
        kit.hex_head(sb, M_UP @ _m_side(6.335, y, z), af, rise, LG)
    for (y, z) in ((11.95, 3.60), (11.95, 5.78), (15.30, 3.60), (15.30, 5.78)):
        kit.hex_head(sb, M_UP @ _m_side(6.275, y, z), af, rise, LG)
    # 下推进器喉腔环唇 6 颗（位置随 M_LO 旋到外倾姿态）
    for k in range(6):
        a = math.radians(60.0 * k + 15.0)
        lx = 4.65 + 1.060 * math.cos(a)
        lz = -3.10 + 1.060 * math.sin(a)
        w = M_LO @ Vector((lx, 10.960, lz))
        kit.hex_head(sb, _m_front(w.x, 10.960, w.z), af, rise, LG)
    nc = NOZ
    for (x, z) in ((nc["x0"] - 0.110, nc["z0"] - 0.110),
                   (nc["x1"] + 0.110, nc["z0"] - 0.110),
                   (nc["x0"] - 0.110, nc["z1"] + 0.110),
                   (nc["x1"] + 0.110, nc["z1"] + 0.110),
                   (0.5 * (nc["x0"] + nc["x1"]), nc["z0"] - 0.110),
                   (0.5 * (nc["x0"] + nc["x1"]), nc["z1"] + 0.110),
                   (nc["x0"] - 0.110, 0.5 * (nc["z0"] + nc["z1"])),
                   (nc["x1"] + 0.110, 0.5 * (nc["z0"] + nc["z1"]))):
        kit.hex_head(sb, _m_back(x, COL["y1"], z), af, rise, LG)
    return kit.finish("ENG_bolts_01", sb, col, bevel=0.0, seal=False)


# ---------------------------------------------------------------- 自检
def _report(names):
    objs = [bpy.data.objects[n] for n in names]
    a = kit.audit_objects(objs)
    dg = bpy.context.evaluated_depsgraph_get()
    tris = {}
    boxes = {}
    em_faces = {}
    for ob in objs:
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        tris[ob.name] = sum(max(len(f.vertices) - 2, 0) for f in me.polygons)
        em = 0
        for f in me.polygons:
            mi = f.material_index
            if (mi < len(me.materials) and me.materials[mi]
                    and me.materials[mi].name == "M_Emissive_Core"):
                em += 1
        if em:
            em_faces[ob.name] = em
        vs = [obe.matrix_world @ v.co for v in me.vertices]
        if vs:
            boxes[ob.name] = [[round(min(v[i] for v in vs), 4) for i in range(3)],
                              [round(max(v[i] for v in vs), 4) for i in range(3)]]
        obe.to_mesh_clear()

    def _slice_top(nm, y0, y1):
        """取对象在 Y 窗口内的最高点（用于读侧视顶线）。"""
        ob = bpy.data.objects.get(nm)
        if ob is None:
            return None
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        zs = []
        for v in me.vertices:
            p = obe.matrix_world @ v.co
            if y0 <= p.y <= y1:
                zs.append(p.z)
        obe.to_mesh_clear()
        return round(max(zs), 4) if zs else None

    def _obj_verts(nm):
        """求值后全部世界坐标顶点。"""
        ob = bpy.data.objects.get(nm)
        if ob is None:
            return []
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh()
        vs = [obe.matrix_world @ v.co for v in me.vertices]
        obe.to_mesh_clear()
        return vs

    def _rng(vs, pred, axis):
        vals = [v[axis] for v in vs if pred(v)]
        return [round(min(vals), 4), round(max(vals), 4)] if vals else None

    # v9（R9b）：冻结件基线（v8 无头实测）与双层阶梯 / 暗颈 / 包箍阶梯判据
    v9_base = {
        "ENG_upper_aft_01": [[3.55, 15.335, 2.3999], [6.711, 21.46, 6.7075]],
        "ENG_upper_nozzle_01": [[3.7222, 21.0, 3.3141], [6.0592, 22.66, 5.6511]],
        "ENG_lower_nozzle_01": [[3.6347, 19.32, -4.1153], [5.6653, 20.73, -2.0847]],
        "ENG_aft_nozzle_01": [[6.64, 21.72, -2.56], [8.36, 23.34, 2.462]],
    }
    pu_v = _obj_verts("ENG_pod_upper_01")
    pl_v = _obj_verts("ENG_pod_lower_01")
    nk_v = _obj_verts("ENG_seam_collar_01")
    v9 = {
        "pod_upper_box": boxes.get("ENG_pod_upper_01"),
        "pod_lower_box": boxes.get("ENG_pod_lower_01"),
        "aft_collar_box": boxes.get("ENG_aft_collar_01"),
        "pod_upper_step_x": round(max(v.x for v in pu_v), 4) if pu_v else None,
        "pod_upper_outer_y": _rng(pu_v, lambda v: v.x >= 8.95, 1),
        "pod_upper_inner_x": (round(max(v.x for v in pu_v if v.y < 14.0), 4)
                              if any(v.y < 14.0 for v in pu_v) else None),
        "pod_lower_step_x": round(max(v.x for v in pl_v), 4) if pl_v else None,
        "pod_lower_outer_y": _rng(pl_v, lambda v: v.x >= 8.95, 1),
        "pod_lower_inner_x": (round(max(v.x for v in pl_v if v.y < 14.0), 4)
                              if any(v.y < 14.0 for v in pl_v) else None),
        "neck_x_max": round(max(v.x for v in nk_v), 4) if nk_v else None,
        "step_out": round(POD_STEP_X1 - POD_X1, 4),
        "neck_gap": round(COL["y0"] - POD_Y1, 4),
        "collar_rise": round(COL["z1"] - POD_U_Z1, 4),
        "collar_drop": round(POD_L_Z0 - COL["z0"], 4),
        "frozen_drift": {},
    }
    for nm, bb in v9_base.items():
        nb = boxes.get(nm)
        v9["frozen_drift"][nm] = (None if not nb else
                                  round(max(abs(nb[i][j] - bb[i][j])
                                            for i in (0, 1) for j in range(3)), 6))
    pub, plb, ccb = v9["pod_upper_box"], v9["pod_lower_box"], v9["aft_collar_box"]
    v9["ok"] = bool(
        pub and abs(pub[1][0] - POD_STEP_X1) <= 1e-4
        and abs(pub[1][2] - POD_U_Z1) <= 0.03 and abs(pub[0][2] - POD_U_Z0) <= 0.03
        and plb and abs(plb[1][0] - POD_STEP_X1) <= 1e-4
        and abs(plb[1][2] - POD_L_Z1) <= 0.03 and abs(plb[0][2] - POD_L_Z0) <= 0.03
        and ccb and abs(ccb[0][1] - COL["y0"]) <= 0.03
        and abs(ccb[0][2] - COL["z0"]) <= 0.03 and abs(ccb[1][2] - COL["z1"]) <= 0.05
        and abs(v9["step_out"] - 0.14) <= 1e-6
        and abs(v9["neck_gap"] - 0.25) <= 1e-6
        and abs(v9["collar_rise"] - 0.80) <= 1e-6
        and abs(v9["collar_drop"] - 0.30) <= 1e-6
        and v9["pod_upper_step_x"] is not None and abs(v9["pod_upper_step_x"] - POD_STEP_X1) <= 1e-4
        and v9["pod_lower_step_x"] is not None and abs(v9["pod_lower_step_x"] - POD_STEP_X1) <= 1e-4
        and v9["pod_upper_outer_y"] is not None
        and abs(v9["pod_upper_outer_y"][0] - POD_STEP_Y0) <= 0.03
        and abs(v9["pod_upper_outer_y"][1] - POD_STEP_Y1) <= 0.03
        and v9["pod_lower_outer_y"] is not None
        and abs(v9["pod_lower_outer_y"][0] - POD_STEP_Y0) <= 0.03
        and abs(v9["pod_lower_outer_y"][1] - POD_STEP_Y1) <= 0.03
        and v9["pod_upper_inner_x"] is not None and abs(v9["pod_upper_inner_x"] - POD_X1) <= 0.03
        and v9["pod_lower_inner_x"] is not None and abs(v9["pod_lower_inner_x"] - POD_X1) <= 0.03
        and v9["neck_x_max"] is not None and abs(v9["neck_x_max"] - 8.70) <= 1e-4
        and all(v is not None and v <= 1e-4 for v in v9["frozen_drift"].values())
    )
    v8 = {
        # 平顶平台中间无顶点，直接读逐件 bbox 最高点（侧视最高点即内上棱）
        "collar_flat_top": boxes.get("ENG_upper_fwd_01", [None, [None] * 3])[1][2],
        "vnotch_rear": _slice_top("ENG_upper_fwd_01", 15.33, 15.37),
        "cowl_front_vnotch": _slice_top("ENG_upper_aft_01", 15.43, 15.47),
        "cowl_platform_top": boxes.get("ENG_upper_aft_01", [None, [None] * 3])[1][2],
        "cowl_tail_top": _slice_top("ENG_upper_aft_01", 21.44, 21.48),
        "cowl_tail_y": boxes.get("ENG_upper_aft_01", [None, [None] * 3])[1][1],
        "nozzle_bbox": boxes.get("ENG_upper_nozzle_01"),
    }
    nb = v8["nozzle_bbox"]
    base_nb = [[3.7222, 21.0, 3.3141], [6.0592, 22.66, 5.6511]]
    v8["nozzle_drift"] = (None if not nb else
                          round(max(abs(nb[i][j] - base_nb[i][j])
                                    for i in (0, 1) for j in range(3)), 6))
    v8["ok"] = bool(
        v8["collar_flat_top"] is not None and abs(v8["collar_flat_top"] - V8["z_collar"]) <= 0.02
        and v8["vnotch_rear"] is not None and abs(v8["vnotch_rear"] - V8["z_vnotch"]) <= 0.03
        and v8["cowl_front_vnotch"] is not None and abs(v8["cowl_front_vnotch"] - V8["z_vnotch"]) <= 0.03
        and v8["cowl_platform_top"] is not None and abs(v8["cowl_platform_top"] - V8["z_cowl"]) <= 0.02
        and v8["cowl_tail_top"] is not None and abs(v8["cowl_tail_top"] - V8["z_cowl_rear_end"]) <= 0.03
        and v8["cowl_tail_y"] is not None and abs(v8["cowl_tail_y"] - V8["y_cowl_rear_cut"][1]) <= 0.03
        and v8["nozzle_drift"] is not None and v8["nozzle_drift"] <= 1e-4
        and a["bbox"][0][0] >= 3.55 - 1e-6
    )

    def _w(m, x, z):
        v = m @ Vector((x, 0.0, z))
        return (v.x, v.z)

    eq_up = all(abs(_w(M_UP, x, z)[0] - tilt_up_xz(x - PIV_UP[0], z - PIV_UP[1])[0]) < 1e-4
                and abs(_w(M_UP, x, z)[1] - tilt_up_xz(x - PIV_UP[0], z - PIV_UP[1])[1]) < 1e-4
                for (x, z) in UP_SEC)
    eq_lo = all(abs(_w(M_LO, x, z)[0] - tilt_lo_xz(x - PIV_LO[0], z - PIV_LO[1])[0]) < 1e-4
                and abs(_w(M_LO, x, z)[1] - tilt_lo_xz(x - PIV_LO[0], z - PIV_LO[1])[1]) < 1e-4
                for (x, z) in LO_SEC)
    up_w = [round(v, 3) for p in UP_SEC for v in tilt_up_xz(p[0] - PIV_UP[0], p[1] - PIV_UP[1])]
    lo_w = [round(v, 3) for p in LO_SEC for v in tilt_lo_xz(p[0] - PIV_LO[0], p[1] - PIV_LO[1])]
    up_dx = round((4.70 + 0.0 * math.cos(TILT) + 1.0 * math.sin(TILT)) - 4.70, 4)
    lo_dx = round((4.65 + 0.0 * math.cos(TILT) - (-1.0) * math.sin(TILT)) - 4.65, 4)
    out = dict(a)
    out.update({
        "tilt_eq_up": bool(eq_up),
        "tilt_eq_lo": bool(eq_lo),
        "up_tilt_dx_at_top": up_dx,
        "lo_tilt_dx_at_bottom": lo_dx,
        "up_sec_world": up_w,
        "lo_sec_world": lo_w,
        "tris_per_object": tris,
        "boxes": boxes,
        "em_faces": em_faces,
        "em_nozzles": sorted(em_faces),
        "mirror": [o.name for o in objs if any(m.type == "MIRROR" for m in o.modifiers)],
        "mods": {o.name: [m.type for m in o.modifiers] for o in objs},
        "x_ok": bool(a["bbox"] and a["bbox"][0][0] >= 3.55 - 1e-6 and a["bbox"][1][0] <= 9.10),
        "tris_ok": bool(a["tris"] <= 38000),
        "nozzles_ok": bool(len(em_faces) >= 3),
        "topology_ok": bool(a["nonmanifold"] == 0 and a["degenerate"] == 0 and not a["bad_slots"]),
        "v8": v8,
        "v9": v9,
    })
    print("DSH_ENG_AUDIT " + json.dumps(out, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- 入口
def build(ctx):
    col = ctx["collection"]
    made = []
    made.append(build_upper_fwd(col))
    made.append(build_upper_aft(col))
    made.append(build_upper_nozzle(col))
    made.append(build_upper_mech(col))
    made.append(build_intake_vanes(col))
    made.append(build_top_grille(col))
    made.append(build_pod_upper(col))
    made.append(build_pod_lower(col))
    made.append(build_pod_waist(col))
    made.append(build_front_ducts(col))
    made.append(build_aft_collar(col))
    made.append(build_aft_nozzle(col))
    made.append(build_aft_vents(col))
    made.append(build_lower_thruster(col))
    made.append(build_lower_nozzle(col))
    made.append(build_pylon(col))
    made.append(build_pipes(col))
    made.append(build_seam_collar(col))
    made.append(build_bolts(col))

    for ob, w, seg, ang in BEVELS:
        kit.add_bevel(ob, w, segments=seg, angle_deg=ang)
    BEVELS.clear()
    names = [o.name for o in made]
    _report(names)
    return names

