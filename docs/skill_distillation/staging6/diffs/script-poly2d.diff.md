# diff：`scripts/poly2d.py`（SK2-legacy，完整副本在 `staging6/scripts/poly2d.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/poly2d.py
+++ b/scripts/poly2d.py
@@ -4,8 +4,9 @@
 Domain-neutral core: plain tuples of floats in and out; nothing knows about
 metres, axes, sides or materials.  Closed loops: ``area2``, ``dedupe_poly``,
 ``chamfer_rect``, ``point_in_polygon``, ``ear_clip``, ``ear_clip_exact``,
-``clip_half_2d``, ``clip_z``.  Open polylines: ``offset_path`` (miter),
-``clip_z`` (band).  Open polylines live in ``polyline.py``.
+``clip_half_2d``, ``clip_z``.  Open polylines: ``clip_z`` (band); the rest of the
+open-polyline set (``offset_path`` with a miter, ``seg_dist``, ``clip_path_z``)
+lives in ``polyline.py``.
 
 ``clip_path_z`` is the important one historically: a clipper that only
 extrapolates the first and last segment of a polyline will happily emit points
@@ -20,15 +21,14 @@
 ``ear_clip_exact`` uses a closed containment test plus a no-ear fallback, is
 correct on the shapes ``ear_clip`` gets wrong, and is never used implicitly.
 Neither handles holes: plates with holes need a tessellator injected (see
-``meshbuild.plate_holes``; in Blender, ``mathutils.geometry.tessellate_polygon``).
+``prims.plate_holes``; in Blender, ``mathutils.geometry.tessellate_polygon``).
 Run ``python poly2d.py --selftest``.
 """
 import math
 import sys
 
 __all__ = ["area2", "dedupe_poly", "chamfer_rect", "point_in_polygon",
-           "ear_clip", "ear_clip_exact", "offset_path", "clip_half_2d",
-           "clip_z"]
+           "ear_clip", "ear_clip_exact", "clip_half_2d", "clip_z"]
 
 EPS = 1e-12
 
```
