# diff：`scripts/maskrender.py`（SK3-fix，完整副本在 `staging7/scripts/maskrender.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/maskrender.py
+++ b/scripts/maskrender.py
@@ -9,7 +9,7 @@
 
 Camera placement, ortho scale, resolution, sensor fit, groups and feature
 specs are arguments.  Run
-``blender -b --factory-startup --python-exit-code 1 --python maskrender.py -- --selftest``.
+``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python maskrender.py -- --selftest``.
 '''
 import math
 import os
@@ -196,6 +196,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         sys.exit(0 if _selftest() else 1)
     print(__doc__)```
