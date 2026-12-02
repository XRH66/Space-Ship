# S2-B 返工 1（主控验收意见）

> 验收结论：**通过，但有 3 处小返工**。主控独立复核的结果如下：
> - 重跑 `run_all.ps1`：自检 240/240、对拍 1083/0，与你的报告一致；
> - 主控另用 1,100 条你的测试里没有的随机输入，对 `offset_path` / `clip_path_z` / `clip_z` / `chamfer_rect` 做差分，0 不一致；
> - 8 个纯脚本里没有 `import bpy`；
> - 全船无头重建（8 个模块、141 个对象）共调用 `ear_clip` 1100 次，其中 6 次面积不对。6 次全部来自 `prism_z` 的同一个 12 点 H 形截面（3 个站位 × 上下两盖），三角形面积和比真实面积多 65%；`ear_clip_exact` 对这 6 次全部算对，对 192 个随机简单多边形也全部算对。**你的发现属实。**
>
> 下面只改这 3 处（第 4 条是加一句话），其余一律不动。

## 1. `detailgen`：`purpose` 改为真正必填

- **现状**：docstring 写「takes a **required** `purpose`」，裁定也是必填；但所有生成器的签名都给了默认值（`purpose='fasten'` 等）。调用方不写也能建，这条要求等于没执行。
- **改法**：
  - 所有生成器去掉 `purpose` 的默认值，改成仅限关键字的必填参数 `*, purpose`；
  - 每个生成器 docstring 的第一行写明「典型用途：xxx」，作为提示，不是默认；
  - 加一项自检：不传 `purpose` 必须抛 `TypeError`；
  - 同步更新 parity 测试与 selftest 的调用点。

## 2. `refcalib` 自检去掉项目常数

- **现状**：`refcalib.py` 自检里的 side view 用了 `46.0/834.0`、`-23.0`、`458.0`、`-0.055156`、`6.812`。这些是本项目的标定值，违反原单 §0.6「通用脚本零项目数值」。
- **改法**：换成中性的合成数字，例如 `Channel(100.0, 0.05, -10.0)`，断言随之调整。项目值只留在 parity 测试和 `case-spaceship.md` 里。

## 3. `fitting.md` diff 的 Hunk 4 去掉项目尺度

- **现状**：「两者都会偏 1–2 px（在 46 m 级的资产上是 0.1 m 级的宽度偏差）」。
- **改法**：改成「两者都会偏 1–2 px；换算到资产尺寸，宽度偏差约等于 1–2 px × 比例尺，几十米级资产上就是分米级」。

## 4. `code-index` diff 补一句

在 `poly2d.py` 行加一句：「**新代码用 `ear_clip_exact`**；`ear_clip` 为对拍保留原行为，它在「反折顶点恰好落在候选耳边上」时会重复覆盖」。

## 交付

重跑 `run_all.ps1`，然后汇报：

```json
{"brief":"S2-B-rework1","fixed":[1,2,3,4],"selftest_total":N,"parity_total":N,"parity_failed":0,"noun_grep_hits":0}
```
