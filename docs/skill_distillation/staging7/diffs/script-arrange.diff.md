# diff：`scripts/arrange.py`（SK3-fix，完整副本在 `staging7/scripts/arrange.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/arrange.py
+++ b/scripts/arrange.py
@@ -6,6 +6,7 @@
   arc(P) / at_arc(P, s)                 折线弧长表 / 弧长 s 处的点与单位切向（维数随输入；s 超出两端按端段直线外推）
   resample(P, step)                     按弧长等距重采样
   starts_along(B, pitch, phase=0.5, s0=0, s1=None)   边界折线上等距起点：s = s0 + (k + phase)·pitch；返回 [(点, 切向, s)]
+  loop_stations(B, nominal_pitch, phase=0.5)         闭合环上等弧长排件（履带 / 链条）：件数取整、首尾刚好接上；返回 (stations, pitch, n)
   march(p0, d, step, stop, max_n, include_stop)   从 p0 沿方向 d（常向量或 d(p) 方向场）走（step 可为函数 step(p)：件随处变大小），stop(p, n) 为真即停
                                         （include_stop = True 时保留越界那一点：件要插进边界件里时用）
   fit(S, s_end, tail=0)                 一维排位等比拉开，使末件（位置 + 尾长 tail）正好收在 s_end（march 停下后边界留空时用）
@@ -52,6 +53,44 @@
         out.append((p, t, s))
         k += 1
     return out
+
+
+def loop_stations(B, nominal_pitch, phase=0.5):
+    """闭合折线上等弧长排件：返回 ``(stations, pitch, n)``，stations 的格式同 ``starts_along``。
+
+    B 可以是 2D 或 3D 闭合折线；末点不等于首点时自动接上。
+    **节距取 L / round(L / nominal_pitch)**：件数先取整，首尾才能刚好接上。按索引等分点做不到——
+    折线顶点疏密不均匀（圆弧采样密、直线常常只有一个段），等索引 = 不等弧长，接缝就错开。
+    ``phase`` ∈ [0, 1)，默认 0.5（首件不压在接缝上）；越界报 ValueError。
+
+    站位按 ``s = (k + phase)·pitch``（k = 0…n-1）直接算，**不靠弧长上界去截**：
+    phase = 0 时第 n 个站位正好落在 s = L，与首件重合；用上界截断会受容差影响，
+    有时多留一站、有时少一站。
+
+    用法须知（不在本函数范围内）：① 弧长沿**中性线**取，转弯处外轨被拉长，件的内外侧长度不同，
+    摆的时候按内外差微调或允许重叠；② 转弯半径太小、件又全刚性时会互穿，先量最小转弯半径再定节距；
+    ③ 链轮处的板按齿形抬一段，按项目现写。
+    """
+    if not (0.0 <= phase < 1.0):
+        raise ValueError("phase 要在 [0, 1) 内（0 = 首件落在起点；1 与 0 重合）")
+    if nominal_pitch <= 0:
+        raise ValueError("nominal_pitch 要大于 0")
+    P = np.asarray(B, float)
+    if len(P) < 3:
+        raise ValueError("闭合折线至少要三个点")
+    if np.linalg.norm(P[0] - P[-1]) > 1e-9:
+        P = np.vstack([P, P[0]])
+    L = float(arc(P)[-1])
+    if L <= 0:
+        raise ValueError("闭合折线长度为 0")
+    n = max(1, int(round(L / float(nominal_pitch))))
+    pitch = L / n
+    stations = []
+    for k in range(n):
+        s = (k + phase) * pitch                                    # phase < 1 → s < L，不会越过接缝
+        p, t = at_arc(P, s)
+        stations.append((p, t, s))
+    return stations, pitch, n
 
 
 def march(p0, d, step, stop, max_n=10000, include_stop=False):
@@ -157,7 +196,68 @@
     assert np.std(gn[:4] - gn[:4].mean()) < np.std(gn), "组内应比组间相近"
     sc = gap_scale([0, 100, 200, 350, 550], 100)
     assert np.allclose(sc, (1.0, 1.0, 1.25, 1.75, 2.0)), "邻距缩放"
-    print("arrange selftest ok：弧长 / 外推、收口、步长函数、等距起点、重采样、推进到边界、方向场、点到折线、成组随机、邻距缩放")
+    # ---- 闭合链：跑道形闭环（两段直线 + 两个半圆），46 件刚好首尾接上
+    R, Sx = 300.0, 900.0
+    pts = []
+    for k in range(37):                                        # 右半圆 −90° → +90°
+        a = math.radians(-90 + 180 * k / 36)
+        pts.append((Sx + R * math.cos(a), R * math.sin(a)))
+    for k in range(36):                                        # 左半圆 +90° → +270°
+        a = math.radians(90 + 180 * k / 36)
+        pts.append((R * math.cos(a), R * math.sin(a)))
+    B = np.array(pts)
+    Bc = np.vstack([B, B[:1]])
+    L = float(arc(Bc)[-1])
+    st, pitch, n = loop_stations(B, 80.0)
+    assert n == int(round(L / 80.0)) and len(st) == n, "闭合链条数 = round(L / 名义节距)"
+    assert abs(pitch - L / n) < 1e-12, "节距 = L / n"
+    gap = [float(np.linalg.norm(st[(i + 1) % n][0] - st[i][0])) for i in range(n)]
+    # 容差 ±2%：弦恒小于弧，圆弧上的相对差 ≈ (p/2R)²/6，本例 p/R ≈ 0.27 → 0.3%；
+    # 2% 留了 6 倍余量；真要超，说明节距相对转弯半径太大——那正该报警。
+    worst = max(abs(g / pitch - 1) for g in gap)
+    assert worst < 0.02, "相邻 / 首尾弦长偏离节距 %.2f%%" % (worst * 100)
+    # phase = 0：站数仍是 n，首站落在起点 s = 0（不能因为 s = L 与首件重合就多一站）
+    st0, p0, n0 = loop_stations(B, 80.0, phase=0.0)
+    assert n0 == n and len(st0) == n, "phase=0 的站数 = %d（应 %d）" % (len(st0), n)
+    assert abs(st0[0][2]) < 1e-12 and np.allclose(st0[0][0], B[0]), "phase=0 的首站应在起点"
+    assert abs(st0[-1][2] - (n - 1) * pitch) < 1e-9, "phase=0 的末站 s = (n−1)·pitch"
+    # 主控报过的那一例：60 点的圆、名义节距 10、phase = 0 —— 曾经返回 n+1 个站
+    th = np.linspace(0, 2 * np.pi, 61)[:-1]
+    circ = np.stack([100 * np.cos(th), 100 * np.sin(th)], axis=1)
+    stc, pc, nc = loop_stations(circ, 10.0, phase=0.0)
+    assert nc == int(round(arc(np.vstack([circ, circ[:1]]))[-1] / 10.0)), "圆的件数"
+    assert len(stc) == nc, "圆的站数 = %d（应 %d）" % (len(stc), nc)
+    assert abs(stc[0][2]) < 1e-12, "圆：phase=0 首站 s = 0"
+    # 名义节距比周长还大 → n = 1，站数也是 1
+    st1, p1, n1 = loop_stations(B, L * 1.5)
+    assert n1 == 1 and len(st1) == 1 and abs(p1 - L) < 1e-9, "节距 > 周长时 n = 1"
+    # phase 越界要报错
+    for bad in (1.0, -0.1):
+        try:
+            loop_stations(B, 80.0, phase=bad)
+        except ValueError:
+            pass
+        else:
+            raise AssertionError("phase=%r 应报 ValueError" % bad)
+    # 首尾已闭合与未闭合两种输入，结果一致
+    st2, pitch2, n2 = loop_stations(Bc, 80.0)
+    assert n2 == n and len(st2) == n and np.allclose([s[0] for s in st2], [s[0] for s in st]), "显式闭合输入"
+    # 3D 闭环：倾斜平面上的椭圆环
+    ang = np.linspace(0, 2 * np.pi, 121)
+    c3 = np.stack([500 * np.cos(ang), 500 * np.sin(ang), 150 * np.sin(ang)], axis=1)
+    L3 = float(arc(np.vstack([c3[:-1], c3[:1]]))[-1])
+    st3, p3, n3 = loop_stations(c3[:-1], 60.0)
+    assert n3 == int(round(L3 / 60.0)) and len(st3) == n3, "3D 闭环件数"
+    g3 = [float(np.linalg.norm(st3[(i + 1) % n3][0] - st3[i][0])) for i in range(n3)]
+    assert max(abs(g / p3 - 1) for g in g3) < 0.02, "3D 弦长"
+    # 反向场景：按索引等分点（错的）—— 顶点疏密不均，接缝直接错开
+    idx = [int(round(i * len(Bc) / n)) % len(Bc) for i in range(n)]
+    seam_idx = float(np.linalg.norm(Bc[idx[0]] - Bc[idx[-1]]))
+    seam_bad = abs(seam_idx / pitch - 1)
+    assert seam_bad > 0.10, "索引等分的接缝应明显偏开节距（实测 %.0f%%）" % (seam_bad * 100)
+    print("  闭合链：n=%d pitch=%.3f 弦长偏差 %.2f%% / 索引等分接缝偏差 %.0f%%（%.1f vs %.1f）"
+          % (n, pitch, worst * 100, seam_bad * 100, seam_idx, pitch))
+    print("arrange selftest ok：弧长 / 外推、收口、步长函数、等距起点、重采样、推进到边界、方向场、点到折线、成组随机、邻距缩放、闭合链等弧长排件")
 
 
 if __name__ == "__main__":
```
