# 13 · Blender API 结论复测（S1-A）

> 执行：DeepSeek（Codex），2026-11-30。复测环境：`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe`，Blender **4.5.12 LTS**（hash 84afd5f785f7，build 2026-07-21），Python **3.11.11**，自带 numpy **1.26.4**。
> 方法：每条一个最小脚本，`-b --factory-startup --python-exit-code 1 --python <脚本>`；只在空场景或内存里建东西，**不保存**。脚本在 `docs/skill_distillation/work/probes/`。
> 判定：**成立** = 与实测一致；**部分成立** = 方向对但机理/属性名/前提有错，必须改写；**不成立** = 与实测相反；**无法无头复测** = 需活 GUI、真实桌面会话或第三方插件。
> 只有**成立**的条目才建议进 `blender-api.md`；部分成立的先按「正确写法」改写，再由主控裁定。

## 1. 反重力 doc03 第一节 20 条

| # | 原说法（doc03） | 复测脚本 | 输出原文（节选） | 结论 | 正确写法 |
|---|---|---|---|---|---|
| 1 | Blackwell（RTX 50 / sm_120）不能用 4.2.x，CUDA kernel 不覆盖该架构（`:13`） | `p01_cuda_kernel.py` | `{"blender-4.2.9-windows-x64": {"kernel_count": 12, "arch": [30,35,37,50,52,60,61,70,75,86,89,120], "has_sm_120": true}, "blender-4.5.12-windows-x64": {…同…}}` | **不成立** | 版本能力靠实物/实测核对，不靠版本号推断：列 `kernel_sm_*.cubin.zst`，或直接跑一次 GPU 渲染。本机 4.2.9 也含 sm_120 kernel；选 4.5 要另写实测理由（功能/驱动），不能写「4.2 不含 kernel」 |
| 2 | 无头 Cycles 默认 `compute_device_type=NONE`，不设就回退 CPU（`:14`） | `p02_headless_device.py` | `"compute_device_type": "NONE"`、`"scene_render_engine_default": "BLENDER_EEVEE_NEXT"`、`"device_count_before_get_devices": 0`、`"device_count_after_get_devices": 3`、`"cycles_scene_device_after_switch": "CPU"` | **成立** | 每次渲染显式：`cp.compute_device_type='OPTIX'` → `cp.get_devices()` → 逐设备 `use=(type=='OPTIX')` → `scene.cycles.device='GPU'`。注意 `get_devices()` 之前设备表为空 |
| 3 | 长跑脚本要包一层 `use_global_undo=False`（`:15`） | `p03_undo_global.py` | `"use_global_undo": true, "undo_steps": 32, "undo_memory_limit": 0, "after_set_false": false, "after_restore_true": true` | **成立** | 脚本前 `False`、后恢复 `True`。`undo_memory_limit=0` 表示不限制，步数只有 32；长跑期间 undo 栈会不断覆盖，不能当回滚用 |
| 4 | 第三方插件自带 autosave 失效（`save_post` 回调签名错），要在脚本层自己做（`:16`） | `p04_gui_only.py`（只给不可测证据） | `"background": true`、`"available_addon_modules": 40`、`"bridge_addon_candidates": ["bl_ext.user_default.render_raw","blenderhub_bridge","dsh_blender_bridge"]` | **无法无头复测** | 通用化为「不依赖插件自带自动保存：脚本层做轮转 + 保存后重开验真」，不写插件名。复现需加载该插件并执行保存，本单禁保存 |
| 5 | GUI 空闲假活：进程在、端口 listen，`rt_do` 仍超时；第三步往返才是判决（`:17`） | `p04_gui_only.py` | 同上（无头进程没有真实桌面事件循环，造不出「端口活、主线程死」） | **无法无头复测** | 保留为运维规则（三步探活），并注明「需活 GUI 才能观察」；证据来自项目实测记录，不是本轮 |
| 6 | Windows 后台终端直拉 `blender.exe` 会落入不可见桌面（`:18`） | `p04_gui_only.py` | 同上 | **无法无头复测** | 写成平台条件句：在 Windows 上从后台终端直拉 GUI 可能落到不可见桌面，用桌面常驻后端的 launch 接口拉起 |
| 7 | 经桥接注入后不推 `undo_push`，用户按一次 Ctrl+Z 会把整批注入撤回（`:21`） | `p05_undo_push.py` | `"has_undo_push": true, "undo_push_ret": ["FINISHED"], "objects_after_cube": 4, "objects_after_sphere": 5, "objects_after_undo": 3` | **部分成立** | operator 存在且可用，但**无头下 undo 不认 push 边界**（一次 undo 从 5 回到 3，跨过 push 点）。必须推 undo 点；同时注入脚本自身要幂等/先删后建，不能把「可整体撤回」当保护 |
| 8 | 中文界面下 `nodes["Principled BSDF"]` 会 KeyError，要按类型查（`:22`） | `p06_node_names.py` | `"language_default": "en_US"`、`"zh_node_name": "原理化 BSDF"`、`"zh_lookup_en": "KeyError: … key \"Principled BSDF\" not found"`、`"zh_lookup_by_type": 1` | **成立** | `next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")`；其他节点同理按 `type`/`bl_idname`，显示名只用于界面提示 |
| 9 | 热更 `[0,0]`：`unpack + reload` 留空图；须 `images.remove` → `load` → `pack` → 视口 `SOLID→RENDERED`（`:23`） | `p07_image_hotswap.py`、`p22_image_reload_zero.py` | `"step2_after_remove_node_image": null`；`"step3_invalid_load": {"no_exception": false, "error": "RuntimeError: Error: Cannot read …"}`；`"case2_reload": "ok"`、`"case2_size_after_source_removed": [0,0]`、`"case2_has_data": false`；`"case4_pack": {"ok": false, "error": "RuntimeError: Error: Unable to pack file, source path … not found"}` | **部分成立** | 两件事分开：① `images.remove` 会把节点 `image` 清空（实测 `null`），所以**必须先记节点引用、load+pack 后回绑**；② `[0,0]` 的真实成因是 **reload 时源文件不可读**——静默清空、不抛异常，只有尺寸变 0。正确流程：记节点 → remove → `load(check_existing=False)`（路径无效会抛 RuntimeError，要捕获）→ 校验 `size>0 and has_data` → `pack()` → 回绑 → 刷新渲染缓冲 |
| 10 | 出 4K 前校验 `pixel_aspect_x/y == 1.0`（`:24`） | `p08_pixel_aspect.py` | `"pixel_aspect_x": 1.0, "pixel_aspect_y": 1.0`、`"after_set_3_2": [3.0,2.0]`、`"is_one_to_one": false`、`"restored_one_to_one": true` | **成立** | 默认 1:1，可被写成 3:2 且不会自动纠正；断言要写进出图脚本 |
| 11 | 视口看不见自定义灯：查 `VIEW_3D shading.use_scene_lights_render`；大半径聚光灯要配 `shadow_soft_size`（`:25`） | `p09_shading_lights.py`、`p10_viewport_perf.py` | `"use_scene_lights": false, "use_scene_world": false, "use_scene_lights_render": false, "use_scene_world_render": false`；`"spot_shadow_soft_size": 0.0, "spot_spot_size_deg": 0.7853981852531433, "area_size": 0.25` | **部分成立** | 属性名对，但要分层次：Material Preview 看 `scene.display.shading.use_scene_lights`；Rendered 视口看 `use_scene_lights_render`；两者默认都 False。新建聚光灯 `shadow_soft_size` 默认 0.0（硬边），大半径灯必须显式给值 |
| 12 | 方案 B 视口降载：`preview_samples=64` + 视口降噪 + `preview_pixel_size=2` + `use_compositor=CAMERA` + AO 8→2 + `texture_limit=2048`（`:26`） | `p10_viewport_perf.py`、`p26_d048_names.py` | `"cycles_preview_samples": 1024`、`"cycles_samples": 4096`、`"cycles_bounces_5": [12,4,4,12,0]`、`"ao_samples_default": 16`；`"render_use_compositor": "<AttributeError…>"`；`"render_use_compositing": true`；`"shading_texture_limit": "<AttributeError…>"`；`"system_gl_texture_limit": "CLAMP_OFF"`；`"cycles_preview_pixel_size": "<AttributeError…>"` | **部分成立** | 三个名字要改：`render.use_compositor` → **`render.use_compositing`（bool）**；`shading.texture_limit` → **`preferences.system.gl_texture_limit`（枚举 `CLAMP_2048` 等）**；`cycles.preview_pixel_size` 在 4.5.12 **不存在**。可用的降载项：`cycles.preview_samples`、`use_preview_denoising`/`preview_denoiser`、AO `samples`、`cycles.bounces`、`render.use_compositing` |
| 13 | 4.5 把 `CompositorNodeGlare` 的 `threshold/mix/size` 迁到输入端口，旧属性赋值静默失效或报错（`:29`） | `p11_glare.py`、`p23_glare_isolate.py`、`p25_glare_sockets.py` | `"glare_type_default": "STREAKS"`；隔离：`isolate_threshold: {"ports_changed": {}, legacy threshold 0.0→0.0}`、`isolate_mix: 同上`、`isolate_size: {"ports_changed": {"Size": [0.5,0.25]}, "legacy_after": {"size": 7}}`；`"legacy_size_to_port": [{"legacy_size":7,"port_value":0.25},{"legacy_size":8,"port_value":0.5},{"legacy_size":9,"port_value":1.0}]`；`"lookup_by_name": {"Threshold":"ok:1.0","Strength":"ok:1.0","Size":"KeyError…"}`；`"by_glare_type": {"STREAKS": {"unreachable_by_name": ["Size","Diagonal"]}, "FOG_GLOW": {"unreachable_by_name": ["Streaks",…]}}` | **部分成立** | ① `threshold`/`mix` 的写入被完全忽略（回读仍 0.0、端口不变）——**静默失效**成立；② `size` 仍生效，但走 `2^(size-9)` 映射（9→1.0、8→0.5、7→0.25…）；③ 端口名随 `glare_type` 变，默认 STREAKS 下 `Size`/`Diagonal` **不能按名取**（KeyError），要先设类型再按名取，或按索引取；④ 正确姿势：先设 `glare_type`，再写 `inputs["Threshold"]/["Strength"]`，写完回读 |
| 14 | 用局部体积域 + Light Linking「排除集合」隔离体积光束（`:30`） | `p12_light_linking.py`、`p24_link_state.py`、`p19_cycles_volume.py` | `"object_light_linking_props": ["receiver_collection","blocker_collection"]`、`"collection_has_light_linking": false`、`"light_object_has_light_linking": true`、`"light_data_has_light_linking": false`；`"collection_object_props": ["rna_type","light_linking"]`、`"member_light_linking_props": ["link_state"]`、`"link_state_enum": ["INCLUDE","EXCLUDE"]` | **部分成立** | 没有「排除集合」这种对象：`receiver_collection`/`blocker_collection` 挂在 **Object** 上（灯光对象 / 接收对象），`Collection` 本身没有 `light_linking`；「排除」是集合成员上的 `CollectionObject.light_linking.link_state = "EXCLUDE"`（默认 `INCLUDE`）。正确写法：建集合 → 把要排除的成员设 `EXCLUDE` → 挂到灯光的 `receiver_collection` |
| 15 | 可动资产材质禁用 `NewGeometry.Position/Normal`，一律 `TexCoord.Object/Normal`（`:31`） | `p13_object_space.py` | `"texcoord_outputs": ["Generated","Normal","UV","Object","Camera","Window","Reflection"]`、`"newgeometry_outputs": ["Position","Normal","Tangent","True Normal","Incoming","Parametric","Backfacing","Pointiness","Random Per Island"]` | **成立** | 两套输出都在；注意 `Pointiness` **只**在 `NewGeometry` 上，换成 `TexCoord` 后还去读 `Pointiness` 必 KeyError（这正是本项目 H1 的成因，审计 `:52`） |
| 16 | 镜像到 -X 后 `Normal.X≈-1` 使遮罩归零；通用解 `SIGN(TexCoord(MIRROR_ORIGIN).Object.X) * TexCoord.Normal.X`；`Normal.X>0.65` 锁右舷（`:32`） | `p14_mirror_normal.py` | `"x_facing_faces": [{"cx":-4.5,"nx":-1.0},{"cx":-3.5,"nx":1.0},{"cx":-0.5,"nx":-1.0},{"cx":0.5,"nx":1.0}]`；`"mask_nx_gt_0_65_hits": [{"cx":0.5,"nx":1.0},{"cx":-3.5,"nx":1.0}]`、`"mask_hits_left_side": [{"cx":-3.5,"nx":1.0}]`；旋转 60° 后 `"objspace_normal_x_after_rot": [-1.0,1.0,1.0,-1.0]`、`"world_normal_after_rotZ60": [[-0.5,-0.866,0.0],…]` | **部分成立** | ① 符号公式只在部件**不绕 Y/Z 旋转**时成立：物体空间法线不随旋转变，世界法线变了（60° 后从 ±1 变成 ±0.5/∓0.866）；② `Normal.X > 0.65` 会同时选中「右舷外表面」和「左舷朝 +X 的内侧面」（世界 x = −1.5 那面），必须加位置或符号条件 |
| 17 | 大尺度模型禁用 `scale≥20` 单层高频噪波，拆 `n_macro 0.75–1.5` + `n_micro 10–18`（`:33`） | `p15_noise_scale.py` | `"scale_default": 5.0`；46 m 跨度零交叉：`scale 0.75 → 50 次 / 平均特征 0.92 m`、`1.5 → 104 / 0.442 m`、`10 → 676 / 0.068 m`、`20 → 1330 / 0.035 m`、`32 → 2060 / 0.022 m` | **部分成立** | 方向成立，但要把数字换成换算：特征长度 ≈ **0.7 / scale**（物体单位）。scale 20 在 46 m 物体上约 3.5 cm 颗粒（胡椒盐）；0.75–1.5 对应 0.45–0.9 m 色阶。给规则时写换算，不写死 0.75/1.5 |
| 18 | 新建相机默认 `clip_end=1000 m`，大场景要设到 25000 m（`:34`） | `p16_camera_clip.py` | `"new_camera_clip_end": 1000.0`、`"scene_camera_clip_end": 100.0`、`"new_camera_lens": 50.0`、`"object_count_factory": 3` | **成立** | 两个数都要写：`bpy.data.cameras.new()` 是 1000 m；**启动场景自带相机是 100 m**。大场景把「全部相机 + 3D 视口」一起抬 |
| 19 | 第三方调色插件会残留外部 `.blend` 库引用并改坏色彩管理；外发前遍历 `bpy.data.libraries` 剥离（`:35`） | `p17_external_library.py` | `"factory_libraries": 0`、`"libraries_after_link": 1`、`"library_filepath": ["…\\probe_lib.blend"]`、`"libraries_after_remove": 0`、`"linked_objects_after_remove": []` | **部分成立** | 检查法可测且有效（link 后 1，remove 后 0、链接对象消失）；但「插件残留」本身不可复现（需装插件并保存）。通用写法：外发前断言 `len(bpy.data.libraries)==0`、色彩管理为原生、合成器无第三方节点 |
| 20 | NumPy 2.x 禁隐式整数溢出，哈希噪波须显式转 `uint32` 并包 `np.errstate(over="ignore")`；归档后硬编码路径断链（`:36-38`） | `p18_numpy_overflow.py` | `"numpy_version": "1.26.4"`；`"uint32_array_mul_plain": {"value": "[0]", "warnings": []}`；errstate ignore → `"[0]"`；errstate raise → `"[0]"`（不抛）；`"uint32_scalar_mul_plain": {"value": "4294967296", "dtype": "int64"}`；`"int32_overflow": "[-2147483648]"`；`"float32_mul_errstate_raise": {"error": "FloatingPointError: overflow encountered in scalar multiply"}` | **不成立（机理）** | ① Blender 自带 numpy 是 **1.26.4**，不是 2.x；② `errstate(over=…)` 只作用于**浮点**：`uint32` 数组乘法在 ignore/raise 下都静默回绕，`float32` 在 raise 下才抛；③ 真正起作用的是**显式 `uint32` 数组运算**；④ 额外坑：`np.uint32(x) * 2`（Python int）会**提升到 int64**（实测得 4294967296），必须用 `np.uint32(2)` 或数组运算才回绕。路径断链是工程规则，不是 numpy 结论 |

## 2. D047 / D049 / D050 / D051 里的 API 结论

| # | 原说法 | 复测脚本 | 输出原文（节选） | 结论 | 正确写法 |
|---|---|---|---|---|---|
| D047-a | 4.5 的 Glare 旧属性迁到端口，旧写法静默失效（`DECISIONS.md:69`） | `p11` / `p23` / `p25` | 同 #13 | **部分成立** | 同 #13：threshold/mix 静默；size 仍生效；端口名随类型变 |
| D047-b | 经桥接注入后必须 `undo_push`，否则 Ctrl+Z 整批撤回（`:70-74`） | `p05` | 同 #7 | **部分成立** | 同 #7：operator 可用，但无头下 undo 边界不可靠；脚本要幂等 |
| D049-a | 左舷遮罩改用 `SIGN(MIRROR_ORIGIN_X0.X) * TexCoord.Normal.X`（`:48`） | `p14` | 同 #16；另 `DECISIONS.md:48` 字面写法会得 `SIGN(0)=0`，审计 `:96`（M1）指出应为 `SIGN(TexCoord(MIRROR_ORIGIN_X0).Object.X)` | **部分成立** | 公式要用「镜像原点的物体坐标符号」，不是「原点 X 常量」；且只在不绕 Y/Z 旋转时成立 |
| D049-b | 出图强制 `pixel_aspect_x = pixel_aspect_y = 1.0`（`:49`） | `p08` | `"after_set_3_2": [3.0,2.0]`、`"restored_one_to_one": true` | **成立** | 同 #10 |
| D050-a | 用 Light Linking 的「排除集合」把非探照灯排除出体积域（`:37`） | `p12` / `p24` | 同 #14 | **部分成立** | 同 #14：集合成员 `link_state="EXCLUDE"` + 灯光对象的 `receiver_collection` |
| D050-b | 置 `world.cycles_visibility.scatter=False` 与 `volume_bounces=0`（`:37`） | `p19` | `"volume_bounces": 0`、`"world_has_cycles_visibility": true`、`"world_cycles_visibility_props": [...,"scatter"]`、`"world_scatter_default": true` | **成立** | `volume_bounces` **默认就是 0**（写 0 是显式化，不是修复）；`world.cycles_visibility.scatter` 存在、默认 True，要关得显式写 |
| D051-a | 中文界面下节点按 `n.type == "BSDF_PRINCIPLED"` 查（`:25`） | `p06` | 同 #8 | **成立** | 同 #8 |
| D051-b | 新建相机 `clip_end` 要抬到 25000 m（`:26`） | `p16` | 同 #18 | **成立** | 同 #18；注意启动相机是 100 m |
| D051-c | `pack_all()` 全内嵌（32/32、0 空图）、0 外部库、AgX VHC、原生 Glare（`:27`） | `p21_pack_check.py`、`p17`、`p20_color_management.py` | `"pack_all_operator": true`、`"after_pack": {"source":"FILE","packed":true,"size":[16,16]}`、`"packed_ok_count": 1`、`"external_libraries": 0`、`"filepath_after_pack_keeps_abs_path": "C:\\…\\probe_pack_a.png"`；`"view_transform": "AgX"`、`"after_set_look": "AgX - Very High Contrast"` | **成立** | 打包判据写成计数：`source=="FILE"` 的图逐张满足 `packed_file and size[0]>0`；`packed` 后 `filepath` **仍是绝对路径**，所以「零绝对路径依赖」应改为「零外部路径依赖（已 packed）」 |

## 3. 次要条目（主控点名）

| 条目 | 复测脚本 | 输出原文（节选） | 结论 | 正确写法 |
|---|---|---|---|---|
| Material Preview 下要看 `use_scene_lights` | `p09` | `"use_scene_lights": false, "use_scene_lights_render": false` | **成立** | 两个开关都在、默认都 False；Material Preview 用前者，Rendered 用后者 |
| `volume_bounces` 默认就是 0 | `p19` / `p10` | `"volume_bounces": 0`、`"cycles_bounces_5": [12,4,4,12,0]` | **成立** | 写 0 只是显式化；真正的降载要动 `max_bounces`/`diffuse` 等 |
| Light Linking 没有「排除集合」这种对象 | `p12` / `p24` | `"collection_has_light_linking": false`、`"link_state_enum": ["INCLUDE","EXCLUDE"]` | **成立** | 排除是集合成员的 `link_state`，不是一种集合对象 |
| 启动场景相机 `clip_end` 是 100 m | `p16` | `"scene_camera_clip_end": 100.0` | **成立** | 与新建相机（1000 m）区分开写 |

## 4. 附加发现（不在本单必测范围，但同属 API 结论）

| 条目 | 复测脚本 | 输出原文 | 结论 | 正确写法 |
|---|---|---|---|---|
| D048「方案 B」里的 `use_compositor='CAMERA'`（`DECISIONS.md:58`） | `p10` / `p26` | `"render_use_compositor": "<AttributeError: 'RenderSettings' object has no attribute 'use_compositor'>"`、`"render_use_compositing": true` | **不成立** | 4.5.12 只有 `scene.render.use_compositing`（bool）；没有 `CAMERA` 这个枚举值 |
| D048 里的 `texture_limit='2048'`（`:58`） | `p26` | `"shading_texture_limit": "<AttributeError…>"`、`"system_gl_texture_limit": "CLAMP_OFF"`、enum `["CLAMP_OFF","CLAMP_8192",…,"CLAMP_2048",…]` | **不成立** | `bpy.context.preferences.system.gl_texture_limit = "CLAMP_2048"` |
| D048 里的 `preview_pixel_size='2'`（`:58`） | `p26` | `"cycles_preview_pixel_size": "<AttributeError: 'CyclesRenderSettings' object has no attribute 'preview_pixel_size'>"` | **不成立** | 4.5.12 无此属性；视口降载用 `cycles.preview_samples` + 降噪 + 视口分辨率百分比 |

## 5. 统计与可进 `blender-api.md` 的清单

- 必测 **29 条**（doc03 20 + D047/D049/D050/D051 拆 9）：**成立 11**、**部分成立 13**、**不成立 2**、**无法无头复测 3**。
- 次要 4 条：全部成立。附加 3 条（D048）：全部不成立（属性名不存在）。
- **建议直接进 `blender-api.md`（成立）**：#2、#3、#8、#10、#15、#18、D049-b、D050-b、D051-a、D051-b、D051-c，共 11 条；另加次要 4 条。
- **改写后可进（部分成立）**：#7、#9、#11、#12、#13、#14、#16、#17、#19、D047-a、D047-b、D049-a、D050-a，共 13 条——每条必须带「正确写法」栏里的前提与属性名。
- **不进**：#1（与实物矛盾）、#20（机理错，只有「显式 uint32」半句可用）；#4/#5/#6 需活 GUI 或真实桌面，转成运维规则时不标 API 事实。
- **失效条件**：以上全部以 Blender 4.5.12 LTS（build 2026-07-21）为准；版本变更后 `glare` 端口、`light_linking`、`use_compositing`、`gl_texture_limit` 四处最可能再变，重测只需重跑 `work/probes/p*.py`。

## 6. 复测脚本清单

| 脚本 | 覆盖条目 |
|---|---|
| `p01_cuda_kernel.py` | #1 |
| `p02_headless_device.py` | #2 |
| `p03_undo_global.py` | #3 |
| `p04_gui_only.py` | #4 / #5 / #6（只证明不可测） |
| `p05_undo_push.py` | #7 / D047-b |
| `p06_node_names.py` | #8 / D051-a |
| `p07_image_hotswap.py`、`p22_image_reload_zero.py` | #9 |
| `p08_pixel_aspect.py` | #10 / D049-b |
| `p09_shading_lights.py` | #11 与次要 1 |
| `p10_viewport_perf.py`、`p26_d048_names.py` | #12 / 附加 3 条 |
| `p11_glare.py`、`p23_glare_isolate.py`、`p25_glare_sockets.py` | #13 / D047-a |
| `p12_light_linking.py`、`p24_link_state.py` | #14 / D050-a / 次要 3 |
| `p13_object_space.py` | #15 |
| `p14_mirror_normal.py` | #16 / D049-a |
| `p15_noise_scale.py` | #17 |
| `p16_camera_clip.py` | #18 / D051-b / 次要 4 |
| `p17_external_library.py` | #19 / D051-c |
| `p18_numpy_overflow.py` | #20 |
| `p19_cycles_volume.py` | D050-b / 次要 2 |
| `p20_color_management.py` | D051-c |
| `p21_pack_check.py` | D051-c |
