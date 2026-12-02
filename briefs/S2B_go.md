# 继续 S2-B（主控裁定）

> 主控：Claude（2026-11-30）。接 `staging2/00_inventory.md`，S2-A 验收通过。下面这些裁定优先于原单 §2；原单 §0 的硬约束继续有效。

## 1. 对 S2-A 的复核结论

- **行号已抽查，全部准确**：`ship_kit.py:104` `ear_clip`、`:627` `SectionXZ`、`:937` `audit_objects`；`measure_assemblies.py:346/373/403/461`；`compute_curvature_spec.py:30`；`review_corner_check.py:11`；`review_plan_overlay.py:18`。
- **§E 引错了版本**：§E 写「`SKILL.md` 218 行版」，当前正式版是 277 行。凡是给出了行号的建议，S2-B 一律改成**按锚点文本定位**（引用原文的一句话），不按行号定位。
- **会话诊断**：里面有一条 `CODE_RUN_FAILED`（seq 361）。汇报时说明它是什么、是否影响清点结论。

## 2. 对 F.3 五个问题的裁定

### 问题 1：俯视中轴取哪个值 → 三个值都不是权威值

主控实测方法如下：
- 用 `measure_assemblies.view_mask(img, bg, 'top')` 取掩膜（阈值 26，`min_area` 900）；
- 在 py 195–230 范围内，以 0.5 px 步长扫描镜像轴；
- 对每个候选轴，算「掩膜与它关于该轴的镜像」之间的 IoU。

结果：

| 轴 py | 镜像 IoU |
|---|---|
| **213.0（最优）** | **0.967** |
| 212.5 | 0.967 |
| 214.5 | 0.959 |
| 211.0 | 0.959 |
| 207 | 0.917 |

另外，逐列取上下缘中点，中位数是 214.0（IQR 212–214，共 833 列）。

结论：
- 211.0 和 214.5 对称地落在最优轴两侧，各偏约 2 px（约 0.1 m）；
- 207 明显是错的；
- 项目已经用这两个值做出来的产物不回改（误差约 0.1 m，在尺寸链容差内）。

落实要求：
- `refcalib.View` 的中轴参数**必填、无默认值**；
- 另外加一个函数 `mirror_axis(mask, lo, hi, step=0.5)`，返回最优轴和 IoU 曲线。对拍时要求：在上面同一个掩膜和扫描范围上，复现 213.0 / 0.967（IoU 误差 ≤ 0.001）；
- **新增拟合教训 B8**：「对称轴用镜像 IoU 扫描来定，不用目测，也不用单列中点；多个工具各写一份常量时，先实测再统一」。落到 `fitting.md` §2e 末尾；
- 上面这组实测写进 `case-spaceship.md`。

### 问题 2：范围 → S2-B 做 9 个脚本，其余 7 个放到 S2-C

- **S2-B 做**：`poly2d`、`meshbuild`、`sectionkit`、`detailgen`、`build_bpy`、`boolops`、`meshquery`、`refcalib`、`scanstruct`。
  - `scanstruct` 提到这一批，是因为它是拟合的输入端（保角顶点、钳位命中率）。老大这次最关心拟合。
- **S2-C 再做**：`detail_tex`、`detail_decal`、`anchor_export`、`rigkit`、`decalsafe`、`decalbake`、`maskrender`。
  - 这 7 个在 `REMOVED.md` 里写成「延后到 S2-C」，不写成「不收」。

### 问题 3：三处重复 → 并入现有脚本，并补上一条断链

- `audit_objects` 并入 `eval_audit.py`，新增一个函数 `audit_objects(objs)`：
  - 对每个对象调用 `audit_object`；
  - 加上 `bad_slots`；
  - 给出合并 bbox；
  - 输出对象可以直接填进 `gate/accept.json` 的 `audits.audit_objects`。
- 原因：skill 的 `gate.py` 规定 `AUDITS = ("eval_audit", "audit_objects", "audit_instances")`，但全篇都没有说明 `audit_objects` 由哪条命令产出。这是另一份冷读报告查出来的断链。
- 同时在 `code-index.md` 的 diff 里写清 gate 三个审计键各自由哪条命令产出。
- `do_iou` 的 `ref_only` / `model_only`，以及 g2 特征点（`extremes` / `dark_blob` / `feature_points`），并入 `silhouette_iou.py`。
- 交付方式：在 `staging2/scripts/merge/` 下放修改后的完整副本 `eval_audit.py`、`silhouette_iou.py`，再各附一份 `.diff`（相对正式版）。原有 selftest 必须仍然通过，并为新增函数补上 selftest。

### 问题 4：出图 → 允许写 PNG 到 `staging2/parity/_out/`

- 只允许 Workbench 出图，不许用 Cycles 或 EEVEE；
- 不保存 `.blend`；
- 本轮 9 个脚本大概用不到出图。

### 问题 5：对照表 → 写「文件 + 函数名 → 新脚本:函数」，不写行号

## 3. 对 B、C、E 三部分的修订

### B（拟合教训）：照收，改三处

1. **B1**：「全资产只允许一个锚」改成「**一个主锚**；其他已知量只用来校核，不并列定尺寸」。
2. **B2–B7**：规则句里不许出现本项目的读数，比如 R=44、0.30 px、BIC −1208。这些数一律放进 `case-spaceship.md`。
3. **加上 B8**（见问题 1）。

### C（纠偏形态）：照收

另有三点要求：
- `collab.md` 新节里留空小节「用户补充」，内容由主控填；
- 每一类形态都要附**一个反例**：「翻译过头」长什么样；
- 新节开头写一句总纲：「用户给的信号先判形态，再翻成约束；同一句话在不同形态下含义不同」。

### E（用途驱动）：收，但不许把规则写成绝对

C5 的教训（规则用过头）同样适用于这次补的句子。逐条修订如下：

| 原建议 | 修订 |
|---|---|
| `detail-maps` §1 B：「四类之外不加」 | 改成「默认四类；超出时写明用途」 |
| `geometry-math` §8：原语与用途一一对应 | 改成「例如……」，只举例，不穷举 |
| `gn-patterns` 镜像零点那一行 | **删掉**。它不属于用途驱动，`animated-assets.md` §1 已经写过 |
| `materials` `:52` 与 `:54` 合并 | 同意；合并后不许丢任何一条原有内容 |

篇幅：每个 hunk 只补 1–2 句，不重写段落。

## 4. 对 `detailgen` 接口的修订

- `purpose` 必填（同意），但不能做成封闭枚举：
  - 允许 `"other:<一句话用途>"`；
  - 枚举值写在常量 `PURPOSES` 里。
- 所有生成器的产出都带上 `purpose` 标签。挂载方式自选：放在 meta，或者作为返回值字段，但要写进 docstring。
- 这样后续审计可以按用途统计细节密度。

## 5. S2-B 交付

按原单 §2 和 §1 的 S2-B JSON 格式汇报，另外再加四个字段：
- `"axis_parity": {"best": ..., "iou": ...}`；
- `"merge_files": ["eval_audit.py", "silhouette_iou.py"]`；
- `"code_run_failed": "<一句话说明>"`；
- `"deferred_to_S2C": 7`。

对拍不过不许交付。交付后停下，等主控验收。
