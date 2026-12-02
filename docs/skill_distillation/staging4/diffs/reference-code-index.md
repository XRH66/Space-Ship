# diff：`references/code-index.md`（SK1-fix-rework1，4 处）

> 定位一律按锚点原文，不按行号。表格只改行，不往表格中间插段落；新规则的「适用范围 / 反例」跟在该条规则的同一段里。
> 口径（rework1 修正）：只搬走**项目名 / 项目读数 / 本机路径与项目模块名**；**领域名词作举例保留**（椽、瓦当、斗拱、翼角、铰座、护甲、机械臂……）。
> 锚点是原文片段（长行或含反引号时给整行以避免歧义）；替换块是该位置**改完之后**的完整文本，原样替换即可。

---

## Hunk 1：layered_material 行：补金属预设与自检

**锚点**：

```text
| `layered_material.py` (bpy) | 成因分层材质，11 个预设 | `build`、`swatch`、预设函数 | `materials.md` | `swatch` | [已验证] |
```

```markdown
| `layered_material.py` (bpy) | 成因分层材质，14 个预设（11 建筑 + 3 金属） | `build`、`swatch`、`selftest`、预设函数；金属预设的落点写在 `METAL_DECL` | `materials.md` | `--swatch` / `--selftest` | 建筑类 [已验证]；金属三预设 [待验证] |
```

## Hunk 2：回归行：去项目名与哈希

**锚点**：

```text
回归：用 support / sweep / arrange / instancing 重写修仙牌楼 stage2 导出，产出与原版逐字节相同（md5 6b5f2e8c…）；用它们做非建筑的鳞甲护臂，0 自交、133 片实例 0 对（`case-bracer.md`）。
```

```markdown
回归：用 support / sweep / arrange / instancing 重写一个旧项目的 stage2 导出，产出与原版逐字节相同；用它们做非建筑的一类薄片叠甲件，0 自交、133 片实例 0 对（哈希与读数见 `case-xiuxian.md`、`case-bracer.md`）。
```

## Hunk 3：项目参考写法一节：整节移进案例篇

**锚点**：

```text
## 项目里的参考写法（不在 skill 里，按原理现写时可参照）

下表路径都是作者本机的项目目录（`default-workspace/…`），不随 skill 发布；没有这些文件时只看原理文档和原语即可。

| 位置 | 演示什么 |
|---|---|
| `default-workspace/case-gauntlet/gen2.py` | 叠层链（从腕往肘逐件求倾角）、折面板放样、安装折面 + 落座 + 开窗铰座 + 回转销、肋纹壳（逐站厚度）、相似截面外翻 |
| `default-workspace/case-gauntlet/fit/fit_cam_sil.py` | 特征点 + 视角先验多起点 → 剪影微调的相机拟合 |
| `default-workspace/case-gauntlet/render_fit.py`、`fit/compare_v2.py`、`render_parts.py` | 拟合相机进 Blender、三联对比图 + IoU、按构件类上色的分件图 |
| `default-workspace/case-bracer/` | 只用原语层做鳞片排布、包边、系带 |
| `default-workspace/xiuxian-gateway/`（牌楼） | 曲线拟合、方案族、屋面原语回归 |
```

```markdown
## 项目里的参考写法

本机项目路径与逐项目录**不进通用篇**：每个案例的参考写法在各自的案例篇末节「项目里的参考写法（不随 skill 发布）」——`case-gauntlet.md`（叠层链、折面板放样、安装件落座、相机拟合）、`case-bracer.md`（只用原语层做薄片排布 / 包边 / 系带）、`case-xiuxian.md`（曲线拟合、方案族、屋面原语回归）。没有这些文件时只看原理文档和原语即可。
```

## Hunk 4：还没抽的原语：剪影微调出处改指案例篇

**锚点**：

```text
- 剪影项进多视图联合拟合（现在 `multiview` 只用特征点；剪影微调参考 `case-gauntlet/fit/fit_cam_sil.py`）。
```

```markdown
- 剪影项进多视图联合拟合（现在 `multiview` 只用特征点；剪影微调的参考写法见 `case-gauntlet.md`）。
```

---

## 影响

- layered_material 行：补金属预设与自检
- 回归行：去项目名与哈希
- 项目参考写法一节：整节移进案例篇
- 还没抽的原语：剪影微调出处改指案例篇
