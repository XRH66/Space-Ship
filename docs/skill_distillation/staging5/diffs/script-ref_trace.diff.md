# diff：`scripts/ref_trace.py`（SK2-fix，完整副本在 `staging5/scripts/ref_trace.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/ref_trace.py
+++ b/scripts/ref_trace.py
@@ -337,7 +337,7 @@
         sys.stdout.reconfigure(encoding="utf-8")
     except Exception:
         pass
-    if argv[:1] == ["selftest"]:
+    if argv[:1] in (["selftest"], ["--selftest"]):   # --selftest 只是别名，与 selftest 行为完全一致
         return 0 if selftest() else 1
     p = argparse.ArgumentParser()
     sp = p.add_subparsers(dest="cmd")
```
