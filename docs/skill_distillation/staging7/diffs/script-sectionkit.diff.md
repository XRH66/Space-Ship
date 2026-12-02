# diff：`scripts/sectionkit.py`（SK3-fix，完整副本在 `staging7/scripts/sectionkit.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/sectionkit.py
+++ b/scripts/sectionkit.py
@@ -28,7 +28,7 @@
 All results are plain tuples; ``place_on`` returns a 4x4 matrix as 16 floats
 (row-major), ready for ``meshbuild.m4_apply`` or a Blender ``Matrix``.
 
-Run ``python sectionkit.py --selftest``.
+Run ``python -B sectionkit.py --selftest``.
 """
 import math
 import sys
```
