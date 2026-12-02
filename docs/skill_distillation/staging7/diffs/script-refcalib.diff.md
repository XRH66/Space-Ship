# diff：`scripts/refcalib.py`（SK3-fix，完整副本在 `staging7/scripts/refcalib.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/refcalib.py
+++ b/scripts/refcalib.py
@@ -24,7 +24,7 @@
 averaging per-column midpoints, both disagree with this by a couple of pixels
 on real references -- enough to bias every width derived from them.
 
-Run ``python refcalib.py --selftest``.
+Run ``python -B refcalib.py --selftest``.
 """
 import sys
 
```
