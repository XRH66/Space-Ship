# diff：`scripts/meshbuild.py`（SK2-legacy，完整副本在 `staging6/scripts/meshbuild.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/meshbuild.py
+++ b/scripts/meshbuild.py
@@ -5,18 +5,16 @@
 position, plus faces carrying an opaque *slot* key.  Nothing here creates
 Blender data; ``build_bpy.finish`` turns a collector into an object.
 
-Primitives: ``box`` / ``box_local`` (axis-aligned, frame-local); ``prism_x/y/z``
-(a 2-D loop extruded along one axis into a closed solid, caps triangulated by
-``poly2d.ear_clip``); ``plate_holes`` (a plate with holes -- caps need a
-hole-aware tessellator injected); ``lathe_open`` (open ``(radius, along)``
-profile revolved, both ends capped); ``revolve_closed`` (closed profile, the
-surface closes on itself: rings, washers); ``ring_plate`` (rectangular-section
-annulus, written out because it is the flange/washer base).
+Primitives here: ``box`` / ``box_local`` (axis-aligned, frame-local).
+
+The solid primitives that emit into a ``Collector`` -- ``prism`` / ``prism_x/y/z``,
+``plate_holes``, ``lathe_open``, ``revolve_closed``, ``ring_plate`` -- were split
+out into ``prims.py`` to keep each file reviewable; import them from there.
 
 Frames are 4x4 matrices as 16 floats (row-major) or a nested 4x4 list, so no
 ``mathutils`` is needed.  Slot keys are any hashable -- the caller decides.
 
-``plate_holes`` deliberately does **not** bundle a general tessellator: a
+``prims.plate_holes`` deliberately does **not** bundle a general tessellator: a
 pure-Python fallback that silently produced a different triangulation would be
 a trap, so holes without a tessellator raise instead.  To rebuild an existing
 asset exactly, inject the host's tessellator
@@ -29,11 +27,9 @@
 
 from poly2d import area2, dedupe_poly, ear_clip
 
-__all__ = [
-    "Collector", "m4_apply", "box", "box_local",
-    "prism", "prism_x", "prism_y", "prism_z", "plate_holes",
-    "lathe_open", "revolve_closed", "ring_plate",
-]
+# Only what this module actually defines.  The solid primitives live in
+# ``prims`` (which imports this module -- a re-export here would be a cycle).
+__all__ = ["Collector", "m4_apply", "box", "box_local"]
 
 
 # ---------------------------------------------------------------- collector
```
