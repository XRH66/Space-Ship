"""MID_plate v10：按装配链构建。每个件都有功能/位置/固定方式。"""
import bpy, bmesh, math, json, os, sys
import numpy as np
sys.path.insert(0, r'X:\General-Project\Space-Ship')
sys.path.insert(0, r'C:\Users\13179\.dsh\skills\blender-reference-modeling\scripts')
import spec
from modules.ship_kit import find_principled
import parts, support
from mathutils import Vector

OUT = r"X:\General-Project\Space-Ship\renders\preview"
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes):
    bpy.data.meshes.remove(m)

def mat(n, c, r=0.5, mt=0.0):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = find_principled(m.node_tree)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = r
    b.inputs["Metallic"].default_value = mt
    return m

M_O1 = mat("M_Armor_Orange", (0.665, 0.238, 0.046), 0.42, 0.2)
M_LAY1 = mat("M_Armor_Layer1", (0.560, 0.196, 0.038), 0.46, 0.2)
M_LAY2 = mat("M_Armor_Layer2", (0.735, 0.286, 0.060), 0.38, 0.2)
M_O2 = mat("M_Armor_Orange_B", (0.600, 0.212, 0.040), 0.46, 0.2)
M_GUN = mat("M_Gunmetal_Frame", (0.115, 0.115, 0.125), 0.38, 0.85)
M_GUN2 = mat("M_Gunmetal_B", (0.058, 0.058, 0.066), 0.42, 0.9)
M_STEEL = mat("M_Steel_Exposed", (0.44, 0.44, 0.46), 0.24, 1.0)
M_WHT = mat("M_Decal_Stripe", (0.78, 0.77, 0.74), 0.5, 0.0)

Y0 = spec.y_of(0.245); LEN = spec.y_of(0.690) - Y0
Z0 = -2.75; HGT = 5.9
XS = spec.W_BODY / 2.0

def hull(u, v):
    t = (u - Y0) / LEN
    return np.array([XS + 0.10 * math.sin(math.pi * min(max(t,0.0),1.0)) - 0.05*((v-Z0)/HGT), u, v])
surf = support.Surface(hull)

POLYS = []
def emit(ps, tag=None):
    "保留每个面自带的 tag；只有单面元组时用传入的 tag 兜底"
    for p in ps:
        v = np.asarray(p[0], float)
        t = p[1] if (len(p) > 1 and p[1]) else (tag or "misc")
        POLYS.append((v, t))

# ================= 01 骨架背板（承力层，装甲坐在它上面） =================
bs = [hull(Y0+0.02, Z0+0.02), hull(Y0+LEN-0.02, Z0+0.02),
      hull(Y0+LEN-0.02, Z0+HGT-0.02), hull(Y0+0.02, Z0+HGT-0.02)]
emit([(np.array(bs[::-1]), "back")] + parts.quads([p - np.array([0.14,0,0]) for p in bs], bs, "backside"), "back")

# ================= 02 主装甲 5 块（防护层） =================
ARMOR = [
  ("fwd",    [(0.00,0.00),(3.10,0.00),(3.10,2.00),(2.30,2.80),(0.00,2.80)], 0.000, 0.055, -2.2, (0.0, 0.0)),
  ("fwd_up", [(0.02,2.84),(2.32,2.84),(3.10,3.64),(3.10,5.88),(0.02,5.88)], 0.012, 0.045, 1.8, (0.0, 0.0)),
  ("mid_up", [(3.12,2.82),(3.12,5.90),(13.30,5.90),(13.30,2.30),(11.60,2.30),(11.60,2.82)], 0.006, 0.050, -1.4, (-1.60, 0.0)),
  ("mid_lo", [(3.12,0.00),(11.58,0.00),(11.58,2.80),(3.12,2.80)], 0.004, 0.048, 2.6, (1.20, 0.0)),
  ("mid_lo2",[(11.60,0.00),(13.30,0.00),(13.30,2.28),(11.60,2.28)], 0.008, 0.048, 1.2, (0.0, 0.0)),
  ("aft",    [(13.32,0.00),(LEN,0.00),(LEN,4.60),(LEN-1.00,5.90),(13.32,5.90)], 0.016, 0.052, -1.9, (0.0, 0.90)),
]

def taper_layer(pts_uv, xoff, z_from, z_thick, scale, taper, tag, shift=(0.0, 0.0)):
    "层叠梯形厚板；shift=(du,dv) 让叠板在板面内偏置，腾出功能带"
    P = [hull(spec.y_of(0.245) + u, -2.75 + v) + np.array([xoff, 0, 0]) for (u, v) in pts_uv]
    c = np.mean(P, axis=0)
    aim = c + np.array([0.0, shift[0], shift[1]])
    n = np.array([1.0, 0.0, 0.0])
    base = [aim + (p - c) * scale + n * z_from for p in P]
    top = [aim + (p - c) * scale * taper + n * (z_from + z_thick) for p in P]
    out = [(np.array(base[::-1]), tag)]
    out += parts.quads(base, top, tag)
    out.append((np.array(top), tag))
    return out

RESP_X = 9.30
HU = spec.HUMAN
SD = spec.STANDARD
TH = SD["armor_t"]
BOLT_PITCH = SD["bolt_pitch"]
def armor_polys(pts_uv, xoff, border, tilt=0.0):
    P = [hull(Y0+u, Z0+v) + np.array([xoff,0,0]) for (u,v) in pts_uv]
    # 绕 Y 轴微倾，制造板间面差（真实装甲贴合船体的必然结果）
    if abs(tilt) > 1e-6:
        c0 = np.mean(P, axis=0)
        a = math.radians(tilt)
        ca, sa = math.cos(a), math.sin(a)
        Q = []
        for p in P:
            d = p - c0
            Q.append(c0 + np.array([d[0]*ca - d[2]*sa, d[1], d[0]*sa + d[2]*ca]))
        P = Q
    n = np.cross(P[1]-P[0], P[3]-P[0]); n /= np.linalg.norm(n)
    if n[0] < 0: n = -n
    front = [p + n*TH for p in P]
    c = np.mean(front, axis=0)
    inner = [c + (p-c)*(1.0-border) for p in front]
    sunk = [p - n*0.026 for p in inner]
    out = [(np.array(P[::-1]), "aside")]
    out += parts.quads(P, front, "aside")
    out += parts.quads(front, inner, "ainset")
    out += parts.quads(inner, sunk, "astep")
    out.append((np.array(sunk), "aface"))
    return out, n, P

PLATES = []
# 叠板：bbox + 黄金分割切分，块间留 20mm 真缝（顺着结构方向）
STACKS = {
  # 每块甲板一整块叠板（不切分、不切角）：最干净的基础状态
  "fwd":     {"lv": 1, "cells": [[(0.50,0.38),(2.62,0.38),(2.62,2.42),(0.50,2.42)]]},
  "fwd_up":  {"lv": 1, "cells": [[(0.44,3.18),(2.66,3.18),(2.66,5.52),(0.44,5.52)]]},
  "mid_up":  {"lv": 1, "cells": [[(3.52,2.70),(9.42,2.70),(9.42,5.60),(3.52,5.60)]]},
  # mid_lo：环带（中间开洞给百叶），四个边条各为一整块
  "mid_lo":  {"lv": 1, "cells": [
      [(6.05,0.32),(11.26,0.32),(11.26,0.58),(6.05,0.58)],
      [(6.05,2.22),(11.26,2.22),(11.26,2.46),(6.05,2.46)],
      [(6.05,0.58),(7.15,0.58),(7.15,2.22),(6.05,2.22)],
      [(9.35,0.58),(11.26,0.58),(11.26,2.22),(9.35,2.22)],
  ]},
  "mid_lo2": {"lv": 1, "cells": [[(11.78,0.22),(13.12,0.22),(13.12,2.06),(11.78,2.06)]]},
  # aft：环带（同上），百叶嵌在洞中
  "aft":     {"lv": 1, "cells": [
      [(14.05,2.62),(19.52,2.62),(19.52,3.05),(14.05,3.05)],
      [(14.05,5.25),(19.52,5.25),(19.52,5.64),(14.05,5.64)],
      [(14.05,3.05),(15.45,3.05),(15.45,5.25),(14.05,5.25)],
      [(18.35,3.05),(19.52,3.05),(19.52,5.25),(18.35,5.25)],
  ]},
}
GOLDEN_GAP = 0.020

def cut_poly(pts, a, b):
    "用直线 ab 切凸/凹多边形，返回 (正侧, 负侧)"
    dx, dy = b[0]-a[0], b[1]-a[1]
    def side(p):
        return dx * (p[1]-a[1]) - dy * (p[0]-a[0])
    left, right = [], []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i+1) % n]
        sp, sq = side(p), side(q)
        if sp >= -1e-9:
            left.append(p)
        if sp <= 1e-9:
            right.append(p)
        if (sp > 1e-9 and sq < -1e-9) or (sp < -1e-9 and sq > 1e-9):
            t = sp / (sp - sq)
            ip = (p[0] + (q[0]-p[0])*t, p[1] + (q[1]-p[1])*t)
            left.append(ip)
            right.append(ip)
    return left, right


def split_with_gap(pts, a, b, gap):
    "沿直线 ab 把多边形切成两块，两侧各退 gap/2 → 形成真缝；两块都保留原轮廓"
    dx, dy = b[0]-a[0], b[1]-a[1]
    L = math.hypot(dx, dy)
    if L < 1e-9:
        return [pts]
    nx, ny = -dy / L, dx / L
    h = gap * 0.5
    a1 = (a[0] + nx*h, a[1] + ny*h)
    b1 = (b[0] + nx*h, b[1] + ny*h)
    a2 = (a[0] - nx*h, a[1] - ny*h)
    b2 = (b[0] - nx*h, b[1] - ny*h)
    left, _ = cut_poly(pts, a1, b1)
    _, right = cut_poly(pts, a2, b2)
    return [p for p in (left, right) if len(p) >= 3]


def split_strips(pts, axis, n, gap):
    "沿指定轴把多边形 bbox 切成 n 条，条间留 gap 的真缝（用于上层面板线）"
    us = [p[0] for p in pts]; vs = [p[1] for p in pts]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    out = []
    span = (u1 - u0) if axis == 'u' else (v1 - v0)
    if span < 0.45 or n < 2:
        return [pts]
    step = span / n
    for i in range(n):
        a = (u0 if axis == 'u' else v0) + i * step + (gap * 0.5 if i > 0 else 0.0)
        b = (u0 if axis == 'u' else v0) + (i + 1) * step - (gap * 0.5 if i < n - 1 else 0.0)
        if axis == 'u':
            out.append([(a, v0), (b, v0), (b, v1), (a, v1)])
        else:
            out.append([(u0, a), (u1, a), (u1, b), (u0, b)])
    return out


def chamfer_poly(pts, cuts):
    "按每个角给定的切角量削掉尖角；cuts[i]=0 表示保留直角"
    n = len(pts)
    out = []
    for i in range(n):
        p = pts[i]
        c = cuts[i] if i < len(cuts) else 0.0
        if c <= 1e-6:
            out.append((p[0], p[1]))
            continue
        a = pts[(i-1) % n]
        b = pts[(i+1) % n]
        d1 = (a[0]-p[0], a[1]-p[1]); L1 = math.hypot(*d1)
        d2 = (b[0]-p[0], b[1]-p[1]); L2 = math.hypot(*d2)
        if L1 < 1e-6 or L2 < 1e-6:
            out.append((p[0], p[1]))
            continue
        c1 = min(c, L1 * 0.40)
        c2 = min(c, L2 * 0.40)
        out.append((p[0] + d1[0]/L1*c1, p[1] + d1[1]/L1*c1))
        out.append((p[0] + d2[0]/L2*c2, p[1] + d2[1]/L2*c2))
    return out

def auto_chamfer(pts, seed):
    "按结构决定切角：长边端点切、短边不切、凹角不切；带固定种子的随机"
    import random as _r
    rnd = _r.Random(seed)
    n = len(pts)
    cuts = []
    for i in range(n):
        a = pts[(i-1) % n]; p = pts[i]; b = pts[(i+1) % n]
        l1 = math.hypot(p[0]-a[0], p[1]-a[1])
        l2 = math.hypot(b[0]-p[0], b[1]-p[1])
        m = min(l1, l2)
        # 凹角（拐向相反）不切，避免破坏结构连续性
        cross = (p[0]-a[0])*(b[1]-p[1]) - (p[1]-a[1])*(b[0]-p[0])
        if cross < 0:
            cuts.append(0.0)
            continue
        if m < 0.42:
            cuts.append(0.0)
            continue
        prob = 0.55 if m > 0.9 else 0.35
        cuts.append(min(m * rnd.uniform(0.10, 0.17), 0.16) if rnd.random() < prob else 0.0)
    return cuts   # 分块之间的真缝

def frame_layer(ob, hb, xoff, z_from, z_thick, tag, taper=0.965):
    "带洞的叠板：外框 ob=(u0,v0,u1,v1)，洞口 hb 同格式；拆成上下左右四块围成框"
    ou0, ov0, ou1, ov1 = ob
    hu0, hv0, hu1, hv1 = hb
    parts_ = [
        (ou0, ov0, ou1, hv0),   # 下条
        (ou0, hv1, ou1, ov1),   # 上条
        (ou0, hv0, hu0, hv1),   # 左条
        (hu1, hv0, ou1, hv1),   # 右条
    ]
    out = []
    for (a0, b0, a1, b1) in parts_:
        if (a1 - a0) < 0.02 or (b1 - b0) < 0.02:
            continue
        out += explicit_layer([(a0, b0), (a1, b0), (a1, b1), (a0, b1)],
                              xoff, z_from, z_thick, taper, tag)
    return out   # 分块之间的真缝

def golden_cells(box, axis, fracs, gap, inset=0.0):
    "把 bbox 按 fracs 切开，段间留 gap 的缝"
    u0, v0, u1, v1 = box
    cells = []
    for i in range(len(fracs) - 1):
        a, b = fracs[i], fracs[i + 1]
        g0 = gap * 0.5 if i > 0 else 0.0
        g1 = gap * 0.5 if i < len(fracs) - 2 else 0.0
        if axis == 'u':
            s0 = u0 + (u1 - u0) * a + g0 + inset
            s1 = u0 + (u1 - u0) * b - g1 - inset
            cells.append([(s0, v0 + inset), (s1, v0 + inset), (s1, v1 - inset), (s0, v1 - inset)])
        else:
            s0 = v0 + (v1 - v0) * a + g0 + inset
            s1 = v0 + (v1 - v0) * b - g1 - inset
            cells.append([(u0 + inset, s0), (u1 - inset, s0), (u1 - inset, s1), (u0 + inset, s1)])
    return cells

def explicit_layer(pts_uv, xoff, z_from, z_thick, taper, tag):
    P = [hull(spec.y_of(0.245) + u, -2.75 + v) + np.array([xoff, 0, 0]) for (u, v) in pts_uv]
    c = np.mean(P, axis=0)
    n = np.array([1.0, 0.0, 0.0])
    base = [p + n * z_from for p in P]
    top = [c + (p - c) * taper + n * (z_from + z_thick) for p in P]
    out = [(np.array(base[::-1]), tag)]
    out += parts.quads(base, top, tag)
    out.append((np.array(top), tag))
    return out

# 按结构决定叠板层数：承力关键区两层、一般区一层、开口区不叠
STACK_LEVEL = {
  "fwd": 0,      # 舰首外露楔形，本身已是复合折面，不叠
  "fwd_up": 1,   # 上缘需要局部加厚
  "mid_up": 2,   # 主承力面，双层
  "mid_lo": 1,   # 功能带占去大半，只叠一层
  "mid_lo2": 1,  # 窄条过渡板，单层
  "aft": 2,      # 引擎段承力，双层
}

for nm, pts, xo, bd, tl, sh in ARMOR:
    # 装甲板本体：先直刀切缝（方正），切完再对每块切角 —— 顺序不能反
    au0 = min(p[0] for p in pts); au1 = max(p[0] for p in pts)
    av0 = min(p[1] for p in pts); av1 = max(p[1] for p in pts)
    apieces = [pts]
    if max(au1 - au0, av1 - av0) > 2.0:
        # 第一刀：横贯长边（0.58 位置），端点让开切角区 0.42m
        if (au1 - au0) >= (av1 - av0):
            cy_ = av0 + (av1 - av0) * 0.58
            apieces = split_with_gap(pts, (au0 - 0.5, cy_), (au1 + 0.5, cy_), 0.030)
        else:
            cx_ = au0 + (au1 - au0) * 0.58
            apieces = split_with_gap(pts, (cx_, av0 - 0.5), (cx_, av1 + 0.5), 0.030)
        # 第二刀：从第一刀的交点起，竖切较大的一块 → T 形转折
        if len(apieces) == 2:
            def _ar(p):
                s_ = 0.0
                for i_ in range(len(p)):
                    x1_, y1_ = p[i_]; x2_, y2_ = p[(i_ + 1) % len(p)]
                    s_ += x1_ * y2_ - x2_ * y1_
                return abs(s_) * 0.5
            big = max(apieces, key=_ar)
            small = [q_ for q_ in apieces if q_ is not big]
            bx0 = min(q_[0] for q_ in big); bx1 = max(q_[0] for q_ in big)
            by0 = min(q_[1] for q_ in big); by1 = max(q_[1] for q_ in big)
            if min(bx1 - bx0, by1 - by0) > 1.0:
                if (au1 - au0) >= (av1 - av0):
                    # 第一刀水平 → 第二刀竖直，落在 0.62 处
                    vx = bx0 + (bx1 - bx0) * 0.55
                    apieces = small + split_with_gap(big, (vx, by0 - 0.4), (vx, by1 + 0.4), 0.030)
                else:
                    hy = by0 + (by1 - by0) * 0.55
                    apieces = small + split_with_gap(big, (bx0 - 0.4, hy), (bx1 + 0.4, hy), 0.030)
    for api, apts in enumerate(apieces):
        apts_c = chamfer_poly(apts, auto_chamfer(apts, seed=hash(nm) % 991 + api * 17))
        ps, n, P = armor_polys(apts_c, xo, bd, tl)
        emit(ps, nm)
    cfg = STACKS[nm]
    lv = cfg["lv"]
    # 第一层：每块多边形各自成板，块间天然是缝
    for ci, cell in enumerate(cfg["cells"]):
        cc = chamfer_poly(cell, auto_chamfer(cell, seed=hash(nm) % 997 + ci * 31))
        # 叠板本体直接切：先一刀，再对较大的一半横切一刀 → 形成 T/L 形转折缝
        def bbox2(poly):
            xs_ = [p[0] for p in poly]; ys_ = [p[1] for p in poly]
            return min(xs_), min(ys_), max(xs_), max(ys_)
        def area2(poly):
            a_ = 0.0
            for i_ in range(len(poly)):
                x1_, y1_ = poly[i_]; x2_, y2_ = poly[(i_ + 1) % len(poly)]
                a_ += x1_ * y2_ - x2_ * y1_
            return abs(a_) * 0.5
        GAP = 0.028
        pieces = [cc]
        b0, b1_, b2_, b3_ = bbox2(cc)
        TARGET_PIECES = 1
        FRACS = [0.618, 0.382, 0.500, 0.276, 0.724]
        guard = 0
        while len(pieces) < TARGET_PIECES and guard < 6:  # TARGET=1 → 不切，纯 v41
            guard += 1
            big = max(pieces, key=area2)
            e0, e1_, e2_, e3_ = bbox2(big)
            if min(e2_ - e0, e3_ - e1_) < 0.55 or area2(big) < 0.30:
                break
            fr = FRACS[(len(pieces) + ci) % len(FRACS)]
            # 切割线角度：交替 0° / ±22° / ±38°，让缝有走向而非全正交
            angs = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]  # 参考图以正交长缝为主
            ang = math.radians(angs[(len(pieces) + ci) % len(angs)])
            ca_, sa_ = math.cos(ang), math.sin(ang)
            ext = 0.9
            # 沿长边切：矮宽板分上下条，高窄板分左右条（缝顺着结构走）
            if (e2_ - e0) >= (e3_ - e1_):
                q = e1_ + (e3_ - e1_) * fr
                c1 = (e0 - ca_ * ext, q - sa_ * ext)
                c2 = (e2_ + ca_ * ext, q + sa_ * ext)
            else:
                q = e0 + (e2_ - e0) * fr
                c1 = (q - sa_ * ext, e1_ - ca_ * ext)
                c2 = (q + sa_ * ext, e3_ + ca_ * ext)
            sub = split_with_gap(big, c1, c2, GAP)
            if len(sub) < 2:
                break
            others = [p_ for p_ in pieces if p_ is not big]
            pieces = others + sub
        if False:
            pass
        for piece in pieces:
            if area2(piece) < 0.12:
                continue
            emit(explicit_layer(piece, xo, TH, 0.200, 0.92, "alayer1"), "alayer1")
    # 第二层：再叠一块更小的（形成三级层次）
    if lv >= 3:
        def area(c):
            a = 0.0
            for i in range(len(c)):
                x1, y1 = c[i]; x2, y2 = c[(i + 1) % len(c)]
                a += x1 * y2 - x2 * y1
            return abs(a) * 0.5
        big = max(cfg["cells"], key=area)
        cx = sum(p[0] for p in big) / len(big)
        cy = sum(p[1] for p in big) / len(big)
        inner = [(cx + (p[0]-cx)*0.62, cy + (p[1]-cy)*0.62) for p in big]
        emit(explicit_layer(inner, xo, TH + 0.200, 0.140, 0.90, "alayer2"), "alayer2")
    PLATES.append((nm, pts, xo, n, P))

# ================= 03 折边：沿每块板的边缘向内折 60mm，抬 22mm（边缘加强） =================
def fold_edge(A, B, n, centroid, w=None, h=None):
    w = w if w is not None else SD["fold_w"]
    h = h if h is not None else SD["fold_h"]
    d = B - A; d /= np.linalg.norm(d)
    mid = (A + B) / 2
    tc = centroid - mid
    tc = tc - d * (tc @ d)
    ln = np.linalg.norm(tc)
    if ln < 1e-9: return []
    inn = tc / ln
    A1, B1 = A + inn*w, B + inn*w
    A2, B2 = A + inn*w + n*h, B + inn*w + n*h
    return [(np.array([A, B, B2, A2]), "fold"), (np.array([A2, B2, B1, A1]), "foldtop")]

FOLD_BOLT_POS = []
for nm, pts, xo, n, P in PLATES:
    cen = np.mean(P, axis=0)
    for i in range(len(P)):
        A, B = P[i], P[(i+1) % len(P)]
        emit(fold_edge(A + n*TH, B + n*TH, n, cen), "fold")
        # 折边螺栓：沿边每 0.62m，两端各让 0.14m
        seg = np.linalg.norm(B - A)
        if seg < 0.5: continue
        d = (B - A) / seg
        cnt = max(2, int(seg / BOLT_PITCH))
        for j in range(cnt + 1):
            t = 0.10 + (seg - 0.20) * j / cnt
            FOLD_BOLT_POS.append(A + n*TH + d*t)

for p in FOLD_BOLT_POS:
    emit(parts.rivet(p + np.array([0.004,0,0]), np.array([1.0,0,0]), np.array([0,1,0]),
                     0.026, 0.014, 0.008, seg=10, tag="fbolt"), "fbolt")

# ================= 04 快拆锁扣：4 个，位于板角接缝旁（便于开启） =================
LOCKS = [(0.34, 0.34), (11.30, 0.34), (13.60, 0.34), (11.30, 5.55)]
for i, (uu, vv) in enumerate(LOCKS):
    o = hull(Y0+uu, Z0+vv) + np.array([TH + 0.02, 0, 0])
    # 锁扣座（带凹陷腔）
    F = parts.frame(o, np.array([0,1,0]), np.array([0,0,1]), np.array([1.0,0,0]))
    emit(parts.block(F, 0.085, 0.105, 0.030, "lockset", win=(0.055, 0.070), floor=0.016), "lock")
    # 销（回转体，穿入座内）
    emit(parts.lathe([(0.020,-0.030),(0.020,0.0),(0.017,0.014),(0.010,0.020)],
                     12, parts.frame(o + np.array([0.012,0,0]), [0,1,0], [0,0,1], [1.0,0,0]), "lockpin", axis="c"), "lockpin")
    # 扳手（收分杆，操作销）
    emit([(np.array([[o[0]+0.030, o[1]-0.085, o[2]], [o[0]+0.030, o[1]-0.020, o[2]+0.055],
                    [o[0]+0.052, o[1]-0.020, o[2]+0.055], [o[0]+0.052, o[1]-0.085, o[2]]]), "handle")], "handle")

# ================= 04b 百叶窗：切角窗框 + 斜置叶片（通风散热，遮光防异物） =================
def sweep_tube(path, radius, seg, tag):
    "沿开放路径扫掠圆截面，两端封口"
    P = np.asarray(path, float)
    rings = []
    for i in range(len(P)):
        t = P[min(i+1, len(P)-1)] - P[max(i-1, 0)]
        t /= (np.linalg.norm(t) + 1e-12)
        ref = np.array([1.0, 0.0, 0.0])
        if abs(abs(t @ ref) - 1.0) < 0.2:
            ref = np.array([0.0, 0.0, 1.0])
        nz = ref - t * (ref @ t); nz /= np.linalg.norm(nz)
        lat = np.cross(nz, t)
        rings.append([P[i] + nz*radius*math.cos(a) + lat*radius*math.sin(a)
                      for a in np.linspace(0, 2*math.pi, seg, endpoint=False)])
    out = []
    for i in range(len(rings) - 1):
        out += parts.quads(rings[i], rings[i+1], tag)
    out.append((np.array(rings[0][::-1]), tag))
    out.append((np.array(rings[-1]), tag))
    return out

def louver_window(u_c, v_c, w, h, n_blade, tag="louver", depth=None):
    "切角窗框 + 倾斜叶片。叶片宽度按间距设计，保证搭接不重叠（关键）"
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.002, 0, 0])
    ex = np.array([0.0, 1.0, 0.0])   # 沿船长（窗宽）
    ey = np.array([0.0, 0.0, 1.0])   # 沿高度
    ez = np.array([1.0, 0.0, 0.0])   # 外法线
    P = lambda a, b, c: o + ex*a + ey*b + ez*c
    out = []
    hw, hh, ch = w/2, h/2, min(w, h) * 0.10
    outer = [(-hw+ch, hh), (hw-ch, hh), (hw, hh-ch), (hw, -hh+ch),
             (hw-ch, -hh), (-hw+ch, -hh), (-hw, -hh+ch), (-hw, hh-ch)]
    inner = [(a*0.86, b*0.86) for (a, b) in outer]
    HOOD = depth if depth is not None else 0.125   # 嵌入深度 / 凸出高度
    A = [P(a, b, HOOD) for (a, b) in outer]       # 罩顶外缘
    B = [P(a, b, 0.012) for (a, b) in inner]      # 内壁收口
    C = [P(a, b, 0.004) for (a, b) in inner]      # 底板（挡直射、不挡通风）
    # 外翻唇边
    lip = [P(a * 1.045, b * 1.045, HOOD - 0.020) for (a, b) in outer]
    out += parts.quads(lip, A, tag)
    out.append((np.array(lip), tag))
    out += parts.quads(A, B, tag)
    out += parts.quads(B, C, tag)
    out.append((np.array([P(a, b, 0.004) for (a, b) in inner]), tag))
    # 叶片：宽 = 间距 / sin(倾角) * 1.20，保证鳞片式搭接
    ang = math.radians(SD["louver_angle"])
    pitch = (h * 0.80) / n_blade
    sw = pitch / math.sin(ang) * 1.20
    st = SD["louver_blade"]
    for k in range(n_blade):
        vv = -h*0.40 + pitch * (k + 0.5)
        half = sw / 2.0
        corners = []
        for su in (-0.5, 0.5):
            for sv in (-0.5, 0.5):
                bl = sv * half
                ln = su * st
                yy = vv + bl * math.cos(ang) - ln * math.sin(ang)
                zz = HOOD * 0.88 + bl * math.sin(ang) + ln * math.cos(ang)
                corners.append(P(su * w * 0.80, yy, zz))
        q = np.array([corners[0], corners[1], corners[3], corners[2]])
        out.append((q, tag + "_blade"))
    return out
def sweep_profile(path, profile, tag, cap=True):
    "沿开放路径扫掠任意闭合截面"
    P = np.asarray(path, float)
    rings = []
    for i in range(len(P)):
        t = P[min(i+1, len(P)-1)] - P[max(i-1, 0)]
        t /= (np.linalg.norm(t) + 1e-12)
        ref = np.array([1.0, 0.0, 0.0])
        if abs(abs(t @ ref) - 1.0) < 0.25:
            ref = np.array([0.0, 0.0, 1.0])
        nz = ref - t * (ref @ t); nz /= np.linalg.norm(nz)
        lat = np.cross(nz, t)
        rings.append([P[i] + nz*u + lat*v for (u, v) in profile])
    out = []
    for i in range(len(rings) - 1):
        out += parts.quads(rings[i], rings[i+1], tag)
    if cap:
        out.append((np.array(rings[0][::-1]), tag))
        out.append((np.array(rings[-1]), tag))
    return out

def handle_base(o, ex, ey, ez, w=0.130, h=0.086, htop=0.056, ht=0.086):
    "铸件式端座：底面大、顶面小、四棱台，装两颗固定螺栓"
    out = []
    B = [o - ex*(w/2) - ey*(h/2), o + ex*(w/2) - ey*(h/2),
         o + ex*(w/2) + ey*(h/2), o - ex*(w/2) + ey*(h/2)]
    T = [p + ez*ht + (o - p)*0.28 for p in B]
    out.append((np.array(B[::-1]), "hbase"))
    out += parts.quads(B, T, "hbase")
    out.append((np.array(T), "hbase"))
    # 座顶面半尺寸（台体上缩到 72%），螺栓必须落在这个范围内
    tw, th_ = (w * 0.5) * 0.72, (h * 0.5) * 0.72
    r_head = min(tw, th_) * 0.22
    margin = r_head * 1.35
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px = sx * (tw - margin)
            py = sy * (th_ - margin)
            b = o + ex*px + ey*py + ez*(ht + r_head*0.04)
            emit(parts.rivet(b, ez, ex, r_head, r_head*0.62, r_head*0.30, seg=8, tag="hbolt"), "hbolt")
    return out

def clamp_ring(c, ex, ey, ez, iw, ih, t, depth, tag="clamp"):
    "矩形箍：四条扁钢围成，套在把手上"
    out = []
    segs = [
        (0.0,  (ih/2 + t/2),  iw/2 + t, t),
        (0.0, -(ih/2 + t/2),  iw/2 + t, t),
        ( (iw/2 + t/2), 0.0,  t, ih + 2*t),
        (-(iw/2 + t/2), 0.0,  t, ih + 2*t),
    ]
    for (ay, az, sy, sz) in segs:
        o = c + ey*ay + ez*az
        V = [o - ey*(sy/2) - ez*(sz/2), o + ey*(sy/2) - ez*(sz/2),
             o + ey*(sy/2) + ez*(sz/2), o - ey*(sy/2) + ez*(sz/2)]
        back = [p + ex*depth for p in V]
        out.append((np.array(back[::-1]), tag))
        out += parts.quads(back, V, tag)
        out.append((np.array(V), tag))
    return out

def industrial_handle(u_c, v_c, span=1.20, lift=None, bar_w=None, bar_h=None, tag="handle"):
    "工业直杆把手：扁宽长方体顺结构方向，两端支架撑起，各加一道矩形箍"
    lift = lift if lift is not None else HU["handle_lift"]
    bar_w = bar_w if bar_w is not None else 0.095
    bar_h = bar_h if bar_h is not None else 0.048
    base = hull(Y0 + NB_OFFSET_U, Z0 + NB_OFFSET_V) if False else None
    p0 = hull(spec.y_of(0.245) + u_c, -2.75 + v_c)
    ez = np.array([1.0, 0.0, 0.0])
    ey = np.array([0.0, 0.0, 1.0])
    ex = np.array([0.0, 1.0, 0.0])
    surf_off = TH + 0.002
    out = []
    # 把手杆（扁宽长方体，离板面 lift）
    c0 = p0 + ez*(surf_off + lift)
    V = [c0 - ex*(span/2) - ez*(bar_h/2) - ey*(bar_w/2),
         c0 + ex*(span/2) - ez*(bar_h/2) - ey*(bar_w/2),
         c0 + ex*(span/2) - ez*(bar_h/2) + ey*(bar_w/2),
         c0 - ex*(span/2) - ez*(bar_h/2) + ey*(bar_w/2)]
    back = [p + ez*bar_h for p in V]
    out.append((np.array(V[::-1]), tag))
    out += parts.quads(V, back, tag)
    out.append((np.array(back), tag))
    # 两端支架（从中段穿出，撑住把手）
    for s in (-1, 1):
        cu = u_c + s * (span/2 - 0.06)
        cp = hull(spec.y_of(0.245) + cu, -2.75 + v_c)
        z0 = surf_off
        z1 = surf_off + lift + bar_h/2
        half = 0.055
        P = [cp + ex*half + ey*0.0 + ez*z0, cp - ex*(half*0.9) + ez*z0,
             cp - ex*(half*0.9) + ez*z1, cp + ex*(half*0.7) + ez*z1]
        P4 = [cp + ex*(half*0.9) + ey*0.052 + ez*z0, cp - ex*half + ey*0.052 + ez*z0,
              cp - ex*half + ey*0.052 + ez*z1, cp + ex*(half*0.8) + ey*0.052 + ez*z1]
        out += parts.quads(P, P4, "hbase")
        out += parts.quads([p - ey*0.052 for p in P], P, "hbase")
        # 端部矩形箍
        cring = cp + ez*(surf_off + lift + bar_h/2)
        out += clamp_ring(cring, ex, ey, ez, bar_h*1.05, bar_w*1.15, 0.013, 0.030, "hring")
        out += clamp_ring(cring - ez*0.030, ex, ey, ez, bar_h*1.45, bar_w*1.55, 0.011, 0.022, "hring2")
    return out

# 百叶窗 2 组（散热区）
emit(louver_window(8.25, 1.40, 2.20, 1.64, int(1.64*0.8/SD["louver_pitch"]), depth=0.200), "louver")
emit(louver_window(16.90, 4.15, 2.90, 2.20, int(2.20*0.8/SD["louver_pitch"]), depth=0.200), "louver")

# 把手 3 个（维护抓握，靠近接缝便于借力）
emit(industrial_handle(10.55, 5.42, span=1.35, lift=0.155), "handle")
emit(industrial_handle(1.45, 5.30, span=0.78, lift=0.140, bar_w=0.080, bar_h=0.042), "handle")
emit(industrial_handle(14.30, 1.45, span=1.25, lift=0.150), "handle")

# ================= 04b2 叠板表面刻线与铆钉（面板线，非分割缝） =================
def score_on_layer(u0, v0, u1, v1, z=None):
    "在叠板顶面铺一条 V 形浅槽：两条平行凸棱夹出凹感"
    zz = (z if z is not None else TH + 0.200) + 0.004
    du, dv = u1 - u0, v1 - v0
    ln = math.hypot(du, dv)
    if ln < 0.15:
        return
    ux, uz = du / ln, dv / ln
    nx, nz = -uz, ux
    for side in (-1, 1):
        off = 0.011 * side
        p0 = (u0 + nx*off, v0 + nz*off)
        p1 = (u1 + nx*off, v1 + nz*off)
        q = [hull(Y0+p0[0], Z0+p0[1]) + np.array([zz, 0, 0]) - np.array([0, nx*0.004, nz*0.004]),
             hull(Y0+p1[0], Z0+p1[1]) + np.array([zz, 0, 0]) - np.array([0, nx*0.004, nz*0.004]),
             hull(Y0+p1[0], Z0+p1[1]) + np.array([zz, 0, 0]) + np.array([0, nx*0.004, nz*0.004]),
             hull(Y0+p0[0], Z0+p0[1]) + np.array([zz, 0, 0]) + np.array([0, nx*0.004, nz*0.004])]
        emit([(np.array(q), "oscore")], "oscore")

def rivet_on_layer(uu, vv, z=None):
    zz = (z if z is not None else TH + 0.200) + 0.002
    o = hull(Y0 + uu, Z0 + vv) + np.array([zz, 0, 0])
    emit(parts.rivet(o, np.array([1.0,0,0]), np.array([0,1,0]), 0.030, 0.018, 0.009, seg=10, tag="orivet"), "orivet")

# mid_lo 叠板（洞两侧）加刻线与铆钉
score_on_layer(6.20, 1.10, 7.00, 1.10)
score_on_layer(9.50, 1.95, 10.90, 1.95)
for (uu, vv) in [(6.40,0.48),(6.40,2.10),(9.60,0.48),(10.60,2.10),(11.05,0.80)]:
    rivet_on_layer(uu, vv)
# mid_up / aft 叠板
score_on_layer(3.80, 3.40, 5.90, 3.40)
score_on_layer(6.60, 5.10, 9.10, 5.10)
score_on_layer(14.35, 4.10, 15.20, 4.10)
score_on_layer(18.55, 3.60, 19.30, 3.60)
for (uu, vv) in [(3.90,2.95),(6.00,5.30),(14.35,2.95),(19.20,2.95),(14.35,5.35),(19.20,5.35)]:
    rivet_on_layer(uu, vv)

# ================= 04c 维护通道组：脚踏(3 级) + 防滑纹（扶手在其上方） =================
def foot_step(u_c, v0, n=3, pitch=0.30):
    for k in range(n):
        vv = v0 + k * pitch
        to_w, _ = parts.surface_seat(surf, Y0 + u_c, Z0 + vv, HU["step_width"]*0.9, HU["step_depth"]*0.5, lift=TH + 0.02)
        emit(parts.block(to_w, HU["step_width"]*0.9, HU["step_depth"]*0.5, HU["step_lift"], 'step', win=(HU["step_width"]*0.62, HU["step_depth"]*0.30), floor=HU["step_lift"]*0.45), 'step')

def anti_slip(u_c, v_c, w=0.50, n=7):
    for k in range(n):
        uu = u_c - w/2 + k * (w / max(n-1, 1))
        o = hull(Y0 + uu, Z0 + v_c) + np.array([TH + 0.040, 0, 0])
        q = [o + np.array([0, -0.010, -0.075]), o + np.array([0, 0.010, -0.075]),
             o + np.array([0, 0.010, 0.075]), o + np.array([0, -0.010, 0.075])]
        emit([(np.array(q), 'grip')], 'grip')

foot_step(3.78, 0.34, n=8, pitch=HU["step_pitch"])
anti_slip(4.30, 5.30, w=0.52, n=8)

# ================= 04d 吊装组：系留环 x4 + 角部包角 x4 =================
def tie_ring(u_c, v_c):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.026, 0, 0])
    to_w = parts.frame(o, np.array([0,1,0]), np.array([0,0,1]), np.array([1.0,0,0]))
    emit(parts.lathe([(0.074, -0.026), (0.074, -0.008), (0.062, 0.004), (0.042, 0.012)],
                     16, to_w, 'ringbase', axis='c'), 'ringbase')
    emit(parts.torus(to_w, SD["ring_d"]*0.5, SD["ring_d"]*0.11, seg=20, rseg=8, tag='ring'), 'ring')

for (uu, vv) in [(10.90, 3.05), (12.05, 3.05), (19.85, 1.05), (19.85, 2.35)]:
    tie_ring(uu, vv)

def corner_guard(u_c, v_c):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.004, 0, 0])
    to_w = parts.frame(o, np.array([0,1,0]), np.array([0,0,1]), np.array([1.0,0,0]))
    emit(parts.angle_plate(to_w, 0.115, 0.100, 0.13, 0.018, tag='guard'), 'guard')

for (uu, vv) in [(0.12, 0.12), (2.98, 0.12), (11.70, 0.12), (13.20, 0.12)]:
    corner_guard(uu, vv)

# ================= 04e 感知组：航行灯 + 传感器窗 =================
def nav_light(u_c, v_c, tag):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.004, 0, 0])
    to_w = parts.frame(o, np.array([0,1,0]), np.array([0,0,1]), np.array([1.0,0,0]))
    emit(parts.lathe([(0.046, -0.012), (0.046, 0.010), (0.038, 0.026), (0.024, 0.032)],
                     14, to_w, 'navbase', axis='c'), 'navbase')
    emit(parts.lathe([(0.026, 0.032), (0.022, 0.040), (0.010, 0.044)],
                     14, to_w, tag, axis='c'), tag)

nav_light(0.55, 3.20, 'navred')
nav_light(19.80, 3.20, 'navgreen')

def sensor_window(u_c, v_c):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.004, 0, 0])
    to_w = parts.frame(o, np.array([0,1,0]), np.array([0,0,1]), np.array([1.0,0,0]))
    emit(parts.block(to_w, 0.115, 0.075, 0.026, 'senbox', win=(0.086, 0.052), floor=0.014), 'senbox')
    emit(parts.lathe([(0.030, 0.012), (0.030, 0.020), (0.020, 0.026)],
                     12, parts.frame(o + np.array([0.008, 0, 0]), [0,1,0], [0,0,1], [1.0,0,0]), 'senlens', axis='c'), 'senlens')

sensor_window(12.75, 3.10)
sensor_window(19.85, 3.60)

# ================= 04f 工艺层：焊缝 + 冲压浅槽 =================
def weld(u0, v0, u1, v1):
    pts = [hull(Y0 + u0 + (u1-u0)*t, Z0 + v0 + (v1-v0)*t) + np.array([TH + 0.006, 0, 0])
           for t in np.linspace(0, 1, 14)]
    emit(sweep_tube(pts, 0.0065, 6, 'weld'), 'weld')

weld(13.45, 0.15, 13.45, 5.10)
weld(3.20, 2.86, 11.50, 2.86)

def stamp_groove(u_c, v_c, w, h):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.002, 0, 0])
    for half in (1, -1):
        q = [o + np.array([0, -w/2, half*h/2 - 0.014]), o + np.array([0, w/2, half*h/2 - 0.014]),
             o + np.array([0, w/2, half*h/2 + 0.014]), o + np.array([0, -w/2, half*h/2 + 0.014])]
        emit([(np.array(q), 'groove')], 'groove')

for (uu, vv, w, h) in [(19.90, 0.42, 1.30, 0.30)]:
    stamp_groove(uu, vv, w, h)

# ================= 04g 标识组：危险三角 + 维护提示牌 =================
def hazard_tri(u_c, v_c):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.006, 0, 0])
    tri = [o + np.array([0, -0.085, -0.060]), o + np.array([0, 0.085, -0.060]), o + np.array([0, 0, 0.085])]
    emit([(np.array(tri), 'hazard')], 'hazard')

hazard_tri(12.60, 5.45)
hazard_tri(19.60, 1.95)

def tip_plate(u_c, v_c):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.004, 0, 0])
    q = [o + np.array([0, -0.16, -0.075]), o + np.array([0, 0.16, -0.075]),
         o + np.array([0, 0.16, 0.075]), o + np.array([0, -0.16, 0.075])]
    emit([(np.array(q), 'tipplate')], 'tipplate')

tip_plate(12.20, 0.45)
# ================= 04h 小型指示灯（标记/示位，4 处） =================
def mini_lamp(u_c, v_c):
    o = hull(Y0 + u_c, Z0 + v_c) + np.array([TH + 0.002, 0, 0])
    to_w = parts.frame(o, np.array([0,1,0]), np.array([0,0,1]), np.array([1.0,0,0]))
    emit(parts.lathe([(0.034, -0.008), (0.034, 0.010), (0.026, 0.020), (0.014, 0.026)],
                     12, to_w, 'lampbase', axis='c'), 'lampbase')
    emit(parts.lathe([(0.014, 0.026), (0.015, 0.033), (0.008, 0.038)],
                     12, to_w, 'lamp', axis='c'), 'lamp')

for (uu, vv) in [(7.90, 5.05), (12.95, 2.62), (14.85, 4.75), (18.30, 1.70)]:
    mini_lamp(uu, vv)

# ================= 05 下沿密封条：每块板底边（防异物） =================
for nm, pts, xo, n, P in PLATES:
    lo = min(pts, key=lambda t: t[1])
    same = [p for p in P if abs(p[2] - (Z0 + lo[1])) < 0.02]
    if len(same) < 2: continue
    same.sort(key=lambda p: p[1])
    A, B = same[0], same[-1]
    d = (B - A) / np.linalg.norm(B - A)
    w = 0.018
    quad = [A + n*TH + np.array([0,-0.0,0]) - d*0, B + n*TH, B + n*TH - np.array([0,0,w]), A + n*TH - np.array([0,0,w])]
    emit([(np.array(quad), "seal")], "seal")

# ================= 06 沿主缝的线束 + 卡箍（走线，从舰首到尾部） =================
PIPE_U = 3.60
pipe_pts = [hull(Y0 + PIPE_U, Z0 + 0.16 + i*(HGT-0.32)/24.0) + np.array([TH + 0.055, 0, 0]) for i in range(25)]
P = np.array(pipe_pts)
rings = []
for i in range(len(P)):
    t = P[min(i+1, len(P)-1)] - P[max(i-1, 0)]
    t /= (np.linalg.norm(t) + 1e-12)
    nz = np.array([1.0, 0.0, 0.0])
    nz = nz - t * (nz @ t); nz /= np.linalg.norm(nz)
    lat = np.cross(nz, t)
    rings.append([P[i] + nz*0.020*math.cos(a) + lat*0.020*math.sin(a) for a in np.linspace(0, 2*math.pi, 10, endpoint=False)])
for i in range(len(rings)-1):
    emit(parts.quads(rings[i], rings[i+1], "pipe"), "pipe")
# 卡箍：每 1.5m 一个（把线束固定在骨架上）
for k in range(0, 25, 1):
    if k % 3: continue
    c = P[k]
    ring = [c + np.array([0.030*math.cos(a), 0.030*math.sin(a)*0, 0.030*math.sin(a)]) for a in np.linspace(0, 2*math.pi, 12, endpoint=False)]
    ring2 = [c + np.array([0.030*math.cos(a), 0.012, 0.030*math.sin(a)]) for a in np.linspace(0, 2*math.pi, 12, endpoint=False)]
    emit(parts.quads(ring, ring2, "clamp"), "clamp")

# ================= 07 警示带与编号（标识，参考图位置） =================
for k in range(13):
    uu = 12.15 + k * 0.62
    o = hull(Y0+uu, Z0+3.72) + np.array([TH + 0.005, 0, 0])
    ex = np.array([0, math.cos(math.radians(35)), math.sin(math.radians(35))]) * 0.17
    ez = np.array([0.0, 0, 0.30])
    emit([(np.array([o-ex-ez, o+ex-ez, o+ex+ez, o-ex+ez]), "stripe")], "stripe")

# 编号板
no = hull(Y0+19.05, Z0+1.55) + np.array([TH + 0.004, 0, 0])
emit([(np.array([no+np.array([0,-0.34,-0.30]), no+np.array([0,0.34,-0.30]),
                no+np.array([0,0.34,0.30]), no+np.array([0,-0.34,0.30])]), "tagplate")], "tagplate")

# ================= 建对象 =================
TAGMAT = {"back": M_GUN2, "backside": M_GUN, "aside": M_O2, "ainset": M_O2, "astep": M_O2,
          "oscore": mat("M_Score", (0.22, 0.085, 0.018), 0.62, 0.0), "orivet": M_STEEL, "aface": M_O1, "alayer1": M_LAY1, "alayer2": M_LAY2, "louver_cav": M_GUN2, "fold": M_O2, "foldtop": M_O1, "fbolt": M_STEEL,
          "lock": M_GUN, "lockpin": M_STEEL, "handle": M_GUN, "seal": M_GUN2,
          "pipe": M_GUN, "clamp": M_STEEL, "louver": mat("M_Louver_Frame", (0.235, 0.240, 0.255), 0.36, 0.75), "louver_blade": mat("M_Louver_Blade", (0.430, 0.440, 0.465), 0.28, 0.9), "handle": M_STEEL, "hbase": M_GUN, "hbolt": M_STEEL, "hring": M_GUN2, "hring2": M_GUN, "lampbase": M_GUN, "lamp": mat("M_Emissive_Core", (0.95, 0.62, 0.20), 0.35, 0.0), "stripe": M_WHT, "tagplate": M_WHT,
"step": M_GUN, "grip": M_STEEL, "ring": M_STEEL, "ringbase": M_GUN, "guard": M_GUN,
"navbase": M_GUN, "navred": mat("M_NavRed", (0.55, 0.03, 0.03), 0.35, 0.0),
"navgreen": mat("M_NavGreen", (0.04, 0.45, 0.10), 0.35, 0.0),
"senbox": M_GUN, "senlens": M_STEEL, "weld": M_STEEL, "groove": M_O2,
"hazard": mat("M_Hazard", (0.72, 0.55, 0.03), 0.5, 0.0), "tipplate": M_WHT}
groups = {}
for verts, tag in POLYS:
    groups.setdefault(tag, []).append(verts)

for tag, plist in groups.items():
    V, F = [], []
    for arr in plist:
        b = len(V)
        for p in arr: V.append(tuple(float(x) for x in p))
        F.append(tuple(range(b, b + len(arr))))
    me = bpy.data.meshes.new("MID_" + tag)
    me.from_pydata(V, [], [f for f in F if len(f) >= 3])
    me.validate(); me.update()
    ob = bpy.data.objects.new("MID_" + tag, me)
    bpy.context.collection.objects.link(ob)
    bm = ob.modifiers.new("bv", "BEVEL")
    bm.width = 0.005; bm.segments = 2; bm.limit_method = "ANGLE"; bm.angle_limit = math.radians(26)
    ob.modifiers.new("wn", "WEIGHTED_NORMAL")
    ob.data.materials.append(TAGMAT.get(tag, M_GUN))

def geo_check():
    "按 tag 统计 bbox，并把结果写进 DSH_RESULT，供人工核对是否越界"
    rep = {}
    for v, tag in POLYS:
        a = np.asarray(v, float)
        lo, hi = a.min(axis=0), a.max(axis=0)
        if tag not in rep:
            rep[tag] = [lo.copy(), hi.copy(), 1]
        else:
            rep[tag][0] = np.minimum(rep[tag][0], lo)
            rep[tag][1] = np.maximum(rep[tag][1], hi)
            rep[tag][2] += 1
    out = {}
    for tag, (lo, hi, n) in rep.items():
        out[tag] = {"n": int(n), "size": [round(float(x), 3) for x in (hi - lo)]}
    return out

def look_at(o, t):
    d = Vector(t) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"; prefs.get_devices()
for d in prefs.devices: d.use = (d.type == "OPTIX")
sc.cycles.device = "GPU"; sc.cycles.samples = 128; sc.cycles.use_denoising = True
sc.world = bpy.data.worlds.new("W"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.14, 0.16, 0.20, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.85
for nm, loc, en, sz in [("key", (30, -24, 26), 42000, 14), ("fill", (4, -32, 8), 9000, 18), ("rim", (-10, 20, 10), 14000, 10), ("top", (2, -8, 34), 12000, 20)]:
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy = en; ld.size = sz
    lo = bpy.data.objects.new(nm, ld); lo.location = loc
    look_at(lo, (9.0, -1.5, 0.4))
    bpy.context.collection.objects.link(lo)
cd = bpy.data.cameras.new("cam"); cd.lens = 42
cam = bpy.data.objects.new("cam", cd)
cam.location = (28, -24, 10.5)
look_at(cam, (9.2, -1.5, 0.2))
bpy.context.collection.objects.link(cam)
sc.camera = cam
sc.render.resolution_x = 1500; sc.render.resolution_y = 950
sc.render.image_settings.file_format = "PNG"
f1 = os.path.join(OUT, "mid_plate_v10.png")
sc.render.filepath = f1
bpy.ops.render.render(write_still=True)
cam.location = (17.5, -13.0, 6.2); cd.lens = 46
look_at(cam, (9.6, -3.4, 1.0))
sc.render.resolution_x = 1400; sc.render.resolution_y = 950
f2 = os.path.join(OUT, "mid_plate_v10_macro.png")
sc.render.filepath = f2
bpy.ops.render.render(write_still=True)
geo = geo_check()
with open(os.path.join(OUT, "geo_check.json"), "w", encoding="utf-8") as fh:
    json.dump(geo, fh, ensure_ascii=False, indent=1)
# ===== 标准三视图（正交，零透视）=====
MID_U = (Y0 + spec.y_of(0.690)) / 2.0
MID_V = 0.2
CEN = (RESP_X + TH + 0.36, MID_U, MID_V)

def ortho_cam(name, loc, rot_deg, scale):
    c = bpy.data.cameras.new(name)
    c.type = "ORTHO"
    c.ortho_scale = scale
    o = bpy.data.objects.new(name, c)
    o.location = loc
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.collection.objects.link(o)
    return o

# 1) 侧视：正对板面（从 +X 看向 -X）
v_side = ortho_cam("v_side", (CEN[0] + 14.0, CEN[1], CEN[2]), (90, 0, 90), 22.5)
sc.camera = v_side
sc.render.resolution_x = 1800
sc.render.resolution_y = 620
f3 = os.path.join(OUT, "view_side.png")
sc.render.filepath = f3
bpy.ops.render.render(write_still=True)

# 2) 顶视：从 +Z 看向 -Z
v_top = ortho_cam("v_top", (CEN[0], CEN[1], CEN[2] + 14.0), (0, 0, 90), 22.5)
sc.camera = v_top
sc.render.resolution_x = 1800
sc.render.resolution_y = 620
f4 = os.path.join(OUT, "view_top.png")
sc.render.filepath = f4
bpy.ops.render.render(write_still=True)

# 3) 前视：沿船长看板端（从 -Y 看向 +Y）
v_front = ortho_cam("v_front", (CEN[0], CEN[1] - 14.0, CEN[2]), (90, 0, 0), 7.5)
sc.camera = v_front
sc.render.resolution_x = 900
sc.render.resolution_y = 700
f5 = os.path.join(OUT, "view_front.png")
sc.render.filepath = f5
bpy.ops.render.render(write_still=True)

sc.camera = cam
print("DSH_RESULT " + json.dumps({"shots": [f1, f2, f3, f4, f5], "polys": len(POLYS), "fold_bolts": len(FOLD_BOLT_POS), "geofile": os.path.join(OUT, "geo_check.json")}))