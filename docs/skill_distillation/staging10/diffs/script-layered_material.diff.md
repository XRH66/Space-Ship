# diff：`scripts/layered_material.py`（SK5-fix，完整副本在 `staging10/scripts/layered_material.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/layered_material.py
+++ b/scripts/layered_material.py
@@ -3,7 +3,7 @@
 预设分两类：
 - 建筑类（青瓦、老木、朱漆、红灰墙、青石岩、夯土地面）：来自一个古建项目的调色，[已验证]。
 - 金属类（metal_bare 裸钢 / metal_painted 涂装钢 / metal_anodized 阳极氧化铝）：[待验证]，只过了合成自检，
-  没经过真实项目的渲染验收。反照率取一手导体色板（见 METAL_SPEC 的 source），粗糙度按工艺区间给。
+  没经过真实项目的渲染验收。反照率取一手导体色板（见 METAL_SOURCE），粗糙度按工艺区间给。
 参数是调好的默认值；新项目复制本文件，把参数挪进自己的 spec 模块，再按参考图调色。
 
 用法 A（库）：
@@ -147,7 +147,7 @@
     "其一手数据是金属光学常数 n/k（refractiveindex.info 收录的 Johnson & Christy 数据集）。\n"
     "粗糙度不是材料常数，是表面状态量：区间是常见工艺的工程值 [待核]，按参考实测替换。")
 METAL_SPEC = dict(
-    metal_bare=dict(label="裸钢", albedo_srgb=FE_SRGB, albedo_linear=_s2l(FE_SRGB), metallic=(0.95, 1.00), roughness=(0.14, 0.62), status="待验证"),
+    metal_bare=dict(label="裸钢", albedo_srgb=FE_SRGB, albedo_linear=_s2l(FE_SRGB), metallic=(1.00, 1.00), roughness=(0.14, 0.62), status="待验证"),
     metal_painted=dict(label="涂装钢（漆层 + 剥漆露金属）", albedo_srgb=(0.34, 0.36, 0.38), albedo_linear=_s2l((0.34, 0.36, 0.38)), metallic=(0.00, 1.00), roughness=(0.20, 0.72), status="待验证"),
     metal_anodized=dict(label="阳极氧化铝", albedo_srgb=AL_SRGB, albedo_linear=_s2l(AL_SRGB), metallic=(0.80, 1.00), roughness=(0.34, 0.82), status="待验证"))
 
@@ -432,9 +432,12 @@
 def lacquer(name, P):
     """朱漆：褪色 → 雨痕 → 龟裂 → 剥落露地仗（棱角先掉）。"""
     b = SB(name, P["col"])
-    v = b.coord(inst=False)
+    var = float(P.get("inst_var", 0.0))            # 逐件色差：0 = 关（默认外观不变）
+    v = b.coord(inst=var > 0)
     fade = b.noise(v, P["fade_scale"], 5.0, 0.6)
     c = b.mix(b.mr(fade, 0.35, 0.75, 0.0, P["fade_k"], True), P["col"], P["faded"])
+    if var > 0:
+        c = b.inst_tint(c, P["col"], 0.0, var)     # 只动明度，朱色不偏
     st = b.noise(b.vscale(v, P["streak_scale"]), 1.0, 4.0, 0.55)
     c = b.mix(b.mr(st, 0.5, 0.75, 0.0, P["streak_k"]), c, b.cscale(c, 0.55))
     cq = b.voronoi(v, P["craq_scale"], "DISTANCE_TO_EDGE")
@@ -456,11 +459,14 @@
 def plaster(name, P):
     """红灰墙心：刷浆斑驳 + 起皮露白灰 + 砂粒 + 发丝裂；streak / damp 来自 GN。"""
     b = SB(name, P["col"])
-    v = b.coord(inst=False)
+    var = float(P.get("inst_var", 0.0))
+    v = b.coord(inst=var > 0)
     w1 = b.noise(v, P["wash_scale"][0], 4.0, 0.6)
     w2 = b.noise(v, P["wash_scale"][1], 3.0, 0.5)
     k = P["wash_k"]
     c = b.cscale(P["col"], b.mr(b.math("ADD", w1, b.math("MULTIPLY", w2, 0.4)), 0.4, 1.0, 1.0 - k, 1.0 + k))
+    if var > 0:
+        c = b.inst_tint(c, P["col"], 0.0, var)
     fl = b.mr(b.noise(v, P["flake_scale"], 7.0, 0.7), P["flake_th"][0], P["flake_th"][1], 0, 1)
     c = b.mix(fl, c, P["flake_col"])
     wob = b.n("ShaderNodeVectorMath", operation="ADD")                       # 发丝裂：坐标先被噪波扭曲，避免规则多边形网
@@ -581,9 +587,12 @@
 def ground(name, P):
     """场地：夯土底（两色大斑）+ 碎石（Voronoi 胞，局部成片）+ 细砂凹凸；离台基越近越湿暗。"""
     b = SB(name, P["col"])
-    v = b.coord(inst=False)
+    var = float(P.get("inst_var", 0.0))
+    v = b.coord(inst=var > 0)
     mo = b.noise(v, P["mottle_scale"], 6.0, 0.6, 0.3)
     c = b.mix(b.mr(mo, 0.35, 0.7, 0, P["mottle_k"], True), P["col"], P["col2"])
+    if var > 0:
+        c = b.inst_tint(c, P["col2"], 0.0, var)
     gd = b.voronoi(v, P["gravel_scale"], "F1", 1.0)
     gcol = b.voronoi(v, P["gravel_scale"], "F1", 1.0, out="Color")
     gm = b.math("MULTIPLY", b.mr(gd, P["gravel_r"], P["gravel_r"] * 0.7, 0, 1, True),
@@ -745,6 +754,12 @@
 def selftest(kinds=None):
     """金属预设自检：能建出节点树；金属度与粗糙度的图区间落在 METAL_DECL 声明的区间里。"""
     kinds = list(kinds or METAL_DECL)
+    # 元数据不许再漂：METAL_SPEC 的 metallic / roughness 必须与 METAL_DECL 逐项相等
+    for kind in METAL_DECL:
+        spec_ = METAL_SPEC[kind]
+        for key in ("metallic", "roughness"):
+            a, b = tuple(spec_[key]), tuple(METAL_DECL[kind][key])
+            assert a == b, "%s.%s 元数据 %s 与 METAL_DECL %s 不一致" % (kind, key, a, b)
     for kind in kinds:
         decl = METAL_DECL[kind]
         m = build(kind, "SELFTEST_" + kind)
```
