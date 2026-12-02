# diff：`references/animation-delivery.md`（S2-C，1 处）

> 定位按锚点原文。检查点 D 只核对证据在不在，生成责任在前面的装配阶段。

---

## Hunk 1：§3 检查点 D 打包表加一行

**锚点**：§3 检查点 D 表「隔离重开」一行之后（原文：新进程 `--factory-startup` 打开，对象 / 网格 / 贴图 / 库 / 动画通道数一致）

```markdown
| 可动件证据 | 资产含可动件时，附 `pivot_report` 的 JSON：每个枢轴的层级路径、轴向、`range_deg`、`location_error` / `pivots_without_location`、后代**求值几何**局部坐标误差、非后代世界位移、`world` 材质名单、`expect` 的 `missing` / `unexpected`、`pivots_without_range`；D **只核对它在不在、字段全不全，不重跑** | `scripts/rigcheck.py` 的 `pivot_report(root, test_angle, expect=...)` |
```

**适用范围**：交付物含可动件（舱门、起落架、关节链、矢量喷口）。**反例**：纯静态资产没有枢轴，写 `n/a`，不要用空 JSON 冒充证据；报告必须由前面的装配阶段生成，D 阶段补不出来。

---

## 影响

- §3 表加 1 行、表后加 1 句适用范围；§4 声明可复现不改。