# diff：`scripts/rigcheck_selftest.py`（SK2-fix，完整副本在 `staging5/scripts/rigcheck_selftest.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/rigcheck_selftest.py
+++ b/scripts/rigcheck_selftest.py
@@ -1,9 +1,15 @@
 # -*- coding: utf-8 -*-
 '''rigcheck_selftest.py -- positive and negative probes for rigcheck.
 
-Run through ``rigcheck.py --selftest``; kept here so the evidence module
-stays focused on production checks.
+Run directly (``blender -b --factory-startup --python rigcheck_selftest.py``) or through
+``rigcheck.py --selftest``; both go through ``cli()`` and print the same result.
+Kept here so the evidence module stays focused on production checks.
 '''
+import os
+import sys
+
+sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # 直接跑时也能 import 兄弟模块
+
 import bpy
 from mathutils import Vector
 
@@ -204,3 +210,19 @@
             'measurements': {'chain_locations': declared_locs,
                              'sweep_first_contact': {'refined': first_ref, 'brute': first_brute,
                                                      'resolution': ref['resolution_deg']}}}
+
+
+def cli():
+    '''CLI 入口：直接跑与经 rigcheck.py --selftest 都走这里，输出与退出码一致。'''
+    result = selftest()
+    checks = result['checks']
+    ok = sum(1 for v in checks.values() if v)
+    for name, value in checks.items():
+        if not value:
+            print('  FAIL', name)
+    print('self-test: %d/%d pass' % (ok, len(checks)))
+    return 0 if ok == len(checks) else 1
+
+
+if __name__ == '__main__':
+    sys.exit(cli())
```
