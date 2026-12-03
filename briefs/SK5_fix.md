# 派活单：SK5-fix · 第五次冷读问题修复

> 主控：Claude（2026-12-02）。执行：DeepSeek（沿用本会话，体例同 SK4-fix）。
> 冷读报告和主控核对表存档在 `docs/skill_distillation/work/24_SK5_cold_read.md`，先通读，尤其是文末的「主控核对」表。行号以正式目录当前版本为准，**修改一律按锚点原文定位**。
> 正式 skill 只读：`X:\Document\deepseek-harness\skills\blender-reference-modeling\`。只写 `docs/skill_distillation/staging10/`（新建）。`SKILL.md` 不归你改，要改的写进 `for_lead_SKILL_md`。
> 新规则都要写适用范围，再给一个反例；不许写成绝对。
> Blender：`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe`。bpy 命令一律把 `--python-exit-code 1 --python-expr "import sys; sys.dont_write_bytecode=True"` 放在 `--python` 之前；纯 Python 一律 `-B`。交付前确认正式目录与 staging 里都没有 `__pycache__`。

## 1. 锚点声明：补字段、补闸门（报告 B2 / C1 / L3，高）

主控已核实：`SKILL.md` §1「过关」把「锚点声明」列为 `gate/ident.json` 的过闸条件。但 `levels.md` §1c 的字段表里没有它，`gate.py` 的模板和 `check_ident` 也没有。另外两处各写了一套字段，对不上：
- `fitting.md` §0b：`(量, 值, 测量方法, 换算基准)` 四项；
- 骨架 `spec.ANCHORS`：`what / how / value / error_budget / px_per_mm` 五项。

修法：
- 在 `ident.json` 顶层加 `anchor` 字段（全资产一个主锚，对应 `fitting.md` §0b「只允许一个主锚」）：
  - 键名定为 `what`（量）、`value`（值）、`unit`、`how`（测量方法）、`basis`（换算基准，例如像素↔mm 的比和它的来源）、`error_budget`；
  - 可选 `checks`：校核用的其它已知量列表，每项 `{what, value, source}`。它们只校核主锚，不参与定尺寸。
- `gate.py`：
  - `init` 生成的模板里加 `anchor`（占位文字照现有模板的写法）；
  - `check_ident` 校验以下几点：`anchor` 存在；`what` / `how` / `basis` 非空，且不是模板原文；`value` 是正数；`error_budget` 是非负数；`unit` 非空；
  - `--selftest` 补 1 个正例和至少 4 个反例：缺 `anchor`、留模板原文、`value` 不是数、`error_budget` 为负。
- `levels.md` §1c 顶层字段表加一行。`fitting.md` §0b 写明这四项对应 `anchor` 的哪几个键。
- 骨架 `spec.py`：`ANCHORS` 的键名改成和 `anchor` 一致，`build.py` 里的必需字段检查同步改。
  - 报告 L3：`spec.REFS` 是 dict 列表，而 `gate.py:156` 的 `refs` 只收字符串。请在 `spec.py` 加一个小函数，把 `REFS`、`ANCHORS` 转成 `ident.json` 的 `refs` / `views` / `anchor` 三项可以直接用的形状。注释写明，不要让读者以为能原样照抄。
- **兼容性要写明**：没有 `anchor` 的旧 `ident.json` 从此会过不了闸，这是有意的。在 `levels.md` 写一句：老项目怎么补。
- **探针**：拿 `gate.py init` 生成的 `gate/`，按骨架 spec 转出来的 `anchor` 填好，跑 `gate.py ident` 判 pass；再删掉 `anchor` 跑一次，判 fail，并交错误文字。

## 2. 骨架接上材质（报告 B3，中）

`build.py` 现在只 `materials.new("M_"+slot)` 建空材质，`spec.MATERIALS` 里写的预设名从没用上。

修法：
- 改成 `layered_material.build(spec.MATERIALS[slot], "M_" + slot)`。参数覆盖怎么传，照 `layered_material.build` 的真实签名。
- 预设名写错时，构建要以非 0 退出，并打印是哪个槽、哪个名字。

实测，交读数：
- **正例**：冷启动构建退出码 0，`BUILD_OK ... rig=pass`；每个 `M_*` 材质的节点数（应明显大于 2）；`pivot_report` 没有把任何材质列进 `world`。
- **反例**：把一个槽改成不存在的预设名，构建以非 0 退出。
- skill 目录新增文件 0。

## 3. 四个建筑预设的逐件色差（报告 C3，中）

主控已核实：`layered_material.py` 的 `lacquer`、`plaster`、`stone`、`ground` 四个预设都是 `coord(inst=False)`，也都不调 `inst_tint`。这和 `materials.md`「通用叠层顺序」第 1 条（底色 + 逐件色差）冲突。一排实例复用朱漆时，会全部同色、同纹理。

修法：
- 四个预设各加一个可选参数，例如 `inst_var`（命名跟现有预设一致）。
  - **默认 0 时，节点图必须和现在完全一样**：这四个预设是古建项目调过色的 [已验证] 版本，不能动默认外观；
  - 大于 0 时走 `coord(inst=True)` 加 `inst_tint`。
- **实测**：
  - 默认参数下，改前、改后各导出一次节点图（节点类型、名字、输入默认值、连线），逐项对比，证明相同；
  - `inst_var > 0` 时，图里出现 Object Info 的 Random 链路；
  - `--selftest` 仍然全过。
- `materials.md` 第 1 条加一句：哪些预设默认不开逐件色差、为什么，以及怎么打开。适用范围和反例照常写。

## 4. `audit_instances` 的设计接触白名单（迁移缺口 G6，主控升级为矛盾，中）

`SKILL.md` §6 第 2 条要求白名单写清「谁嵌谁、多少、为什么」。但 `audit_instances.py` 没有任何白名单参数，docstring 只说「设计上搭接的件别放进来」。斗拱、履带板和销轴这类件本来就是设计接触，现在没法审。

修法：
- 加 `--allow A,B`，可以重复给。
  - 实例模式下，A / B 是**实例源对象名**；对象模式下是对象名。`A,A` 表示同源实例之间的接触。
  - 先读懂脚本现在怎么给实例对打标签，再决定按什么匹配，并在 docstring 写清楚。
- 命中白名单的对进 `allowed_contacts`，带计数，**不计入判定**；其余照旧进违规列表。命名对齐 `rigcheck.sweep_interference` 的 `allowed_contacts`。
- 穿透深度不在本脚本里测：白名单只做分流。深度登记仍然按 `geometry-math.md` §6b 写在 spec 里。docstring 写明这一点。
- `--allow` 的值缺了或格式不对，以退出码 2 报错，保持 SK4-fix 的参数加固。
- **探针**，在 Blender 无头里：
  - 造一个最小场景，两组实例，一组是设计接触，一组是真穿插；
  - 不带 `--allow`：两组都报；
  - 带上 `--allow`：设计接触那组进 `allowed_contacts`，真穿插那组仍然报，verdict 为 fail；
  - 再造一个只有设计接触的场景，带 `--allow`，verdict 为 pass；
  - `--allow` 缺值：退出码 2。
- `code-index.md` 的用法行同步更新。`SKILL.md` §6 的措辞建议写进 `for_lead_SKILL_md`。

## 5. 小项（代码）

- **R1**：`layered_material.py` 文件头写「见 METAL_SPEC 的 source」，实际来源在 `METAL_SOURCE`。改指针。
- **R2**：`METAL_SPEC["metal_bare"]["metallic"]` 是 `(0.95, 1.00)`，`METAL_DECL` 和实际节点都是 1.0。改成一致，并在 selftest 里加一条：`METAL_SPEC` 和 `METAL_DECL` 的 metallic / roughness 逐项相等，免得以后又漂。
- **C2**：主控实测 `python -B scripts/verify_packed.py --selftest` 纯 Python 就是 7/7（`import bpy` 是在函数里延迟导入的）。在 `code-index.md`「怎么跑自检」表里把它挪到对的那一行；两种通道都能跑的话就写明。

## 6. 小项（文字）

- **B1**：`toolchain.md`「改了模块要冷启动」那句里的命令，补全成和骨架 README 一致的完整命令（含 `-- --skill-scripts <路径>`，或注明改用环境变量 `SKILL_SCRIPTS`），并指向 README。`SKILL.md` §6 第 3 条同样的问题写进 `for_lead_SKILL_md`。
- **L1**：`animated-assets.md`「一路到根都没有枢轴时，世界空间与物体空间等价」说得太满。两者都不随动画漂移，但纹理落位差一个对象变换。改准。
- **L2**：`code-index.md` 闭合链读数那句写着「一次性验收探针，不随 skill 发布」，读数却就在发布文件里。改成「验收探针本身不随 skill 发布；下面是它的读数」之类不自相矛盾的说法。
- **L4**：`detail-maps.md` 写明纯文字、纯颜色标识（例如只在一面的匾额字、型号字）只走 A → B' → E，C / D 写 n/a。`SKILL.md` 流程表里 5b 那一格的措辞建议写进 `for_lead_SKILL_md`。
- **G2**：`code-index.md` 的 roofkit 行补上范围：只做矩形平面的 90° 转角（其它角度直接报错），不含歇山山花、博风、正脊收头。

## 7. 残留：案例读数清出通用篇（报告 §6，加主控复扫）

执行方报了 4 处，主控复扫出更多，清单如下（行号仅供参考，按原文定位）：
- `math-form.md`：:31 和 :33 的「本项目已用」「本项目用处」；:61「本项目先手工粗量」；:62、:69、:91、:165、:217 的 ref02 读数；:82「本项目 76 mm / 235 mm」；:176「本项目的刀锋段」；:202「本项目未用到」；:63「误差差 4 倍」。
- `pitfalls.md`：:39、:42、:44、:45、:50 的 ref02 读数。
- `animation-delivery.md:5`「本项目只做到单帧 4K」。
- `gn-patterns.md`：:57「8 s 涨到 15–21 s」；:58「5 万 / 约 38 万」。
- `code-index.md`：:88「133 片实例 0 对」「与原版逐字节相同」；:118「本项目 spec」。:118 指的是读者自己的项目，不是残留，但措辞容易被误读，改成「你项目的 spec」。

做法同 SK4-fix 第 5 项：
- 读数移进对应的 case，案例篇已有的就只删通用篇这边；
- 通用篇只留规则，加一句「读数见 `case-xxx.md`」；
- 「本项目」一律改成具体指向，例如「古建案例（`case-xiuxian.md`）」；
- 表格列名「本项目用处」改成「案例用处」之类的说法；
- 状态标记（[实测] / [已验证] / [自检]）保留，不许为了清残留把可信度标记一起删掉。

**终检**：对 `references/` 下 `case-*.md` 之外的文件和 `SKILL.md` 跑 `本项目|ref0[0-9]|stage2`。剩下的只能是脚本文件名 `ref02_refit.py` 的引用，逐条列出。交 `MOVED.md`。

## 8. 交付

在 `staging10/` 下交：
- `diffs/`：体例同前；
- `scripts/`：改过的脚本完整副本及 `.diff`，骨架改过的文件也放完整副本；
- `probes/`；
- `_out/`：每项探针的原始输出、全部自检读数、名词自查与终检 grep；
- `MOVED.md`。

汇报：

```json
{"brief":"SK5-fix","fixed":["1","2","3","4","5","6","7"],
 "anchor":{"gate_selftest":"pass","negatives":N,"probe_pass":true,"probe_missing_fail":true},
 "skeleton":{"build_exit":0,"material_nodes":{"M_shell":N,"M_trim":N},"world_materials":0,"bad_preset_exit":"!=0","skill_dir_new_files":0},
 "inst_var":{"default_graph_identical":["lacquer","plaster","stone","ground"],"random_link_when_on":true},
 "audit_allow":{"no_allow_reports":N,"allowed_contacts":N,"real_hits_still_fail":true,"only_designed_pass":true,"bad_allow_exit":2},
 "moved":N,"final_grep_left":["..."],"selftests_run":N,"selftests_failed":0,"pycache":0,
 "for_lead_SKILL_md":[{"anchor":"...","suggest":"..."}]}
```

交付后停下，等主控验收。
