# diff：`scripts/decalsafe.py`（SK3-fix，完整副本在 `staging7/scripts/decalsafe.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/decalsafe.py
+++ b/scripts/decalsafe.py
@@ -8,7 +8,7 @@
 Terms: the *mirror side* is the copy produced by the mirror modifier; the
 *source side* is the authored image.  ``image`` / ``label`` are record keys,
 not sides.
-Run ``python decalsafe.py --selftest``.
+Run ``python -B decalsafe.py --selftest``.
 '''
 import sys
 import numpy as np
@@ -393,6 +393,10 @@
     print('self-test: %d/%d pass' % (ok, len(checks)))
     return ok == len(checks)
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         sys.exit(0 if _selftest() else 1)
     print(__doc__)```
