# diff：`references/detail-maps.md`（S2-C，6 处）

> 定位按锚点原文。表格只改行；「适用范围 / 反例」集中放在整张流程表之后，避免插进表格中间把表截断。

---

## Hunk 1：§1 流程 A 锚点导出

**锚点**：`| A 锚点导出 | 从封版模型量真实 3D 附件位置（紧固件、门、百叶、缝、标识位），导出锚点表 + 线框底图 |`

```markdown
| A 锚点导出 | 从封版模型量真实 3D 附件位置（紧固件、门、百叶、缝、标识位），导出锚点表 + 线框底图。**代码：`scripts/anchor_export.py` 的 `collect_polys(objs, projection)` 与 `draw_guide(polys, projection)`** | 锚点数与模型实体数对得上；底图与渲染同机位重合 | 0（几何未冻结） |
```

---

## Hunk 2：§1 流程 B 生成

**锚点**：`| B 生成 | 用锚点画有向距离场，输出高度 / 遮蔽 / 曲率 / 色差 / 标识 / 自发光 |`

```markdown
| B 生成 | 用锚点画有向距离场，输出高度 / 遮蔽 / 曲率 / 色差 / 标识 / 自发光。**三场代码：`scripts/detail_tex.py` 的 `Projector`、`polygon_sdf / segment_distance / oriented_box_sdf`、`relief_groove / relief_slot / relief_louver / relief_rivet / relief_pad`** | 每张图有唯一区域、唯一通道语义 | A |
| B' 贴花 | **`scripts/detail_decal.py`：`tracked_text`、`fitted_text`、`chevron`、`hazard_strip`、`barcode_block`、`logo_layer`、`preview_composite`、`pack_emissive`** | 字距/对齐/单侧层可复算；预览能看出叠层关系 | B |
```

---

## Hunk 3：§1 流程 C 通道契约

**锚点**：`| C 通道契约 | 写明每通道的中性值与容差（见 §2） | 契约能写成 JSON |`

```markdown
| C 通道契约 | 写明每通道的中性值与容差（见 §2）。**代码：`scripts/detail_tex.py` 的 `Channel(scale, offset, lo, hi, field_lo, field_hi, rounding)` + `compose_rgb`；B 通道低于阈值归零用 `curvature_band`** | 契约能写成 JSON | B |
```

---

## Hunk 4：§1 流程表之后集中加 bullet

**锚点**：§1 流程表最后一行（E 挂载）之后

```markdown
- **A 锚点导出**：适用范围是「贴图必须与几何同一套像素坐标」；反例是只做噪声质感、不要求对缝的贴图，不走 A，直接进 5 材质。
- **B 生成**：适用范围是几何已冻结、需要分缝/浮雕认结构；反例是只求拉丝、锈斑、噪波的材料感贴图，用材质节点即可。
- **B' 贴花**：适用范围是标识、警示、Logo 这类可读内容；反例是纯装饰纹样，直接画在色层里，不必单列贴花层。
- **C 通道契约**：适用范围是数值图（高度/遮蔽/曲率）；反例是颜色与标识层走 sRGB + alpha，不进这个打包器。
```

---

## Hunk 5：§2 通道契约表之后补代码出处

**锚点**：`- **容差怎么定**：在同一批已验收的贴图上量中位数分布` 这一条之前

```markdown
- **契约的代码出口**：`Channel` 把中性值、场限幅、输出限幅、取整方式全写成参数；`compose_rgb` 只堆三个已量化的通道。中性值与容差**不进脚本默认参数**——每张图显式传，契约 JSON 与代码同源。
```

---

## Hunk 6：§3 镜像资产补代码出处

**锚点**：§3 末尾「单侧遮罩用带符号的物体坐标 × 法线」那一条之后

```markdown
- **代码出口**：门禁、共享翻转中心与逐字节复核用 `scripts/decalsafe.py` 的 `gate_box`、`gate_image`、`resolve_centers`、`apply_flips`、`verify_texture`；几何侧把 MIRROR 烘成绕指定轴 180° 的真拷贝用 `scripts/decalbake.py` 的 `bake_mirror_rotation`。适用范围是镜像侧有可读文字/编号、且两侧都必须可读；反例是纯装饰、两侧对称的纹饰，直接参与镜像即可。
```

---

## 影响

- 表格 3 行改写、新增 1 行（B'）；表后加 4 条 bullet；§2、§3 各加 1 条代码出处。流程五步本体不动。