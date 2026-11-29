# Space-Ship 星舰建模项目 · 总索引

> 项目位置：`X:\General-Project\Space-Ship`　时区：America/Los_Angeles
> 最后更新：2026-11-29 09:53（**Epoch 3 终版收官 + Skill 方法论沉淀完结**）

## 六类职责入口

| 职责 | 文件 | 用途 |
|---|---|---|
| 总索引 | `Index.md` | 本文件 |
| 项目说明 | `ProjectContext.md` | 目标、交付物、完成判定、业务约束 |
| 工作规则 | `AGENTS.md` | 环境、双通道、Blender 生命周期、留痕节奏、写作用域 |
| 项目状态 | `ProjectStatus.md` | **当前进度唯一权威快照** |
| 工作记录 | `WorkLogs/Index.md` | 阶段记录索引（终版 `WorkLog202611290755_船体灯光土星环境与终版打包收官.md`） |
| 交接 | `Handoffs/Index.md` | 接续快照索引（现行 `Handoff202611290755.md`） |

## 业务正文

| 内容 | 位置 | 说明 |
|---|---|---|
| 全部参考图（5 张） | `Design.jpg`（3/4 主参考）、`spaceship_3view.jpg`（三视正交坐标基准）、`spaceship_structural_diagram.jpg`（爆炸解剖图）、`spaceship_xray_3view.jpg`、`spaceship_xray_front_view.jpg` | 交叉实测与立体拆解唯一视觉源 |
| **Epoch 3 终版封存与单文件分享包（现行终版）** | `build/epochs/ship_v11_epoch3_final.blend`、`build/export/SpaceShip_v11_Saturn_Packed.blend`（含 `build/export/README.md`） | `34.77 MB` 压缩独立成品（SHA-256 `738e811ea3339b09`，`238` 对象 / `32/32` 贴图全 packed / `0` 外部库 / `10` 条运动 Action）；集成 `v11` 8 总成 + 15 `PIVOT_*` + 暖金船体灯 + Light Linking 体积光束 + 卡西尼土星 v7 无限分辨率深空环境 + `AgX - Very High Contrast` |
| **前序阶段 `v11` 封版基线（可回退）** | `build/epochs/ship_v11_epoch1_clay_done.blend`、`ship_v11_epoch2_textured.blend`、`ship_v11_epoch2_damaged.blend`、`ship_v11_anim20s.blend` | 白模（141 网格 / 292,380 tris / 0 非流形 / 0 退化）、标准服役版、战损标杆版与纯棚拍 20s 动画基线；更早 `core6`/`v10` 均归入各目录 `_archive/` |
| **终版收官记录与现行交接** | `WorkLogs/WorkLog202611290755_船体灯光土星环境与终版打包收官.md`、`Handoffs/Handoff202611290755.md` | Epoch 3 灯光、性能优化、左舷修复、体积光束、三套 3D 环境、卡西尼土星 v7、4K 成片与外发打包全记录 |
| `v11` 装配材质与三维结构记录 | `WorkLogs/WorkLog202611280935_v11装配材质与4K硬表面全船收官.md`、`WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md`、`WorkLogs/WorkLog202611272306三维结构深化v10全船封版.md` | D040 折面法则、R0–R9 扩模、15 枢轴装配与 5 大区 4K 硬表面细节详录 |
| 规格数值源 | `spec.py` | **唯一权威数值**，所有脚本 import 它 |
| 8 大总成与材质模块 | `modules/mod_B0_mid08.py`、`mod_B1_{spd_keel,fwd_wedge,eng_housing}.py`、`mod_B2_cockpit.py`、`mod_B3_trs_mid.py`、`mod_B5_pod_duc.py`、`mod_B6_ldg_fwd.py`、`mat_ship_core.py`、`mat_B0_mid08.py`、`ship_kit.py`、`modules/versions/` | 全船 8 总成几何源码、公共硬表面原语库与材质源码（已含 D049 左舷镜像法线修复） |
| 灯光、环境、装配与贴图工具 | `tools/build_hull_lights.py`、`tools/build_hull_light_beams.py`、`tools/gen_tex_hull_emissive.py`、`tools/gen_env_textures.py`、`tools/build_env_presets.py`、`tools/build_ship.py`、`tools/rig_ship.py`、`tools/run_ship_materials.py`、`tools/gen_tex_*.py`、`tools/gui_open.py`、`tools/gui_restart.py` | 暖金船体灯、Light Linking 光束、三套 360° 暗调 3D 环境、全船合龙装配与 4K 贴图管线（详见 `tools/README.md`） |
| 4K 贴图与环境贴图清单 | `build/textures/README.md`、`build/textures/ship_detail_anchors.json`、`build/textures/env/` | 5 大区 + `MID_08` + 3 张嵌缝自发光 + 4 张 360° 环境贴图全清单 |
| 派活单索引 | `briefs/README.md` | 现行 / 历史 / `archive_v11_tex/`（4K 贴图任务单） / 作废分类 |
| 构件树与规范 | `docs/COMPONENT_TREE.md`、`docs/BUILD_CONVENTIONS.md`、`docs/SUBAGENT_BRIEF.md`、`docs/FUNCTION_LIST.md`、`docs/PLATE_LESSONS.md` | 构件定级、建模规范与历史经验 |
| **通用 Skill 沉淀素材（交接 Opus 5.5）** | `docs/skill_distillation/01_END_TO_END_WORKFLOW_AND_ARCHITECTURE.md`、`02_MULTI_AGENT_AND_HUMAN_COLLAB_PLAYBOOK.md`、`03_TECHNICAL_PITFALLS_AND_SKILL_ABSTRACTION_GUIDE.md` | 6 阶段全流程架构、人机/多代理协作交流复盘、Blender 4.5 20 条避坑手册与通用 Skill 抽象交接蓝图 |
| 版本快照与归档地图 | `docs/VERSIONING.md` | `v11` Epoch 1–3 封版、单文件分享包及全部 `_archive/` 回退路径 |
| 决策记录 | `DECISIONS.md` | D001–D051（完整覆盖立项至 Epoch 3 灯光/光束/土星环境/打包收官） |
| 执行口径与需求原文 | `PROMPT_v2.md`、`PROMPT_DEEPSEEK_EXTREME.md` | 流程门禁与原始需求存档 |
| 三视图测量与环境探测 | `ref/measured.json`、`ref/views/`、`tools/extract_contours_v2.py`、`_probe/` | 实测轮廓与 G0 证据 |

## 阅读路线

- **抽象通用 3D 建模 Skill（Opus 5.5 入口）**：`docs/skill_distillation/01_END_TO_END_WORKFLOW_AND_ARCHITECTURE.md` → `02_MULTI_AGENT_AND_HUMAN_COLLAB_PLAYBOOK.md` → `03_TECHNICAL_PITFALLS_AND_SKILL_ABSTRACTION_GUIDE.md`
- **快速恢复上下文 / 查终版资产**：`Index.md` → `ProjectStatus.md` → `Handoffs/Handoff202611290755.md`
- **直接外发或二次渲染**：`build/export/README.md` → `build/export/SpaceShip_v11_Saturn_Packed.blend`
- **继续灯光 / 环境 / 材质迭代**：`Handoffs/Handoff202611290755.md` → `DECISIONS.md`（D042–D051）→ `tools/README.md` → `build/textures/README.md`
- **查某个决定为什么这么定**：`DECISIONS.md` → 对应 `WorkLogs/`

## 产物目录

`build/`（`epochs/` 现行 5 套 `v11` 阶段封版含 `epoch3_final`、`export/` 单文件分享成品包、`gui/` 活 GUI 工作副本、`samples/` 最新 8 总成单模、`textures/` 船体 4K 与 `env/` 环境贴图、`autosave/` 轮转槽；历史文件均归入各目录 `_archive/`）、`renders/`（`final/` 顶层 18 份成品图与用户压缩包，迭代图在 `final/_archive/`，旧日志在 `_archive_logs/`）、`gate/`、`modules/`、`tools/`、`qa/`、`_probe/`
