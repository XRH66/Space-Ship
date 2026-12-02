# diff：`references/case-xiuxian.md`（SK3-leftover，1 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本。

---

## Hunk 1：1 补一行：img_probe 回代误差从 toolchain 移进来

**锚点**：

```text
| `img_diff` 灵敏度：加宽 10% → IoU 0.915（最差列落在扰动的那条边上）；无插件路径 `silhouette_iou` 同一组图 0.9147 | `toolchain.md` 阶段表（SK3-fix 移入） |
```

```markdown
| `img_diff` 灵敏度：加宽 10% → IoU 0.915（最差列落在扰动的那条边上）；无插件路径 `silhouette_iou` 同一组图 0.9147 | `toolchain.md` 阶段表（SK3-fix 移入） |
| `img_probe` → `img_measure` 回代：正交渲染上误差 0.22%，约 0.6 px | `toolchain.md` 阶段表「量尺寸」行（SK3-leftover 移入） |
```

---

## 影响

- 1 补一行：img_probe 回代误差从 toolchain 移进来
