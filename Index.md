# Space-Ship 星舰建模项目 · 总索引

> 项目位置：`X:\General-Project\Space-Ship`　时区：America/Los_Angeles
> 最后更新：2026-11-27 20:55

## 六类职责入口

| 职责 | 文件 | 用途 |
|---|---|---|
| 总索引 | `Index.md` | 本文件 |
| 项目说明 | `ProjectContext.md` | 目标、交付物、完成判定、业务约束 |
| 工作规则 | `AGENTS.md` | 环境、双通道、Blender 生命周期、留痕节奏、写作用域 |
| 项目状态 | `ProjectStatus.md` | **当前进度唯一权威快照** |
| 工作记录 | `WorkLogs/Index.md` | 阶段记录索引 |
| 交接 | `Handoffs/Index.md` | 接续快照索引（现行 `Handoff202611262331.md`） |

## 业务正文

| 内容 | 位置 | 说明 |
|---|---|---|
| 全部参考图（5 张） | `Design.jpg`（3/4 主参考）、`spaceship_3view.jpg`（三视正交坐标基准）、`spaceship_structural_diagram.jpg`（爆炸解剖图）、`spaceship_xray_3view.jpg`、`spaceship_xray_front_view.jpg` | 交叉实测与立体拆解唯一视觉源 |
| **三维结构独立评审与重构方案（现行）** | `WorkLogs/WorkLog202611271940三维结构深化评审与重构方案.md` | 校准下行两份分析的曲率结论（R=44/14/14.5 改折面）、Y≈-6.2 甲板台阶、四层构件清单与 R0–R7 分轮薄单（v2.1：已并入 3 路对抗复核与 D040 四项拍板）；核对图 `gate/crops/review_{corner_loss,plan_top,plan_side_front}.png`，脚本 `tools/review_corner_check.py`、`tools/review_plan_overlay.py` |
| 结构与曲率分析（已评审） | `WorkLogs/WorkLog202611271815全船三维结构层次与尺寸实测分析.md`、`WorkLogs/WorkLog202611271835硬表面与流线型曲率尺寸计算报告.md` | **协同方案评审入口**：含实测 JSON（`gate/structural_analysis_20261127.json`、`gate/curvature_cad_spec.json`）、脚本（`tools/analyze_ship_structure.py`、`tools/compute_curvature_spec.py`）与 5 张标注蓝图（`gate/crops/analysis_01..04_*.png`、`curvature_fit_report.png`）及高清局部放大图（`gate/crops/zoom_*.png`） |
| 核心 6 总成封版资产（里程碑 #1–#3） | `build/epochs/ship_core6_epoch1_clay_done.blend`、`ship_core6_epoch2_textured.blend`、`ship_core6_epoch2_damaged.blend`、`build/epochs/std_*_clay.blend` | 116 正式网格 / 252,228 tris / 0 非流形 / 0 退化；高清渲染在 `renders/assembly/ship_core6_epoch1_clay_done_*.png` 与 `renders/final/ship_core6_epoch2_*_*.png` |
| 规格数值源 | `spec.py` | **唯一权威数值**，所有脚本 import 它 |
| 现版本说明 | `docs/MID08_v13f.md`、`docs/MID08_m6_materials.md`、`docs/OVERNIGHT_PLAN_20261127.md` | 08 小样定版 + 现有 6 大核心总成通宵闭环清单 |
| 派活单 | `briefs/README.md` | 现行 / 历史 / 作废分类 |
| 模块与快照 | `modules/mod_B0_mid08.py`、`modules/mod_B1_{spd_keel,fwd_wedge,eng_housing}.py`、`modules/mod_B2_cockpit.py`、`modules/mod_B5_pod_duc.py`、`modules/mat_ship_core.py`、`modules/ship_kit.py`、`modules/versions/` | 全部 6 总成白模源码、公共硬表面原语库与全船材质/体积喷焰模块 |
| 运行与校验 | `tools/build_ship.py`、`tools/run_module.py`、`tools/run_ship_materials.py`、`tools/analyze_ship_structure.py`、`tools/compute_curvature_spec.py`、`tools/gui_open.py`、`tools/gui_restart.py` | 合龙镜像、单件审计、材质出图、结构曲率实测与 GUI 送显 |
| 构件树 | `docs/COMPONENT_TREE.md` | 10 总成 / 48 节点，带来源标注与定级 |
| 建模规范 | `docs/BUILD_CONVENTIONS.md` | 子代理必读 |
| 派活模板 | `docs/SUBAGENT_BRIEF.md` | 主代理派活用 |
| 功能清单 | `docs/FUNCTION_LIST.md` | 每个件的存在理由，举一反三用 |
| 版本快照 | `docs/VERSIONING.md` | 回退规则与已存快照 |
| 注意事项 | `docs/PLATE_LESSONS.md` | 老大逐条指出过的要求，开工前必读 |
| 决策记录 | `DECISIONS.md` | 为什么这么定 |
| 执行口径 v2 | `PROMPT_v2.md` | 流程、门禁、团队分工 |
| 需求原文 v1 | `PROMPT_DEEPSEEK_EXTREME.md` | 存档不改 |
| 三视图测量 | `ref/measured.json`、`ref/views/` | bbox 与逐列轮廓 |
| 测量脚本 | `tools/extract_contours_v2.py`（v1 已替代） | 可复现的轮廓提取 |
| 工具索引 | `tools/README.md` | 全部脚本分类：现行 / 探针 / 审查 workflow / dsh 补丁 / 历史 |
| 环境探测 | `_probe/` | G0 证据 |

## 阅读路线

- **开工**：`ProjectStatus.md` -> `docs/COMPONENT_TREE.md` -> `spec.py` -> `AGENTS.md`
- **恢复上下文**：`Index.md` -> `ProjectStatus.md` -> `Handoffs/Handoff202611262331.md` -> `docs/MID08_v13f.md`
- **查某个决定为什么这么定**：`DECISIONS.md` -> 对应 `WorkLogs/`

## 产物目录

`gate/`（识别 / 总成框 / 参考局部图）、`build/`（`samples/` 样件、`epochs/` 阶段快照、`gui/` 送显副本、`autosave/` 轮转槽）、`modules/`、`renders/`、`qa/`、`_probe/`（DeepSeek 临时探针与固定机位 side 图）
