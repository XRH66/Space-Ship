# diff：`scripts/audit_instances.py`（SK1-fix-rework1，完整副本在 `staging4/scripts/audit_instances.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/audit_instances.py
+++ b/scripts/audit_instances.py
@@ -8,10 +8,10 @@
     blender -b file.blend --python audit_instances.py -- --objects 对象或集合名… [--out out.json]
   求值后网格（含修改器）两两求交；名字是集合时取其中全部网格对象。设计上贴合的件别放进同一次审计。
 
-- 只审"本不该相交"的件（椽、栏杆、阵列件）。按设计搭接的件（瓦上下片、鳞片叠压）不要放进来，否则全是假阳性。
+- 只审"本不该相交"的件（成排杆件、栏杆、阵列件）。按设计搭接的件（上下片、叠压件）不要放进来，否则全是假阳性。
 - --xmin：只审 |x| ≥ 该值（m）的实例（只看接口 / 新加区域时用，省时间）。
-- 贴合面（共面接触）也会报相交：两层件设计上贴合时，先按净距规则让开（见 pitfalls"两层椽"），再审。
-[实测：修仙牌楼 C2 转角 224 件椽，63 对 → 下放檐椽后 0 对]
+- 贴合面（共面接触）也会报相交：两层件设计上贴合时，先按净距规则让开（见 pitfalls"叠层净距"），再审。
+[实测：一次转角阵列回归，224 件报 63 对 → 下放后 0 对（读数与构造见 case-xiuxian.md）]
 """
 import sys
 import json
```
