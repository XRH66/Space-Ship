# diff：`references/animated-assets.md`（S2-C，3 处）

> 定位按锚点原文。新增条目都带适用范围与反例，避免把「可动件」规则套到静态资产。

---

## Hunk 1：§1 层级与拆分

**锚点**：`- **枢轴**：每个可动件一个空物体，挂在根下；件作为枢轴子级。枢轴位置写进数值源的表，不散在脚本里。`

```markdown
- **枢轴**：每个可动件一个空物体，件作为枢轴子级；枢轴位置写进数值源的表，不散在脚本里。**层级分两种：独立活动件（舱门、起落架、单侧挂舱）直接挂根下；串联机构（肩 → 肘 → 腕）用 `rigkit.add_pivot(name, location, axis, parent=...)` 逐级父化，父枢轴转动时整条子链刚性跟随；枢轴按世界坐标落位，并把传入值写进 `location_declared`，`pivot_report` 会核对 `location_error`。**
- **适用范围**：只有载荷沿链传递、父级转动必须带动子级时才串。**反例**：两个互不联动的舱门不要为了少一层而互为父子——动一个会拖着另一个走。
```

**锚点**：`- **镜像零点**：对称资产单独建一个位于对称面的空物体，所有镜像修改器指向它。不要用各件自己的原点当镜像中心。`

```markdown
- **镜像零点**：对称资产单独建一个位于对称面的空物体，所有镜像修改器指向它。不要用各件自己的原点当镜像中心。**代码：`rigkit.setup_mirror_origin(scene, root_name, origin_name, collection_name)` 建根与锁定的镜像原点，`rigkit.bind_mirror(objects, origin, axis)` 把一组修改器重指向它。** 适用范围：成对镜像的资产。反例：有意只做单侧的挂件（单侧 Logo、单侧天线）不参与镜像，不要硬塞进同一原点。
```

**锚点**：`- **连通岛拆分**：并模对象跨功能组时，按连通面岛无损拆分（几何不变，只分对象），再分别挂到对应枢轴。不拆，枢轴只能带半个件。`

```markdown
- **连通岛拆分**：并模对象跨功能组时，按连通面岛无损拆分（几何不变，只分对象），再分别挂到对应枢轴。不拆，枢轴只能带半个件。**代码：`rigkit.split_mesh_by_islands(ob, classify)`；`classify(cx, cy, cz, xb, yb, zb)` 由项目给，返回目标对象名。** 适用范围：一个并模对象确实跨了两个以上功能组。反例：承力框架本身要求单对象交付（下游按对象做碰撞或导出）时不要拆，改在材质/集合层分组。
```

---

## Hunk 2：§4 验收表加两行

**锚点**：`| 可复现 | 枢轴位置、轴向、活动范围在数值源里 | 重新构建后比对 |` 这一行之后

```markdown
| 枢轴证据 | 每个枢轴一份 JSON：层级路径、轴向、`range_deg`（无则在 `pivots_without_range` 汇总）、`location_error`（无声明则进 `pivots_without_location`）、后代**求值几何**在枢轴局部空间的坐标不变、非后代世界坐标零位移、`world` 材质名单（`allow_world_materials` 可豁免）、`expect` 的 `missing` / `unexpected`；不给 `expect` 时空枢轴失败并列出 `static_meshes` | `scripts/rigcheck.py` 的 `pivot_report(root, test_angle, expect=..., allow_world_materials=...)` |
| 行程干涉 | 行程内按 `steps` 采样，报干涉角度区间与对象对；设计接触用 `allow` 列入 `allowed_contacts`、不计 `hits`；`resolution_deg = (hi-lo)/steps`，`refine` 时区间两端二分到 `resolution_deg/16` | `scripts/rigcheck.py` 的 `sweep_interference(pivot, lo_deg=None, hi_deg=None, steps=24, allow=..., refine=True)` |
```

适用范围：资产含可动件，且行程内存在邻近件。反例：纯静态资产、或孤立喷口四周无件，写 `n/a`，不要生成空报告充数。

---

## Hunk 3：§2 材质坐标补代码出处

**锚点**：`- 原因：世界空间坐标不随件转；一开动画，贴花、旧化、分缝全部滑走。`

```markdown
- 原因：世界空间坐标不随件转；一开动画，贴花、旧化、分缝全部滑走。**代码：`rigkit.lock_materials_to_object_space(materials)`：把 `New Geometry` 的 Position / Normal 链接改到 `Tex Coord` 的 Object / Normal，返回改写条数。** 适用范围：装配晚于材质、且件会旋转/平移。反例：件从不离开原点时，世界空间与物体空间等价，不必批量改写（但要在数值源里写明「不动的理由」）。
```

---

## 影响

- §1 三条加代码与适用范围；§2 加 1 条代码出处；§4 加 2 行。层级表与现有验收项不动。