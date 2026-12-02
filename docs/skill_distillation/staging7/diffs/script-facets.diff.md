# diff：`scripts/facets.py`（SK3-fix，完整副本在 `staging7/scripts/facets.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/facets.py
+++ b/scripts/facets.py
@@ -146,4 +146,9 @@
 
 
 if __name__ == "__main__":
+    import sys
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     selftest()
```
