# diff：`references/code-index.md`（S2-C，2 处）

> 体例同 S2-B 的「几何原语层（S2 新增）」子表；行数按当前 staged 文件。

---

## Hunk 1：几何原语层子表补 8 行

**锚点**：几何原语层子表的最后一行（`meshquery.py`）之后

```markdown
| `detail_tex.py` | numpy + PIL | 几何对齐贴图核心：世界两轴 → 像素投影、像素网格 SDF、浮雕三场、模糊/曲率、RGB 通道打包 | `Projector`、`polygon_sdf`、`segment_distance`、`oriented_box_sdf`、`relief_groove / slot / louver / rivet / pad`、`gaussian_soft`、`binomial_blur5`、`curvature_from_height`、`two_scale_difference`、`curvature_band`、`Channel`、`compose_rgb` | `detail-maps.md` §0–2 | [自检 + 对拍] |
| `detail_decal.py` | PIL + numpy | 贴花层：字距文字、chevron、45° 警示条、条码块、单侧 Logo、半分辨率预览、core+halo 自发光 | `load_font`、`tracked_text`、`fitted_text`、`text_width`、`chevron`、`hazard_strip`、`hazard_indexed`、`barcode_block`、`logo_layer`、`line_layer`、`preview_composite`、`pack_emissive` | `detail-maps.md` §1 | [自检 + 对拍] |
| `anchor_export.py` | bpy + PIL | 求值网格 → 逐对象 bbox + 按世界法向过滤的 2D 多边形 + 1 m 网格底图 | `Projection`、`collect_polys`、`draw_guide`、`build_anchor_document`、`save_anchor_document` | `detail-maps.md` §1 A | [自检 + 对拍] |
| `rigkit.py` | bpy | 装配原语：连通岛拆分、换父保世界、串联枢轴、镜像零点、对称误差、材质坐标改写、归组接口 | `split_mesh_by_islands`、`parent_keep_world`、`add_pivot`、`symmetry_error`、`setup_mirror_origin`、`bind_mirror`、`remove_duplicate_side`、`lock_materials_to_object_space`、`route_by` | `animated-assets.md` §1–3 | [自检 + 对拍] |
| `rigcheck.py` | bpy | 枢轴证据与行程干涉：求值几何局部坐标、位置核对、世界材质、层级期望、允许接触、区间加密 | `pivot_report`、`sweep_interference`（自检在 `rigcheck_selftest.py`） | `animated-assets.md` §4 | [自检；4 个反向探针] |
| `decalsafe.py` | numpy | 镜像侧单侧内容门禁：8 连通、框门禁、跨图共享翻转中心、逐字节复核 | `components`、`gate_box`、`gate_rect`、`gate_image`、`resolve_centers`、`gate_target_alpha`、`apply_flips`、`verify_texture`、`flip_image` | `detail-maps.md` §3 | [自检 + 对拍] |
| `decalbake.py` | bpy | 把 MIRROR 烘成绕指定轴 180° 的真拷贝，并按参数校验计数/岛/外表面法线 | `bake_mirror_rotation` | `detail-maps.md` §3 | [自检 + 对拍] |
| `maskrender.py` | bpy | Workbench 平涂透明底三视 RGBA 掩膜 + 求值网格特征点 | `setup_workbench`、`add_ortho_camera`、`render_views`、`evaluated_points`、`feature_point`、`feature_points` | `detail-maps.md` §1 A，`fitting.md` §2e | [自检 + 对拍] |
```

---

## Hunk 2：「还没抽的原语」段补一句

**锚点**：「还没抽的原语」小节里以 `2026-11-21 已抽：` 开头的那一段之后

```markdown
2026-11-30 S2-C 又补：贴图 SDF/贴花、锚点导出、装配/枢轴证据、镜像内容门禁与烘焙、剪影掩膜。仍未抽的项与边界见抽取工作的删减清单。
```

---

## 影响

- 子表 +8 行；「还没抽的原语」+1 句。现有方法层、领域包、审计键表不动。