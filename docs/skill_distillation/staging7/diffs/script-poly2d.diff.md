# diff：`scripts/poly2d.py`（SK3-fix，完整副本在 `staging7/scripts/poly2d.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/poly2d.py
+++ b/scripts/poly2d.py
@@ -22,7 +22,7 @@
 correct on the shapes ``ear_clip`` gets wrong, and is never used implicitly.
 Neither handles holes: plates with holes need a tessellator injected (see
 ``prims.plate_holes``; in Blender, ``mathutils.geometry.tessellate_polygon``).
-Run ``python poly2d.py --selftest``.
+Run ``python -B poly2d.py --selftest``.
 """
 import math
 import sys
```
