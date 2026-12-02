# diff：`scripts/build_bpy.py`（SK3-fix，完整副本在 `staging7/scripts/build_bpy.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/build_bpy.py
+++ b/scripts/build_bpy.py
@@ -20,7 +20,7 @@
 triangulation as the source kit did.
 
 Run inside Blender:
-  blender -b --factory-startup --python-exit-code 1 --python build_bpy.py -- --selftest
+  blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python build_bpy.py -- --selftest
 """
 import math
 import os
@@ -284,6 +284,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         p, f = _selftest()
         sys.exit(0 if f == 0 else 1)
```
