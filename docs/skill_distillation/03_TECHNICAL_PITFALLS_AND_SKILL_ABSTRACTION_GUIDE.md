# 03 · Blender 4.5 避坑手册、视觉反模式表与 Skill 抽象指南（交接 Opus 5.5）

> 沉淀时间：2026-11-29 09:50（America/Los_Angeles）　执笔：Antigravity（Space-Ship 全流程主控）
> 目标读者：**Opus 5.5** 与项目作者，用于直接将本项目的全部实战经验抽象为可复用的通用 3D 建模 Skill。

---

## 一、Blender 4.5 / Cycles / Windows / GPU 实战避坑硬清单（20 条）

> 以下每一条都在 Space-Ship 实战中**亲手踩中并验证出根治方案**，可直接沉淀进通用 Skill 的 `references/blender45_pitfalls.md`。

### A. 环境、硬件与双通道稳定类
1. **Blackwell GPU（RTX 5070 Ti / `sm_120`）版本陷阱**：Blender 4.2.x CUDA kernel 不覆盖 `sm_120`，必须使用 **Blender 4.5+ LTS**。
2. **无头 Cycles 默认 CPU 陷阱**：无头启动默认 `compute_device_type = 'NONE'`，每次渲染脚本必须显式设 `OPTIX` + 遍历 `p.devices` 启用 `OPTIX` + `scene.cycles.device = 'GPU'`。
3. **Undo 栈卡死主因**：长时间通过 Python 批量建模/修改器操作时，`use_global_undo=True` 会迅速撑爆内存并假死；脚本前后必须包一层 `False → 执行 → 恢复 True`。
4. **桥接插件自带 autosave 失效**：不要迷信第三方插件内置自动保存（实测其 `save_post` 回调签名报错），必须在脚本层自己实现 3 槽轮转保存 + 无头重开验真。
5. **GUI 空闲假活（通道失联）**：进程在、`Responding=True`、9876 端口 `LISTEN` 仍可能完全卡死；心跳探活必须做第三步 **`rt_do` 往返（超时 10s）** 才算真健康。
6. **终端直启 GUI 掉入隐藏桌面**：Windows 下在后台终端直接拉起 `blender.exe` 可能落入不可见桌面会话，重启可见 GUI 必须走桌面常驻后端（9877 `POST /launch`）。

### B. 活 GUI 共创与热更类
7. **活 GUI 编程写入必推 Undo 点（D047）**：经 9876 `execute_code` 向活 GUI 批量注入物体/灯光/节点后，若不调 `bpy.ops.ed.undo_push(message=...)`，用户按一次 `Ctrl+Z` 会连带撤回整批脚本注入内容。
8. **中文 Blender UI 节点名称 `KeyError`**：中文界面下新建材质默认节点叫 `"原理化 BSDF"` 而非 `"Principled BSDF"`；**所有节点查找严禁按显示名 `nodes["Principled BSDF"]`，必须按类型 `next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")`**。
9. **打包贴图热更 `[0, 0]` 空图与旧 GPU 缓存（D046）**：对已 `pack()` 的 Image 执行 `unpack + reload` 易留下 `[0, 0]` 空图且 Cycles 视口沿用旧显存纹理；必须**先 `bpy.data.images.remove` 销毁旧同名 datablock → 全新 `load(..., check_existing=False)` 校验 `size[0] > 0` → `pack()` → 视口切换 `SOLID -> RENDERED`**。
10. **活 GUI `pixel_aspect` 隐形压扁**：输出 4K 前必须显式校验 `scene.render.pixel_aspect_x == 1.0` 和 `pixel_aspect_y == 1.0`（曾因残留 `3:2` 导致整张 4K 渲染横向压扁）。
11. **视口看不见自定义灯光**：检查 `VIEW_3D` `shading.use_scene_lights_render`（为 `False` 时渲染预览会屏蔽场景灯）；大半径（如 `50 m`）聚光灯在近距几乎无方向光束感，须匹配合理 `shadow_soft_size`。
12. **方案 B 视口丝滑优化配方（D048）**：当活 GUI 内存飙升/拖动卡顿时，保留 F12 4K 终渲质量不变，仅将视口降载：`preview_samples=64` + OPTIX 视口降噪 + `preview_pixel_size='2'` + `use_compositor='CAMERA'` + Shader AO `samples 8→2` + `texture_limit='2048'` + 清洗全帧恒定冗余 Action（抽样帧验证 `max_mat_diff == 0.0`）+ 优雅重启释放内存。

### C. Blender 4.5 着色器、合成器与渲染类
13. **Blender 4.5 `CompositorNodeGlare` API 破坏性变更**：4.5 起 `threshold` / `mix` / `size` 等改为输入端口（`node.inputs["Threshold"].default_value` 等），旧版属性赋值会静默失效或报错。
14. **Blender 4.5 Light Linking 隔离体积光束**：用局部体积域（边缘 20% 平滑衰减去硬盒边）+ Light Linking 排除集合屏蔽非探照光源 + `world.cycles_visibility.scatter = False` + `volume_bounces = 0`，完胜全局世界体积散射。
15. **Object-Space 坐标锁死 vs World-Space 滑皮（D042）**：凡需做动画/枢轴旋转的资产，材质与贴花投影**严禁使用 `NewGeometry.Position / Normal`**，一律用 `TexCoord.Object / Normal`。
16. **镜像资产左舷（`-X`）外法线遮罩归零（D049）**：单侧开发的 `MapRange(Normal.X, 0.25, 0.50)` 在 `Mirror_X` 镜像到 `-X` 侧后 `Normal.X ≈ -1` 导致全部贴图消失；通用解法为 **`SIGN(TexCoord(MIRROR_ORIGIN_X0).Object.X) * TexCoord.Normal.X`**。
17. **大尺度模型单层高频噪波颗粒化（D043）**：真实米制大模型（如 46 m）严禁用 `scale ≥ 20` 单层噪波驱动颜色/粗糙度，必须拆成 `n_macro (0.75–1.5)` + `n_micro (10–18)`。
18. **新建摄像机看不到远景天体**：Blender 新相机默认 `clip_end = 1000 m`，太空/大场景必须同步脚本把所有相机与 3D 视口 `clip_end` 设为 `25000 m` 以上。
19. **第三方调色插件残留外部库污染（`Render Raw` 踩坑）**：用户试用第三方插件（如 `Render Raw`）后，即使关掉插件，`.blend` 内仍可能残留外部库链接（如 `render_raw_nodes_4-5.blend`）并改坏色彩管理与眩光；外发打包前必须遍历 `bpy.data.libraries` 彻底剥离外部库并验证原生 `AgX` 与合成器链路。
20. **NumPy 2.x 整数溢出 & 归档后硬编码路径断链**：
    - NumPy 2.x 禁止默认隐式整数溢出，程序化哈希噪波必须显式转 `np.uint32` 并包 `np.errstate(over="ignore")`；
    - 阶段归档把旧 `.blend` 移入 `_archive/` 后，务必检查合龙/材质脚本里是否硬编码了顶层旧路径（例如本项目归档后巡检出 `build_ship.py` / `run_ship_materials.py` 仍指向顶层 `mid08_epoch*.blend`，通用 Skill 的资产加载器应内置「顶层优先 → `_archive/` 自动回落」辅助函数）。

---

## 二、视觉与建模「反模式 → 根因 → 正确解法」速查表

| 视觉/几何病症（人类直觉反馈） | 真实技术根因 | 通用正确解法 |
|---|---|---|
| “像实心大黑砖 / 积木拼的” | 实心厚壳表面贴片，缺纵深负空间 | **四层立体构造**：内骨架桁架 → 凹槽管线 → 阶梯装甲 → 悬挑薄外甲 |
| “侧面折线很怪 / 曲率不对” | 对方形多构件包络强行拟合大圆弧 | 取消伪圆弧，改用实测拐点 **保角折面 + 三级折脊** |
| “细节像田字格 / 全船面条化 / 看着累” | `for` 循环画直角网格、中轴劈开、满屏塞百叶 | **45° 硬折线 + 零 `X=0` 中轴切线 + 70/20/10 留白 + 三级缝隙梯队** |
| “集装箱/表面发糊” | 用 `TexWave` 程序化波纹冒充冲压肋 | 删 `TexWave`，改用 **4K SDF 硬边冲压高度图 + 缎面金属底材** |
| “全船灰蒙蒙一块没层次” | 深灰全用同一个 `M_Gunmetal` 材质 | 按功能拆分 **5 档深灰材质**（哑光漆/铸钢/烤漆合金/阳极钛管/磨耗铁） |
| “贴图全发白 / 盖掉了战损” | `*_relief.png` 的 B 通道写了 128，或 `*_col.png` 实心 Alpha=255 | 强制 **numpy 通道中位数门禁**（`B_med==0`, `col_A_med<95`） |
| “转一下组件文字滑走了” | 材质用了世界空间 `NewGeometry.Position` | 全船强制 **`TexCoord.Object / Normal`** |
| “左半边贴图/管线全没了” | `Mirror_X` 镜像后 `-X` 侧 `Normal.X` 为负 | 改用 **`SIGN(MIRROR_ORIGIN_X0.X) * TexCoord.Normal.X`** |
| “云像灰蘑菇 / 火山像纸杯蛋糕” | 用表面实心多面球/圆锥体冒充流体或地形 | 改用 **3D 域扭曲真体积云** / **连续阶梯地形 + 裂缝微光** |
| “行星像塑料弹珠 / 特写全是马赛克” | 空心 `Emission` 大气壳 + 单靠 4K 贴图拉长焦 | **指数衰减真 `Volume Scatter` 大气 + 4K 底图叠无限分辨率 3D 流体湍流** |
| “船和太空背景各亮各的、像 P 上去的” | 棚拍多光源与背景太阳方向冲突 | **全场景统一唯一主太阳 `SUN`** + 极克制天体反照与引擎轮廓补光 |

---

## 三、给 Opus 5.5 的通用 Skill 抽象交接蓝图

> 接下来由 Opus 5.5 基于 `docs/skill_distillation/01..03` 把本实战体系抽象为可跨项目复用的通用 Skill（例如命名为 `blender-hard-surface-asset` 或升级现有建模 Skill）。以下给出直接可执行的**抽象边界与结构建议**。

### 1. 去项目化边界：哪些剥离，哪些保留为通用规则？

| 必须剥离（Space-Ship 项目特化项） | 必须保留并抽象为通用 Skill 核心 |
|---|---|
| 具体尺寸（46 m）、具体总成名（`MID_08` / `SPD_keel` / `FWD_wedge` / `ENG_housing` / `POD_duc` / `LDG_fwd`） | 6 阶段流水线状态机（G0–G5）、单件双标杆先行策略、四层立体构造与保角折面法则 |
| 具体文字与配色（`08`、`A1.A`、`HHL-08`、工业橙） | `spec.py` 单一真相源模式、公共几何原语库设计范式、70/20/10 留白与三级缝隙梯队 |
| 具体土星/雷暴/深海场景坐标与 4,500 冰粒参数 | 混合 4K SDF 2.5D 贴图通道契约 + numpy 门禁、Object-Space + 镜像法线修正公式 |
| 本地绝对路径（`X:\Blender_Version\...`、具体 PID） | 双通道分工协议、三步探活、活 GUI 保护红线（`copy=True` + `undo_push` + 毁旧建新刷新 GPU 缓存）、方案 B 视口优化 |
| 具体 dsh 通道脚本名 | 主控 × 执行代理路由矩阵、薄单 3 视角预审、并发防迟到覆写、审美直觉→物理根因翻译表、单文件隔离打包验真标准 |

### 2. 建议抽象后的通用 Skill 目录结构

```text
<skill-name>/
├── SKILL.md                              # 精简核心指令：6 阶段状态机、强制门禁、人机交互与活 GUI 保护红线、按需加载下述 references
├── references/
│   ├── 01_geometry_and_rigging.md        # 证据三分、spec.py 范式、四层构造、保角折面、半边镜像装配与 Object-Space 锁死
│   ├── 02_hybrid_4k_materials.md         # 物理底材分级、双尺度噪波、锚点导出 + 4K SDF 通道契约、numpy 门禁、镜像法线与无侵入战损
│   ├── 03_lighting_env_and_export.md     # 功能灯光、Light Linking 局部体积光束、360° 3D 环境（无限分辨率/真体积/单主光）、单文件隔离打包
│   ├── 04_blender45_pitfalls.md          # 上述 20 条 Blender 4.5 / Cycles / 中文 UI / GPU / 活 GUI 避坑清单与反模式对照表
│   └── 05_human_and_multiagent_collab.md # 人机共创节奏（先送显/手绘白线/审美翻译/活 GUI 保护）与多代理派单路由/防迟到覆写
└── scripts/                              # （可选）抽离 3–4 个通用无头工具骨架：
    ├── audit_mesh_template.py            # 非流形/退化/法线/BVH 白名单审计 + DSH_RESULT JSON
    ├── verify_textures_gate.py           # 4K SDF relief/col 通道中位数自动门禁
    └── verify_packed_export.py           # 单文件打包后隔离 --factory-startup 零外库/零空图/冒烟渲染验证
```

### 3. 本仓库内最值得 Opus 5.5 按需抽查的 6 份原始参照

Opus 5.5 无需通读整个仓库的 50+ 个历史文件；若抽象某块细节时需要看真实代码范式或原始规范，只需精准抽查以下 6 处即可：

1. **几何规范与前期建模踩坑原文**：[docs/BUILD_CONVENTIONS.md](../BUILD_CONVENTIONS.md)
2. **完整演进决策树（D001–D051）**：[DECISIONS.md](../../DECISIONS.md)
3. **公共硬表面几何原语与 BVH 审计代码范式**：[modules/ship_kit.py](../../modules/ship_kit.py)
4. **动画级无损装配 + `MIRROR_ORIGIN_X0` 代码范式**：[tools/rig_ship.py](../../tools/rig_ship.py)
5. **物理底材 + 4K SDF 投影 + D049 左舷镜像修复代码范式**：[modules/mat_ship_core.py](../../modules/mat_ship_core.py)
6. **Light Linking 局部体积光束 + 三套 360° 3D 环境代码范式**：[tools/build_hull_light_beams.py](../../tools/build_hull_light_beams.py) 与 [tools/build_env_presets.py](../../tools/build_env_presets.py)
