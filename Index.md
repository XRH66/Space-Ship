# Space-Ship 星舰建模项目 · 总索引

> 项目位置：`X:\General-Project\Space-Ship`　时区：America/Los_Angeles
> 最后更新：2026-11-28 09:35

## 六类职责入口

| 职责 | 文件 | 用途 |
|---|---|---|
| 总索引 | `Index.md` | 本文件 |
| 项目说明 | `ProjectContext.md` | 目标、交付物、完成判定、业务约束 |
| 工作规则 | `AGENTS.md` | 环境、双通道、Blender 生命周期、留痕节奏、写作用域 |
| 项目状态 | `ProjectStatus.md` | **当前进度唯一权威快照** |
| 工作记录 | `WorkLogs/Index.md` | 阶段记录索引（最新 `WorkLog202611280935_v11装配材质与4K硬表面全船收官.md`） |
| 交接 | `Handoffs/Index.md` | 接续快照索引（现行 `Handoff202611280935.md`） |

## 业务正文

| 内容 | 位置 | 说明 |
|---|---|---|
| 全部参考图（5 张） | `Design.jpg`（3/4 主参考）、`spaceship_3view.jpg`（三视正交坐标基准）、`spaceship_structural_diagram.jpg`（爆炸解剖图）、`spaceship_xray_3view.jpg`、`spaceship_xray_front_view.jpg` | 交叉实测与立体拆解唯一视觉源 |
| **`v11` 全船封版资产与 20s 动画快照（现行）** | `build/epochs/ship_v11_epoch1_clay_done.blend`、`ship_v11_epoch2_textured.blend`、`ship_v11_epoch2_damaged.blend`、`ship_v11_anim20s.blend` | 8 大总成 / 141 正式镜像网格 / 292,380 tris / 0 非流形 / 0 退化；15 `PIVOT_*` 动画装配 + 5 级深灰 + 5 大区 4K SDF 细节 + 4 处单侧 Logo + 烤漆钢集装箱；成品图在 `renders/final/ship_v11_*.png`（旧版 `core6`/`v10` 均归入各目录 `_archive/`） |
| **本轮收官总结与协作复盘（现行）** | `WorkLogs/WorkLog202611280935_v11装配材质与4K硬表面全船收官.md` | `v10→v11` 扩模、装配、材质、4K 贴图、踩坑沉淀与全仓归档统计 |
| 三维结构深化方案（已落地） | `WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md`、`WorkLogs/WorkLog202611272306三维结构深化v10全船封版.md` | D040 折面法则、四层结构清单与 R0–R7 封版记录 |
| 规格数值源 | `spec.py` | **唯一权威数值**，所有脚本 import 它 |
| 8 大总成与材质模块 | `modules/mod_B0_mid08.py`、`mod_B1_{spd_keel,fwd_wedge,eng_housing}.py`、`mod_B2_cockpit.py`、`mod_B3_trs_mid.py`、`mod_B5_pod_duc.py`、`mod_B6_ldg_fwd.py`、`mat_ship_core.py`、`ship_kit.py`、`modules/versions/` | 全船 8 总成几何源码、公共硬表面原语库与全船材质/4K 细节/体积喷焰模块 |
| 装配、出图与 4K 贴图工具 | `tools/build_ship.py`、`tools/rig_ship.py`、`tools/run_ship_materials.py`、`tools/export_detail_anchors.py`、`tools/gen_tex_{top_fwd,top_spd,side_fwd_pod,side_cargo,side_eng}.py`、`tools/run_module.py`、`tools/gui_open.py`、`tools/gui_restart.py` | 合龙镜像、15 枢轴装配、5 区域 4K SDF 贴图生成与 GUI 通道（详见 `tools/README.md`） |
| 4K 贴图与投影锚点清单 | `build/textures/README.md`、`build/textures/ship_detail_anchors.json` | 5 大区 + `MID_08` 贴图通道规范、投影盒与对齐预览底图 |
| 派活单索引 | `briefs/README.md` | 现行 / 历史 / `archive_v11_tex/`（4K 贴图任务单） / 作废分类 |
| 构件树与规范 | `docs/COMPONENT_TREE.md`、`docs/BUILD_CONVENTIONS.md`、`docs/SUBAGENT_BRIEF.md`、`docs/FUNCTION_LIST.md`、`docs/PLATE_LESSONS.md` | 构件定级、建模规范与历史经验 |
| 版本快照与归档地图 | `docs/VERSIONING.md` | `v11` 封版、20s 动画快照及各 `_archive/` 回退路径 |
| 决策记录 | `DECISIONS.md` | D001–D046（含 45° 反网格、单侧 Logo、DeepSeek 通道审计与 GUI 动画保护红线） |
| 执行口径与需求原文 | `PROMPT_v2.md`、`PROMPT_DEEPSEEK_EXTREME.md` | 流程门禁与原始需求存档 |
| 三视图测量与环境探测 | `ref/measured.json`、`ref/views/`、`tools/extract_contours_v2.py`、`_probe/` | 实测轮廓与 G0 证据 |

## 阅读路线

- **快速恢复上下文**：`Index.md` → `ProjectStatus.md` → `Handoffs/Handoff202611280935.md`
- **继续材质/动画迭代**：`Handoffs/Handoff202611280935.md` → `DECISIONS.md`（D042–D046）→ `build/textures/README.md`
- **查某个决定为什么这么定**：`DECISIONS.md` → 对应 `WorkLogs/`

## 产物目录

`build/`（`epochs/` 现行 `v11` 封版与 20s 动画快照、`gui/` 活 GUI 工作副本、`samples/` 最新 8 总成单模、`textures/` 4K 贴图与锚点、`autosave/` 轮转槽；历史版本均已收纳入各目录 `_archive/`）、`renders/`（`final/` 现行 `v11` 成品图，旧图在 `_archive/`）、`gate/`、`modules/`、`tools/`、`qa/`、`_probe/`
