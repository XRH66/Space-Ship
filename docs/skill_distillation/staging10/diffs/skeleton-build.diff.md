# diff：`examples/project_skeleton/build.py`（SK5-fix）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/examples/project_skeleton/build.py
+++ b/scripts/examples/project_skeleton/build.py
@@ -49,6 +49,7 @@
     import build_bpy
     import rigkit
     import rigcheck
+    import layered_material
     import spec
 
     need = ("UNITS", "REFS", "ANCHORS", "PARAMS", "PIVOTS", "PARTS", "MATERIALS", "ASSET")
@@ -90,11 +91,15 @@
             raise SystemExit("枢轴父子链成环或断链：%s" % ", ".join(q["name"] for q in pending))
 
     # 3 件：每个件建一个盒子，挂到 spec 指定的那个枢轴下
+    # 材质：spec.MATERIALS 的值是 layered_material 的预设名，名字写错就停下并指名道姓
     mats = {}
     for slot in sorted(set(spec.MATERIALS)):
-        m = bpy.data.materials.new("M_" + slot)
-        m.use_nodes = True
-        mats[slot] = m
+        kind = spec.MATERIALS[slot]
+        try:
+            mats[slot] = layered_material.build(kind, "M_" + slot)
+        except KeyError:
+            raise SystemExit("材质槽 %r 的预设 %r 不在 layered_material.PRESETS 里（可用：%s）"
+                             % (slot, kind, ", ".join(sorted(layered_material.PRESETS))))
     for p in spec.PIVOTS:
         for part in p["parts"]:
             e = meshbuild.Collector()
```
