# diff：`scripts/rigcheck_selftest.py`（SK3-fix，完整副本在 `staging7/scripts/rigcheck_selftest.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/rigcheck_selftest.py
+++ b/scripts/rigcheck_selftest.py
@@ -1,7 +1,7 @@
 # -*- coding: utf-8 -*-
 '''rigcheck_selftest.py -- positive and negative probes for rigcheck.
 
-Run directly (``blender -b --factory-startup --python-exit-code 1 --python rigcheck_selftest.py``) or through
+Run directly (``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python rigcheck_selftest.py``) or through
 ``rigcheck.py --selftest``; both go through ``cli()`` and print the same result.
 Kept here so the evidence module stays focused on production checks.
 '''
@@ -225,4 +225,8 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     sys.exit(cli())
```
