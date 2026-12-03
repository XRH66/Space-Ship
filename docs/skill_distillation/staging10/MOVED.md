# MOVED（SK5-fix）

## 1. 通用篇的案例读数（12 条，全部移到 `case-xiuxian.md` 附 A，标「SK5-fix 移入」）

| 文件 | 移走的读数 | 通用篇留什么 |
|---|---|---|
| `math-form.md` | ref02 两侧约 130 点；手取 14 点 vs 密集取点 4 倍；sympose 4.33→1.70 px / −0.52° / 7 px；76 mm / 235 mm；104 mm 对 43 mm；`wing_curve` 撞下限 | 规则 + 「读数见 case-xiuxian.md」 |
| `pitfalls.md` | κ(s) 变号 4–5 次；拐点圆角 0.3 m / 0.01 m；拐角半径 10 mm vs 带厚 280 mm；檐底代理取决于收分与椽 | 现象 + 修法 + 指针 |
| `gn-patterns.md` | 构建 8 s → 15–21 s；原网格 5 万 → 求值 38 万 | 「涨到原来的两倍左右」「能涨一个数量级」+ 指针 |
| `animation-delivery.md` | 单帧 4K、没跑整段序列 | 「只做到单帧 4K」+ 指针 |
| `code-index.md` | 133 片实例 0 对 | 「自交与实例对数为 0」+ 指针 |

「本项目」一律改成「古建案例（`case-xiuxian.md`）」；表头「本项目用处」→「案例用处」；状态标记（[实测]/[已验证]/[自检]）全部保留。

## 2. 终检

`references/`（排除 `case-*.md`）+ `SKILL.md` 跑 `本项目|ref0[0-9]|stage2`：剩 **2 条**，都是脚本文件名 `examples/ref02_refit.py` 的引用（`code-index.md:171`、`math-form.md:97`），见 `_out/final_grep.txt`。

## 3. 代码侧改动（详见 diffs/）

- `gate.py`：`ident.json` 模板加 `anchor`；`check_ident` 校验 what/unit/how/basis 非空且非模板原文、value 为正数、error_budget ≥ 0、checks 每项有 what/value/source；selftest 加 1 正例 + 5 反例。
- `layered_material.py`：`lacquer` / `plaster` / `ground` 加可选 `inst_var`（默认 0 = 图形与改动前逐项相同；>0 时切 `coord(inst=True)` + `inst_tint`）；`stone` 本来就有逐件色差（`coord(inst=True)` + `inst_shift`），未动；R1 指针改 `METAL_SOURCE`；R2 `metal_bare.metallic` 改成 (1.00, 1.00)，selftest 加 METAL_SPEC vs METAL_DECL 一致性检查。
- `audit_instances.py`：加 `--allow A,B`（可重复），命中进 `allowed_contacts` 带计数、不计入判定；`--allow` 缺值/格式错退出 2。
- 骨架 `spec.py`：`ANCHORS` 键名与 `ident.json` 的 `anchor` 对齐，新增 `ident_refs()` / `ident_views()` / `ident_anchor()` 三个转换函数（`REFS` 的 dict 不能原样填进 `refs`）；`build.py` 改走 `layered_material.build`，预设名写错就停下并指名道姓。

## 4. 没动的

- 通用篇里 `E1`（阶段代号）/ `C1`（C¹ 连续）等：不是案例残留。
- `case-*.md` 里的读数：案例专用，按规则允许。