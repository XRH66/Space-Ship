# diff：`scripts/scanstruct.py`（SK3-fix，完整副本在 `staging7/scripts/scanstruct.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/scanstruct.py
+++ b/scripts/scanstruct.py
@@ -22,7 +22,7 @@
 axis of a mask or a profile; ``rdp_keep`` reduces an ordered point list to the
 corners that survive a perpendicular-distance tolerance.
 
-Run ``python scanstruct.py --selftest``.
+Run ``python -B scanstruct.py --selftest``.
 """
 import sys
 
```
