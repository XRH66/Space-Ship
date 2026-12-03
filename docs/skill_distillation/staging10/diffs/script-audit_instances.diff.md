# diff：`scripts/audit_instances.py`（SK5-fix，完整副本在 `staging10/scripts/audit_instances.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/audit_instances.py
+++ b/scripts/audit_instances.py
@@ -12,6 +12,9 @@
 - 只审"本不该相交"的件（成排杆件、栏杆、阵列件）。按设计搭接的件（上下片、叠压件）不要放进来，否则全是假阳性。
 - --xmin：只审 |x| ≥ 该值（m）的实例（只看接口 / 新加区域时用，省时间）。
 - 贴合面（共面接触）也会报相交：两层件设计上贴合时，先按净距规则让开（见 pitfalls"叠层净距"），再审。
+- --allow A,B：**设计接触白名单**，可重复给。实例模式下 A / B 是**实例源对象名**（`-- 载体…` 里那些名字），
+  `A,A` 表示同源实例之间的接触；对象模式下是对象名。命中白名单的对进 `allowed_contacts`（带计数），
+  不计入判定；其余照旧进违规列表。**它只做分流，不测穿透深度**——深度登记按 geometry-math.md §6b 写进 spec。
 [实测：转角阵列回归里下放前后的对数对比（读数与构造见 `case-xiuxian.md`）]
 """
 import sys
@@ -30,6 +33,7 @@
 def _cfg():
     g = globals()
     names, xmin, out = list(g.get("INST_NAMES", [])), g.get("INST_XMIN", None), g.get("INST_OUT", None)
+    allow = {tuple(sorted(t)) for t in g.get("INST_ALLOW", [])}
     g["OBJ_MODE"] = g.get("OBJ_MODE", False)
     if "--" in sys.argv:
         rest = sys.argv[sys.argv.index("--") + 1:]
@@ -49,15 +53,36 @@
                     _die(tok + " 后面缺路径")
                 out = rest[i + 1]
                 i += 2
+            elif tok == "--allow":
+                if i + 1 >= len(rest):
+                    _die("--allow 后面缺值（形如 A,B）")
+                val = rest[i + 1]
+                parts = [x.strip() for x in val.split(",")]
+                if len(parts) != 2 or not all(parts):
+                    _die("--allow 的格式要 A,B（现在是 %r）" % val)
+                allow.add(tuple(sorted(parts)))
+                i += 2
             elif tok.startswith("--"):
-                _die("不认识的参数：%s（只认 --xmin / --out / --json / --objects）" % tok)
+                _die("不认识的参数：%s（只认 --xmin / --out / --json / --objects / --allow）" % tok)
             else:
                 names.append(tok)
                 i += 1
-    return names, xmin, out
+    return names, xmin, out, allow
 
 
-def run(names, xmin=None):
+def _split(pairs, allow):
+    """按白名单把对分红：命中 allow 的进 allowed（带计数），其余是违规。"""
+    bad, ok = [], {}
+    for p in pairs:
+        key = " × ".join(sorted((p[0], p[2])))
+        if tuple(sorted((p[0], p[2]))) in allow:
+            ok[key] = ok.get(key, 0) + 1
+        else:
+            bad.append(p)
+    return bad, ok
+
+
+def run(names, xmin=None, allow=frozenset()):
     dg = bpy.context.evaluated_depsgraph_get()
     items = []
     for inst in dg.object_instances:
@@ -81,14 +106,16 @@
                 continue
             if a["bvh"].overlap(b["bvh"]):
                 pairs.append((a["src"], a["at"], b["src"], b["at"]))
+    bad, allowed = _split(pairs, allow)
     by = {}
-    for p in pairs:
+    for p in bad:
         k = " × ".join(sorted((p[0], p[2])))
         by[k] = by.get(k, 0) + 1
-    return dict(verdict="pass" if not pairs else "fail", instances=len(items), overlap_pairs=len(pairs), by_pair=by, sample=pairs[:12])
+    return dict(verdict="pass" if not bad else "fail", instances=len(items), overlap_pairs=len(bad),
+                by_pair=by, allowed_contacts=allowed, allowed_total=sum(allowed.values()), sample=bad[:12])
 
 
-def run_objects(names):
+def run_objects(names, allow=frozenset()):
     dg = bpy.context.evaluated_depsgraph_get()
     obs = []
     for nm in names:
@@ -103,29 +130,35 @@
             items.append(dict(src=ob.name, lo=Vector([min(v[k] for v in vs) for k in range(3)]), hi=Vector([max(v[k] for v in vs) for k in range(3)]),
                               bvh=BVHTree.FromPolygons(vs, [list(p.vertices) for p in me.polygons])))
         ev.to_mesh_clear()
-    by = {}
+    by, allowed = {}, {}
     for i in range(len(items)):
         for j in range(i + 1, len(items)):
             a, b = items[i], items[j]
             if any(a["hi"][k] < b["lo"][k] or b["hi"][k] < a["lo"][k] for k in range(3)):
                 continue
             n = len(a["bvh"].overlap(b["bvh"]))
-            if n:
-                by[a["src"] + " × " + b["src"]] = n
-    return dict(verdict="pass" if not by else "fail", objects=len(items), overlap_pairs=len(by), by_pair=by)
+            if not n:
+                continue
+            key = " × ".join(sorted((a["src"], b["src"])))
+            if tuple(sorted((a["src"], b["src"]))) in allow:
+                allowed[key] = n
+            else:
+                by[key] = n
+    return dict(verdict="pass" if not by else "fail", objects=len(items), overlap_pairs=len(by), by_pair=by,
+                allowed_contacts=allowed, allowed_total=sum(allowed.values()))
 
 
 if __name__ == "__main__":
-    names, xmin, out = _cfg()
+    names, xmin, out, allow = _cfg()
     if not names:
         print(__doc__)
     elif globals().get("OBJ_MODE"):
-        res = run_objects(names)
+        res = run_objects(names, allow)
         print("OBJECTS", json.dumps(res, ensure_ascii=False))
         if out:
             json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
     else:
-        res = run(names, xmin)
+        res = run(names, xmin, allow)
         print("INSTANCES", json.dumps({k: v for k, v in res.items() if k != "sample"}, ensure_ascii=False))
         if out:
             json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
```
