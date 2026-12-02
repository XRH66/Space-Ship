# diff：`references/animated-assets.md`（SK4-fix + rework1，1 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：3 expect 语义改成「整棵子树」，示例与反例重写（B6 返工）

**锚点**：

```text
| 枢轴证据 | 每个枢轴一份 JSON：层级路径、轴向、`range_deg`（无则在 `pivots_without_range` 汇总）、`location_error`（无声明则进 `pivots_without_location`）、后代**求值几何**在枢轴局部空间的坐标不变、非后代世界坐标零位移、`world` 材质名单（`allow_world_materials` 可豁免）、`expect` 的 `missing` / `unexpected`；不给 `expect` 时空枢轴失败并列出 `static_meshes` | `scripts/rigcheck.py` 的 `pivot_report(root, test_angle, expect=..., allow_world_materials=...)` |
| 行程干涉 | 行程内按 `steps` 采样，报干涉角度区间与对象对；设计接触用 `allow` 列入 `allowed_contacts`、不计 `hits`；`resolution_deg = (hi-lo)/steps`，`refine` 时区间两端二分到 `resolution_deg/16` | `scripts/rigcheck.py` 的 `sweep_interference(pivot, lo_deg=None, hi_deg=None, steps=24, allow=..., refine=True)` |

- 「枢轴证据」「行程干涉」两项的适用范围：资产含可动件，且行程内存在邻近件。反例：纯静态资产、或四周无件的孤立活动件，写 `n/a`，不要生成空报告充数。
```

````markdown
| 枢轴证据 | 每个枢轴一份 JSON：层级路径、轴向、`range_deg`（无则在 `pivots_without_range` 汇总）、`location_error`（无声明则进 `pivots_without_location`）、后代**求值几何**在枢轴局部空间的坐标不变、非后代世界坐标零位移、`world` 材质名单（`allow_world_materials` 可豁免）、`expect` 的 `missing` / `unexpected`；不给 `expect` 时空枢轴失败并列出 `static_meshes` | `scripts/rigcheck.py` 的 `pivot_report(root, test_angle, expect=..., allow_world_materials=...)` |
| 行程干涉 | 行程内按 `steps` 采样，报干涉角度区间与对象对；设计接触用 `allow` 列入 `allowed_contacts`、不计 `hits`；`resolution_deg = (hi-lo)/steps`，`refine` 时区间两端二分到 `resolution_deg/16` | `scripts/rigcheck.py` 的 `sweep_interference(pivot, lo_deg=None, hi_deg=None, steps=24, allow=..., refine=True)` |

- 「枢轴证据」「行程干涉」两项的适用范围：资产含可动件，且行程内存在邻近件。反例：纯静态资产、或四周无件的孤立活动件，写 `n/a`，不要生成空报告充数。

`expect` 的形状是 **`{枢轴名: [网格对象名, …]}`**，值是**这个枢轴的整棵子树**里的网格——不只看直接挂在它下面的件，子枢轴下面挂的件也要算进来。串联机构里，上级枢轴要把下级的件一并列出：

```python
# ROOT → PIV_BOOM → PIV_STICK → PIV_BUCKET，每级挂自己的件
expect = {
    "PIV_BOOM":   ["BOOM_CORE", "BOOM_SHELL", "STICK", "BUCKET"],   # 整棵子树
    "PIV_STICK":  ["STICK", "BUCKET"],                              # 它自己 + 下级
    "PIV_BUCKET": ["BUCKET"],                                       # 末级只有自己
}
report = rigcheck.pivot_report(root, 15.0, expect=expect)
```

- 判据就一句：`unexpected = 子树 − 你列的`、`missing = 你列的 − 子树`。**只写自己那级**（`PIV_BOOM: ["BOOM_CORE", "BOOM_SHELL"]`）会把 `STICK`、`BUCKET` 判成 `unexpected`，整份报告 `ok=False`。
- `expect` 里列了不存在的枢轴会进 `expect_unknown`，同样判失败。**每个带件的枢轴都要列**：没列的枢轴按空集比，它子树里的件全进 `unexpected`。
- 不给 `expect` 时，空枢轴会算失败、并列出 `static_meshes`（谁都没挂）。
- **适用范围**：可动件之间有明确的「谁跟着谁转」（串联臂、门铰链、回转台）。**反例**：一个枢轴下挂着几十上百个实例件（履带板那种），别手写这份表——用代码从 spec 或命名规则**生成** `expect`（见 `scripts/examples/project_skeleton/spec.py` 的 `expect()`：按 parent 链把每个枢轴的子树件收集起来），手写既容易漏也跟不上改名。
- **实测**（`probes/expect_probe.py`，三级串联）：按子树写 `ok=True`；只写自己那级的写法在 `PIV_BOOM` 上报 `unexpected=['STICK', 'BUCKET']`、在 `PIV_STICK` 上报 `unexpected=['BUCKET']`，`ok=False`。
````

---

## 影响

- 3 expect 语义改成「整棵子树」，示例与反例重写（B6 返工）
