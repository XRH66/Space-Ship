# diff：`scripts/detail_tex.py`（SK3-fix，完整副本在 `staging7/scripts/detail_tex.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/detail_tex.py
+++ b/scripts/detail_tex.py
@@ -377,6 +377,10 @@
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
