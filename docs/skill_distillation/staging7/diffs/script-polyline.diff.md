# diff：`scripts/polyline.py`（SK3-fix，完整副本在 `staging7/scripts/polyline.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/polyline.py
+++ b/scripts/polyline.py
@@ -14,7 +14,7 @@
   them leaves the silhouette it was supposed to stay inside.  This one asserts
   the invariant before returning.
 
-Run ``python polyline.py --selftest``.
+Run ``python -B polyline.py --selftest``.
 """
 import math
 import sys
```
