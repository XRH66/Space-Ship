# tools/ 索引

> 更新：2026-11-29 07:55（America/Los_Angeles）　维护：主控
> 项目已接入 Git（分支 `main`）；大资产与版本快照同时靠 `modules/versions/`、`build/samples/`、`build/epochs/`、`build/export/` 与本索引留档。

## Epoch 3 船体灯光、体积光束与三套 360° 3D 环境管线（现行终版）

| 文件 | 干什么 | 怎么用 |
|---|---|---|
| `gen_tex_hull_emissive.py` | 生成全船 3 张 4K 嵌缝自发光贴图（`top_fwd_emissive` / `top_spd_emissive` / `side_fwd_pod_emissive`） | `python tools/gen_tex_hull_emissive.py` |
| `build_hull_lights.py` | 构建 `08_HULL_LIGHTS` 暖金重工船体灯体系（15 灯具 + 34 实光 + Blender 4.5 `Glare` + `undo_push`，挂接 `SHIP_ROOT`） | 无头或 9876 `execute_code` 调用 `apply_hull_lights(...)` |
| `build_hull_light_beams.py` | 方案 A 局部体积探照光束域（`08_HULL_LIGHT_BEAMS` + Blender 4.5 Light Linking `LL_EXCLUDE_BEAM_DOMAIN`，仅 12 盏 `HL_S*` 投射光柱） | 无头或 9876 `execute_code` 调用 `apply_hull_light_beams(...)` |
| `gen_env_textures.py` | 生成 `build/textures/env/` 下 4 张高精球面/径向环境贴图（深空星野、卡西尼土星气巨星带纹、土星环、风暴天穹） | `python tools/gen_env_textures.py` |
| `build_env_presets.py` | 构建并一键切换三套 360° 暗调 3D 电影环境：`deep_space`（卡西尼土星 v7 + 无限分辨率流体云带 + 4500 颗 3D 冰粒环 + 统一单太阳主光）、`storm_cloud`（暗夜真 3D 体积雷暴云海）、`deep_abyss`（玄武岩裂谷 + 无缝丁达尔光柱） | `blender.exe -b <file> --python tools/build_env_presets.py -- --preset=deep_space` 或 9876 调 `apply_env_preset(scene, "deep_space")` |

## `v11` 现行核心管线（全船 8 总成合龙、15 枢轴装配与 5 大区 4K 硬表面贴图）

| 文件 | 干什么 | 怎么用 |
|---|---|---|
| `rig_ship.py` | 全船动画级装配：无损拆分 5 处跨组连通岛、`SHIP_ROOT` + `MIRROR_ORIGIN_X0`、7 集合 + 15 `PIVOT_*`、镜像喷焰随动 | `build_ship.py` / `run_ship_materials.py` 自动调用，也可无头单跑 |
| `run_ship_materials.py` | 全船标准服役版与战损版材质、5 级深灰、5 大区 4K 细节、体积喷焰与多机位 OPTIX 渲染封版 | `blender.exe -b --factory-startup --python tools/run_ship_materials.py` |
| `export_detail_anchors.py` | 从 `v11` 正式模型导出全船 5 大区精确 Object-Space 投影锚点（`ship_detail_anchors.json`）与顶/侧正交线框底图 | `blender.exe -b --factory-startup --python tools/export_detail_anchors.py` |
| `gen_tex_top_fwd.py` | 前顶甲板 4K SDF 细节 v2（零 `X=0` 切线、45° 折线、单侧 `HHL-08`/`SEC-08` Logo） | `python tools/gen_tex_top_fwd.py` |
| `gen_tex_top_spd.py` | 中轴背脊 4K SDF 细节 v2（对接环、Z2 `04`、Z4 跨中轴叠甲、单侧 `CORE-04`） | `python tools/gen_tex_top_spd.py` |
| `gen_tex_side_fwd_pod.py` | 前翼肩 4 斜百叶 + 前橙舱 `POD_a1a` 侧视 4K SDF 细节 | `python tools/gen_tex_side_fwd_pod.py` |
| `gen_tex_side_cargo.py` | 5 个烤漆合金钢集装箱 4K SDF 冲压肋、角件、锁杆凹槽与丝印 | `python tools/gen_tex_side_cargo.py` |
| `gen_tex_side_eng.py` | 尾上引擎贯通折线 + 尾暗舱上下折线 + 单侧右舷 `V-08 // DRIVE` 徽标 | `python tools/gen_tex_side_eng.py` |

## 现行基础工具（v13f 几何复现、m6 材质标杆、全船合龙与日常流程必用）

| 文件 | 干什么 | 怎么用 |
|---|---|---|
| `run_module.py` | 无头跑一个构件模块 `build(ctx)`，落盘样件 `.blend`（唯一允许写样件的入口） | `blender.exe -b --factory-startup --python tools/run_module.py -- modules/mod_B0_mid08.py mid08_v13f` |
| `build_ship.py` | 全船无头合龙验证脚本：挂载已封版正式模块（统一镜像 X=0）+ 叠加 B1 半透明参考框架与总成包围框，审计并可选出 4 视图 | `blender.exe -b --factory-startup --python tools/build_ship.py -- --out=ship_assembly_v0 --mid08=epoch1 --render` |
| `gen_phase1_crops.py` | 生成第一阶段主骨架（`SPD_keel` / `FWD_wedge` / `ENG_housing`）三视工具实测读图核对图与坐标摘要 | `python tools/gen_phase1_crops.py` |
| `../modules/ship_kit.py` | 全船公共硬表面原语库（自 v13f 沉淀：`SB` / `SectionXZ` / `clip_path_z` / `chamfer_plane` / `raycast_frame` / 细节生成器） | 新建 `modules/mod_*.py` 内 `from modules import ship_kit as kit` |
| `gen_mid08_maps.py` | 按 `spec.py` 与真实螺栓坐标生成 08 标准服役 6 张 4K 贴图（含 SDF 45° 倒角装甲浮雕与连接颈管线） | `python tools/gen_mid08_maps.py` |
| `gen_mid08_damage_maps.py` | 生成 08 战损变体 2 张 4K 多层贴图（单向迎流掠射、锯齿弹片、鱼鳞焊补丁、湿亮油渍） | `python tools/gen_mid08_damage_maps.py` |
| `run_mat_mid08.py` | 标准材质无头运行器：复制 `epoch1_clay_done.blend` → 应用 `mat_B0_mid08.py` → 冻结与 sha256 校验 → OPTIX 出 6 图 | `blender.exe -b --factory-startup --python tools/run_mat_mid08.py -- mid08_m6_std` |
| `run_mat_mid08_damaged.py` | 战损材质自包含无头运行器：复制 `epoch2_textured.blend` → 应用 `mat_B0_mid08_damaged.py` → 冻结与 sha256 校验 → OPTIX 出 6 图 | `blender.exe -b --factory-startup --python tools/run_mat_mid08_damaged.py -- mid08_m6_damaged` |
| `checks_mid08_v13f.py` | v13f 验收校验（依赖 `modules/versions/mid08_v13e.py`、`_probe/side_fixed_mid08_v13{e,f}.png`） | `blender.exe -b --factory-startup --python tools/checks_mid08_v13f.py` |
| `closeups_mid08_v13f.py` | v13f 近景出图 | 同上 |
| `diff_mid08_v11.py` | **固定机位 side 正交出图 + 像素差**；第 71 行写 `_probe/side_fixed_<名>.png`（checks 依赖它） | 参数在 `--` 之后，见文件头 `ARGV` |
| `gui_open.py` | 送显：GUI 当前场景另存 `build/gui/before_*.blend`，再开样件副本 `build/gui/view_*.blend` | `python tools/gui_open.py build/samples/<名>.blend` |
| `gui_restart.py` | 安全重启 GUI Blender：先备份当前 GUI 场景 → 优雅退出（卡死兜底）→ 重拉 GUI 打开样件副本并复验 9876 重连 | `python tools/gui_restart.py build/samples/<名>.blend` |
| `ds.sh` | 派单给 DeepSeek（dsh web 3080）：`start / send / wait / status` | 见 `Handoffs/Handoff202611262331.md` §3 |
| `restart_dsh_web.ps1` | 重启 dsh web（从用户环境变量注入 token，不落盘） | PowerShell 运行 |
| `health.ps1` | 心跳初筛（进程 / 端口 / 存档年龄 / 内存）；终判必须靠 `rt_do` | PowerShell 运行 |
| `save_snapshot.py` | 轮转 3 槽保存 `build/autosave/ship_autosave_{A,B,C}.blend` | GUI 或无头内执行 |

## 主控探针 `probes/`（只读，开样件量数，不写任何文件）

都是无头一次性脚本：`blender.exe -b --factory-startup --python tools/probes/<名>.py`，结果打印 JSON。路径写死了当时的样件，复用时改第 2–5 行。

| 文件 | 当时用途 |
|---|---|
| `probe.py` | v13c 全部网格包围盒（定位不漂核对） |
| `probe2.py` | v13c 每对象连通岛统计（找游离件） |
| `probe3.py` | 后端框 / band_02 在 y=7.472 截面点，frame_int 后端面（v13d 端框接缝） |
| `probe4.py` / `probe6.py` | D9 包围盒与到内衬 / band / frame_int 的最近距离、穿入点计数（v13d D9 根因：穿透而非悬空） |
| `probe5.py` | 红灯到芯墙 / 端盖 / 端框距离，芯墙截面点（灯柱父件） |
| `probe_neck.py` | 加载模块读 `SEC` 截面、ZT/ZB/ZS 与 Y 关键站（颈部设计输入） |
| `neck_probe.py` | v13c 颈区 y 7.2–10.3 各对象 x/z 范围 |
| `neck_probe2.py` | v13e 颈部件 x/y/z 范围（定位「大 X」：块伸到 x=13，D025 根因） |
| `epoch_verify.py` | 无头重开 `build/epochs/mid08_epoch1_clay_done.blend` 验对象数 / tris / 非流形 / 材质 |

## 派单前审查 `workflows/`（Claude Workflow 脚本，存档用）

| 文件 | 用途 |
|---|---|
| `verify-v13c-brief-*.js` / `verify-v13d-brief-*.js` | 3 个只读视角（可行性 / 数字 / 缺口）审单子，派单前跑 |
| `audit-docs-v13f-*.js` | v13f 封版后文档审计 |

再用：在 Claude Code 里 `Workflow({scriptPath: "tools/workflows/<名>.js"})`；里面的 brief 路径按新单改。

## dsh 插件补丁 `dsh_patches/`（改的是项目外文件，这里只留 diff）

见 `dsh_patches/README.md`。dsh 升级后若派单通道坏了，照它重打。

## 历史（保留可回退，不再用于新版本）

| 文件 | 说明 |
|---|---|
| `checks_mid08_v11/v13/v13c/v13d/v13e.py`、`closeups_mid08_v13/v13c/v13d/v13e.py` | 各版验收与近景；配合 `modules/versions/mid08_<版>.py` 复现旧版 |
| `measure_assemblies.py` | B1 全船总成量测 + 三视剪影 IoU（铺开全船时还会用） |
| `extract_contours_v2.py` | 参考图轮廓提取 → `ref/measured_v2.json`（v1 `extract_contours.py` 已被替代） |
| `build_l1.py` | 早期 L1 放样（D020 架构前），仅作参考 |
| `dsh_headless_model.yml` | `dsh --profile headless` 配置；该 profile 缺模型 key，未使用 |
