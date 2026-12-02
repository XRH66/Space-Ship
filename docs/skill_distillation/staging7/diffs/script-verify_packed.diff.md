# diff：`scripts/verify_packed.py`（SK3-fix，完整副本在 `staging7/scripts/verify_packed.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/verify_packed.py
+++ b/scripts/verify_packed.py
@@ -6,9 +6,9 @@
 在 Blender 里跑时用适配器采集真实数据。
 
 用法：
-  python verify_packed.py --selftest
-  blender -b <file>.blend --python-exit-code 1 --python verify_packed.py -- --check
-  blender -b <file>.blend --python-exit-code 1 --python verify_packed.py -- --check --json out.json
+  python -B verify_packed.py --selftest
+  blender -b <file>.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python verify_packed.py -- --check
+  blender -b <file>.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python verify_packed.py -- --check --json out.json
 
 判据（与项目无关，阈值由调用方定）：
   - source == "FILE" 的图：必须 packed，且 size[0] > 0 且 size[1] > 0；
@@ -142,4 +142,8 @@
 
 
 if __name__ == "__main__":
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     sys.exit(main())
```
