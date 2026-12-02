# diff：`scripts/rigkit.py`（SK3-fix，完整副本在 `staging7/scripts/rigkit.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/rigkit.py
+++ b/scripts/rigkit.py
@@ -342,6 +342,10 @@
 
 
 if __name__ == '__main__':
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if '--selftest' in sys.argv:
         sys.exit(0 if _selftest() else 1)
     print(__doc__)```
