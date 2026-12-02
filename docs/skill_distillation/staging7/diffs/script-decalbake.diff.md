# diff：`scripts/decalbake.py`（SK3-fix，完整副本在 `staging7/scripts/decalbake.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/decalbake.py
+++ b/scripts/decalbake.py
@@ -8,7 +8,7 @@
 texture flip; it changes the mesh, so the caller supplies the expected counts
 and side ranges that prove the bake did what it claims.
 
-Run ``blender -b --factory-startup --python-exit-code 1 --python decalbake.py -- --selftest``.
+Run ``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python decalbake.py -- --selftest``.
 '''
 import math
 import sys
@@ -209,6 +209,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         sys.exit(0 if _selftest() else 1)
     print(__doc__)```
