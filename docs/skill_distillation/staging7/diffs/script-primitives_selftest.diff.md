# diff：`scripts/primitives_selftest.py`（SK3-fix，完整副本在 `staging7/scripts/primitives_selftest.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/primitives_selftest.py
+++ b/scripts/primitives_selftest.py
@@ -2,7 +2,7 @@
 """几何原语层合成测试：各模块 selftest（support / sweep / arrange / instancing / facets / parts / bodies / multiview / profilefit；--quick 跳过 profilefit） + 一个串起来的合成场景（无 Blender）。
 场景：四坡锥面（多边形汤）当支承 → 底边等距起点、沿坡向上推进到斜脊为止 → drape 取高程、法向定标架 → 实例记录 + 镜像
 → 沿两条斜脊放样盖条（顶点斜接）→ 检查：件都在支承上、盖条底不低于支承、镜像件与原件对称、两层叠放净距。
-    python primitives_selftest.py
+    python -B primitives_selftest.py
 """
 import sys
 import numpy as np
```
