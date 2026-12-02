# diff：`scripts/formkit.py`（SK3-fix，完整副本在 `staging7/scripts/formkit.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/formkit.py
+++ b/scripts/formkit.py
@@ -1,6 +1,6 @@
 """数形结合的基础算法（纯 Python，可选 numpy；Blender 内外都能用）。
 
-    python formkit.py --selftest          # 逐项自检，打印每项的误差数字
+    python -B formkit.py --selftest          # 逐项自检，打印每项的误差数字
 
 内容（每个函数都在 selftest 里有一条断言）：
   曲线    kappa_curve 曲率沿弧长分段积分（欧拉 / 对数螺线）· wing_curve 平—起势—回落—直段 · resample 等弧长重采样
```
