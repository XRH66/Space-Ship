# S2-C 返工 2（主控验收意见）

> **返工 1 的判据改对了。** 主控重跑（PowerShell 5.1）：自检 78 项全过、对拍 134 例 0 失败。主控另写的 7 个探针里，有 3 个是你没见过的新场景，结果如下：
>
> | 场景 | 结果 |
> |---|---|
> | 错挂父级、链外镜像物体、世界坐标材质 | 都判失败 ✔ |
> | 正确的串联链 | 判通过 ✔（不误报） |
> | 用 Copy Location 约束把后代钉在静止空物体上 | 判失败 ✔ |
> | 用 `expect` 声明了期望，前臂却挂错到肩上 | 报出 `P_elbow` 缺 `forearm` ✔ |
>
> **但查出一个新的实质缺陷：串联枢轴的位置全部丢失。**
>
> ```python
> sh = add_pivot("P_shoulder", (0,0,0.5), "Y", parent=root)
> el = add_pivot("P_elbow",    (0,0,1.0), "Y", parent=sh)
> wr = add_pivot("P_wrist",    (0,0,1.8), "Y", parent=el)
> # 实测 matrix_world.translation：三个全是 (0,0,0)
> ```
>
> 原因：
> - `make_empty` 刚给 `location` 赋完值，`matrix_world` 还没有刷新，读出来仍是单位矩阵；
> - `parent_keep_world` 接着读到这个过期的单位矩阵，又把它写了回去，枢轴就被挪到了原点；
> - 网格件也有同样的问题：新建对象、赋 `location` 以后马上调用 `parent_keep_world`，对象同样会掉到原点。
>
> 项目原版没出过事，是因为它只对早就存在、矩阵已经刷新过的对象换父。新加的 `add_pivot` 是新建以后立刻换父，就踩中了。
>
> 你的 selftest 只验证了「转父枢轴时子级刚性跟随」，没有验证「枢轴在不在它该在的位置」。所以三个关节全部塌到原点，测试照样全绿。

## 1. 修复（必须改）

1. **`parent_keep_world`**：读取 `ob.matrix_world` 之前，先执行 `bpy.context.view_layer.update()`。
   - 对已经刷新过的对象，结果和原来一致，对拍不受影响；
   - 在 docstring 里写明原因：赋 `location` 后矩阵要刷新才生效。
2. **`make_empty` / `add_pivot`**：
   - 给了 `parent` 时，按「世界坐标 = 传入的 `location`」落位；
   - 另外把传入的位置写进自定义属性 `location_declared`（世界坐标）。
3. **`rigcheck.pivot_report` 增加位置核对**：
   - 每个枢轴报 `location_error = |matrix_world.translation − location_declared|`；
   - 误差超过 `tol` 时，该枢轴 `ok=false`；
   - 没有 `location_declared` 的枢轴，标 `location_known=false`，并且汇总进顶层的 `pivots_without_location`。

## 2. 补 selftest（必须加）

1. **三级串联落位**：肩、肘、腕分别放在 (0,0,0.5)、(0,0,1.0)、(0,0,1.8)。断言三个枢轴的世界坐标与传入值一致，误差 ≤ 1e-9。
2. **转动中心不动**：转肘 30° 以后：
   - 肘轴上的一个点（例如肘枢轴原点）在世界空间里不动；
   - 前臂末端点绕肘心转过 30°，与解析值比较，误差 ≤ 1e-6。
3. **新建网格对象马上换父**：新建一个对象，赋 `location=(1,2,3)`，**不刷新**，直接调用 `parent_keep_world`。断言它仍然在 (1,2,3)。
4. **枢轴被挪走要报错**：手动把一个枢轴挪离 `location_declared`，`pivot_report` 必须 `ok=false`。
5. **行程扫描加密要对得上**：
   - 摆一根绕 Y 轴转的连杆和一块静止挡块，保证行程内一定会撞上（先断言静止或某个角度下 `overlap_pairs` 非空，避免场景本身没撞到）；
   - 用 `steps=12, refine=True` 扫一遍，再用 `steps=2400, refine=False` 暴力扫一遍；
   - 两者的第一次接触角相差不得超过 `resolution_deg / 16 + 暴力步长`。

## 3. 返工 1 没做完的一处

返工 1 第 4.2 条只改了 `rigkit.py`，`detail_tex.py:12-19` 还留着往 `../../staging2/scripts` 找依赖的兜底，请改成直接 `import detailgen`。

## 4. 文档同步

`animated-assets` 的 diff 里写到 `add_pivot` 的地方，补一句：枢轴按世界坐标落位，并记下 `location_declared`，`pivot_report` 会核对位置。`pivot_report` 的字段清单同步加上 `location_error`。

## 交付

用 **Windows PowerShell 5.1** 重跑 `run_all.ps1`，然后汇报：

```json
{"brief":"S2-C-rework2","fixed":["1.1","1.2","1.3","2.1","2.2","2.3","2.4","2.5","3","4"],
 "selftest_total":N,"parity_total":N,"parity_failed":0,"save_guard_tripped":0,
 "chain_locations":{"P_shoulder":[x,y,z],"P_elbow":[x,y,z],"P_wrist":[x,y,z]},
 "sweep_first_contact":{"refined":deg,"brute":deg,"resolution":deg}}
```
