# diff：`scripts/detailgen.py`（SK3-fix，完整副本在 `staging7/scripts/detailgen.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/detailgen.py
+++ b/scripts/detailgen.py
@@ -27,7 +27,7 @@
 20 mm edge stock), not coordinates of any particular asset; a project working
 at another scale passes its own ``edge_t`` / ``weld`` / ``decal_t``.
 
-Run ``python detailgen.py --selftest``.
+Run ``python -B detailgen.py --selftest``.
 """
 import math
 import sys
```
