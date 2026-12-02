# diff：`scripts/audit_instances.py`（SK3-fix，完整副本在 `staging7/scripts/audit_instances.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/audit_instances.py
+++ b/scripts/audit_instances.py
@@ -2,16 +2,16 @@
 """实例间干涉审计：逐对象审计（eval_audit）看不到 GN / 点实例之间的穿插。
 把指定载体对象的实例按 depsgraph 展开成世界坐标 BVH，包围盒预筛后两两求交。
 
-    blender -b file.blend --python-exit-code 1 --python audit_instances.py -- 载体A 载体B … [--xmin 4.5] [--out out.json]
+    blender -b file.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python audit_instances.py -- 载体A 载体B … [--xmin 4.5] [--out out.json]
 或在会话里 exec，先设全局 INST_NAMES = [...]（可选 INST_XMIN、INST_OUT）。
 对象之间模式（逐对象审计只看自交，看不到两个对象互穿）：
-    blender -b file.blend --python-exit-code 1 --python audit_instances.py -- --objects 对象或集合名… [--out out.json]
+    blender -b file.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python audit_instances.py -- --objects 对象或集合名… [--out out.json]
   求值后网格（含修改器）两两求交；名字是集合时取其中全部网格对象。设计上贴合的件别放进同一次审计。
 
 - 只审"本不该相交"的件（成排杆件、栏杆、阵列件）。按设计搭接的件（上下片、叠压件）不要放进来，否则全是假阳性。
 - --xmin：只审 |x| ≥ 该值（m）的实例（只看接口 / 新加区域时用，省时间）。
 - 贴合面（共面接触）也会报相交：两层件设计上贴合时，先按净距规则让开（见 pitfalls"叠层净距"），再审。
-[实测：一次转角阵列回归，224 件报 63 对 → 下放后 0 对（读数与构造见 case-xiuxian.md）]
+[实测：转角阵列回归里下放前后的对数对比（读数与构造见 `case-xiuxian.md`）]
 """
 import sys
 import json
```
