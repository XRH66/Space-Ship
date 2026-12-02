# diff：`scripts/sweep.py`（SK3-fix，完整副本在 `staging7/scripts/sweep.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/sweep.py
+++ b/scripts/sweep.py
@@ -12,7 +12,7 @@
                                         沿若干条边走（名前加 "-" = 反向），节点处斜接；closed = 首尾也斜接成环
   join(legs, clear, closed)             多段站列在公共节点斜接：节点一站，lat = 两侧向角平分 / cos(半折角)（3D 时 n 取平均）；
                                         离节点 < clear 的站剔掉（内侧环不互穿）；clear ≥ 截面在折角内侧的伸出量
-                                        （截面在路径一侧伸出 u 时，离角 d < u 的环越过斜接线；护臂包边按 0.45 × 截面宽取，四角自交 57 处）
+                                        （截面在路径一侧伸出 u 时，离角 d < u 的环越过斜接线；clear 按截面在折角内侧的实际伸出量取，实取系数与读数见 `case-bracer.md`）
   decimate(st, min_step)                站距下限（倒角宽的几倍以上，否则活 Bevel 自交）
   limit_rate(st, key, k)                st[key] 沿弧长的变化率限幅（前后两遍；截面宽度骤变处不立薄墙）
   slope(st, key)                        st[key] 对弧长的导数（如脊顶坡度 → 截面竖向补偿）
@@ -202,7 +202,7 @@
     m = miters[0]
     assert np.allclose(np.asarray(m["lat"]) * w, (w, -w), atol=1e-6), "斜接侧向量应为 (1, −1)·w（右侧外角）"
     assert all(np.linalg.norm(np.asarray(s["p"])[:2] - (1000, 0)) >= 0.45 * w for s in st if not s.get("miter")), "节点附近站未剔"
-    assert len(st) == 21 + 21 - 1, "只该剔掉节点那一站（两段站距 50 > clear 45，不该多剔）"   # [回归：牌楼脊骨架曾多剔 1 站]
+    assert len(st) == 21 + 21 - 1, "只该剔掉节点那一站（两段站距 50 > clear 45，不该多剔）"   # [回归：曾出现多剔一站，读数见 `case-xiuxian.md`]
     box = lambda s: [(0, 0), (w, 0), (w, 50), (0, 50)]
     strips = sweep(st, box)
     polys = loft_polys(strips, "trim")
```
