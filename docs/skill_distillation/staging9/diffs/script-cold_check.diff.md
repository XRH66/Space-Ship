# diff：`scripts/cold_check.py`（SK4-fix，完整副本在 `staging9/scripts/cold_check.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/cold_check.py
+++ b/scripts/cold_check.py
@@ -384,6 +384,10 @@
 
 
 if __name__ == "__main__":
+    try:                                     # --selftest 分支不走 main()，这里也得设一次
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if "--selftest" in sys.argv:
         p, f = selftest()
         sys.exit(0 if f == 0 else 1)
```
