# diff：`scripts/anchor_export.py`（SK3-fix，完整副本在 `staging7/scripts/anchor_export.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/anchor_export.py
+++ b/scripts/anchor_export.py
@@ -9,7 +9,7 @@
 
 Projection axis, normal axis / threshold, face-side cutoff, world bounds,
 texture and guide sizes and the palette are all arguments.  Run
-``blender -b --factory-startup --python-exit-code 1 --python anchor_export.py -- --selftest``.
+``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python anchor_export.py -- --selftest``.
 '''
 import json
 import os
@@ -229,6 +229,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         sys.exit(0 if _selftest() else 1)
     print(__doc__)```
