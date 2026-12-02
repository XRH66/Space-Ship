# diff：`scripts/rigcheck.py`（SK2-fix，完整副本在 `staging5/scripts/rigcheck.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/rigcheck.py
+++ b/scripts/rigcheck.py
@@ -273,13 +273,6 @@
 
 if __name__ == '__main__':
     if '--selftest' in sys.argv:
-        from rigcheck_selftest import selftest
-        result = selftest()
-        checks = result['checks']
-        ok = sum(1 for v in checks.values() if v)
-        for name, value in checks.items():
-            if not value:
-                print('  FAIL', name)
-        print('self-test: %d/%d pass' % (ok, len(checks)))
-        sys.exit(0 if ok == len(checks) else 1)
+        from rigcheck_selftest import cli        # 与直接跑 rigcheck_selftest.py 共用同一个入口
+        sys.exit(cli())
     print(__doc__)```
