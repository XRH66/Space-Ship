# diff：`scripts/meshquery.py`（SK3-fix，完整副本在 `staging7/scripts/meshquery.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/meshquery.py
+++ b/scripts/meshquery.py
@@ -18,7 +18,7 @@
 ``build_bpy.matrix_from`` when a ``Matrix`` is needed.
 
 Run inside Blender:
-  blender -b --factory-startup --python-exit-code 1 --python meshquery.py -- --selftest
+  blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python meshquery.py -- --selftest
 """
 import bmesh
 import os
@@ -170,6 +170,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         p, f = _selftest()
         sys.exit(0 if f == 0 else 1)
```
