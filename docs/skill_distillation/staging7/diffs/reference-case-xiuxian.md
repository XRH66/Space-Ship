# diff：`references/case-xiuxian.md`（SK3-fix + rework1，1 处）

> 定位一律按锚点原文，不按行号；替换块是该位置**改完之后**的完整文本，原样替换即可。
> 表格只改行，不往表格中间插段落；新规则的「适用范围 / 反例」跟在该条同一段或紧邻的列表项。

---

## Hunk 1：6 补一行：img_diff 灵敏度读数从 toolchain 移进来

**锚点**：

```text
| 原语框架回归：stage2 导出与原版逐字节相同（md5 6b5f2e8c…） | `code-index.md` 回归行 |
```

```markdown
| `img_diff` 灵敏度：加宽 10% → IoU 0.915（最差列落在扰动的那条边上）；无插件路径 `silhouette_iou` 同一组图 0.9147 | `toolchain.md` 阶段表（SK3-fix 移入） |
| 原语框架回归：stage2 导出与原版逐字节相同（md5 6b5f2e8c…） | `code-index.md` 回归行 |
```

---

## 影响

- 6 补一行：img_diff 灵敏度读数从 toolchain 移进来
