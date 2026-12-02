# diff：`scripts/rigcheck.py`（SK3-fix，完整副本在 `staging7/scripts/rigcheck.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/rigcheck.py
+++ b/scripts/rigcheck.py
@@ -15,7 +15,7 @@
 a designed-contact allow list, and can bisect interval ends down to
 ``resolution_deg / 16``.
 
-Run ``blender -b --factory-startup --python-exit-code 1 --python rigcheck.py -- --selftest``.
+Run ``blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python rigcheck.py -- --selftest``.
 '''
 import os
 import sys
```
