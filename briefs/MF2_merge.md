# 派活单：MF2 · 材质与细节推理框架并入 skill

> 主控：Claude（2026-12-02）。执行：DeepSeek。
> 目标：把「大纲 30 的推理骨架 + MF1 的物理底稿 + 反重力 31 的实现配方」并成 skill 的正式材质层。按主控在 34 号文档里的裁定处理冲突。改动面大，**先读完第 1 节全部输入再动手**。

## 0. 范围与纪律

- **只读**：
  - 正式 skill：`X:\Document\deepseek-harness\skills\blender-reference-modeling\`
  - `docs/skill_distillation/work/30_detail_material_framework_outline.md`（骨架，老大已批）
  - `docs/skill_distillation/work/31_*.md`、`32_*.md`、`33_*.md`（反重力三份）
  - `docs/skill_distillation/work/34_antigravity_docs_review.md`（主控裁定，**有约束力**）
  - `docs/skill_distillation/staging11/` 全部。版本优先级：`rework2/` > `rework1/` > 根目录；同名文件取最新那份。
- **只写**：`docs/skill_distillation/staging12/`（新建）。
- **交付方式改了**（与 SK 系列不同）：
  - 先把正式 skill 整个复制到 `staging12/skill/`，在副本上改；不交 diff 片段。
  - 另交 `CHANGES.md`：逐文件写改了什么、为什么、对应本单哪一项。
  - 主控会对正式目录跑 `diff -r` 验收。
- `SKILL.md` 不归你改，要改的写进汇报的 `for_lead_SKILL_md`，体例同前。
- 新规则都要写适用范围，再给一个反例，不许写成绝对。
- 通用篇禁止出现项目专名。`case-*.md` 之外不许有：`MID_08`、`A1.A`、编号 `08`、`D0xx`、`46 m`、`Space-Ship`、`mat_ship_core`、土星、`Render Raw`、本机路径。「载具」「飞船」这类品类词可以当例子。
- Blender 用 `X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe`。bpy 命令把 `--python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True"` 放在 `--python` 之前；纯 Python 一律 `-B`。不碰 GUI Blender，不建 `.blend`，不下载贴图。
- 可以联网核查，但本单不要求新调研。查到改动数值的，进 `sources.md` 并写来源级别。

## 1. 先读，再交一份读后对表

读完第 0 节全部输入后，先在 `staging12/READ_MAP.md` 写一张表：

- 列：内容块 / 出处（文件:节）/ 去向（skill 哪个文件哪一节，或「进 case」「不收」）/ 理由。
- 覆盖面：31 的 §2–§9、§11、§12，32 的 §8 四条建议，33 的 §1.2、§3.1(1)、§5，MF1 的全部文件。
- 32 和 33 的多数内容 skill 已经有了（见 34 号 §0）。每条先在 skill 里 grep，已有的写「已有：文件:行」，不重复收。

这张表是验收依据：主控会拿它核「有没有漏、有没有重复收」。

## 2. 冲突裁定（照办，不重议）

34 号 §1 的 C1–C13 逐条照办。要点：

| 号 | 怎么落 |
|---|---|
| C1 / C2 | 通用层物理基线按 MF1 `pbr_table.md` 写：金属度取 0 或 1，中间值只用于过渡或亚像素混合，并写明这一点；金属的线性反照率按导体色板。「看起来很暗的金属」写成两层：电介质表层（漆、氧化膜、积垢）+ 磨损处露出的金属。31 §5.2 的数值整表移进 `case-spaceship.md`，表头标「AgX 下的外观校准值，不是物理基线」 |
| C3 | 橡胶 `Specular IOR Level 0.08` 只进 case，标「艺术压反光」 |
| C4 | `flow-fields.md` 和 `materials.md` 都写两条：① 贴在件上、随件动的，用物体空间；② 重力、来流这类方向在资产根的静止姿态下求，再固化到件的局部。各配一个反例：① 世界坐标贴花在枢轴旋转后滑动；② 局部 g 在旋转件上偏 90°，用 MF1 返工 1 的读数 |
| C5 | 31 配方 3、4 收进配方篇，但标适用范围：固定 `Mapping` 角 = 平板上走势场为常量的特例；噪波阈值只负责打散与留白，不负责选址。曲面、回转件、多朝向件指向 `flow-fields.md` |
| C6 | 「标定灰棚 + 实战主光」双环境验收收进 ⑨，**只在验收副本或临时场景里做**，不写进交付文件。色彩管理（AgX 等）进 ⓪ 问询，给推荐答案，不当静默默认 |
| C7 | 双侧文字仍以 `detail-maps.md` 现路线为默认；PORTFLIP 作为备选进 `case-spaceship.md`，`detail-maps.md` §3 加一句指针 |
| C8 | 不写死 `0.32..0.68`。写方法：按 `blender-api.md` #28 的 Fac 分布取 5%–95% 分位定映射区间；0..1 映射为反例 |
| C9 / C10 / C11 | Pointiness 阈值、通道中位数契约、三级细节的绝对尺寸都进 case。通用层只写方法，或改成相对量（按资产特征尺寸换算） |
| C12 | 反重力的 `[实做验证]` 进通用层时，只在飞船案例里成立的改标 `[已验证：仅飞船案例]`，跨两个以上案例成立的才标 `[已验证]`，纯物理原理标来源。**不许为了统一把标签删掉** |
| C13 | 见第 0 节禁词 |

## 3. 文档改动

### 3.1 `references/materials.md` 重写

- 主体：大纲 30 §1 的 ⓪–⑨ 总链。每步写清做什么、产出（对应第 5 节 gate 字段）、判据、常见错。
  - ⓪ 收 31 §2.1 六个问题的通用化版本，每题带推荐答案和理由；色彩管理一题按 C6 处理。
  - ① 收 31 §3.1（五属性读取）、§3.2（光照分离四招）、§3.3（AI 参考图五类坑）。
  - ⑦ 收 31 §5.3 七条路线的选型判据与禁区。
  - ⑧ 是物理参数表：引 MF1 `pbr_table.md`，按 C1/C2 写。表可以拆到附表文件，见 3.5。
  - ⑨ 收 31 §9.2 的五步排查树，以及 31 §9.1 中通用的那部分门禁。
- 现有配方（11 个建筑预设、3 个金属预设、第三方噪波节点）降为文末「预设配方（示例）」一节。**内容和状态标签原样保留**，只挪位置、改小标题。
- 机制卡片在这里放索引：卡名 → 文件 → 一句话。

### 3.2 新增 `references/semantics-details.md`

- 语义识别：大纲 30 §2 + 31 §4 的四维判据（位置 × 连接 × 朝向 × 截面）+ 置信度三档协议 + 核对图要求。
- 语义 → 细节表：取 MF1 `rework1/semantics_details.md`，并入 31 §4 表中没有的行，去掉项目专名。
- 随机化表：取 MF1 `randomization.md`，并入 31 §7.1 的结构「可变 / 不许变 / 幅度 / 相关来源」。31 的具体幅度进 case，通用表写幅度怎么定（依据 + 单位）。
- 31 §7.2 的可复现规则（`Object Info.Random` 派生、显式种子）收进来。

### 3.3 新增 `references/flow-fields.md`

- 以 MF1 `rework2/flow_fields.md` 为准，整理成 skill 体例：§0 统一管线（含「坐标空间」一步与反例）、七行走势场、退化处置、点域端棱问题。
- 第 4 节代码出口指向 `scripts/flowfield.py`。

### 3.4 新增 `references/material-recipes.md`（实现层配方）

- 收 31 §6.1（五步因果构思、形态包络、油与烟的宽度和浓度律、五通道联动）、§6.2 配方 1–7、§6.3 第 2 点（45° 切角 SDF 与三通道数据图）。
- **先查 `detail-maps.md`、`detail_tex.py` 已有什么**，已有的只写指针。
- 每个配方开头写：适用范围、走势来源（指向 `flow-fields.md` 的哪一行）、反例。
- 31 配方 6 第 1 点（热回火色带）收进来，要和 MF1 热变色卡对上：色序、来源。第 2–4 点（喷焰、体积光束、天体混合着色）属于 E2，**进 `lighting-env.md` 或 case，不进本篇**。
- 数值一律标单位和尺度前提，例如「Bump Distance 按米制，适用于 1 BU = 1 m」。

### 3.5 机制卡片入库

- MF1 的 15 张卡复制进 `references/mechanisms/`，用最新版本。
- 文件名改成英文 slug，例如 `rust-uniform.md`、`oil-stain.md`。对照表写进 `materials.md` 的卡片索引。
- 卡片里 31 能补的（形态包络、五通道、常见错），按卡就近补，标来源 `31 §x`。
- 卡片格式统一照大纲 30 §3 的十个字段。缺的字段写 `n/a` 加原因，不许留空。
- PBR 表放 `references/mechanisms/_pbr_table.md`，或并进 `materials.md` ⑧，二选一并说明理由。
- `sources.md` 一并入库，放 `references/mechanisms/_sources.md`。

### 3.6 其它文件的小改

- `levels.md` §1 八问第 ①：加「语义候选 + 置信度 + 核对图」，指向 `semantics-details.md`。§1c 字段表不改，语义证据放第 5 节的新闸门。
- `research.md`：加一节「决策前扩选项」（大纲 30 §5）：在 ②③④⑧ 定方案前先搜，列 2–3 个候选再选；收 31 §8 的可信度判据。
- `lighting-env.md`：
  - 加 33 §3.1(1) `LightPath.Is Camera Ray` 解耦背景与照明；
  - 加 33 §1.2 第 2 点：实体灯光不受 Mirror 修改器影响，须成对生成；
  - 把 33 §5 诊断表里 skill 没有的行并进现有诊断表，去专名。
- `detail-maps.md` §3：按 C7 加指针。
- `case-spaceship.md`：接收所有「进 case」的内容。**按主题归节，不整段堆在文末**。
- `code-index.md`：新脚本登记；「怎么跑自检」表同步；`layered_material.py` 那行按第 4 节改。
- `SKILL.md` §5、检查点 A / C 的措辞建议，写进 `for_lead_SKILL_md`。

## 4. 代码改动

### 4.1 `layered_material.py`：阳极氧化预设

`metal_anodized` 现在金属度 0.80–1.00，与 C1 冲突。氧化膜是电介质，反射来自膜下的铝。

- 改成「铝底 metallic 1 + 电介质涂层」。用 Principled 的 Coat：Coat Tint 做染色，Coat IOR 按氧化铝取值并写来源。具体接法你定，理由写进 docstring。
- 同步改 `METAL_DECL`、`METAL_SPEC`、`materials.md` 表。`--selftest` 的区间断言要能覆盖 coat 参数，至少断言 Coat Weight > 0、金属度恒 1。
- **其它 13 个预设节点图必须不变**：改前改后各导出一次（节点类型、名字、输入默认值、连线），逐项对比，交对比结果。

### 4.2 新增 `scripts/flowfield.py`（bpy）

- 把 MF1 `rework2/probes/` 的 GN 组构建提成可复用函数：
  - 下坡切向；
  - 运动方向，即 `v = a × (P − c)` 投影到切平面；
  - 来流点积。
- 世界方向经 `Self Object` → `Object Info.Transform` → 求逆、转置换算到局部，父级链算进去。存成指定域的属性，默认面域。
- 退化处置照 `flow-fields.md`：写 `*_valid` 属性，不给假方向。
- `-- --selftest` 至少包含：
  - 三物体空间测试：不转；绕 X 转 90°；父级绕 Y 30° 加自身绕 Z 45°。面域、点域都测，max_err < 1e-4；
  - 门板加销的运动测试；
  - 一个反例：故意用局部常量 g，断言误差显著大于阈值，证明测试能抓到错。
- 加一个可视化辅助：把方向属性显示成颜色，供检查点 C「走势场单独显示」用。只建节点，不渲染。

### 4.3 `gate.py`：新增 `material` 步

- `init` 生成 `gate/material.json` 模板，结构如下：
  - `qa`：列表，每项 `{q, recommended, reason, answer}`；
  - `slots`：每个材质槽一份 material_plan，字段对应 ①–⑨；
  - `details`：每个出细节的节点一份 detail_plan。
  
  字段名你定，写进 `materials.md`。
- `check_material` 判 fail 的条件（每条都要有反例覆盖）：
  - `qa` 中有题的 `recommended` 为空；
  - 任一必需字段为空，或仍是模板原文；
  - 痕迹条目缺 `source`（`ref` / `mechanism` / `invented` 三选一）。`mechanism` 的要引用存在的卡片文件；`ref` 的要给参考图坐标或证据图路径；
  - 参数缺来源，且没标 `estimate`；
  - 语义置信度为中或低，却没有存在的核对图路径；
  - 随机化条目的 `bound_to` 不在 `{cause_field, part_hash}`；
  - 金属度既不是 0 也不是 1，且没写 `blend_reason`；
  - 金属度为 1、线性反照率最大通道 < 0.40，且没写 `override_reason`。阈值依据引 `pbr_table`，写进代码注释；
  - 电介质线性反照率在 [0.01, 0.95] 之外，且没写 `override_reason`。
- `run` / `all` 接上新步。`--selftest` 补 1 个正例、至少 8 个反例，交原始输出。
- 兼容性：老项目没有 `material.json` 时，`all` 怎么处理（跳过并提示，还是 fail）你定，写明理由。主控倾向：**有材质槽却没 `material.json` 就 fail**。

## 5. 自检与终检（交原始输出，不交转述）

在 `staging12/skill/` 上跑：

1. `code-index.md` 「怎么跑自检」表里的**全部**命令，含新增的。汇总表列：脚本 / 命令 / 退出码 / 关键读数。
2. `python -B scripts/cold_check.py scripts`。
3. 指针检查：所有 `.md` 里形如 `xxx.md`、`xxx.md §n`、`scripts/xxx.py` 的引用都能解析到文件和小节。脚本你写，放 `probes/`。
4. 禁词 grep：对 `case-*.md` 之外的文件跑 `MID_08|A1\.A|D0[0-9][0-9]|46 m|Space-Ship|mat_ship_core|土星|Render Raw|本项目|X:\\|C:\\`。逐条列出剩余项及理由。
5. `__pycache__`：正式目录与 staging 里都为 0。

## 6. 篇幅上限与不许牺牲的东西

| 文件 | 上限 |
|---|---|
| `materials.md` | ≤ 260 行，不含文末预设示例节 |
| `semantics-details.md` | ≤ 220 行 |
| `flow-fields.md` | ≤ 200 行 |
| `material-recipes.md` | ≤ 280 行 |
| 每张卡 | ≤ 50 行 |

**不许为了凑上限牺牲**：
- 来源与来源级别；
- 实测 / 推断 / 待核标签；
- 适用范围与反例；
- 数值的单位与尺度前提；
- 走势场的坐标空间规则；
- C1–C13 的裁定内容。

超了就移进 case 或附表，删掉的东西逐条列进 `TRIMMED.md`。

## 7. 交付

`staging12/` 下交：
- `skill/`：改后的完整副本；
- `READ_MAP.md`、`CHANGES.md`、`TRIMMED.md`；
- `probes/`；
- `_out/`：第 4、5 节所有原始输出。

汇报（JSON 摘要 + 正文）：

```json
{"brief":"MF2",
 "read_map_rows":N,"already_in_skill":N,"to_case":N,"dropped":N,
 "files":{"new":["..."],"rewritten":["..."],"edited":["..."]},
 "cards":{"count":15,"renamed":{"中文名":"slug"},"fields_na":N},
 "rulings":{"C1":"done",...,"C13":"done"},
 "anodized":{"coat_weight_gt0":true,"metallic":1.0,"other_presets_identical":13},
 "flowfield":{"identity_max_err":0.0,"rotx90_max_err":0.0,"parented_max_err":0.0,"domains":["FACE","POINT"],"door_vs_truth":0.0,"negative_caught":true},
 "gate_material":{"positive":"pass","negatives":N,"legacy_policy":"..."},
 "selftests":{"run":N,"failed":0},"cold_check":"pass","broken_pointers":0,
 "banned_words_left":["..."],"pycache":0,
 "line_counts":{"materials.md":N,"semantics-details.md":N,"flow-fields.md":N,"material-recipes.md":N,"max_card":N},
 "for_lead_SKILL_md":[{"anchor":"...","suggest":"..."}]}
```

正文写：
- 自己拿不准、需要主控拍板的点；
- 和 34 号裁定冲突的地方。只能写理由，不许自行改裁定。

交付后停下，等主控验收。
