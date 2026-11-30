# 派活单：F2 · 左舷文字翻正（「08」几何 + 8 张贴花丝印）

> 主控：Claude（2026-11-30）。执行：Codex 中的 DeepSeek。**F1 验收通过后才开始**（要用 F1 新建的 `tools/asset_paths.py`）。
> 依据：DECISIONS **D052**（老大定：左舷文字也要读正，两舷都读正，不采用「只上右舷」）；审计 H5；本单方案经过 3 路只读调查 + 1 路对抗复核，探测脚本在主控 scratchpad，数据都已写进本单。
> 一句话：左舷所有反字（「80」「A1.A」以及各处丝印）改成正读；**字块之外的任何像素、任何几何、右舷外表面一律不变**。

## 0. 硬约束（违反任何一条即整单打回）

1. **封版只读**：`build/epochs/`、`build/export/` 只许读。终版补丁只写副本 `build/samples/ship_v11_epoch3_final_portfix.blend`，路径必须经过 `guard_output()`。
2. **不碰活 GUI**：不准运行 `tools/gui_open.py`、`gui_restart.py`、`save_snapshot.py`，不准连 9876/9877。老大 GUI 里有未落盘的 20s 动画（D046/D047/D052）。
3. **终版补丁只做增量**：补丁脚本里**不准调用**任何 `build_*_mat`、`apply_ship_materials`、`apply_top_detail_maps`、`apply_dark_grey_differentiation`、`_clear_tree`。这些函数会 `nodes.clear()`，把老大在 GUI 里手调的参数抹掉。
4. **按类型识别节点**：一律按 `node.type` 和 `image.name` 识别，**不准按节点名**。5 大区材质是在中文 GUI 里建的，节点名都是「图像纹理」「映射范围.005」这类中文。
5. 不改：`spec.py`；灯光、采样、色彩管理（Q3 未定）；动画与时间轴；`modules/mod_*.py` 的几何；字的**内容**（`-R`/`STBD` 这类右舷文案保持原样，改不改由老大另定）；`>>>>>>` 条纹、警示斜纹、导引箭头（它们不是字，镜像后的指向在物理上就是对的）。
6. 渲染最多同时 2 个进程，必须拿 `build/render.lock`（用 `build_ship.acquire_render_lock` / `release_render_lock`）。
7. 不改行尾，不顺手重构。

## 1. 写作用域（主控本单授权）

| 允许写 | 用途 |
|---|---|
| `tools/portflip_lib.py`（新） | 纯 numpy 的字框翻转与门禁（模块顶层**不准** import bpy）；`bake_port_readable(ob)`（在函数内部 import bmesh） |
| `tools/port_text_boxes.json`（新） | 字框数据 |
| `tools/gen_port_text_variants.py`（新） | 离线生成 6 张 `*_port.png` |
| `modules/mat_ship_core.py` | `generate_a1a_decals` 同时输出 port 版本；新增 `PORT_TEXT_IMAGES`、`_portflip_factor`、`apply_port_text_flip`；挂接点见 §4.3 |
| `tools/build_ship.py`、`tools/run_ship_materials.py` | `PORT_READABLE_GEOM` 分支（§3） |
| `tools/patch_portflip.py`（新） | 给终版副本打补丁 |
| `tools/checks_portflip.py`（新） | 验收 |
| `tools/closeups_portflip.py`（新） | 8 张核对特写 |
| `tools/README.md` | 登记以上新脚本 |
| 产物 | `build/textures/<stem>_port.png`（8 张）、`build/samples/ship_v11_epoch3_final_portfix.blend`、`renders/sample/portflip_*.png` |

**不许写**：`docs/`、`ProjectStatus.md`、`DECISIONS.md`、`TASK_LEDGER.json`、`WorkLogs/`、`briefs/`、`modules/mat_B0_mid08.py`（单件 +X 样件用，没有左舷）、任何现有 `gen_tex_*.py` 和 `gen_mid08_*.py` 生成器。

## 2. 根因（已实测，不用重查）

| 现象 | 根因 | 证据 |
|---|---|---|
| 左舷「08」读成「80」，字形也是镜像的 | 「08」是真几何：`MID_number_01`，3 mm 厚字牌，由 `modules/mod_B0_mid08.py:1200-1247` 生成。Mirror_X（mirror_object=`MIRROR_ORIGIN_X0`）在 X=-8.80 处生成的副本 Y 坐标没变；左舷观察者的屏幕右方是 -Y，所以看反了 | 原网格 X[8.802,8.804]；字形 0 在 Y[3.511,4.434]（32 顶点），字形 8 在 Y[4.612,5.534]（48 顶点）；Z[-1.390,0.097]；求值后共 160 顶点 / 256 面；只有一个修改器 Mirror_X；`data.users==1` |
| 左舷丝印全部左右反 | 侧面贴花的 UV 只取 Object.Y/Z（`u=MapRange(Object.Y,y0,y1)`，`v=MapRange(Object.Z,z0,z1)`），两舷采到的是同一批像素 | `mat_B0_mid08.py:202-220`；`mat_ship_core.py:258-272`、`434-446`、`799-805`、`854-860` |
| 不受影响 | 顶面贴图 `top_fwd_*`、`top_spd_*` 按带符号的 X 采样整张全宽图，没有反字；`side_eng_logo_r.png` 有右舷专属遮罩；emissive 贴图里没有字 | 已实测 |
| 浮雕不会错位 | **所有字都只在颜色/decal 通道里**，任何 relief 高度图里都没有字；终版 0 个 NORMAL_MAP 节点（起伏全部是高度图 → Bump）；`mid08_damage_data` 的 R 通道（高度）在 REP-04 框内恒为 168 | 已实测 |

## 3. 改法 G：「08」几何（左舷改成旋转拷贝）

1. 在 `tools/portflip_lib.py` 里写 `bake_port_readable(ob)`：
   - **前置断言**：`ob.name=="MID_number_01"`；只有一个 MIRROR 修改器，且其 `mirror_object` 是 `MIRROR_ORIGIN_X0`；`ob.data.users==1`；所有顶点 X 在 [8.800, 8.805] 内。
   - `Yc=(ymin+ymax)/2`，断言 `|Yc-4.5225|<0.01`。
   - bmesh：复制全部几何，对复制出来的顶点施加 `M = Translation((0,Yc,0)) @ Rotation(pi,4,'Z') @ Translation((0,-Yc,0))`，相当于绕竖轴 (X=0, Y=Yc) 转 180°。效果是 0 和 8 的 Y 槽位互换，字形本身从左舷看也是正的。
   - 写回网格，删除 Mirror_X 修改器。
   - **后置断言**：求值后 160 顶点 / 256 面（和改前的求值结果一致）；左舷两个岛 X≈-8.80，其中 32 顶点岛（0）的 Y∈[4.611,5.534]，48 顶点岛（8）的 Y∈[3.511,4.434]；左舷外表面的法线 nx<0。
   - 不能改用「旋转 180° 的关联副本对象」：副本的局部法线是 +X，而 X_mo<0，D049 遮罩会把 wear/damage 归零，字牌变成光板。
2. `tools/build_ship.py` 增加常量 `PORT_READABLE_GEOM={"MID_number_01"}`：`load_mid08`（`:171-173`）和 `load_registered_module`（`:188-190`）里，名字在这个集合里的对象**不调用** `apply_mirror_x`，改调 `bake_port_readable`。`tools/run_ship_materials.py:111` 同样处理。
3. **前提条件，写进代码注释**：`PIVOT_MID_08` 只允许平移和绕 X 轴旋转。实测帧 1-40 里只有 `location[1]` 和 `rotation_euler[0]` 在变。一旦出现绕 Y/Z 的旋转，烘进网格的左舷字牌会和镜像船体错开，到时要重新评估。

## 4. 改法 A：贴花丝印（生成左舷版贴图，着色器按朝向切换）

### 4.1 涉及的 8 张图与字框（PIL 像素坐标，左上角为原点；`[u0,v0,u1,v1]`）

| 图（packed 名） | 尺寸 / 投影盒 | 要翻的字框（多行左对齐的字组按整组一个框，组框中心翻转） | 不进框 |
|---|---|---|---|
| `mid08_tech_decal.png` | 4096×2048；Y[-4.25,10.21] Z[-3.38,4.24] | ARMOR-R [845,159,1025,174]；SHROUD [1719,130,1869,145]；HULL MODULE [735,679,1125,697]；ACCESS+TORQUE [2688,687,2828,724]；PRESSURIZED [2491,904,2861,919]；HYD [1157,1181,1417,1196]；DRAIN [1157,1692,1317,1707]；JACK [2469,1783,2689,1794]；**M+08-AFT [3705,241,3804,350]**（框要扩宽，把下划线整个包进去）；CAUTION AFT [3805,774,3945,789]；铭牌 [888,1198,973,1236] [216,1376,457,1473] [3091,1501,3269,1540] [3747,1479,3879,1532] | 螺栓圈 |
| `mid08_damage_col.png` + `mid08_damage_data.png`（**两张图用同一个框**，data 三通道一起翻） | 同上投影 | REP-04 + FIELD WELD 合成一个框 [2437,1754,2598,1825]（框底下是不透明的焊补板，mode=`rect_opaque`） | — |
| `ship_pod_a1a_decal.png`（构建时由 `generate_a1a_decals` 现画） | 2048×1024；Y[-15.95,-9.90] Z[-3.00,2.65] | A1.A 整组（字 + 下划线 + UNIT-01）[752,300,1218,520] | 黑斜纹 [1486,148,1682,202] |
| `ship_eng_a1a_decal.png`（同上） | 2048×1024；Y[13.70,20.55] Z[-3.25,-0.75] | A1.A 整组 [612,355,1288,612] | 黄斜纹 [394,378,558,452] |
| `side_fwd_pod_decal.png` | 4096×2816；Y[-17.5,-5.0] Z[-3.5,5.2] | INTAKE BAY [1291,1666,1726,1701]；LAT 04 [1303,1757,1612,1776]；POD A1a [1290,915,1629,942]；MAINT [1308,2488,1521,2515]；L.SHOULDER [497,585,793,612]；BLEED 04 [2692,579,2826,598] | 引导线、检修图标 |
| `side_cargo_decal.png` | 4096×2816；Y[-10.0,1.6] Z[-4.5,3.4] | BAY-U1 组 [1651,204,1894,277]；BAY-U2 组 [1705,679,1894,751]；C-0x 组（含条码，条码一起翻无害）[732,1100,1008,1205] [2109,1100,2385,1205] [3451,1100,3727,1205]；LIFT PT ×6：v[2668,2688]，u 分别为 [230,329] [1014,1113] [1607,1706] [2391,2490] [2949,3048] [3733,3832] | 黄条、45° 警示带、下三角 |
| `side_eng_decal.png` | 4096×3328；Y[10.2,23.2] Z[-3.5,7.0] | INTAKE-04 [1240,494,1441,523]；SVC-01+框 [1943,430,2155,507]；CAUTION HOT [3300,462,3527,492]；A2 // 07 [1887,1907,2036,1941]；THRUST-U [2554,1994,2779,2025]；LIFT+框 [1149,2937,1288,3005]；GND [2954,2960,3049,2989] | 箭头、刻度、圆点、接地符号 |

以上是初值，来源是生成器 textbbox 实算加 alpha 连通块实测。**落进 `tools/port_text_boxes.json` 之前必须跑通 §4.2 的门禁**；哪个框不通过，就逐框收缩或扩张到通过为止，并在汇报里列出最终值。JSON 每条记录：`{image, label, box, pad:4, mode:"rect"|"rect_opaque", flip_center_u:null}`。

### 4.2 `tools/portflip_lib.py` 里的翻转核心（纯 numpy），供 `gen_port_text_variants.py` 与 `generate_a1a_decals` 共用

1. 框加 pad 后夹到图像范围内。
2. **门禁一**：框外圈 1 px 的 alpha 全部小于 8（`rect_opaque` 豁免这一条）。
3. **门禁二**：对 alpha>8 的像素做 8 连通标记，凡是和框相交的连通块，必须整个落在框内。
4. 框之间两两不重叠。
5. 默认翻转：`out[v0:v1,u0:u1,:] = src[v0:v1,u0:u1,:][:, ::-1, :]`。
6. **跨图共用翻转中心**：同一个材质上有两张贴花图的字框在世界 YZ 里重叠时，必须按共同中心翻。已知一例：`M_Orange_POD_A1A` 上，A1.A 组的下划线和 UNIT-01 与 side_fwd_pod 的 INTAKE BAY 重叠，范围世界 Y[-13.58,-12.37]、Z[-0.21,0.04]。
   - 做法：取两个框在世界 Y 上的并集中心 Yc，换算成各图自己的像素 u（`u_px=(Y-y0)/(y1-y0)*W`），写进 `flip_center_u`。
   - 翻转时把源框关于 `flip_center_u` 镜像到目标位置，并把源框里没有被目标覆盖的部分清成透明。
   - **门禁**：目标区域在原图里必须是透明的（源框自身除外），不满足就退回按框自身中心翻，并在汇报里写明。
   - 脚本要自己扫描全部材质、全部图对，找出所有这种重叠，不能只处理已知的这一例。
7. **后置断言**：框外的字节与原图逐字节相同；每个框都有像素被改动；尺寸、模式、alpha 中位数和原图一致（D045 口径）。

### 4.3 着色器：`modules/mat_ship_core.py`

- `generate_a1a_decals()`：画完两张 A1.A 原图后，用同一个 numpy 核心当场生成 `ship_pod_a1a_decal_port.png` 和 `ship_eng_a1a_decal_port.png`（框数据读 JSON），并重新跑门禁。返回的 dict 里加上这两张 port 图的路径。**不要**用固定 md5 去校验这两张：它们每次构建都会重画。
- `PORT_TEXT_IMAGES = {原图名: port 图名}`，共 8 项。色彩空间与 alpha_mode 照抄原图节点：`mid08_damage_data` 是 Non-Color，其余是 sRGB。
- `_portflip_factor(nt)`：先找 `label=="PORTFLIP_FACTOR"` 的节点，找到就复用；没有就新建 `TexCoord`（不设 object）→ `.Normal` → SeparateXYZ.X → `Math(LESS_THAN, input[1]=0.0)`，label 设为 `PORTFLIP_FACTOR`。
  - **判据用朝向（物体空间法线 nx<0），不用位置。** 原因：5 大区和 A1.A 的遮罩是 `|nx|`，朝内的面也显示贴花；按位置判断会把左舷内侧面翻反。按朝向判断，字永远朝着法线那一侧读正。
  - MID08 的遮罩只放出外向面，在那里两种判据等价。
  - 物体空间法线不受枢轴旋转影响。
- `apply_port_text_flip()`：遍历所有材质。
  - **筛选**：`n.type=="TEX_IMAGE"`，且 `image.name` 在映射表里；匹配不上时，再用 `basename(image.filepath)` 去掉 `.NNN` 后缀后匹配一次。
  - **幂等**，跳过两类节点：`label=="PORTFLIP_TEX"` 的节点；输出已经接到 `label=="PORTFLIP_MIX"` 节点上的 T。
  - **对每个 T**：
    - 新建 T2：`ShaderNodeTexImage`，用 port 图；interpolation、extension、projection 照抄 T；label 设为 `PORTFLIP_TEX`。Vector 输入接到 T 的 Vector 来源 socket 上。
    - T 的 Color 有出线时，建 `ShaderNodeMix(data_type="RGBA", clamp_factor=True)`，label 设为 `PORTFLIP_MIX`。输入按 identifier 取：`Factor_Float` ← factor，`A_Color` ← T.Color，`B_Color` ← T2.Color；输出取 `Result_Color`。
    - T 的 Alpha 有出线时，同样建一个 `data_type="FLOAT"` 的 Mix（`A_Float`/`B_Float`/`Result_Float`）。
    - 先把 T 原有的出线复制成 list，再逐条把 `to_socket` 改接到对应 Mix 的输出上。
  - port 图载入用 `bpy.data.images.load(check_existing=False)`，改名为 `<stem>_port.png`，然后 `pack()`。注意 `_reload_packed_image` 按「name + "."」前缀删旧图，不会误删 port 图，自己再核一遍。
  - 返回 `{materials, nodes, per_material}`。
- **挂接**：在以下 3 个函数的**末尾**各调用一次 `apply_port_text_flip()`。这 3 个函数都会重建这些材质，挂在其它地方会被 `nodes.clear()` 无声抹掉，所以必须挂在末尾。
  - `apply_ship_materials`：在 `fix_mid08_mirror_normals` 与 `apply_top_detail_maps` 之后、`pack_all`（`:1196`）之前。
  - `apply_top_detail_maps`（`:923`）：`build_hull_lights.py:507` 会调用它。
  - `apply_dark_grey_differentiation`（`:714`）：`:737-739` 会重建 `M_Gunmetal_ENG_A1A`。
  - 再 grep 一遍 `mat_ship_core.py` 里还有没有别的公开函数会重建这 10 个材质，有的话同样处理。

### 4.4 终版补丁：`tools/patch_portflip.py`

```
blender.exe -b --factory-startup build/epochs/ship_v11_epoch3_final.blend --python tools/patch_portflip.py -- --out build/samples/ship_v11_epoch3_final_portfix.blend
```

0. **预检**：`MIRROR_ORIGIN_X0` 存在；6 张离线原图都已 packed，并且打包字节的 md5 与磁盘 PNG 一致（已实测一致）；8 张 port 图都已存在。`preferences.edit.use_global_undo=False`。
1. **记录基线**：每个材质的 `(len(nodes), len(links))`；每个网格对象求值后顶点坐标的哈希（`np.round(co,5).tobytes()` 的 md5）；全部修改器清单。
2. 调用 `mat_ship_core.apply_port_text_flip()`，和源码是同一份实现。命中数必须**正好是 10 个材质、16 个节点**，不符就中止。期望分布：

   | 材质 | 节点数 |
   |---|---|
   | `MID08_M_Orange.001` | 3 |
   | `MID08_M_LabelGrey.001` | 1 |
   | `MID08_M_Gunmetal.001` | 2 |
   | `MID08_M_White.001` | 2 |
   | `M_Orange_POD_A1A` | 2 |
   | `M_Orange_FwdTop` | 1 |
   | `M_Cargo_Container` | 1 |
   | `M_Orange_EngUpper` | 1 |
   | `M_Dark_Armor_EngSide` | 1 |
   | `M_Gunmetal_ENG_A1A` | 2 |
3. 调用 `bake_port_readable(bpy.data.objects["MID_number_01"])`。
4. **自检**：
   - 只有这 10 个材质的节点数和连线数变了，其它材质与基线相同；
   - 除 `MID_number_01` 外，所有对象的求值顶点哈希不变；
   - 再调一次 `apply_port_text_flip()`，节点数和连线数不再变化（幂等）。
5. `save_as_mainfile(filepath=guard_output(out), copy=True)`。保存后轮询文件大小两次，确认稳定；然后**另起一个无头进程**打开副本，跑 `checks_portflip.py`，通过才算存档有效。

**不做**：`ship_v11_anim20s.blend` 和老大 GUI 里的 20s 版本都不在本单范围。实测 anim20s 的 MID08 材质里没有打 D049，要先补 D049 才能翻字。等老大告知 20s 版本的落盘路径后，由主控另行安排。

## 5. 验收：`tools/checks_portflip.py`（单行 `DSH_RESULT`，必须 `ok:true`）

- **V1 贴图**：对 8 张 port 图的每个字框，断言 `port[box] == fliplr(orig[box])`，逐字节相同；用了共用中心的框按实际变换核对。框外逐字节相同。门禁一、门禁二都通过。`damage_data` 的 R 通道整张图不变。
- **V2 拓扑硬断言**（在补丁副本上）：
  - 16 个 T 都有对应的 T2：用的是 port 图，Vector 来自同一个源 socket，插值和外延与 T 一致；
  - 每个 Mix：`A_*` ← T 的同名输出，`B_*` ← T2，`Factor_Float` ← `MATH(LESS_THAN)`；这个 MATH 节点的 `inputs[0]` ← `SEPXYZ.X` ← `TEX_COORD.Normal`，`inputs[1]` 没有连线且 `default_value==0`；
  - T 只剩连到 PORTFLIP Mix 的出线，没有其它出线；
  - 8 张 port 图都已 packed，色彩空间正确。
- **V3 按图求值**（不准按设计意图另算）：写一个小解释器，从补丁副本的**实际连线**逐节点求值，支持 `TEX_COORD`/`SEPXYZ`/`MAP_RANGE`/`COMBXYZ`/`MATH`/`MIX`/`TEX_IMAGE` 即可。
  - 对每个字框，取它在左舷外表面上的多边形，按重心坐标采样一网格点，求出最终颜色和 alpha，放到左舷观察者的屏幕坐标（s=-Y，t=Z）上拼成小栅格；
  - 右舷同样处理，用 s=+Y；
  - 判据：每个字框单独比较，`NCC(左, 右) ≥ 0.99`，并且明显大于 `NCC(左, fliplr(右))`；
  - **对照组**：对未打补丁的终版跑同一个解释器，必须得到相反的结论（`NCC(左, fliplr(右))` 更高）。这一步用来证明判据确实能区分翻正和没翻正。
  - 在帧 1、20、40 各跑一次。
- **V4「08」**：求值后 4 个岛；左舷按 s=-Y 有 `s(0) < s(8)`，即读作 08；字形 0 的斜杠在 (s,t) 下的斜率符号与右舷相同；在帧 1/20/40，左舷两个岛的**世界** bbox 等于右舷 bbox 关于 X=0 的镜像，误差小于 1 mm。
- **V5 回归**：右舷外表面（nx>0）的 factor 恒为 0，所以输出等于原值，用 V3 的解释器抽样证明；除 `MID_number_01` 外，几何哈希全部不变。
- **V6 只读证明**：`build/epochs/`、`build/export/` 下所有文件的 mtime 和 size，跑前跑后一致。
- **V7 源码路径**：空场景下导入 `mat_ship_core`，调用 `generate_a1a_decals()`，确认两张 A1.A port 图生成且通过门禁。全船源码重建不要求在本单跑。

## 6. 核对特写：`tools/closeups_portflip.py`（在补丁副本上跑，拿 render.lock，Cycles GPU OPTIX）

- 正交相机，固定在第 20 帧，按当时的世界矩阵摆位；1600×900，64 spp + 降噪，像素比 1:1。不改场景里的灯光、世界和色彩管理（相机临时建，用完删掉；**不保存**）。
- 4 个左舷机位：相机在 X=-40，朝 +X，上方为 +Z。
  - Z1：Y≈4.5、Z≈2.0、ortho 12（08、HULL MODULE 08-R、ACCESS、REP-04）
  - Z2：Y≈-12.8、ortho 12（A1.A、INTAKE BAY、POD A1a、L.SHOULDER）
  - Z3：Y≈16.8、ortho 13（尾 A1.A、THRUST-U、A2 // 07、INTAKE-04）
  - Z4：Y≈-4.2、ortho 12（C-01 到 C-03、BAY-U1/U2、LIFT PT）
- 另外 4 个右舷对照机位：X=+40，其余同上。
- 输出 `renders/sample/portflip_{port,stbd}_{z1..z4}.png`。如果实际取景和上面的估算对不上，以实际包围盒为准调整中心点，并在汇报里写明。

## 7. 交付汇报

```json
{"brief":"F2","ok":true,"boxes_final":{...},"shared_center_clusters":[...],"patched":{"materials":10,"nodes":16},
 "mid_number":"...","checks_portflip":{...DSH_RESULT 原样...},"renders":["renders/sample/portflip_*.png"],
 "files_changed":["..."],"not_done":["..."],"side_findings":["..."]}
```

再附一句：**哪个字框或哪个材质最可能还有问题**。不要只报好消息。
