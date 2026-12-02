# diff：`scripts/layered_material.py`（SK4-fix，完整副本在 `staging9/scripts/layered_material.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/layered_material.py
+++ b/scripts/layered_material.py
@@ -824,3 +824,6 @@
         swatch(a[1])
     elif a[:1] == ["--selftest"]:
         selftest()
+    else:
+        print("不认识的参数：%s（只认 --selftest / --swatch <png>）" % (" ".join(a) or "(空)"), file=sys.stderr)
+        raise SystemExit(2)
```
