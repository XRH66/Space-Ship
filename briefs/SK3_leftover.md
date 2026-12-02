# 派活单：SK3-leftover · 清掉 SK3-fix 有意留下的 3 处残留

> 主控：Claude（2026-12-02）。执行：DeepSeek（沿用本会话，体例照旧）。
> 正式 skill 只读：`X:\Document\deepseek-harness\skills\blender-reference-modeling\`。只写 `docs/skill_distillation/staging8/`（新建）。
> 背景：这 3 处是你在 SK3-fix 的 `MOVED.md`「没动的」一节里列出、按范围限制留下的。现在把它们收掉。

## 1. 通用篇里的两条读数

| # | 位置 | 内容 |
|---|---|---|
| 1 | `references/toolchain.md:88`（阶段表「1 识别：量尺寸」行） | `[已验证：正交渲染上误差 0.22%，约 0.6 px]` |
| 2 | `references/geometry-math.md:69`（「台阶高 ≥ 2·w_b」条） | `台肩差 0.4、倒角 0.25 时出 96 个退化面；倒角降到 0.15 后 0` |

做法同 SK3-fix 第 6 项：
- 读数移进对应的 `case-*.md`。先在案例篇里找，已有就只删通用篇这边；没有就按「附 A：通用篇里已删掉的读数」那张表的体例新增一行，标「SK3-leftover 移入」。
- 通用篇只留规则与验证方式，加指针。
  - 第 1 条：写成「给已知长度回代能把误差压在亚像素级（读数见 `case-…`）」之类，保留「已验证」的标注与验证方法。
  - 第 2 条：规则「台阶高 ≥ 2·w_b」原样保留，例子去掉数字，只留现象与指针。

## 2. `roofkit.py` 里带案例批次号的标识符

现状：只有 `roofkit.py` 内部在用，skill 其他文件里没有调用方。主控已全目录 grep 过：
- `e1_items()`：方法，`roofkit.py:421`，调用点在 `:759`；
- `self.E1`、`self.E1th`：属性，`:477-478`，读取点在 `:538`、`:541`；
- docstring 和注释里的 `E1 原样`、`C1 旧做法`、`（C2）`、`（C1）`、`旧 C1 固定 2800` 等：`:394`、`:422`、`:536`、`:593`、`:717`。

要求：
- 改成描述性名字（比如 `straight_rafter_items()`、`self.eave_pts` / `self.eave_th`，你按语义定），名字要说清「这是什么」，不要说「这是哪一批」。
- **保留兼容层**：旧名继续能用。
  - 方法：`e1_items = straight_rafter_items` 这样的别名；
  - 属性：用 property 别名，或同时赋值。
  - 在别名旁写一行注释：「旧名，来自 case-xiuxian 的批次号，保留兼容；新代码用 `<新名>`」。
- docstring 和注释里的批次号改成参数描述，跟 SK3-fix 对文件头的处理一致，例如「`axis_beam=False` 的旧做法」「`sag=1`」。
- `jl_tail_fixed` 那条注释里的 `2800` 是案例读数，改成「回归核对旧方案用（读数见 `case-xiuxian`）」。
- 行为一行都不能变：
  - `roofkit.py --selftest` 前后输出逐字一致（文件头读数行除外，如有）；
  - 另写一个探针：同一组参数下，新名和旧名调用的返回值逐元素相等（`np.array_equal`），并且 `hasattr(K, "E1")`、`hasattr(K, "e1_items")` 仍为真。

## 3. 验收读数

交进 `_out/`：
- 名词自查。表照旧，另加批次号检查：在通用篇和 `scripts/` 里 grep `\bE1\b|\bB3\b|\bC1\b|\bC2\b`，排除 `case-*.md`，命中的逐条说明是不是批次号；兼容别名那几行允许命中。
- `roofkit.py --selftest` 前后的 diff。
- 新旧名等价探针的输出。
- `primitives_selftest.py`、`cold_check.py <scripts 副本>` 的读数，命令带 `-B`。

## 4. 交付

`staging8/` 下放：
- `diffs/`：references 的 diff，锚点原文加替换后全文；
- `scripts/roofkit.py` 完整副本加 `.diff`；
- `probes/`；
- `_out/`；
- `MOVED.md`。

汇报：

```json
{"brief":"SK3-leftover","moved":2,"renamed":[{"old":"e1_items","new":"..."},{"old":"E1","new":"..."},{"old":"E1th","new":"..."}],
 "compat_aliases":true,"selftest_output_identical":true,"alias_equivalence":"pass",
 "batch_id_hits_remaining":N,"noun_grep_hits":0}
```

交付后停下，等主控验收。
