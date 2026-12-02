# diff：`scripts/build_bpy.py`（SK2-legacy，完整副本在 `staging6/scripts/build_bpy.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/build_bpy.py
+++ b/scripts/build_bpy.py
@@ -15,7 +15,7 @@
 build an open shell and close it once, instead of closing every piece by hand.
 
 ``mathutils_triangulator`` is the hole-aware tessellator to inject into
-``meshbuild.plate_holes``.  It wraps ``mathutils.geometry.tessellate_polygon``
+``prims.plate_holes``.  It wraps ``mathutils.geometry.tessellate_polygon``
 and returns point triples, so a plate rebuilt through it gets the **same**
 triangulation as the source kit did.
 
@@ -146,7 +146,8 @@
 def surface_patch(section, name, collection, facets, s0, s1, v0, v1, d0, d1, slot, materials,
                   bevel=0.0, seal=True, bevel_segments=3):
     """Shell built from a section: offset the facet chain twice, extrude along the axis."""
-    from poly2d import dedupe_poly, offset_path
+    from poly2d import dedupe_poly          # 闭多边形去重
+    from polyline import offset_path        # 开路径偏移（miter），在 polyline 里
 
     path = section.path_of(facets, v0, v1)
     a = offset_path(path, d0)
@@ -245,6 +246,36 @@
     m = matrix_from((1, 0, 0, 2, 0, 1, 0, 3, 0, 0, 1, 4, 0, 0, 0, 1))
     check('matrix_from', tuple(m.translation) == (2.0, 3.0, 4.0), str(tuple(m.translation)))
 
+    # surface_patch：把截面上的一条面链偏移 d0 / d1 两次夹成薄壳，再沿轴挤出。
+    # 用一个最小截面（矩形，取一条直的上边）→ 路径是直段、没有斜接，厚度是解析值 d1 - d0。
+    try:
+        from sectionkit import ConstantSection
+        sec = ConstantSection([(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)],
+                              {'top': (1, 2)}, axis='y')
+        D0, D1, S0, S1 = 0.02, 0.05, 0.0, 0.4
+        patch = surface_patch(sec, 'SELFTEST_PATCH', col, ['top'], S0, S1, None, None,
+                              D0, D1, 'a', mats)
+        check('surface_patch object', patch is not None and patch.type == 'MESH')
+        bmp = bmesh.new()
+        bmp.from_mesh(patch.data)
+        check('surface_patch sealed',
+              sum(1 for ed in bmp.edges if len(ed.link_faces) == 1) == 0,
+              '%d boundary edges' % sum(1 for ed in bmp.edges if len(ed.link_faces) == 1))
+        bmp.free()
+        pb = [patch.matrix_world @ Vector(c) for c in patch.bound_box]
+        ext = (max(v.x for v in pb) - min(v.x for v in pb),
+               max(v.y for v in pb) - min(v.y for v in pb),
+               max(v.z for v in pb) - min(v.z for v in pb))
+        # 容差 2e-6：Collector 把顶点按 1e-6 归并（vid() 里 round(..., 6)），
+        # 断言比这更严只会量到归并误差，量不到几何。
+        check('surface_patch thickness = d1-d0', abs(ext[2] - (D1 - D0)) < 2e-6,
+              '%.6f vs %.6f' % (ext[2], D1 - D0))
+        check('surface_patch facet length / axis span',
+              abs(ext[0] - 1.0) < 2e-6 and abs(ext[1] - (S1 - S0)) < 2e-6,
+              '%.6f x %.6f' % (ext[0], ext[1]))
+    except Exception as exc:                       # import 断了也要算 FAIL，不要炸掉整轮自检
+        check('surface_patch runs', False, '%s: %s' % (type(exc).__name__, exc))
+
     total = ok + len(bad)
     print('[self-test] build_bpy: %d/%d pass' % (ok, total))
     if bad:
```
