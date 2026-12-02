# 返工单：SK4-fix-rework1

> 主控：Claude（2026-12-02）。执行：DeepSeek（沿用本会话）。
> 只写 `docs/skill_distillation/staging9/`，在原交付上改，不新开目录。正式 skill 仍只读。
> 主控验收结论：参数加固（5 个脚本）、5 处读数搬家、`detail-maps` 三分表、R2/R3/C2、`scale-up` 指针 **已收**，不用动。下面 4 项要返工，每项都附了主控的实测或源码依据。

## 1. 项目骨架：单位不统一、父级被忽略、名词像具体项目

主控在临时目录冷启动你的 `build.py`，逐对象打印世界坐标：

```
OBJ EXAMPLE_ASSET MESH (0.0, 0.0, 0.0) dims (4.2, 1.8, 0.6) parent= PIV_BOOM
OBJ PIV_BOOM EMPTY (1200.0, 0.0, 900.0)                     parent= None
```

- **单位**：件按 mm/1000 建成米，枢轴直接拿 mm 值，落在 1200 **米**处。要求：spec 里统一写 mm，`build.py` 只在一个地方换算（例如一个 `mm()` 函数），件和枢轴都走它。
- **父级**：`for p in spec.PIVOTS: ... parent=pivot` 把每个枢轴串到上一个下面，`spec.PIVOTS[*]["parent"]` 根本没读。要求：按名字查父级；父级名不存在时报错退出，不能静默挂根。
- **名词**：`track_width`、「接地长」「前轮心到后轮心」、`PIV_BOOM` 都像冷读那个履带挖掘机任务。骨架不许像具体项目，改成中性名，例如 `overall_len`、`overall_width`、`PIV_LID`、`PIV_HANDLE`。
- **示例要真能当证据用**：
  - spec 里放 **两个**枢轴，第二个的 `parent` 指向第一个，每个枢轴挂一个件；
  - 加一个根空物体；
  - 构建末尾调用 `rigcheck.pivot_report(root, ..., expect=...)`，`expect` 由 spec 生成（见第 3 项的语义）；
  - 打印 `BUILD_OK objects=N pivots=M rig=pass`。`pivot_report` 不过就非 0 退出。
- **README**：
  - 冷启动命令块标的是 `powershell`，却用了 `\` 续行，在 PowerShell 里不成立。改成单行，或用反引号续行，并在 PowerShell 里真跑一次。
  - 标题「（示例，不随 skill 发布的案例）」与事实不符：它就在 skill 里随目录发布。改成「示例骨架，随 skill 发布；不是案例，所有值都是示例值」之类。
- **实测要交**：
  - 正例：冷启动退出码 0，逐对象的世界坐标、尺寸、父级；枢轴位置要等于 spec 值 /1000。
  - 反例 ①：删掉 `PIVOTS`，非 0。
  - 反例 ②：父级名写错，非 0，并打印哪个名字找不到。
  - 反例 ③：故意把第二个件挂到错的枢轴下，`pivot_report` 判不过，非 0。
  - skill 目录新增文件 0。

## 2. B4「B 从哪来」：原语点名错了

依据：`polyline.offset_path(pts, t)` 是**单一距离 t** 的等距偏移，内角点做**斜接**（docstring 原文 "Interior vertices get a *miter* offset"）。所以：

- 各轮半径不同（驱动轮、引导轮、支重轮通常都不同）时，偏移轮心折线得不到外包络；
- 斜接出来的是尖角，不是绕轮的圆弧；
- `arrange.resample(P, step)` 是**按弧长均匀**重采样，你写的「圆弧段密、直线段稀」跟它对不上。

要求：

- 改写这段：外包络的正确做法是——相邻两圆（圆心 cᵢ，半径 Rᵢ = rᵢ + 板厚/2）求**外公切线**，两切点之间连直线段；在每个圆上，从入切点到出切点**沿外侧**取圆弧，按弧长步长采样；首尾接成闭合折线 B。
- 写出外公切线的公式（二维，用 d = |c₂ − c₁|、sin α = (R₁ − R₂)/d 之类），并写明前提：d > |R₁ − R₂|，轮按绕行顺序给出。
- 原语只点名真能用的：`arrange.resample` 可用于整条 B 生成后统一重采样；`offset_path` **只在所有轮半径相同时**可以代替，作为反例写出来。
- 交一个纯 Python 探针 `probes/envelope_probe.py`：3–4 个半径不同的圆，用你写的公式生成 B，量：
  - 每个圆心到 B 的最近距离 = Rᵢ（误差 < 1e-6·尺度）；
  - B 闭合、不自交；
  - 对照：用 `offset_path` 偏移轮心折线时，最近距离偏差多大。
  - 再接 `arrange.loop_stations(B, 节距)` 跑一遍，读件数和首尾间距。
- 探针用的函数写在探针里，按「项目几何」的定位，不进 skill 的 `scripts/`。

## 3. B6 `expect`：示例在串联链上会判失败

依据：`rigcheck.py:82` 写的是 `expect` maps a pivot name to **every mesh that must be in its subtree**；`:96` 的 `subtree` 是 `descendant_meshes(pivot)`，即全部后代网格，包括子枢轴下的件；`:118` 中未列出的枢轴取 `set()`，于是子树里的件全进 `unexpected`。

所以你的示例（`"PIV_BOOM": ["BOOM_CORE", "BOOM_SHELL"]`，下面串 STICK、BUCKET）会把 `STICK`、`BUCKET` 判为 `unexpected`。另外，反例里的「写承载它们的那个集合对象名」脚本并不支持：名字是和网格对象名比对的。

要求：

- 改写：`expect` 列的是**整棵子树**里的网格，上级枢轴要包含下级枢轴的件；**每个**带件的枢轴都要列出。
- 示例改成串联三级的正确写法。
- 反例改成：实例件很多时，用代码从 spec / 命名规则**生成** `expect` 列表，不要手写；别写脚本不支持的用法。
- 用 Blender 无头写探针证明：
  - 你文档里的示例在三级串联场景上 `pivot_report` 判过；
  - 主控上面指出的那种「只写自己那级」的写法会判不过，并打印 `unexpected` 的内容。
- 第 1 项骨架里的 `expect` 生成与这里的语义一致。

## 4. code-index「命令的工作目录」一处措辞

「脚本 docstring 里的命令写成 `<脚本>`（有的带 `scripts/`）」——主控 grep 了 `scripts/*.py`，docstring 里的命令没有一处带 `scripts/` 前缀。要么删掉括号，要么列出你看到的具体位置（`文件:行`）。

## 5. 交付

- 在 `staging9/` 原位更新相关 diff、骨架文件、探针、`_out/`。
- 重跑 `_out/checks.txt`，加 `envelope_probe` 和 `expect` 探针的读数。

汇报：

```json
{"brief":"SK4-fix-rework1","skeleton":{"build_exit":0,"pivot_loc_matches_spec_m":true,"rig":"pass","neg_missing_field":"!=0","neg_bad_parent":"!=0","neg_wrong_attach":"!=0","skill_dir_new_files":0},
 "envelope":{"max_dist_err":0.0,"offset_path_err_unequal_radii":0.0,"stations":N},
 "expect_probe":{"doc_example":"pass","own_level_only":"fail"},"noun_grep_hits":0}
```

交付后停下，等主控验收。
