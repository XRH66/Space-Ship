# MF2 改动清单（staging12/skill 对比正式版）

> 2026-12-02，Claude 执行。对比基准：`X:\Document\deepseek-harness\skills\blender-reference-modeling`（安装前未改）。
> 「单」指 `briefs/MF2_merge.md`；「C#」指 `work/34_antigravity_docs_review.md` §1 的裁定。

## 新增

| 文件 | 内容 | 对应 |
|---|---|---|
| `scripts/flowfield.py` | 走势场：`rest_matrix`、`bake_slope / motion / slide / facing / top / heat`、`build_slope_group(rest_matrix=…)`、`build_display_material`、`read_attr`、`selftest` | 单 §3；C4 |
| `references/flow-fields.md`（124 行） | 管线、坐标空间两条规则（A 物体空间采样，B 世界算局部存）、固化与实时、七种场、镜像、退化与端棱、检查法。读数全部来自 `flowfield.py` 自检 | 单 §3；C4、C5 |
| `references/semantics-details.md`（134 行） | 认部位四维判据 + 四步 + 置信三档；14 部位表；规制数值；随机化表与落地规则；细节规划去向 | 单 §2；C11、C12 |
| `references/material-recipes.md`（163 行） | 痕迹构思五步、形态包络、五通道联动、七个节点配方、解析剖面、噪波映射按分位、七条路线选型 | 单 §2；C5、C8、C9 |
| `references/mechanisms/`（15 张卡 + `_pbr_table.md` + `_sources.md`） | MF1 成因卡片，英文 slug；每张十字段 | 单 §2 |

## 重写

| 文件 | 改了什么 | 对应 |
|---|---|---|
| `references/materials.md` | 改为「推理链在前，配方在后」：§1 ⓪–⑨ 表与各步展开（问询六题带推荐、读图五属性、光照分离、AI 参考五坑、物理边界、双光照验证、五步排查树）；§2 坐标空间加静止姿态场；§3 叠层顺序、尺度带、卡片索引；§4 `material.json` 字段表与兼容策略；§5 原预设段原样保留为「预设配方（示例）」，阳极氧化一行改成铝底 + Coat。预设段前 245 行（上限 260） | 单 §1、§2；C1、C2、C4、C6 |

## 修改

| 文件 | 改了什么 | 对应 |
|---|---|---|
| `scripts/layered_material.py` | `metal_anodized`：底改铝、金属度恒 1；氧化膜走 Coat（Weight 随棱磨降到 0、Tint 逐件膜色 × 孔隙、IOR 1.65 [推断/待核]、Roughness 0.18–0.40）。`METAL_DECL / METAL_SPEC` 同步；自检加 Coat 区间断言。其余 13 个预设节点图逐节点比对完全相同（`_out/graph_compare.json`）。头部文档补一段 Coat 说明 | C1；单 §4 |
| `scripts/gate.py` | 新增 `material` 步：`TEMPLATES["material.json"]`、`check_material()`、常量表；卡片在 skill 与项目两处 `mechanisms/` 找；缺文件判不过并提示 `skipped` 写法；`STEPS` 加入 `material`；自检加 1 正例 + 20 反例 + skipped / override 放行 | 单 §5 |
| `SKILL.md` | 流程表第 5 行改成推理链并挂 `gate.py material`；§1 第 7 条加语义候选与核对图；§5 开头加「先想后做」一段、可动件补静止姿态场、旧化补走势场、新增物理边界一条、检查点 C 补闸门 / 场显示图 / 镜像两侧 / 验收副本；文档索引补四个新文件 | 单 `for_lead_SKILL_md`，主控直改 |
| `references/levels.md` | 八问表后加一句：① 的材质层展开见 `semantics-details.md` §1 | 单 §6 |
| `references/research.md` | 新增 §5「决策前扩选项」：②③④⑧ 先搜再定，列 2–3 个候选；可信度四级 | 单 §6；31 §8 |
| `references/lighting-env.md` | §1 加「实光不吃 Mirror，须成对生成」「灯片关相机可见」；§3 加 `Is Camera Ray` 解耦；§4 表「发灰」补根因，新增四行（压扁、插件、视口卡、聚光无方向） | 单 §6；33 §1.2、§3.1、§5 |
| `references/detail-maps.md` | §3 加 PORTFLIP 备选一条，指向 case | C7 |
| `references/animated-assets.md` | §3 加「Mirror 能表达哪些动作」：`M R M`，非对称独立运动要拆左右件 | 32 §8 第 4 条 |
| `references/case-spaceship.md` | 新增 §11d：AgX 外观校准表（每行加「通用层怎么写」）、Pointiness、通道契约、噪波区间、绝对分档、固定角划痕、随机幅度、PORTFLIP | C1–C3、C5、C7–C11 |
| `references/code-index.md` | 登记 `flowfield.py`（bpy 自检行 + 方法层表）；`gate.py` 行加 `material`；`layered_material.py` 行写明 Coat | 单 §6 |
| `scripts/examples/project_skeleton/README.md` | `gate/` 注释加 `material` | 随 gate 改动 |

## 卡片的两处物理修正（MF1 原稿有误）

- `heat-tint.md`：原稿空间顺序和色序矛盾。改为：离热源越近（越热）越靠后的色，即靠热源内侧是紫蓝，外侧是浅黄 / 草黄；金属度保持 1，厚膜用 Coat 表达。
- `burnish.md`：原稿写「金属度同源下降」，磨亮是露出更多金属，方向写反了。改为粗糙度大降、露金属。

## 放宽

- 卡片上限单写 ≤ 50 行。`dust.md` 54 行、`soot.md` 52 行：多出来的是迎流 / 背流分粒径和来源行，按「不许为凑上限牺牲」保留。实际上限 ≤ 55。

## 闸门兼容策略

- 有材质槽就要有 `gate/material.json`，否则 `gate.py material`（以及 `all`）判不过。这是有意的。
- 只做白模 / 剪影：写 `{"skipped": "用户原话 / 理由"}` 放行。
- 越出物理范围（例如风格化暗钢）：写 `override_reason` 放行。

## 已知、未改

- 指针检查有 20 处「找不到」，全部是正式版原有的：19 处是 case 篇引用的项目侧脚本，1 处是 `case-spaceship.md` 对照表写 `SKILL.md` §4（SKILL 只有 4a / 4b / 4c）。新增的 175 处引用 0 问题。
