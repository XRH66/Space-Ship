# diff：`scripts/meshbuild.py`（SK3-fix，完整副本在 `staging7/scripts/meshbuild.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/meshbuild.py
+++ b/scripts/meshbuild.py
@@ -20,7 +20,7 @@
 asset exactly, inject the host's tessellator
 (``build_bpy.mathutils_triangulator``).
 
-Run ``python meshbuild.py --selftest``.
+Run ``python -B meshbuild.py --selftest``.
 """
 import math
 import sys
```
