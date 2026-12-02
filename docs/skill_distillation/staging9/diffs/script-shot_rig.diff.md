# diff：`scripts/shot_rig.py`（SK4-fix，完整副本在 `staging9/scripts/shot_rig.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/shot_rig.py
+++ b/scripts/shot_rig.py
@@ -17,6 +17,12 @@
 from mathutils import Vector
 
 
+def _die(msg):
+    """参数有问题就退出 2：不认识的 --xxx、位置参数个数不对。"""
+    print(msg, file=sys.stderr)
+    raise SystemExit(2)
+
+
 def _cfg():
     g = globals()
     shots, out = g.get("SHOTS"), g.get("OUT_DIR")
@@ -29,7 +35,12 @@
         if "--no-sun" in rest:
             sun = False
             rest.remove("--no-sun")
-        if len(rest) >= 2:
+        for a in rest:
+            if a.startswith("--"):
+                _die("不认识的参数：%s（shot_rig 只认 --keep-comp / --no-sun，另要两个位置参数：shots.json 与输出目录）" % a)
+        if rest and len(rest) != 2:
+            _die("位置参数要两个（shots.json、输出目录），现在 %d 个：%s" % (len(rest), " ".join(rest)))
+        if len(rest) == 2:
             shots = json.load(open(rest[0], encoding="utf-8"))
             out = rest[1]
     return shots, out, sun, comp_off, g.get("SAMPLES", 48), g.get("RES", (1200, 800))
```
