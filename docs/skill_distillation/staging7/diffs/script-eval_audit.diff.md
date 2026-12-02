# diff：`scripts/eval_audit.py`（SK3-fix，完整副本在 `staging7/scripts/eval_audit.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/eval_audit.py
+++ b/scripts/eval_audit.py
@@ -1,7 +1,7 @@
 """审计求值后的网格（修改器 / 几何节点之后），而不是原网格。
 
 在 Blender 里运行（任一通道均可）：
-    blender file.blend --background --python eval_audit.py -- COL_A COL_B --out audit.json
+    blender file.blend --background --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python eval_audit.py -- COL_A COL_B --out audit.json
 或在已打开的会话里 exec 本文件，先设全局变量 AUDIT_COLLECTIONS = ["COL_A", ...]。
 
 副本模式（给只审原网格的外部审计工具用，如插件 audit_mesh）：
@@ -312,6 +312,10 @@
 
 
 if __name__ == "__main__":
+    try:
+        sys.stdout.reconfigure(encoding="utf-8")
+    except Exception:
+        pass
     if "--selftest" in sys.argv:
         _ok, _bad = selftest()
         raise SystemExit(0 if _bad == 0 else 1)
```
