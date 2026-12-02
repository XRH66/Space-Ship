# diff：`scripts/eval_audit.py`（SK4-fix，完整副本在 `staging9/scripts/eval_audit.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/eval_audit.py
+++ b/scripts/eval_audit.py
@@ -27,6 +27,12 @@
 
 
 QC_COLL = "QC_EVAL"
+
+
+def _die(msg):
+    """参数有问题就退出 2：不认识的 --xxx、缺值。"""
+    print(msg, file=sys.stderr)
+    raise SystemExit(2)
 
 
 def _args():
@@ -43,8 +49,13 @@
             rest.remove("--clear-copies")
         if "--out" in rest:
             i = rest.index("--out")
+            if i + 1 >= len(rest):
+                _die("--out 后面缺路径")
             out = rest[i + 1]
             rest = rest[:i] + rest[i + 2:]
+        for a in rest:
+            if a.startswith("--"):
+                _die("不认识的参数：%s（eval_audit 只认 --make-copies / --clear-copies / --out）" % a)
         cols = cols or rest
     return cols, out, mode
 
```
