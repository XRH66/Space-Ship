# diff：`scripts/layered_material.py`（SK1-fix-rework1，完整副本在 `staging4/scripts/layered_material.py`）

> 与正式版逐行 unified diff（3 行上下文）。

```diff
--- a/scripts/layered_material.py
+++ b/scripts/layered_material.py
@@ -1,7 +1,10 @@
 """成因分层写实材质构建器（Cycles，纯 bpy，不依赖任何插件 / 第三方节点）。
 
-来源：xiuxian-gateway R8 / R8b（古建牌楼：青瓦、老木、朱漆、红灰墙、青石岩、夯土地面）。
-参数是该项目调好的默认值；新项目复制本文件，把参数挪进自己的 spec 模块，再按参考图调色。
+预设分两类：
+- 建筑类（青瓦、老木、朱漆、红灰墙、青石岩、夯土地面）：来自一个古建项目的调色，[已验证]。
+- 金属类（metal_bare 裸钢 / metal_painted 涂装钢 / metal_anodized 阳极氧化铝）：[待验证]，只过了合成自检，
+  没经过真实项目的渲染验收。反照率取一手导体色板（见 METAL_SPEC 的 source），粗糙度按工艺区间给。
+参数是调好的默认值；新项目复制本文件，把参数挪进自己的 spec 模块，再按参考图调色。
 
 用法 A（库）：
     import layered_material as LM          # 或 exec 本文件
@@ -85,11 +88,75 @@
 MT_MOSS = dict(col_a=(0.035, 0.070, 0.015), col_b=(0.11, 0.12, 0.030), scale=60.0, rough=0.85, sss=0.15)
 
 
-
-
-
-
-# ---------------------------------------------------------------- 节点工具与配方（与项目 build/v2/materials.py 同源）
+# ---------------------------------------------------------------- 金属预设（[待验证]：只过合成自检，没经过真实项目的渲染验收）
+# 导体底色：google/filament 的 docs/Materials.md.html 表 baseColorsConductors（列名 sRGB，十六进制能对上）。
+# 该表的量由金属 n/k 折算出 F0，一手实测见 refractiveindex.info 收录的 Johnson & Christy 数据集；
+# 本文件颜色一律线性，所以这里把 sRGB 换算一次（_s2l）。
+# 粗糙度不是材料常数，是表面状态量：下表区间是常见工艺的工程值，标 [待核]，按参考实测替换。
+def _s2l(c):
+    """sRGB（显示编码）-> 线性。"""
+    out = []
+    for v in c:
+        out.append(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92)
+    return tuple(out)
+
+
+FE_SRGB = (0.77, 0.78, 0.78)          # 铁（裸钢）：baseColorsConductors 表的 sRGB 列，十六进制 #c4c6c6
+AL_SRGB = (0.91, 0.92, 0.92)          # 铝：同一张表的 sRGB 列，十六进制 #e8eaea（0xE8 = 232/255 = 0.910）
+
+MT_METAL_BARE = dict(                 # 裸钢：沿主轴拉丝 + 大尺度氧化斑 + 油污 + 缝脏 + 棱边磨亮；金属度恒 1
+    col=_s2l(FE_SRGB), warm=_s2l((0.80, 0.79, 0.75)), warm_mix=0.30, inst_var=0.16,
+    mottle_scale=1.6, mottle_k=0.14,
+    brush_stretch=(1.0, 60.0, 60.0), brush_scale=3.0,   # 横向压密的拉伸噪波 = 研磨 / 轧制方向
+    oil_scale=6.0, oil_k=0.06,
+    rough=(0.30, 0.62), wear_k=0.10,                    # 底色区间 -> 油污更光 -> 棱边更光
+    micro_scale=90.0, micro_k=0.35, micro_dist=0.0004,
+    ao_dist=0.06, ao_k=0.55, edge_dist=0.006, edge_ao=(0.97, 0.55))
+MT_METAL_PAINTED = dict(              # 涂装钢：漆层是电介质（金属度 0），棱损与划痕处剥漆露金属
+    paint=_s2l((0.34, 0.36, 0.38)), metal=_s2l(FE_SRGB),   # 漆色是设计取值，按项目参考改，不是物性
+    warm=_s2l((0.40, 0.36, 0.33)), warm_mix=0.35, inst_var=0.22,
+    mottle_scale=1.8, mottle_k=0.18,
+    scratch_stretch=(1.0, 8.0, 8.0), scratch_scale=14.0, scratch_th=(0.72, 0.80),
+    chip_edge=0.55, chip_scr=1.0, chip_th=(0.35, 0.75), chip_rough=0.10,
+    rough=(0.38, 0.72), wear_k=0.08,
+    micro_scale=70.0, micro_k=0.30, micro_dist=0.0005,
+    ao_dist=0.08, ao_k=0.60, edge_dist=0.008, edge_ao=(0.97, 0.5))
+MT_METAL_ANODIZED = dict(             # 阳极氧化铝：氧化膜是半金属，封孔晶界 + 边角磨亮露铝（更亮更光）
+    col=_s2l((0.80, 0.82, 0.82)), metal=_s2l(AL_SRGB),     # 氧化膜色是设计取值，按项目参考改，不是物性
+    warm=_s2l((0.82, 0.81, 0.77)), warm_mix=0.25, inst_var=0.14,
+    pore_scale=45.0, mottle_scale=2.4, mottle_k=0.12,
+    metal_lo=0.80, metal_hi=1.00,                       # 氧化膜让它不是纯金属：金属度落在这条带里
+    rough=(0.46, 0.82), wear_k=0.12,
+    micro_scale=120.0, micro_k=0.25, micro_dist=0.0003,
+    ao_dist=0.05, ao_k=0.50, edge_dist=0.006, edge_ao=(0.96, 0.55))
+
+# 声明区间：由上面的参数算出（金属度上下界；粗糙度是底色区间扣掉油污 / 剥漆 / 棱磨之后的范围）。
+# 改预设必须同步改这里——selftest 在节点图上做区间算术复核，对不上就失败。
+METAL_DECL = dict(
+    metal_bare=dict(metallic=(1.00, 1.00), roughness=(0.14, 0.62)),
+    metal_painted=dict(metallic=(0.00, 1.00), roughness=(0.20, 0.72)),
+    metal_anodized=dict(metallic=(0.80, 1.00), roughness=(0.34, 0.82)))
+
+METAL_SOURCE = (
+    "导体底色：google/filament docs/Materials.md.html 表 baseColorsConductors。该表只有三列"
+    "（Metal | sRGB | Hexadecimal | Color），没有单独的线性列；下面两行原样抄自该表：\n"
+    "  Iron     | 0.77, 0.78, 0.78 | #c4c6c6 | -> _s2l -> 0.554, 0.570, 0.570\n"
+    "  Aluminum | 0.91, 0.92, 0.92 | #e8eaea | -> _s2l -> 0.807, 0.828, 0.828\n"
+    "十六进制与 sRGB 两列逐位对得上（0xC4 = 196/255 = 0.769，0xE8 = 232/255 = 0.910），"
+    "所以取的是 sRGB 列，进本文件再线性化一次。该表给的是金属反射色的常用取值，"
+    "其一手数据是金属光学常数 n/k（refractiveindex.info 收录的 Johnson & Christy 数据集）。\n"
+    "粗糙度不是材料常数，是表面状态量：区间是常见工艺的工程值 [待核]，按参考实测替换。")
+METAL_SPEC = dict(
+    metal_bare=dict(label="裸钢", albedo_srgb=FE_SRGB, albedo_linear=_s2l(FE_SRGB), metallic=(0.95, 1.00), roughness=(0.14, 0.62), status="待验证"),
+    metal_painted=dict(label="涂装钢（漆层 + 剥漆露金属）", albedo_srgb=(0.34, 0.36, 0.38), albedo_linear=_s2l((0.34, 0.36, 0.38)), metallic=(0.00, 1.00), roughness=(0.20, 0.72), status="待验证"),
+    metal_anodized=dict(label="阳极氧化铝", albedo_srgb=AL_SRGB, albedo_linear=_s2l(AL_SRGB), metallic=(0.80, 1.00), roughness=(0.34, 0.82), status="待验证"))
+
+
+
+
+
+
+# ---------------------------------------------------------------- 节点工具与配方
 class SB:
     """着色节点小工具：输入既可以是常量也可以是 socket。"""
 
@@ -547,12 +614,78 @@
 
 
 
+def metal_bare(name, P):
+    """裸钢：大尺度氧化斑 + 沿主轴拉丝 + 油污（只动粗糙度）+ 缝脏 + 棱边磨亮；金属度恒 1。"""
+    b = SB(name, P["col"])
+    v = b.coord()
+    c = b.inst_tint(P["col"], P["warm"], P["warm_mix"], P["inst_var"])
+    ox = b.noise(v, P["mottle_scale"], 5.0, 0.62, 0.15)
+    c = b.cscale(c, b.mr(ox, 0.34, 0.70, 1.0 - P["mottle_k"], 1.0 + P["mottle_k"]))
+    st = b.noise(b.coord(stretch=P["brush_stretch"]), P["brush_scale"], 3.0, 0.55)
+    c = b.cscale(c, b.mr(st, 0.30, 0.70, 0.94, 1.06))
+    oil = b.mr(b.noise(v, P["oil_scale"], 6.0, 0.60, 0.30), 0.55, 0.85, 0.0, 1.0, True)
+    e = b.edge(P)
+    rough = b.mr(st, 0.30, 0.70, P["rough"][0], P["rough"][1])
+    rough = b.math("SUBTRACT", rough, b.math("MULTIPLY", oil, P["oil_k"]))
+    rough = b.math("SUBTRACT", rough, b.math("MULTIPLY", e, P["wear_k"]))
+    c = b.mix(b.math("MULTIPLY", e, 0.35), c, b.cscale(c, 1.30))
+    c = b.grime(c, P)
+    h = b.math("ADD", b.math("MULTIPLY", st, 0.6),
+               b.math("MULTIPLY", b.noise(v, P["micro_scale"], 2.0, 0.5), 0.4))
+    return b.finish(c, rough, b.bump(h, P["micro_k"], P["micro_dist"]), **{"Metallic": 1.0})
+
+
+def metal_painted(name, P):
+    """涂装钢：漆层（电介质，金属度 0）+ 棱损与划痕处剥漆露金属；同一个剥漆遮罩驱动色与金属度。"""
+    b = SB(name, P["paint"])
+    v = b.coord()
+    c = b.inst_tint(P["paint"], P["warm"], P["warm_mix"], P["inst_var"])
+    mo = b.noise(v, P["mottle_scale"], 5.0, 0.60, 0.20)
+    c = b.cscale(c, b.mr(mo, 0.32, 0.68, 1.0 - P["mottle_k"], 1.0 + P["mottle_k"]))
+    e = b.edge(P)
+    scr = b.mr(b.noise(b.coord(stretch=P["scratch_stretch"]), P["scratch_scale"], 4.0, 0.60),
+               P["scratch_th"][0], P["scratch_th"][1], 0.0, 1.0, True)
+    chip = b.math("MAXIMUM", b.math("MULTIPLY", e, P["chip_edge"]), b.math("MULTIPLY", scr, P["chip_scr"]))
+    chip = b.mr(chip, P["chip_th"][0], P["chip_th"][1], 0.0, 1.0, True)
+    metal = b.inst_tint(P["metal"], P["warm"], P["warm_mix"], 0.0)
+    c = b.mix(chip, c, metal)
+    rough = b.mr(mo, 0.32, 0.68, P["rough"][0], P["rough"][1])
+    rough = b.math("SUBTRACT", rough, b.math("MULTIPLY", chip, P["chip_rough"]))
+    rough = b.math("SUBTRACT", rough, b.math("MULTIPLY", e, P["wear_k"]))
+    c = b.grime(c, P)
+    h = b.math("ADD", b.math("MULTIPLY", scr, 0.5),
+               b.math("MULTIPLY", b.noise(v, P["micro_scale"], 2.0, 0.5), 0.5))
+    return b.finish(c, rough, b.bump(h, P["micro_k"], P["micro_dist"]), **{"Metallic": chip})
+
+
+def metal_anodized(name, P):
+    """阳极氧化铝：氧化膜是半金属 + 封孔晶界 + 边角磨亮露铝（更亮、更光）。"""
+    b = SB(name, P["col"])
+    v = b.coord()
+    c = b.inst_tint(P["col"], P["warm"], P["warm_mix"], P["inst_var"])
+    pore = b.voronoi(v, P["pore_scale"], "F1", 1.0)
+    c = b.cscale(c, b.mr(pore, 0.0, 0.35, 0.93, 1.05))
+    mo = b.noise(v, P["mottle_scale"], 6.0, 0.60, 0.20)
+    c = b.cscale(c, b.mr(mo, 0.33, 0.70, 1.0 - P["mottle_k"], 1.0 + P["mottle_k"]))
+    e = b.edge(P)
+    c = b.mix(b.math("MULTIPLY", e, 0.45), c, b.cscale(b.inst_tint(P["metal"], P["warm"], P["warm_mix"], 0.0), 1.25))
+    metallic = b.mr(mo, 0.30, 0.70, P["metal_lo"], P["metal_hi"], True)
+    rough = b.mr(pore, 0.0, 0.35, P["rough"][1], P["rough"][0])
+    rough = b.math("SUBTRACT", rough, b.math("MULTIPLY", e, P["wear_k"]))
+    c = b.grime(c, P)
+    h = b.math("ADD", b.math("MULTIPLY", pore, 0.4),
+               b.math("MULTIPLY", b.noise(v, P["micro_scale"], 2.0, 0.5), 0.6))
+    return b.finish(c, rough, b.bump(h, P["micro_k"], P["micro_dist"]), **{"Metallic": metallic})
+
 PRESETS = dict(tile=MT_TILE, ridge=MT_RIDGE, bed=MT_BED, wood=MT_WOOD, lacquer=MT_LACQUER, frame=MT_FRAME,
-               plaster=MT_PLASTER, stone=MT_STONE, stone_dark=MT_STONE_DARK, ground=MT_GROUND, moss=MT_MOSS)
+               plaster=MT_PLASTER, stone=MT_STONE, stone_dark=MT_STONE_DARK, ground=MT_GROUND, moss=MT_MOSS,
+               metal_bare=MT_METAL_BARE, metal_painted=MT_METAL_PAINTED, metal_anodized=MT_METAL_ANODIZED)
 _RECIPE = dict(tile=lambda n, P: tile(n, P), ridge=lambda n, P: tile(n, P), bed=lambda n, P: tile(n, P),
                lacquer=lambda n, P: lacquer(n, P), frame=lambda n, P: lacquer(n, P), plaster=lambda n, P: plaster(n, P),
                stone=lambda n, P: stone(n, P), stone_dark=lambda n, P: stone(n, P), ground=lambda n, P: ground(n, P),
-               moss=lambda n, P: moss(n, P))
+               moss=lambda n, P: moss(n, P),
+               metal_bare=lambda n, P: metal_bare(n, P), metal_painted=lambda n, P: metal_painted(n, P),
+               metal_anodized=lambda n, P: metal_anodized(n, P))
 KINDS = tuple(PRESETS)
 
 
@@ -563,6 +696,74 @@
         return wood(name, P, axis, k)
     return _RECIPE[kind](name, P)
 
+
+# ---------------------------------------------------------------- 金属预设自检
+def _ival(sock, depth=0):
+    """节点图上的区间算术：返回该 socket 可能取到的 [lo, hi]。
+    纹理 / AO / 未知节点按 [0, 1] 保守处理；MapRange 取 To Min / To Max（本文件里的 mr() 一律 clamp）。"""
+    if depth > 40:
+        return (0.0, 1.0)
+    if not sock.is_linked:
+        v = getattr(sock, "default_value", None)
+        if isinstance(v, (int, float)):
+            return (float(v), float(v))
+        return (0.0, 1.0)
+    nd = sock.links[0].from_node
+
+    def iv(i):
+        return _ival(nd.inputs[i], depth + 1)
+
+    def ivn(name):
+        s = nd.inputs.get(name)
+        return (0.0, 1.0) if s is None else _ival(s, depth + 1)
+
+    t = nd.type
+    if t == "MATH" and len(nd.inputs) >= 2:
+        a, b = iv(0), iv(1)
+        op = nd.operation
+        if op == "ADD":
+            return (a[0] + b[0], a[1] + b[1])
+        if op == "SUBTRACT":
+            return (a[0] - b[1], a[1] - b[0])
+        if op == "MULTIPLY":
+            p = (a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1])
+            return (min(p), max(p))
+        if op == "MAXIMUM":
+            return (max(a[0], b[0]), max(a[1], b[1]))
+        if op == "MINIMUM":
+            return (min(a[0], b[0]), min(a[1], b[1]))
+        return (0.0, 1.0)
+    if t == "MAP_RANGE" and nd.clamp:
+        a, b = ivn("To Min"), ivn("To Max")
+        return (min(a[0], b[0]), max(a[1], b[1]))
+    if t == "MIX" and getattr(nd, "data_type", "") == "FLOAT":
+        a, b = iv(2), iv(3)
+        return (min(a[0], b[0]), max(a[1], b[1]))
+    return (0.0, 1.0)
+
+
+def selftest(kinds=None):
+    """金属预设自检：能建出节点树；金属度与粗糙度的图区间落在 METAL_DECL 声明的区间里。"""
+    kinds = list(kinds or METAL_DECL)
+    for kind in kinds:
+        decl = METAL_DECL[kind]
+        m = build(kind, "SELFTEST_" + kind)
+        nt = m.node_tree
+        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
+        assert bs is not None, kind + "：没有 Principled BSDF"
+        assert len(nt.nodes) >= 30, kind + "：节点树只有 %d 个节点" % len(nt.nodes)
+        mi = _ival(bs.inputs["Metallic"])
+        ri = _ival(bs.inputs["Roughness"])
+        lo, hi = decl["metallic"]
+        assert mi[0] >= lo - 1e-6 and mi[1] <= hi + 1e-6, \
+            "%s：金属度图区间 %s 越出声明 %s" % (kind, mi, decl["metallic"])
+        lo, hi = decl["roughness"]
+        assert ri[0] >= lo - 1e-6 and ri[1] <= hi + 1e-6, \
+            "%s：粗糙度图区间 %s 越出声明 %s" % (kind, ri, decl["roughness"])
+        assert ri[0] > 0.0, kind + "：粗糙度下界 <= 0"
+        print("SELFTEST %-16s ok  nodes=%d  metallic=(%.2f, %.2f)  roughness=(%.2f, %.2f)"
+              % (kind, len(nt.nodes), mi[0], mi[1], ri[0], ri[1]))
+    print("layered_material selftest ok：%d 个金属预设建出节点树，金属度 / 粗糙度落在声明区间内" % len(kinds))
 
 # ---------------------------------------------------------------- 色板自检
 def swatch(out, kinds=KINDS, size=0.5, samples=64, res=(2000, 340)):
@@ -617,3 +818,5 @@
     a = sys.argv[sys.argv.index("--") + 1:]
     if a[:1] == ["--swatch"] and len(a) >= 2:
         swatch(a[1])
+    elif a[:1] == ["--selftest"]:
+        selftest()
```
