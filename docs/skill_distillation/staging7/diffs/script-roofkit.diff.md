# diff：`scripts/roofkit.py`（SK3-fix，完整副本在 `staging7/scripts/roofkit.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/roofkit.py
+++ b/scripts/roofkit.py
@@ -1,12 +1,12 @@
 # -*- coding: utf-8 -*-
 """
 roofkit：中式带翼角屋顶的转角模块（方案族）。纯 numpy；输出 preview 的多边形汤 [(quad, tag)]，Blender / Pillow 共用。
-来源：case-xiuxian E1 / B3 / C1 / C2（2026-11-20/21）抽成与项目无关的写法；项目只给数值（spec）和本体立面（body）。
+来源：见 `case-xiuxian.md`（方案族对比那一节）；抽成与项目无关的写法。项目只给数值（spec）和本体立面（body）。
 
 两族
-  blade（刀锋族）  平面收拢到翼尖（中轴上），没有山面。axis_beam=False → E1；True → B3（中轴角梁 + 翼角椽扇落角梁两侧）。
+  blade（刀锋族）  平面收拢到翼尖（中轴上），没有山面。axis_beam=False：纯刀锋；True：中轴角梁 + 翼角椽扇落角梁两侧（两档的读数见 `case-xiuxian.md`）。
   true（真转角族） 45° 角梁，山面檐 = 前檐镜像的平面；山面檐高由 sag 连续控制：
-                   sag = 1：镜像下垂（C1，山面陡、檐底 V 形折线）；sag = 0：抬平到"前檐在山面那个 x 处的高度"（C2，正视里山面檐藏在前檐后）；
+                   sag = 1：镜像下垂（山面陡、檐底 V 形折线）；sag = 0：抬平到"前檐在山面那个 x 处的高度"（正视里山面檐藏在前檐后）；各档读数见 `case-xiuxian.md`；
                    中间值插值。cam 给定时前檐 / 戗脊沿参考视线对位（像点不变 = 按新平面重拟合），否则用本体原样。
   同族方案的差别只剩一个量（axis_beam / sag），对比才公平。
 
@@ -389,7 +389,7 @@
     return out
 
 
-# ==================================================================== 刀锋族（E1 / B3）
+# ==================================================================== 刀锋族（axis_beam False / True）
 class BladeCorner(CornerBase):
     """角在翼尖（中轴上），角梁轴 = +x。axis_beam=False：E1 原样（椽按 span_cap 截，不放角梁）。"""
 
@@ -458,7 +458,7 @@
     return out
 
 
-# ==================================================================== 真转角族（C1 / C2 / 中间档）
+# ==================================================================== 真转角族（sag 1 … 0 及中间档）
 class TrueCorner(CornerBase):
     """矩形平面 45° 角梁。sag ∈ [0, 1]：山面檐高 = 抬平 + sag·(镜像 − 抬平)。cam（camkit.Pinhole）给定 → 前檐 / 戗脊沿视线对位。"""
 
```
