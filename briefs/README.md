# 派活单目录

> 更新：2026-11-28 09:35。模板与写法见 `Handoffs/Handoff202611280935.md` 与 `docs/SUBAGENT_BRIEF.md`。文件一律保留，不删；下表标明用途。

## `v11` 4K 硬表面贴图任务单（已归档于 `archive_v11_tex/`，原 `build/briefs/` 合并迁入）
| 文件 | 说明 |
|---|---|
| `archive_v11_tex/tex_top_fwd_v2.md` | 前顶甲板 v2（零 `X=0` 切线、45° 折线、单侧 `HHL-08`/`SEC-08` Logo） |
| `archive_v11_tex/tex_top_spd_v2.md` | 中轴背脊 v2（消灭 Z4 方格、按白线重做 `04` 导引、单侧 `CORE-04` 徽标） |
| `archive_v11_tex/tex_side_fwd_pod.md` | 前翼肩 4 斜百叶 + 前橙舱 `POD_a1a` 侧视 45° 硬折线 |
| `archive_v11_tex/tex_side_cargo.md` | 5 个烤漆钢集装箱 4K SDF 冲压肋、角件、双锁杆凹槽与丝印 |
| `archive_v11_tex/tex_side_eng.md` | 尾上引擎贯通 45° 折线 + 尾暗舱上下折线 + 单侧右舷 `V-08 // DRIVE` 徽标 |
| `archive_v11_tex/tex_top_fwd.md`、`tex_top_spd.md` | 首轮试点任务单（已被 v2 取代，留档对照） |

## 收官修复（2026-11-30，Claude 写，派 Codex 中的 DeepSeek，按序执行）
| 文件 | 说明 |
|---|---|
| `F1_repro_fixes.md` | 审计 H1 MID08 材质崩溃 / H2 归档断路径 27 处（`tools/asset_paths.py`）/ H3 封版写入护栏 / tools README 纠错补登 / BSDF 按类型查找 |
| `F2_port_text_flip.md` | D052 左舷文字翻正：「08」几何旋转拷贝 + 8 张贴花字框原地翻转、着色器按法线朝向切换；终版只在副本上增量打补丁。**F1 验收后才开始** |
| `S1_skill_retrospective.md` | skill 整合：按 `docs/skill_distillation/00_FRAMEWORK_v1.md` 复盘取证（时间线 / 返工台账 / 教训映射 / API 复测），停下待主控审，再起草 staging 增量稿；不碰正式 skill。与 F1/F2 写作用域不相交，可并行 |

## 现行 / 范例（`08` 标杆与建模模板）
| 文件 | 说明 |
|---|---|
| `B0_mid08_v13f.md` | v13f（白模封版）：颈部 clip_path_z 修复 |
| `B0_mid08_v13e.md` | 颈部横块数据来源（D024）、08 切角斜杠、百叶 |
| `B0_mid08_v13c.md`、`B0_mid08_v13d.md` | 范例：根因表 + 精确参数 + 冻结 + 校验；派前审核后版本 |
| `B0_mid08_v12_code.md` | **代码架构模板**（D020），铺开全船照抄 |
| `B0_mid08_v13.md` | 细节层数据表结构（D021） |

## 历史（理解来龙去脉用）
- **白模线**：`B0_mid08_sample.md`（小样最初需求）、`B0_mid08_rework2/3/3b.md`、`B0_mid08_v9*.md`、`B0_mid08_v10*.md`、`B0_mid08_v11.md`、`B0_mid08_v12_steer1/2.md`（并入 v12）、`B1_blockout.md`、`B1_ident.md`（全船白模 / 识别，铺开时还要用）
- **材质线**：`B0_mid08_m1.md`（首轮纯程序化基线）、`B0_mid08_m2.md`（Noise 动态范围拉伸与 Brick 实验，后者已弃用；m3–m6 标杆由主控直写定型，见 `docs/MID08_m6_materials.md`）

## 作废（未发或被取代，勿再派）
`B0_mid08_v12b.md`（老大要求其他不变，作废）、`B0_mid08_v13b.md`（被 v13c 取代）、`B0_mid08_rework1.md`、`rework3c–3f.md`（被后续版本取代）
