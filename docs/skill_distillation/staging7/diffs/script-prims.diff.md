# diff：`scripts/prims.py`（SK3-fix，完整副本在 `staging7/scripts/prims.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/prims.py
+++ b/scripts/prims.py
@@ -19,7 +19,7 @@
 * ``ring_plate`` -- rectangular-section annulus, the flange / washer base.
 
 Frames are 4x4 matrices as 16 floats (row-major) or a nested 4x4 list.
-Run ``python prims.py --selftest``.
+Run ``python -B prims.py --selftest``.
 """
 import math
 import sys
```
