# 电影级功能灯光、Blender 4.5 Light Linking 体积光束与 360° 3D 环境 Lookdev 通用方法（Antigravity 实战全录）

> 生成时间：2026-12-02 08:20（America/Los_Angeles）　作者：Antigravity（Space-Ship Epoch 3 灯光 / 环境 / 交付主控）
> 定位：与 `31`（材质细节）、`32`（拟合分件装配）配套的 **Lookdev 与交付收官篇**，精准对接框架 `00_FRAMEWORK_v1.md` 中的附加环节 **`E2 灯光与环境`**、**`E3 动画与成片`** 与 **检查点 D（打包验真）**。
> 边界声明（遵从框架裁定）：本篇属于**主线几何与材质资产交付完成后，由用户明确选择是否开启的附加环节**；默认不侵入纯资产主线，一切灯光、光束与环境必须封装在独立可一键开关的集合中，绝不污染资产本体网格 `[实做验证]`。
> 可信度标注：`[实做验证]` 做过且实测有效 · `[做过未验证]` 做过但未闭环验证 · `[经验判断]` 来自多轮实战归纳 · `[推测]` 理论推演尚未实测。

---

## 1. 资产本体功能灯光与实体灯具设计体系

硬表面资产进入暗调/夜景/太空镜头后，决定“像 46 米庞然大物还是 15 厘米桌面手办”的核心，不是把主光拉亮，而是**尺度克制、结构合理的功能灯光体系** `[实做验证]`。

### 1.1 六类功能灯光分层范式（零污染独立集合）
将全部资产自发光与实体灯具收口进独立集合（如 `08_HULL_LIGHTS`），按功能与色温严分 6 类，并暴露为 6 组独立可控材质方便用户一键调明暗 `[实做验证]`：

| 灯具类型 | 实体构造要点（反裸发光球） | 光源类型与核心参数参考 | 视觉职责 | 标注 |
|---|---|---|---|---|
| **1. 万向聚光探照灯** | U 型耳架 + 八角装甲厚壳 + 防眩遮光檐 + 十字护栏 + 发光透镜 | `SPOT` 实光 + `M_HL_Warm_Lens`（暖金 `(1.0, 0.86, 0.66)`，Strength `26`），`visible_camera = False` | 划破暗调空间、打亮前方/侧方装甲，配合体积光束出丁达尔光柱 | `[实做验证]` |
| **2. 引导灯槽 / 遮光泛光箱** | 暗钢包边弧形/45° 遮光槽，严禁发光面直接裸露 | 嵌槽自发光（琥珀暖金 `(1.0, 0.56, 0.10)`，Strength `12`）配克制近距 `AREA` | 勾勒对接环、作业甲板与起降通道尺度 | `[实做验证]` |
| **3. 防撞护笼航行信标** | 法兰底座 + 八角暗红灯罩 + 4 筋金属粗护笼 + 顶帽（按资产尺度放大至远景可辨） | `M_HL_Beacon_Red`（深红 `(1.0, 0.11, 0.04)`，Strength `24`），可不配大功率实光防染红整船 | 交代资产外形边界端点与航空工业识别度 | `[实做验证]` |
| **4. 4K 嵌缝微自发光贴图** | 随 4K 45° 折线硬表面短槽精准对齐（`*_emissive.png`），**严禁画通长直灯条** | 叠入主体材质 `Emission`（Strength `7.0–9.0`），总发光面积极克制 | 暗面微弱科技呼吸感，绝不变成赛博霓虹灯 | `[实做验证]` |
| **5. 深槽散热/动力背光** | 藏在真实百叶或格栅深槽后方 | 青蓝/冷色背光（`(0.20, 0.80, 1.0)`，Strength `15`） | 与主暖金灯形成冷暖对比，暗示内部动力舱 | `[实做验证]` |
| **6. 「见光不见灯」内腔照明** | 不建假灯泡，将矩形 `AREA` 灯隐藏于结构暗槽与驾驶舱顶内 | `AREA(shape='RECTANGLE', spread=受控角度)` + **`visible_camera = False`** | 照亮驾驶舱双座椅仪表与露空桁架缝隙，杜绝死黑 | `[实做验证]` |

### 1.2 灯具建模、瞄准、动画兼容与活 GUI 注入铁律 `[实做验证]`
1. **局部坐标系与精准瞄准**：
   - 灯具实体用 `_basis_from_dir(forward, up_hint)` 构造正交旋转矩阵（`+Z` 对准照射方向），再建八角灯壳与遮光檐并挂 `BEVEL(width=0.008, angle=32°)` 保利落高光；
   - Cycles 实光（`SPOT`/`AREA` 默认沿局部 `-Z` 发射）统一用 `Vector(aim_dir).normalized().to_track_quat("-Z", "Y").to_euler()` 精确瞄准目标，并**强制关闭 `lo.visible_camera = False`** 防止镜片或暗槽里穿帮露出白色光片。
2. **灯具镜像 vs 实光成对生成**：
   - 灯具实体网格可挂 `Mirror_X(MIRROR_ORIGIN_X0)` 保持轻量化与对称；
   - **但真实 Cycles `LIGHT` 对象不支持 `Mirror` 修改器**，必须在脚本里显式生成对称副本 `_L`（位置 `(-x, y, z)`、瞄准方向 `(-dx, dy, dz)`）！
3. **严格动画兼容与幂等重建**：
   - 若场景已有用户手 K 动画，脚本必须**先记录当前帧 → 切至静止参考帧（Frame 1）→ 计算局部变换挂入对应 `PIVOT_*`（`_parent_keep_world`）→ 恢复用户原帧**，确保 100% 随动且零破坏原关键帧；
   - 每次重跑先整组清空旧集合再重建，保证幂等无残留。
4. **活 GUI 注入强制 `undo_push`（D047）**：
   - 凡经 9876 向活 GUI 批量注入灯具/实光/环境，先 `save_as_mainfile(..., copy=True)` 留底，结尾**必须调用 `bpy.ops.ed.undo_push(message="...")`**，否则用户按一次 `Ctrl+Z` 会把整批注入成果连根抹除。

### 1.3 Blender 4.5 `CompositorNodeGlare` 端口 API 与 `AgX` 曝光联动 `[实做验证]`
- **Blender 4.5 破坏性接口变动**：`CompositorNodeGlare`（`FOG_GLOW`）的旧版属性（`threshold` / `mix` / `size`）已迁至输入端口（`inputs["Threshold"]`、`inputs["Strength"]`、`inputs["Size"]`），旧写法会静默失效或报错。脚本必须做兼容分支检测：
  ```python
  if "Threshold" in glare.inputs:  # Blender 4.5+
      glare.inputs["Threshold"].default_value = 2.5  # 暗调 2.4-2.8 / 棚拍 4.5
      glare.inputs["Strength"].default_value = 0.22  # 克制泛光，防糊成雾球
      glare.inputs["Size"].default_value = 0.35
  ```
- **高光死白防线**：在 `AgX`（`Medium High Contrast` / `Very High Contrast`）下，`Threshold` 过低会把普通金属高光全染成光晕；应让 `Threshold` 刚好卡在普通漫反射/高光之上、仅由探照灯透镜（`26`）、红信标（`24`）与等离子核（`26–34`）触发辉光。

---

## 2. 方案 A 局部体积光束域 + Blender 4.5 Light Linking 完整技术范式

### 2.1 为什么绝不能在太空/暗调外景开全局 `World Volume Scatter`？
- 全局世界体积散射有三大死穴：① 远景数千米外的星空与行星被均匀雾化发灰、丧失深邃对比；② 主太阳、棚拍灯、红信标、喷焰点光全在空气里泛出脏雾；③ Cycles 光线步进贯穿全场景，噪点飙升且渲染时间暴涨 `[实做验证]`。

### 2.2 局部体积域 + Light Linking 完整实现（`tools/build_hull_light_beams.py`）`[实做验证]`
1. **构建紧包射程的局部盒域**：
   - 放进独立可一键开关集合（`08_HULL_LIGHT_BEAMS`），挂接在 `SHIP_ROOT` 下随动画移动；
   - 设 `display_type = "WIRE"`、`hide_select = True`（防视口遮挡或误选）；光线可见性仅开 `visible_camera = True` 与 `visible_volume_scatter = True`，**关闭 `diffuse / glossy / transmission / shadow`**（防止体积盒在船壳上投假阴影或干扰反射）。
2. **20% 盒边平滑衰减节点数学（彻底消除硬盒边界）**：
   ```text
   TexCoord.Generated (0..1)
     └─► VectorMath(SUBTRACT, (0.5,0.5,0.5)) ─► ABSOLUTE ─► SeparateXYZ
           └─► MAX(X, MAX(Y, Z))  [中心=0.0, 六面盒壁=0.5]
                 └─► MapRange(From 0.40..0.50 → To 1.0..0.0, SMOOTHSTEP)  ← 外侧 20% 平滑归零
                       │
   TexCoord.Object ─► TexNoise(Scale=0.09, Detail=3, Rough=0.55)
                        └─► MapRange(0.28..0.72 → 0.72..1.28) ─► MUL(density=0.0045)
                                                                       │
                                                 MUL ◄─────────────────┘
                                                  └─► ShaderNodeVolumeScatter(
                                                        Color=(1.0,0.96,0.90),
                                                        Anisotropy=0.72) ─► Output.Volume
   ```
   - `Anisotropy = 0.72–0.75`（强前向散射）是探照灯光束出电影级锐利丁达尔感的关键参数；`density` 按环境微调（深空 `0.0045` / 雷暴 `0.0056` / 深海 `0.0066`）。
3. **Blender 4.5 原生 Light Linking 精确隔离 API**：
   ```python
   # 创建排除集合，将体积域链接进去并设为 EXCLUDE
   ll_excl = bpy.data.collections.new("LL_EXCLUDE_BEAM_DOMAIN")
   ll_excl.objects.link(dom)
   ll_excl.collection_objects[0].light_linking.link_state = "EXCLUDE"

   for ob in bpy.data.objects:
       if ob.type != "LIGHT":
           continue
       if ob.name in beam_searchlights:
           ob.light_linking.receiver_collection = None
           ob.visible_volume_scatter = True      # 仅探照灯点亮局部体积域
       else:
           ob.light_linking.receiver_collection = ll_excl  # 屏蔽太阳/棚灯/信标/闪电
   ```
4. **渲染加速与防脏雾开关**：
   - `scene.world.cycles_visibility.scatter = False`（世界天球永不参与体积散射）；
   - `scene.cycles.volume_bounces = 0`（单次散射足够出锐利光柱且无多次散射发灰与高噪点），`volume_step_rate = 1.5`，`volume_max_steps = 256`。

---

## 3. 360° 暗调电影级 3D 环境构建方法论（三种通用范式）

核心设计观：**「一套硬表面模型配多套一键互斥切换的 360° 真实 3D 环境（各自独立集合 `ENV_0X_*`），彻底拒绝表面假球/假壳/贴片背景，用统一物理光源把资产“种”进环境里」** `[实做验证]`。

### 3.1 范式一 · 深空与巨型行星环带（`deep_space` 卡西尼土星 v7）`[实做验证]`
1. **双分支高动态星空世界（`LightPath.Is Camera Ray` 解耦照明与背景）**：
   - 摄像机直视分支（`bg_cam`）：4K 星野图（32K 多级星点 + 暗尘银河）拆两路——原图保留暗尘与微星 + `ADD(Color^3.0 * 9.0)` 把亮星推入 HDR 泛光区，再乘大尺度 3D 噪波（`0.36..1.75`）做出暗星云裂隙与亮星团反差；
   - 环境照明分支（`bg_amb`）：仅给极克制低照冷蓝底光（`Strength = 0.08`），防止星空把飞船暗部照得发灰发平。
2. **巨型天体近景防马赛克混合着色器（通杀一切超大型特写资产）**：
   - 几何精度：`256×128` 高分段 UV 球防地平线折线锯齿，按扁率（如 `z *= 0.92`）压扁并使赤道与星环平面严格对齐；
   - **混合材质公式**：归一化 `TexCoord.Object` 经各向异性 3D 纬向急流噪波（`Mapping Scale (2.6, 2.6, 15.0)`, `Distortion=0.9`）做 `0.022` 微幅 UV 域扭曲后采样 4K 宏观带纹底图（消除低频底图边界模糊）→ `Mix(OVERLAY, Fac=0.62)` 叠入无限分辨率 3D 细流体云丝（`Mapping Scale (4.2, 4.2, 52.0)`, `Detail=15, Roughness=0.74, Distortion=1.8`）→ 同源细流体输入 `Bump(Strength=0.26, Distance=2.0)`，明暗交界线（Terminator）上云顶立体感拉满且 8K 放大永不糊。
3. **指数衰减真 `VolumeScatter` 行星大气薄雾（取代空心 `Emission` 霓虹弹珠）**：
   - 外包一层 `R_atmo = 1.026 * R_p`、同扁率、关闭阴影/漫反射/高光可见性的大气球；
   - 着色器将 `TexCoord.Object` 先乘 `(1, 1, 1/0.92)` 反压扁还原真实球半径 `r = LENGTH`，映射高度 `h = MapRange(r, 0.998*R_p, R_atmo → 1.0..0.0)`，取高次指数 **`Density = (h ^ 5.2) * 0.00065`** 接 `VolumeScatter(Color=(0.58,0.68,0.84), Anisotropy=0.52)`。阳光照不到的背阴面自然变暗，边缘呈现真实卡西尼实拍般的薄膜瑞利散射蓝晕！
4. **半透明冰环 + 实体 3D 冰粒**：
   - 环面用 `MixShader(Transparent, AddShader(Principled, Translucent))` 驱动背光透射与径向卡西尼/恩克缝，同时叠程序化 Voronoi 冰晶闪烁；
   - 在 B/A 环有效半径区间内程序散射数千颗（如 `4,500` 颗）真实 3D 微冰粒网格，打破薄片感。
5. **全场景唯一统一主太阳（消灭“抠图 P 上去”割裂感）**：
   - 拆除所有方向打架的棚拍主光，全场景仅留一盏高反差、极锐利（`angle ≈ 0.35°`、`energy ≈ 6.8`）的 `SUN` 同时照亮飞船、土星、冰环并投出真实行星环影；再在飞船靠近土星一侧补极柔和的行星漫反射反照 `AREA`（暖金反光）与尾部喷焰微轮廓光，船与世界瞬间融为一体。

### 3.2 范式二 · 暗夜雷暴真 3D 体积云海（`storm_cloud`）`[实做验证]`
- **为什么表面多面球堆云必翻车**：用几十个噪波置换的 Icosphere 拼云团，怎么调都像“一堆发灰的蘑菇/棉球”，因为缺少真实云层的光线次表面透射与体散射渐变。
- **真 3D 域扭曲体积云范式**（`build_env_presets.py::_make_true_vol_cloud_sea_mat` / `_make_true_vol_supercell_mat`）：
  1. 用大尺寸体积盒（下方云海平板 + 周围 5–11 个超级单体雷暴云盒 + 高空薄卷云盒）+ `ShaderNodeVolumePrincipled`（`Color (0.26,0.38,0.48)`、`Absorption Color (0.012,0.036,0.070)`、`Anisotropy 0.66`）；
  2. **域扭曲云体数学**：用世界 `Position` 经低频 `TexNoise(Scale=0.008)` 放大 `55 m` 偏移采样 `n_cloud(Scale=0.020, Detail=10, Rough=0.70)`，与 `Generated` 径向归零墙罩 `wall_mask(0.74..0.98 → 1..0)` 相乘，再用陡峭 `MapRange(0.28..0.44 → 0..0.34)` 切出厚重翻涌的暗夜雷暴云墙；
  3. **云内片状闪电**：直接把高能冷蓝/琥珀 `POINT` 灯（`shadow_soft_size=20 m`）藏在超级单体体积盒深处（且排除出飞船光束域），设 `volume_bounces = 1`，让闪电从云团内部真实透亮！

### 3.3 范式三 · 深海玄武岩裂谷与无缝水下光柱（`deep_abyss`）`[实做验证]`
- **否决假造型**：绝不摆孤立圆锥体+发光球冒充海底热泉（一眼像插蜡烛的纸杯蛋糕），绝不用交叉平面贴片做光柱（必露锐利片边）。
- **正解组合**：
  1. **连续阶梯玄武岩峡谷 + Beer-Lambert 视距雾**：单张高细分网格（`140×140`）用正弦叠合生成连续弯曲峡谷墙（在资产下方刻意下凹 `safe_dip` 防穿模），着色器用 `ShaderNodeCameraData.View Z Depth` 经 `MapRange(55..280 m, SMOOTHSTEP)` 将深海玄武岩平滑混入深海蓝绿 `Emission` 雾色，无需极重全局水体体积散射即得真实深海透视衰减；
  2. **无缝渐变锥体光柱（`M_ENV3_GodRay_Seamless`）**：建无上下底盖（`cap_ends=False`）的平滑斜圆台，用 `AddShader(Transparent, Emission)` 驱动，发光强度 = `(1 - LayerWeight(0.5).Facing)^3.0`（侧边彻底消失零硬边）× `MapRange(Generated.Z, 0.10..0.92)^1.9`（上下自然消散）× 竖向拉伸噪波（`Scale (0.12, 0.12, 0.006)`），关闭阴影/漫反射/高光可见性；
  3. **3D 海雪微粒**：在资产周围散射 360 颗不规则半透明微粒，**强校验 `(p - cam_pos).length >= 14.0 m`** 防止微粒贴镜头形成巨大模糊斑。

### 3.4 大尺度环境 3 条工程刚性规则 `[实做验证]`
1. **全相机 & 全 3D 视口 `clip_end` 同步抬升**：行星/云海常在数千至上万米外，用户新建摄像机默认 `clip_end = 1000 m` 会瞬间裁掉整个土星！环境安装脚本必须遍历 `bpy.data.cameras` 与全部 `VIEW_3D` `space.clip_end` 统一抬升至 `25000 m` 以上；
2. **语言无关节点查找**：中文版 Blender GUI 新建材质默认 BSDF 叫 `"原理化 BSDF"`，一切环境与材质脚本严禁写 `nodes["Principled BSDF"]`，一律写 `next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")`；
3. **跨环境自适应特效强度**：太空真空下的高能等离子喷焰（`Strength 34`）放进水下深海会过曝失真，切换环境预设时应联动回调特效材质色温与强度（如水下切 MHD 磁流体推进柔蓝 `8.5`）。

---

## 4. 活 GUI 视口优化（方案 B）与单文件交付验真（对应 `E3` / 检查点 D）

### 4.1 方案 B：只降视口开销、不降 F12 成片画质（D048）`[实做验证]`
长周期在常开 GUI 里叠加 4K 贴图、船体灯、体积光束与 3D 环境后，视口旋转会明显卡顿且内存攀升（实测曾达 `3680.2 MB`）。不要因此砍掉最终渲染精度，而应执行**方案 B 视口专项瘦身**：
1. **视口参数降载（不影响 F12 终渲）**：`cycles.preview_samples = 64`（原 `4096`）、开启 `use_preview_denoising = True`（`OPTIX`）、`render.preview_pixel_size = '2'`、视口合成器改 `use_compositor = 'CAMERA'`、视口显存纹理上限 `preferences.system.gl_texture_limit = 'CLAMP_2048'`（F12 仍全 4K）、全局 37 个 Shader `AmbientOcclusion.samples` 从 `8` 降为 `2`、`max_bounces` 收紧至 `6/3/3/6/0`；
2. **无损清洗全帧恒定冗余 Action**：用户全选打 K 帧常产生上百条数值从头到尾不变的冗余 Action；脚本遍历所有 `Action` 检查所有 `FCurve` 关键帧值域（`max - min < 1e-6` 且无外推变化），无损清理冗余项（实测 `172 → 10` 条有效运动对象），并在 **6 个抽样帧上对比清洗前后的全对象 `matrix_world`，硬断言 `max_mat_diff == 0.0`**；
3. **安全存盘 + 9877 桌面优雅重启**：先备份副本 → 无头重开验证 → 优雅退出旧 GUI → 经 9877 桌面通道重拉；实测内存由 `3680.2 MB` 直降至 `1286.7 MB`（**-65.0%**），9876 往返响应 `69.8 ms`。

### 4.2 第三方插件污染恢复与单文件外发打包硬门禁（D051）`[实做验证]`
- **实测教训**：用户在 GUI 里试点了第三方调色插件（`Render Raw`）后，即使关掉，场景依然留下了两处暗伤：① 色彩管理与合成器链路被劫持导致眩光异常；② `.blend` 内残留外部库链接 `render_raw_nodes_4-5.blend`，直接发给别人打开就会报缺文件/缺节点。
- **单文件外发打包 6 步硬验收流程** `[实做验证]`：
  1. 恢复原生色彩管理（如 `AgX - Very High Contrast`）与标准原生合成器（`Render Layers → Glare → Color Balance → Composite`）；
  2. 执行 `bpy.ops.file.pack_all()`，逐张校验所有 `img.source == 'FILE'` 的贴图满足 `img.packed_file is not None` 且 `img.size[0] > 0`；
  3. 遍历 `bpy.data.libraries` 与 orphaned node groups 彻底剥离一切外部 `.blend` 库链接（实测 `libraries == []`）；
  4. 核验 `pixel_aspect == [1.0, 1.0]`、活动相机 `clip_end`、帧号，并将 `scene.render.filepath` 改为跨机器兼容的相对路径 `//render_out/`；
  5. 以 `compress=True` 写出独立导出包（本项目实测由 `52.8 MB` 压至 `34.77 MB`）；
  6. **隔离验真**：用干净无插件的 `blender.exe -b --factory-startup <export.blend>` 无头重开，断言 `unpacked == []`、`zero_imgs == []`、`libraries == []`，并**实际渲染一张小分辨率冒烟图**确认 0 报错、0 粉图，同时留下一份面向接收方的极简 `README.md`（推荐 Blender 版本、Outliner 一键开关集合清单）。

---

## 5. 「人类直觉反馈 → 物理 / 渲染参数根因」诊断速查表

这套翻译表直接来自我们两天的高频共创对话，可原样沉淀进通用 Skill 的 `references/lighting-env.md` `[实做验证]`：

| 人类直觉反馈 | 真实物理 / 渲染根因 | 标准根治动作 | 标注 |
|---|---|---|---|
| “画面发灰 / 没电影感 / 像蒙了层雾” | 开全局世界体积散射、`World` 照明强度过高、或棚拍补光太亮吃掉暗部 | 关 `world.cycles_visibility.scatter`；`LightPath.Is Camera Ray` 压低环境照明至 `≤ 0.1`；改方案 A 局部体积域 + Light Linking | `[实做验证]` |
| “船和背景像 P 上去的 / 割裂” | 资产棚拍主光与背景天体/天空主光源方向、色温打架 | 隐藏旧棚拍主灯，全场景建立**唯一统一主太阳 `SUN`** 同时照亮主体与背景，再补极弱环境反照 `AREA` | `[实做验证]` |
| “行星/背景特写全是马赛克太糊” | 单靠 4K 球面贴图经长焦裁切放大，单像素覆盖数十像素 | 改「4K 底图经 3D 噪波微域扭曲 + 无限分辨率 3D 细流体 `OVERLAY` + `Bump`」混合着色器 | `[实做验证]` |
| “行星像塑料弹珠 / 大气边假亮” | 用空心 `Emission` 球冒充大气，背阴面也在发亮 | 改真实 `VolumeScatter` + 按海拔高次指数衰减 `((R_atmo-r)/(R_atmo-R_p))^5.2` | `[实做验证]` |
| “云像灰蘑菇 / 火山像纸杯蛋糕” | 用表面置换多面球或孤立圆锥体冒充流体/地貌 | 云改 3D 域扭曲真 `VolumePrincipled` 盒；地形改连续多频正弦峡谷网格 + 视距雾 | `[实做验证]` |
| “加了个摄像机远景土星不见了” | Blender 新建摄像机默认 `clip_end = 1000 m` 裁掉远景 | 同步抬升全部 `cameras` 与 `VIEW_3D` `clip_end = 25000 m` | `[实做验证]` |
| “视口里看不到刚加的探照灯 / 聚光” | `VIEW_3D` `shading.use_scene_lights_render = False`，或聚光 `radius` 过大（如 50 m）失去方向束感 | 启用场景渲染灯开关；聚光半径按灯口真实尺寸设（`0.1–0.8 m`） | `[实做验证]` |
| “4K 渲染出来整张图被压扁了” | 场景残留非 `1:1` 的 `pixel_aspect_x / pixel_aspect_y`（曾见 `3:2`） | 脚本与检查点强制断言 `pixel_aspect == [1.0, 1.0]` | `[实做验证]` |
| “点了 Render Raw 后闪光/色彩全不对了” | 第三方插件接管色彩管理与合成器节点树并塞入外部库 | 切回原生 `AgX` + 重建干净 `Glare (4.5 inputs)` 合成器 + 打包前剥离 `bpy.data.libraries` | `[实做验证]` |
| “刚调好的视口一转就卡死” | `preview_samples=4096` + 满屏 AO 8 采样 + 上百条恒定冗余 Action + 长会话未重启 | 执行方案 B 视口瘦身 + 无损清洗恒定 Action + 9877 桌面安全重启 | `[实做验证]` |

---

## 6. 实战迭代复盘与 10 条 Lookdev 反模式

### 6.1 典型实战演进：卡西尼土星环境 `v1 → v7` 与三环境闭环 `[实做验证]`
- `v1–v2`：三套环境初版出图，用户一眼毙掉表面多面球云（像灰蘑菇）、圆锥热泉（像纸杯蛋糕）、卡通小行星与过亮环境光；
- `v3`（暗调低照重构）：`storm_cloud` 彻底换真 3D 体积云与云内闪电，`deep_abyss` 换连续玄武岩裂谷 + 无缝锥体光柱 + 3D 海雪，压低整体照度让暖金船体探照灯成为视觉主角，两套预设一次定型；
- `v4–v5`（土星物理化）：引入指数衰减真体积大气与 4,500 颗 3D 环冰粒，对齐扁球赤道与冰环，统一全场景单太阳主光消除光影打架；
- `v6–v7`（近景无限分辨率突破）：用户指出长焦镜头下土星分辨率仍偏低 → 升级 `256×128` 扁球 + 4K 宏图叠 3D 开尔文-亥姆霍兹流体程序化云带与微凹凸，修复中文 Blender UI `KeyError: "Principled BSDF"` 后热装入活 GUI，最终在用户精调的 `摄像机` 帧 24 上出 4K 512spp 母片（用户经 PS 70mm 胶片级精调成片）并打包 `34.77 MB` 独立分享文件。

### 6.2 Lookdev 与交付的 10 条实测反模式 `[实做验证]`
1. **全局开 `World Volume Scatter` 做探照光束** → 星空全灰、渲染慢 5 倍；必须改局部体积盒 + Light Linking。
2. **用 `Mirror_X` 修改器去镜像 Cycles `LIGHT` 对象** → 无效；灯光必须显式成对生成位置与反转瞄准向量。
3. **实体灯具不做遮光壳与护笼，或实光忘关 `visible_camera`** → 渲染出廉价漂浮白球或穿帮亮片。
4. **沿用 Blender 4.2 的 `glare.threshold` 属性写法跑 Blender 4.5** → 辉光参数静默失效导致死白过曝。
5. **在动画非第 1 帧直接给运动总成挂新灯具** → 局部偏移错位，播动画时灯具脱离船壳。
6. **在活 GUI 批量注入物体末尾不调 `undo_push`** → 用户一按 `Ctrl+Z` 整批脚本成果瞬间蒸发。
7. **在中文 UI 下用 `nt.nodes["Principled BSDF"]` 查找节点** → 直接 `KeyError` 崩脚本。
8. **用空心 `Emission` 球充当行星大气、用多面球堆云、用交叉片做光柱** → 每一项在 4K 下都一眼出假。
9. **给群友发 `.blend` 前只点 `pack_all()` 不查 `bpy.data.libraries` 与相对路径** → 第三方插件残留库或绝对路径让对方一打开就报错。
10. **只保存不跑 `--factory-startup` 隔离重开与冒烟渲染** → 掩盖 `[0,0]` 空图与隐藏依赖，把坏包发给下游。
