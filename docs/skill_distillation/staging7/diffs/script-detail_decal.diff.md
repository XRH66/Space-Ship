# diff：`scripts/detail_decal.py`（SK3-fix，完整副本在 `staging7/scripts/detail_decal.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/detail_decal.py
+++ b/scripts/detail_decal.py
@@ -6,7 +6,7 @@
 emissive packing.  Fonts are passed in as paths; a missing font falls back to
 ``ImageFont.load_default``.  No palette, copy or canvas constant is baked in.
 
-Run ``python detail_decal.py --selftest``.
+Run ``python -B detail_decal.py --selftest``.
 '''
 import os
 import sys
@@ -230,6 +230,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         sys.exit(0 if _selftest() else 1)
     print(__doc__)
```
