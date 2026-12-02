# S2-C 返工 1（主控验收意见）

> 验收结论：**6 个脚本通过；`rigkit` 的两项新增不通过，要返工。另有 4 处小改。**
>
> 主控的独立复核如下：
> - 用 Windows PowerShell 5.1 重跑 `run_all.ps1`：自检 7/7 个脚本、对拍 117 例 0 失败、护栏 0 次触发，与你的报告一致；
> - 抽查对拍：确认用 `ast` 摘出项目原函数执行，再与新脚本逐值比较，不是自比；
> - 派单以来，项目目录和 `staging2/` 没有被写过；
> - 你在 `_guard.py` 里写的「`bpy.ops.wm.save_as_mainfile = None` 在 4.5.12 里静默无效」，主控复测属实。这条会进 skill 的坑表。
>
> 主控另写了反向探针：故意造出 4 个错误场景，检验 `pivot_report` 和 `sweep_interference` 能不能抓到。**结果 4 个全部漏报：**
>
> | 造的错误 | 实际情况 | 你的报告 |
> |---|---|---|
> | 前臂错挂在根节点下（应该挂在肘部） | 转肘时前臂不动 | `ok=true`；肘部后代数为 0，但没有标记 |
> | 臂上的 Mirror 修改器指向链外一个静止的空物体 | 转 30° 后，镜像那一半在枢轴局部空间里偏了 **0.51 m** | `ok=true`，`rigid_follow_error=0` |
> | 活动件的材质用了 `New Geometry → Position` | 一转动纹理就会滑 | `world_links=1`，但 `ok=true` |
> | 铰链处销轴插在孔里（设计上的接触） | 不算干涉 | 报 1 条干涉，而且没有办法列入白名单 |
>
> 原因有两条：
> 1. `rigid_follow_error` 只是复算了父子矩阵的乘法，`object_space_drift` 算的是 `inv(M) @ (M @ p) - p`。这两项按构造恒等于 0，证明不了任何事。
> 2. 只用了 `bound_box`，没看修改器之后的求值几何。

## 1. `pivot_report` 重写判据（必须改）

1. **刚性跟随用求值几何**：
   - 对每个后代网格，取 depsgraph 求值后的顶点（含修改器），换算到**该枢轴的局部空间**；
   - 转动前后，这些局部坐标必须不变，最大偏差记为 `rigid_follow_error`；
   - 非后代网格取求值后的**世界坐标**，转动前后必须不变，最大偏差记为 `non_descendant_drift`；
   - 删掉同义反复的 `object_space_drift`。
2. **世界坐标材质要判失败**：
   - 子树里 `world_links > 0` 时，`ok=false`，并列出材质名；
   - 提供参数 `allow_world_materials=()`，名单内的材质豁免。
3. **层级期望可声明**：
   - 新增可选参数 `expect: dict[pivot_name, iterable[mesh_name]]`；
   - 给出时，逐枢轴报 `missing`（应该跟随、实际没跟随）和 `unexpected`（不该跟随、实际跟随了），两项任一非空即 `ok=false`；
   - 不给时：后代为 0 的枢轴标记 `empty_pivot=true`，并且 `ok=false`；另外列出不在任何枢轴下的网格（`static_meshes`），交给人核对。
4. **`range_deg` 缺失要显式**：保持现有 `range_known=false`，并在顶层汇总 `pivots_without_range: [...]`。

## 2. `sweep_interference` 补白名单和精度（必须改）

1. 新增参数 `allow=()`，元素为对象对 `(a, b)`，不分顺序。命中白名单的对不计入干涉，但另外列在 `allowed_contacts` 里，不能静默吞掉。
2. `lo_deg` / `hi_deg` 可以省略。省略时读枢轴的 `range_deg`；两样都没有就抛 `ValueError`。
3. 返回值加 `resolution_deg = (hi - lo) / steps`。可选参数 `refine=True`：对每个区间的两端用二分加密，精度到 `resolution_deg / 16`，区间边界改报加密后的值。

## 3. 反向测试（必须加，写进 rigkit 的 selftest）

照上表 4 个场景各写一个 selftest，要求：
- 前 3 个场景 `ok=false`；
- 第 4 个场景：不传 `allow` 时 `hits ≥ 1`；把销轴与孔所在的两个对象传进 `allow` 后，`hits = 0`，`allowed_contacts` 非空；
- 另外各配一个正确装配的场景，要求 `ok=true`，防止判据过严。

## 4. 小改 4 处

1. **拆文件**：`rigkit.py` 原来是 436 行，加上这次的改动会更长。把 `pivot_report`、`sweep_interference` 以及它们的辅助函数拆到新文件 `rigcheck.py`（bpy）；`rigkit.py` 只留装配原语。`code-index` 的 diff 同步拆成两行。
2. **删掉 staging 路径兜底**：`detail_tex.py:16`、`rigkit.py:18` 的 `try/except ImportError` 会往 `../../staging2/scripts` 找依赖。合并进 skill 以后脚本都在同一目录，直接 `import`。对拍时由 `_harness.setup()` 负责 `sys.path`。
3. **diff 里的说明句不许插进表格中间**：`detail-maps` 的 Hunk 1–3 在表格行之间夹了「适用范围 / 反例」段落，原样合并会把表格截断。改成在整张表之后集中写一组 bullet，每条标明对应 A / B / B' / C 哪一步。
4. **`detail-maps.md` §3 补代码出处**：§3「镜像资产上的单侧内容」目前没挂脚本。补一句：门禁和逐字节复核用 `decalsafe`，几何侧烘焙用 `decalbake`，各写主函数名；同样要写适用范围和反例。

`animated-assets` 和 `animation-delivery` 的 diff 里关于 `pivot_report` 的字段描述，按第 1 节的新判据同步改写。尤其要删掉「对象空间漂移 0」这一项。

## 5. 修汇总脚本

`_aggregate.py` 读 `_selftest.json` 时改用 `utf-8-sig`。Windows PowerShell 5.1 的 `Set-Content -Encoding utf8` 会写 BOM，主控按原样运行时汇总脚本崩了。

## 交付

用 **Windows PowerShell 5.1**（`powershell`，不是 `pwsh`）重跑 `run_all.ps1`，然后汇报：

```json
{"brief":"S2-C-rework1","fixed":["1","2","3","4.1","4.2","4.3","4.4","5"],
 "line_counts":{"rigkit":N,"rigcheck":N},"negative_tests":{"wrong_parent":"pass","external_mirror":"pass","world_material":"pass","designed_contact":"pass"},
 "selftest_total":N,"parity_total":N,"parity_failed":0,"save_guard_tripped":0,"noun_grep_hits":0}
```
