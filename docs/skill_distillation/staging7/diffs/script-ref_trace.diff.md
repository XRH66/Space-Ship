# diff：`scripts/ref_trace.py`（SK3-fix，完整副本在 `staging7/scripts/ref_trace.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/ref_trace.py
+++ b/scripts/ref_trace.py
@@ -6,7 +6,7 @@
     python ref_trace.py register SHOT.png CANVAS.png [--scales 1.45 1.55 21] [--shift 12] [--ignore-red]
     python ref_trace.py sympose PTS.json --axis-x AX --ground-y GY [--min-abs-x XS] [--no-perspective]
     python ref_trace.py crop IMG --roi X0 Y0 X1 Y1 [--scale 3] [--grid 0] [--raw] --out OUT.png
-    python ref_trace.py selftest
+    python -B ref_trace.py selftest
 
 trace：在 ROI 内逐列从上往下找"第一段足够长的前景"，取它的下缘（edge=bottom，剪影下缘）或上缘（edge=top，如屋面上轮廓）。
   先认线：仰视图里剪影下缘可能是底面的透视轮廓，不是立面线（见 references/math-form.md 3.1 第 3 步）。
```
