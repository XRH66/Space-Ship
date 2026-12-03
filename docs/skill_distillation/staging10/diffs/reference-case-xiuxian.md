# diff：`references/case-xiuxian.md`（SK5-fix，1 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：7 附 A 追加 SK5-fix 移入的读数

**锚点**：

```text
| 方案 A 漏了一类构件（山面椽底棱）→ 换人复算对不上 | `pitfalls.md` 方案 A 行 |
```

```markdown
| 方案 A 漏了一类构件（山面椽底棱）→ 换人复算对不上 | `pitfalls.md` 方案 A 行 |
| 手取 14 点 vs 密集取点：误差差约 4 倍；`ref_trace trace` 两侧各约 130 点 | `math-form.md` §3 取特征线（SK5-fix 移入） |
| `sympose` 去位姿：左右不对称 4.33 → 1.70 px，倾角 −0.52°，中轴偏 7 px | `math-form.md` 去位姿、`pitfalls.md` 对称拟合行（SK5-fix 移入） |
| 原参数回代：76 mm / 235 mm；约束版 vs 自由版 104 mm 对 43 mm | `math-form.md` 标注重拟合（SK5-fix 移入） |
| `wing_curve` 回落比例撞下限（想要更急的拐 → 后来发现那里是拐角） | `math-form.md` 撞边界（SK5-fix 移入） |
| 自由曲率样条 κ(s) 正负来回变号 4–5 次 | `pitfalls.md` 自由曲率样条行（SK5-fix 移入） |
| 拐点圆角两次拟合差一个数量级（0.3 m / 0.01 m 量级） | `pitfalls.md` 参数定不了行（SK5-fix 移入） |
| 拐角半径 10 mm 远小于带厚 280 mm → 法线偏移自交 | `pitfalls.md` 连檐带翻折行（SK5-fix 移入） |
| 檐底辅助线代理取决于平面收分与翼尖有无椽 | `pitfalls.md` 相机 + 形状联合拟合行（SK5-fix 移入） |
| 青苔散布实化：整座建筑构建 8 s → 15–21 s | `gn-patterns.md` 实例优先（SK5-fix 移入） |
| 求值三角面：原网格 5 万 → 求值后约 38 万 | `gn-patterns.md` 记录每版面数（SK5-fix 移入） |
| 出图只做到单帧 4K，没跑整段序列合成 | `animation-delivery.md` 可信度行（SK5-fix 移入） |
| 薄片叠甲：133 片实例 0 对 | `code-index.md` 回归行（SK5-fix 移入） |
```

---

## 影响

- 7 附 A 追加 SK5-fix 移入的读数
