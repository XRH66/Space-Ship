# MOVED（SK4-fix + rework1）

## 1. 通用篇的 5 处读数

| # | 读数 | 通用篇原位 | 案例篇落点 |
|---|---|---|---|
| 1 | `[实测：护臂]`（0.75 及格线的来源） | `fitting.md` §0 及格线表 | `[实测：见 case-gauntlet.md]`——读数在 `case-gauntlet.md` 的剪影 IoU 行 |
| 2 | 上下层 18 面相交 | `geometry-math.md` §3 | `case-gauntlet.md` 第 4 行（原有） |
| 3 | 改成等比压缩后为 0 | `geometry-math.md` §5 | `case-gauntlet.md` 第 6 行（原有） |
| 4 | 误差只有 23 mm | `math-form.md` §3.1 | `case-xiuxian.md` 阶段六表（原有：1.1 px（23 mm）） |
| 5 | 加密站离已有关键站只有 0.6 mm | `pitfalls.md` 加密站行 | `case-gauntlet.md` 第 5 行（原有） |

## 2. rework1 改的三处（都在原位覆盖，没有新目录）

- `code-index.md`「B 从哪来」整段重写：外公切线公式 + 「先是切线段、再是外侧圆弧」+ 前提 `d > |R₁−R₂|`；`offset_path` 从「能用」降级成**反例**（单一距离、斜接），只保留 `arrange.resample` / `loop_stations` 两个真能用的原语；附 `probes/envelope_probe.py` 的读数（偏差 2.0e-13 mm vs 偏移法 421.5 mm）。
- `animated-assets.md` 的 `expect` 段重写：值是**整棵子树**（含子枢轴的件），示例改成三级串联，反例改成「用代码从 spec 生成，别手写」；附 `probes/expect_probe.py` 的读数。**这一段从表格中间挪到了表格下面**——之前夹在「枢轴证据」和「行程干涉」两行之间，会把表截断。
- `code-index.md` 的命令工作目录：删掉「（有的带 `scripts/`）」这个不成立的括号（grep 过 `scripts/*.py`，docstring 里没有一处带该前缀）。

## 3. 项目骨架（`scripts/examples/project_skeleton/`）

- 单位：spec 全 mm，`build.py` 只在 `mm()` 一处换算；件、枢轴、根都走它。
- 父级：按 `spec.PIVOTS[*]["parent"]` 的名字查，父级不存在直接 `SystemExit` 并打印名字；父子链成环也会报错。
- 名词：`track_width` / 「接地长」/ `PIV_BOOM` 全部换成中性的 `overall_len` / 「整件高」/ `PIV_LID`（父）→ `PIV_HANDLE`（子）。
- 结构：根空物体 `ROOT` + 两个串联枢轴 + 每级一个件；末尾 `rigcheck.pivot_report(root, 15.0, expect=spec.expect())`，不过就非 0 退出。
- README：PowerShell 冷启动改成**一整行**（不再用 `\` 续行），标题改成「示例骨架，随 skill 发布；不是案例」。

## 4. 没动的

- 通用篇的 `E1`（阶段代号）/ `C1`（C¹ 连续）4 处：不是批次号，见 `_out/noun_grep.txt`。
- 案例篇里的批次号、项目路径：案例专用，按规则允许。