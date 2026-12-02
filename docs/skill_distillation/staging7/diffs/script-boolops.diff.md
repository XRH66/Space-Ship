# diff：`scripts/boolops.py`（SK3-fix，完整副本在 `staging7/scripts/boolops.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/boolops.py
+++ b/scripts/boolops.py
@@ -16,7 +16,7 @@
 depth' workflow.
 
 Run inside Blender:
-  blender -b --factory-startup --python-exit-code 1 --python boolops.py -- --selftest
+  blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python boolops.py -- --selftest
 """
 import bmesh
 import bpy
@@ -230,6 +230,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         p, f = _selftest()
         sys.exit(0 if f == 0 else 1)
```
