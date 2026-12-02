# diff：`scripts/audit_instances.py`（SK4-fix，完整副本在 `staging9/scripts/audit_instances.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/audit_instances.py
+++ b/scripts/audit_instances.py
@@ -3,6 +3,7 @@
 把指定载体对象的实例按 depsgraph 展开成世界坐标 BVH，包围盒预筛后两两求交。
 
     blender -b file.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python audit_instances.py -- 载体A 载体B … [--xmin 4.5] [--out out.json]
+（--json 是 --out 的别名；不认识的 --xxx 一律报错并按退出码 2 退出，不会被当成对象名）
 或在会话里 exec，先设全局 INST_NAMES = [...]（可选 INST_XMIN、INST_OUT）。
 对象之间模式（逐对象审计只看自交，看不到两个对象互穿）：
     blender -b file.blend --python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True" --python audit_instances.py -- --objects 对象或集合名… [--out out.json]
@@ -20,6 +21,12 @@
 from mathutils import Vector
 
 
+def _die(msg):
+    """参数有问题就退出 2：不认识的 --xxx、缺值。宁可停下，也不要把它当成对象名吞掉。"""
+    print(msg, file=sys.stderr)
+    raise SystemExit(2)
+
+
 def _cfg():
     g = globals()
     names, xmin, out = list(g.get("INST_NAMES", [])), g.get("INST_XMIN", None), g.get("INST_OUT", None)
@@ -28,17 +35,24 @@
         rest = sys.argv[sys.argv.index("--") + 1:]
         i = 0
         while i < len(rest):
-            if rest[i] == "--xmin":
+            tok = rest[i]
+            if tok == "--xmin":
+                if i + 1 >= len(rest):
+                    _die("--xmin 后面缺数值")
                 xmin = float(rest[i + 1])
                 i += 2
-            elif rest[i] == "--objects":
+            elif tok == "--objects":
                 globals()["OBJ_MODE"] = True
                 i += 1
-            elif rest[i] == "--out":
+            elif tok in ("--out", "--json"):        # --json 是 --out 的别名（老文档里写的就是 --json）
+                if i + 1 >= len(rest):
+                    _die(tok + " 后面缺路径")
                 out = rest[i + 1]
                 i += 2
+            elif tok.startswith("--"):
+                _die("不认识的参数：%s（只认 --xmin / --out / --json / --objects）" % tok)
             else:
-                names.append(rest[i])
+                names.append(tok)
                 i += 1
     return names, xmin, out
 
```
