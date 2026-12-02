# -*- coding: utf-8 -*-
"""
arrange：面上 / 线上排布（几何原语层，领域无关）。瓦垄、鳞片、甲片、砖、板条、铆钉、栏杆、椽都是它。
规则 = 起点沿边界等距 → 按方向推进 → 碰停止条件就停；尺寸渐变 + 成组随机。只出平面点列（mm），高程 / 法向交 support。

  arc(P) / at_arc(P, s)                 折线弧长表 / 弧长 s 处的点与单位切向（维数随输入；s 超出两端按端段直线外推）
  resample(P, step)                     按弧长等距重采样
  starts_along(B, pitch, phase=0.5, s0=0, s1=None)   边界折线上等距起点：s = s0 + (k + phase)·pitch；返回 [(点, 切向, s)]
  loop_stations(B, nominal_pitch, phase=0.5)         闭合环上等弧长排件（履带 / 链条）：件数取整、首尾刚好接上；返回 (stations, pitch, n)
  march(p0, d, step, stop, max_n, include_stop)   从 p0 沿方向 d（常向量或 d(p) 方向场）走（step 可为函数 step(p)：件随处变大小），stop(p, n) 为真即停
                                        （include_stop = True 时保留越界那一点：件要插进边界件里时用）
  fit(S, s_end, tail=0)                 一维排位等比拉开，使末件（位置 + 尾长 tail）正好收在 s_end（march 停下后边界留空时用）
  dist_to_polyline(p, P)                平面点到折线距离与最近点弧长
  ray_polyline(p, d, P)                 射线与折线首个交点距离（None = 不交）；做"走到边界为止"的停止条件
  group_noise(n, size, amp, seed)       成组随机：每 size 个一组共享一个偏移，再加组内小抖动（amp 的 20%）
  gap_scale(S, nominal)                 线上排布时按两侧邻距与名义间距之比给每件宽度缩放（翼角扇开处件变宽 / 变窄）
[实测：case-xiuxian瓦垄 walk() 与椽排布（本模块是其去领域化版本）；case-bracer排距随周长变 + fit 收口]
"""
import math
import numpy as np


def arc(P):
    P = np.asarray(P, float)                                    # 维数随输入：传 P[:, :2] 得平面弧长，传 3D 得空间弧长
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def at_arc(P, s):
    P = np.asarray(P, float)
    S = arc(P)
    i = int(np.clip(np.searchsorted(S, s) - 1, 0, len(P) - 2))
    seg = P[i + 1] - P[i]
    L = max(np.linalg.norm(seg), 1e-12)
    t = seg / L
    return P[i] + t * (s - S[i]), t


def resample(P, step):
    S = arc(P)
    n = max(1, int(round(S[-1] / step)))
    return np.array([at_arc(P, s)[0] for s in np.linspace(0, S[-1], n + 1)])


def starts_along(B, pitch, phase=0.5, s0=0.0, s1=None):
    S = arc(B)
    s1 = S[-1] if s1 is None else s1
    out, k = [], 0
    while True:
        s = s0 + (k + phase) * pitch
        if s > s1 + 1e-9:
            break
        p, t = at_arc(B, s)
        out.append((p, t, s))
        k += 1
    return out


def loop_stations(B, nominal_pitch, phase=0.5):
    """闭合折线上等弧长排件：返回 ``(stations, pitch, n)``，stations 的格式同 ``starts_along``。

    B 可以是 2D 或 3D 闭合折线；末点不等于首点时自动接上。
    **节距取 L / round(L / nominal_pitch)**：件数先取整，首尾才能刚好接上。按索引等分点做不到——
    折线顶点疏密不均匀（圆弧采样密、直线常常只有一个段），等索引 = 不等弧长，接缝就错开。
    ``phase`` ∈ [0, 1)，默认 0.5（首件不压在接缝上）；越界报 ValueError。

    站位按 ``s = (k + phase)·pitch``（k = 0…n-1）直接算，**不靠弧长上界去截**：
    phase = 0 时第 n 个站位正好落在 s = L，与首件重合；用上界截断会受容差影响，
    有时多留一站、有时少一站。

    用法须知（不在本函数范围内）：① 弧长沿**中性线**取，转弯处外轨被拉长，件的内外侧长度不同，
    摆的时候按内外差微调或允许重叠；② 转弯半径太小、件又全刚性时会互穿，先量最小转弯半径再定节距；
    ③ 链轮处的板按齿形抬一段，按项目现写。
    """
    if not (0.0 <= phase < 1.0):
        raise ValueError("phase 要在 [0, 1) 内（0 = 首件落在起点；1 与 0 重合）")
    if nominal_pitch <= 0:
        raise ValueError("nominal_pitch 要大于 0")
    P = np.asarray(B, float)
    if len(P) < 3:
        raise ValueError("闭合折线至少要三个点")
    if np.linalg.norm(P[0] - P[-1]) > 1e-9:
        P = np.vstack([P, P[0]])
    L = float(arc(P)[-1])
    if L <= 0:
        raise ValueError("闭合折线长度为 0")
    n = max(1, int(round(L / float(nominal_pitch))))
    pitch = L / n
    stations = []
    for k in range(n):
        s = (k + phase) * pitch                                    # phase < 1 → s < L，不会越过接缝
        p, t = at_arc(P, s)
        stations.append((p, t, s))
    return stations, pitch, n


def march(p0, d, step, stop, max_n=10000, include_stop=False):
    p = np.asarray(p0, float)[:2].copy()
    out = []
    for n in range(max_n):
        if stop(p, n):
            if include_stop:
                out.append(p.copy())
            break
        out.append(p.copy())
        v = np.asarray(d(p) if callable(d) else d, float)[:2]
        p = p + v / max(np.linalg.norm(v), 1e-12) * (step(p) if callable(step) else step)
    return np.array(out).reshape(-1, 2)


def fit(S, s_end, tail=0.0):
    S = np.asarray(S, float)
    if len(S) < 2:
        return S
    k = (s_end - tail - S[0]) / max(S[-1] - S[0], 1e-12)
    return S[0] + (S - S[0]) * k


def dist_to_polyline(p, P):
    p, P = np.asarray(p, float)[:2], np.asarray(P, float)[:, :2]
    S = arc(P)
    best = (np.inf, 0.0)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        ab = b - a
        L2 = max(float(ab @ ab), 1e-24)
        u = float(np.clip((p - a) @ ab / L2, 0, 1))
        d = float(np.linalg.norm(p - (a + u * ab)))
        if d < best[0]:
            best = (d, S[i] + u * math.sqrt(L2))
    return best


def ray_polyline(p, d, P):
    p, d, P = np.asarray(p, float)[:2], np.asarray(d, float)[:2], np.asarray(P, float)[:, :2]
    d = d / max(np.linalg.norm(d), 1e-12)
    hit = None
    for i in range(len(P) - 1):
        e = P[i + 1] - P[i]
        den = d[0] * (-e[1]) - d[1] * (-e[0])
        if abs(den) < 1e-12:
            continue
        w = P[i] - p
        t = (w[0] * (-e[1]) - w[1] * (-e[0])) / den
        u = (d[0] * w[1] - d[1] * w[0]) / den
        if t >= 0 and -1e-9 <= u <= 1 + 1e-9 and (hit is None or t < hit):
            hit = t
    return hit


def group_noise(n, size, amp, seed=0):
    rng = np.random.default_rng(seed)
    g = rng.uniform(-amp, amp, size=(n + size - 1) // size)
    return np.repeat(g, size)[:n] + rng.uniform(-0.2 * amp, 0.2 * amp, size=n)


def gap_scale(S, nominal):
    S = np.asarray(S, float)
    if len(S) < 2:
        return np.ones(len(S))
    g = np.diff(S)
    left, right = np.r_[g[0], g], np.r_[g, g[-1]]
    return 0.5 * (left + right) / nominal


def selftest():
    B = [(0, 0), (1000, 0), (1000, 500)]                       # L 形边界
    assert abs(arc(B)[-1] - 1500) < 1e-9
    p, t = at_arc(B, 1200)
    assert np.allclose(p, (1000, 200)) and np.allclose(t, (0, 1)), "at_arc"
    p, _ = at_arc(B, 1600)
    assert np.allclose(p, (1000, 600)), "端外直线外推"
    st = starts_along(B, 100, phase=0.5)
    assert len(st) == 15 and np.allclose(st[0][0], (50, 0)), "起点等距 / 相位"
    R = resample(B, 50)
    assert np.allclose(np.diff(arc(R)), 50), "等距重采样"
    # 从底边起点向 +y 走，碰到斜线 y = 800 − 0.5x 就停
    top = np.array([(0, 800), (1000, 300)])
    rows = []
    for q, _, _ in starts_along([(0, 0), (1000, 0)], 200):
        lim = ray_polyline(q, (0, 1), top)
        rows.append(march(q, (0, 1), 50, lambda p, n, q=q, lim=lim: p[1] - q[1] >= lim))
    assert all(len(r) and r[-1][1] < 800 - 0.5 * r[-1][0] <= r[-1][1] + 50 + 1e-9 for r in rows), "停止条件"
    assert [len(r) for r in rows] == sorted([len(r) for r in rows], reverse=True), "越往右越短"
    # 方向场：绕原点的圆周走一圈的四分之一
    circ = march((1000, 0), lambda p: (-p[1], p[0]), 10, lambda p, n: p[0] < 0)
    assert abs(np.linalg.norm(circ, axis=1).max() - 1000) < 60, "方向场"
    assert len(march((0, 0), (1, 0), 10, lambda p, n: p[0] > 25, include_stop=True)) == 4, "保留越界点"
    assert abs(arc([(0, 0, 0), (3, 0, 4)])[-1] - 5) < 1e-12, "3D 弧长"
    g = march((0, 0), (1, 0), lambda p: 10 + 0.5 * p[0], lambda p, n: p[0] > 200)
    assert np.allclose(np.diff(g[:, 0]), 10 + 0.5 * g[:-1, 0]), "步长函数"
    assert np.allclose(fit([0, 10, 20], 50, tail=10), [0, 20, 40]), "收口拉开"
    d, s = dist_to_polyline((500, 30), B)
    assert abs(d - 30) < 1e-9 and abs(s - 500) < 1e-9, "点到折线"
    gn = group_noise(12, 4, 10.0, seed=1)
    assert len(gn) == 12 and np.abs(gn).max() <= 12.0 + 1e-9, "成组随机"
    assert np.std(gn[:4] - gn[:4].mean()) < np.std(gn), "组内应比组间相近"
    sc = gap_scale([0, 100, 200, 350, 550], 100)
    assert np.allclose(sc, (1.0, 1.0, 1.25, 1.75, 2.0)), "邻距缩放"
    # ---- 闭合链：跑道形闭环（两段直线 + 两个半圆），46 件刚好首尾接上
    R, Sx = 300.0, 900.0
    pts = []
    for k in range(37):                                        # 右半圆 −90° → +90°
        a = math.radians(-90 + 180 * k / 36)
        pts.append((Sx + R * math.cos(a), R * math.sin(a)))
    for k in range(36):                                        # 左半圆 +90° → +270°
        a = math.radians(90 + 180 * k / 36)
        pts.append((R * math.cos(a), R * math.sin(a)))
    B = np.array(pts)
    Bc = np.vstack([B, B[:1]])
    L = float(arc(Bc)[-1])
    st, pitch, n = loop_stations(B, 80.0)
    assert n == int(round(L / 80.0)) and len(st) == n, "闭合链条数 = round(L / 名义节距)"
    assert abs(pitch - L / n) < 1e-12, "节距 = L / n"
    gap = [float(np.linalg.norm(st[(i + 1) % n][0] - st[i][0])) for i in range(n)]
    # 容差 ±2%：弦恒小于弧，圆弧上的相对差 ≈ (p/2R)²/6，本例 p/R ≈ 0.27 → 0.3%；
    # 2% 留了 6 倍余量；真要超，说明节距相对转弯半径太大——那正该报警。
    worst = max(abs(g / pitch - 1) for g in gap)
    assert worst < 0.02, "相邻 / 首尾弦长偏离节距 %.2f%%" % (worst * 100)
    # phase = 0：站数仍是 n，首站落在起点 s = 0（不能因为 s = L 与首件重合就多一站）
    st0, p0, n0 = loop_stations(B, 80.0, phase=0.0)
    assert n0 == n and len(st0) == n, "phase=0 的站数 = %d（应 %d）" % (len(st0), n)
    assert abs(st0[0][2]) < 1e-12 and np.allclose(st0[0][0], B[0]), "phase=0 的首站应在起点"
    assert abs(st0[-1][2] - (n - 1) * pitch) < 1e-9, "phase=0 的末站 s = (n−1)·pitch"
    # 主控报过的那一例：60 点的圆、名义节距 10、phase = 0 —— 曾经返回 n+1 个站
    th = np.linspace(0, 2 * np.pi, 61)[:-1]
    circ = np.stack([100 * np.cos(th), 100 * np.sin(th)], axis=1)
    stc, pc, nc = loop_stations(circ, 10.0, phase=0.0)
    assert nc == int(round(arc(np.vstack([circ, circ[:1]]))[-1] / 10.0)), "圆的件数"
    assert len(stc) == nc, "圆的站数 = %d（应 %d）" % (len(stc), nc)
    assert abs(stc[0][2]) < 1e-12, "圆：phase=0 首站 s = 0"
    # 名义节距比周长还大 → n = 1，站数也是 1
    st1, p1, n1 = loop_stations(B, L * 1.5)
    assert n1 == 1 and len(st1) == 1 and abs(p1 - L) < 1e-9, "节距 > 周长时 n = 1"
    # phase 越界要报错
    for bad in (1.0, -0.1):
        try:
            loop_stations(B, 80.0, phase=bad)
        except ValueError:
            pass
        else:
            raise AssertionError("phase=%r 应报 ValueError" % bad)
    # 首尾已闭合与未闭合两种输入，结果一致
    st2, pitch2, n2 = loop_stations(Bc, 80.0)
    assert n2 == n and len(st2) == n and np.allclose([s[0] for s in st2], [s[0] for s in st]), "显式闭合输入"
    # 3D 闭环：倾斜平面上的椭圆环
    ang = np.linspace(0, 2 * np.pi, 121)
    c3 = np.stack([500 * np.cos(ang), 500 * np.sin(ang), 150 * np.sin(ang)], axis=1)
    L3 = float(arc(np.vstack([c3[:-1], c3[:1]]))[-1])
    st3, p3, n3 = loop_stations(c3[:-1], 60.0)
    assert n3 == int(round(L3 / 60.0)) and len(st3) == n3, "3D 闭环件数"
    g3 = [float(np.linalg.norm(st3[(i + 1) % n3][0] - st3[i][0])) for i in range(n3)]
    assert max(abs(g / p3 - 1) for g in g3) < 0.02, "3D 弦长"
    # 反向场景：按索引等分点（错的）—— 顶点疏密不均，接缝直接错开
    idx = [int(round(i * len(Bc) / n)) % len(Bc) for i in range(n)]
    seam_idx = float(np.linalg.norm(Bc[idx[0]] - Bc[idx[-1]]))
    seam_bad = abs(seam_idx / pitch - 1)
    assert seam_bad > 0.10, "索引等分的接缝应明显偏开节距（实测 %.0f%%）" % (seam_bad * 100)
    print("  闭合链：n=%d pitch=%.3f 弦长偏差 %.2f%% / 索引等分接缝偏差 %.0f%%（%.1f vs %.1f）"
          % (n, pitch, worst * 100, seam_bad * 100, seam_idx, pitch))
    print("arrange selftest ok：弧长 / 外推、收口、步长函数、等距起点、重采样、推进到边界、方向场、点到折线、成组随机、邻距缩放、闭合链等弧长排件")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    selftest() if len(sys.argv) > 1 and sys.argv[1] in ("--selftest", "selftest") else print(__doc__)
