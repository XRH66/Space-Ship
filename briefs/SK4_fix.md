# 派活单：SK4-fix · 第四次冷读问题修复

> 主控：Claude（2026-12-02）。执行：DeepSeek（沿用本会话，体例照旧）。
> 冷读报告存档在 `docs/skill_distillation/work/23_SK4_cold_read.md`，先通读。行号以正式目录当前版本为准，**修改一律按锚点原文定位**。
> 正式 skill 只读：`X:\Document\deepseek-harness\skills\blender-reference-modeling\`。只写 `docs/skill_distillation/staging9/`（新建）。`SKILL.md` 不归你改，要改的写进 `for_lead_SKILL_md`。
> 新规则都要写适用范围，再给一个反例；不许写成绝对。

## 1. `audit_instances` 的参数（报告 R1 / C1 / B7，中）

主控已核实：`code-index.md:158` 写的是 `--json out.json`，脚本只认 `--out`。`--json` 会落进 `else` 分支被当成对象名，**不报错，也不出 JSON**。

修法：
- 文档改成 `--out`。
- 脚本加 `--json` 作为 `--out` 的别名。
- 更要紧的是：**不认识的 `--xxx` 参数一律报错，以退出码 2 退出**，不许再被当成对象名吞掉。这一条对 skill 里所有自己手写参数解析的 bpy 脚本都适用，至少检查 `eval_audit.py`、`verify_packed.py`、`anchor_export.py` 三个，有同样问题的一并改。
- 探针：在 Blender 无头里分别跑 `--out`、`--json`、`--bogus` 三种。前两种都产出 JSON；`--bogus` 退出码 2，并打印「不认识的参数」。对象可以用临时脚本生成一个最小场景。

## 2. 项目骨架模板（报告 B1，中）

`SKILL.md` 和 `scale-up.md` 要求「单一数值源 spec 模块 + 生成器」，但没给骨架。请新增 `scripts/examples/project_skeleton/`，内容包括：
- `spec.py`：最小字段，包括单位、参考清单、锚点表、形参表（值 + 来源 + 误差）、枢轴表（名、位置、轴、范围、父级）、材质槽。每个字段一行注释，说明它对应 `gate/*.json` 的哪一项。只用占位值，并标「示例值」。
- `build.py`：
  - 开头 `sys.dont_write_bytecode = True`；
  - 从 `SKILL_SCRIPTS` 环境变量或 `-- --skill-scripts` 参数取路径，插进 `sys.path`；
  - 读 `spec`，用 `build_bpy` 建一个最小件，用 `rigkit.add_pivot` 挂一个枢轴；
  - 出错时让异常冒出来，不吞。
- `README.md`：说明目录怎么放（`<项目目录>/spec.py`、`build.py`、`gate/`、`build/`），以及冷启动命令。

**实测**：在临时目录里复制这套骨架，执行 `cold_check.py` 判 pass。然后用冷启动命令真跑一次 `build.py`，交以下读数：
- 退出码 0；
- 场景里件和枢轴的数量；
- skill 目录新增文件 0。

再做一个反向场景：故意在 `spec` 里删一个必需字段，确认构建以非 0 退出码失败。

在 `code-index.md` 的「示例脚本」表、`scale-up.md` 要求 spec 的那一段，各加一个指针。不要把项目骨架写得像某个具体项目。

## 3. 命令的工作目录（报告 B2，中）

在 `code-index.md`「怎么跑自检」开头写明：
- references 里的命令，以 **skill 根目录**为当前目录（所以是 `scripts/<脚本>`）；
- 脚本 docstring 里的命令，以 **`scripts/` 目录**为当前目录；
- 从项目目录调用时，用 skill 的绝对路径（例如 `"$SKILL/scripts/cold_check.py"`），不要依赖当前目录。

适用范围和反例照常写。另外核对 `levels.md:95` 等处的命令，都要符合这条约定。

## 4. 小项

- **报告 R2**：`code-index.md:63`，`verify_packed` 用法行补上 `scripts/` 前缀。
- **报告 R3**：`code-index.md:176`，「见下面」改成「见上面」，或者直接写节名。
- **报告 B8**：`cold_check.py --selftest` 分支也要设 utf-8 输出，和 `main()` 保持一致。顺手查一下其它脚本的 `--selftest` 分支有没有同样的遗漏。
- **报告 C2**：`code-index.md:164` 说「项目里的参考写法（不随 skill 发布）」，但案例篇实际上随目录发布了。措辞改准，例如「案例专用写法，只作参考，不是通用原语」。
- **报告 B3**：在 `detail-maps.md` 写一条专门的规则，说明「两侧内容各不相同」该怎么做：两侧各建一层独立投影，各用各的锚点表，不走镜像。同时说清它和「单侧内容」「镜像后只翻内容块」这两种情况怎么区分，并给反例。
- **报告 B4**：在闭合链排件那节补一段，说明闭合折线 B 从哪来：驱动轮、引导轮、支重轮的外包络。做法是把各轮的圆按「半径 + 板厚的一半」偏移，取外公切线段加圆弧，采样成折线。写明这一步算项目几何，按项目现写。如果现有原语里有能直接用的（比如 `polyline` 的偏移），点名。
- **报告 B6**：在 `animated-assets.md` 讲 `pivot_report(expect=...)` 的地方，写出 `expect` 的数据结构 `{枢轴名: [网格对象名…]}`，给一行示例。

## 5. 残留：5 处读数（报告 §6）

`fitting.md:14`（0.75 [实测：护臂]）、`geometry-math.md:55`（18 面）、`geometry-math.md:68`（「改成等比压缩后为 0」）、`math-form.md:66`（23 mm）、`pitfalls.md:59`（0.6 mm）。

做法同 SK3-fix 第 6 项：
- 读数移进对应的 case，案例篇已有的只删通用篇这边；
- 通用篇只留规则和指针；
- 标注里有案例名的，例如 `[实测：护臂]`，改成 `[实测：见 case-gauntlet]`；
- 交 `MOVED.md`。

## 6. 和另一个 Blender skill 的关系（报告 B5，只读调查）

你这个会话里能看到一个 `blender-modeling`（v2.6）skill。只读调查以下几点，不改它：
- 它装在哪个路径，由谁提供；
- `description` 原文是什么；
- 它管什么，不管什么。

然后给主控一句建议，准备写进本 skill 的 `SKILL.md`：两者怎么分工，什么情况下该用哪一个。写进 `for_lead_SKILL_md`，并附上你核对过的依据，即对方 SKILL.md 的路径和行号。

## 7. 交付

在 `staging9/` 下交：
- `diffs/`：体例同前；
- `scripts/`：改过的脚本完整副本及 `.diff`，新目录 `examples/project_skeleton/` 放完整文件；
- `probes/`；
- `_out/`：参数探针、骨架冷启动正反两例、自检读数、名词自查；
- `MOVED.md`。

汇报：

```json
{"brief":"SK4-fix","fixed":["1","2","3","4","5","6"],
 "unknown_flag_exit":2,"scripts_arg_hardened":["..."],
 "skeleton":{"cold_check":"pass","build_exit":0,"objects":N,"pivots":N,"negative_exit":"!=0","skill_dir_new_files":0},
 "moved":5,"other_skill":{"path":"...","scope":"..."},
 "noun_grep_hits":0,"for_lead_SKILL_md":[{"anchor":"...","suggest":"..."}]}
```

交付后停下，等主控验收。
