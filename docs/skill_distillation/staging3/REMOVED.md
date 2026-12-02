# S2-C 删减清单（REMOVED）

> 口径同 `staging2/REMOVED.md`：每条「没抽进来」的功能都要有去向。三种去向：**案例篇**（项目数据/审美，进 `case-spaceship.md` 的 diff）、**参数化**（通用脚本收接口，项目值由调用方传）、**不收**（重复、被覆盖、或不属于该脚本职责）。
> 本文件是项目记录，允许出现项目文件名与专有名词；通用脚本与其余 reference diff 仍按 S2 §3 自查。

## 1. 不进通用脚本的项目内容

| 原功能 | 去向 | 理由 |
|---|---|---|
| 五份贴图生成器的区域多边形、站位、Logo/文案 | 案例篇 | 纯项目坐标与美术；`Projector` / `relief_*` 只收投影与算子 |
| 调色板、底色、金属度、做旧/积灰配方 | 案例篇 | 材质观感属于项目；通用脚本不设默认色 |
| 画布尺寸与 `Y_MIN..X_MAX`、`Z_MIN..Z_MAX` 常量 | 案例篇 + `Projector` 必填参数 | 通用篇不得带项目画布；每个投影显式传范围 |
| `gen_tex_top_fwd` 的三组对称绘制小函数 | `detail_decal.tracked_text` / `chevron` / `logo_layer` + 调用方镜像 | 合并成像素级原语，不再各写一套 |
| `add_noise` 三档值噪声 | 不收 | 属材质噪波，不是几何对齐贴图核心；用材质噪波节点 |
| `gen_tex_side_cargo.gblur` 箱式近似 | 不收 | 是快速模糊实现；通用侧用 `gaussian_soft` 或调用方自己的模糊 |
| `gen_tex_top_spd.ColCanvas` 逐块色差/高温带 | 案例篇 | 颜色层是项目材质配方；`detail_tex` 只管三场与通道 |
| `gen_tex_side_eng` 的 2x 超采样与 `down` | 参数化 | 采样倍率由调用方决定；原语直接画到目标分辨率 |
| `gen_tex_*` 的 `main()`、输出路径与 CLI | 参数化 | 脚本只返回图/数组；落盘路径由项目包装层给 |
| `load_font` 的 Windows 字体路径表 | 参数化 | `load_font(paths, size)`；路径进案例篇 |
| `export_detail_anchors.main` 的 5 个区域规格 | 案例篇 | 对象前缀、bounds、tex/guide 尺寸是项目数据 |
| `export_detail_anchors` 的 JSON `proj` 字段名 | 参数化 | `build_anchor_document` 给等价字段；项目键名在案例篇 |
| `rig_ship._split_shared_objects` 的 5 个命名分类器 | 案例篇 | 对象名到目标名的映射是项目数据；通用 `split_mesh_by_islands(classify)` 已收 |
| `rig_ship.PIVOT_SPECS` 与 `_route_object` | 案例篇 | 15 个枢轴坐标与对象名前缀是项目数据；通用只留 `route_by(predicate)` |
| `rig_ship.apply_ship_rig` 的总装流程 | 案例篇 | 建集合、喷焰去重、15 枢轴编排是一次性装配脚本；`rigkit` 收可复用件 |
| `portflip_lib` 的箱表/图像读写 | 不收 | `decalsafe` 只收数组算法；JSON 与 PNG 路径属项目工作流 |
| `portflip_lib.strip_dup_suffix` / `port_name` | 不收 | 文件命名约定，不是门禁算法 |
| `portflip_lib.make_port_image` 的文件编排 | 参数化 | `decalsafe.flip_image` 返回数组与报告；落盘由调用方做 |
| `bake_port_readable` 的对象名、轴、顶点范围、岛数与 Y 区间 | 参数化 | `decalbake.bake_mirror_rotation(expected=...)`；项目断言进案例篇 |
| `render_model_masks` 的三视相机常量与部件前缀 | 参数化 | `maskrender.render_views(views)` / `feature_points(groups, specs)`；项目值进案例篇 |
| `feature_points` 的 `_blk_` 分组规则 | 参数化 | 调用方显式给 groups；不在通用脚本里猜对象名 |
| `gen_tex_*` 每张图的通道幅度/中性值 | 案例篇 | `Channel` 收机制；具体 scale/offset/clip 是项目贴图契约 |
| `detail_decal` 的条码种子（由 u0 派生）与单侧 Logo 位置 | 参数化 | 种子与位置由调用方传；项目取法进案例篇 |
| `gen_tex_top_fwd` 预览的线宽/亮度公式 | 参数化 | `preview_composite` 收四层图；线层强度是项目观感 |

## 2. 合并进更合适的位置

| 原功能 | 并入 | 说明 |
|---|---|---|
| `gen_tex_top_spd.poly_sdf` / `seg_distance` | `detail_tex.polygon_sdf` / `segment_distance` | 与 `gen_tex_side_fwd_pod` 的同名算子合并；对拍覆盖两处 |
| `gen_tex_side_fwd_pod` 的 `groove/slot/louver/rivet/pad_up` | `detail_tex.relief_*` | 统一的 `purpose` 必填接口；算法逐位保留 |
| `gen_tex_*` 的 R/G/B 写入 | `detail_tex.Channel` / `compose_rgb` | 中性值、限幅、取整方式显式化 |
| `gen_tex_*` 的两尺度差 | `detail_tex.two_scale_difference` | 宽-窄模糊差，输出仍由调用方限幅 |
| `gen_tex_hull_emissive._save_emissive` | `detail_decal.pack_emissive` | 去掉落盘，返回 RGB 数组 |

## 3. 实现期与清单的差异

| 原计划 | 实际做法 | 理由 |
|---|---|---|
| `detail_decal` 纯 PIL | 引入 numpy 仅用于警示条超采样与条码 RNG | 与 `gen_tex_side_eng.hazard` 的逐像素对拍需要同一套网格；文本/矢量仍是 PIL |
| `detail_tex` 一个文件 | 按职责拆成 `detail_tex`（投影/SDF/浮雕/模糊/通道）与 `detail_decal`（贴花/预览/自发光） | 原计划已预警超 400 行；拆分后 386 / 235 行 |
| `decalbake` 只支持项目轴 | `axis=` 参数化，`expected` 收计数/岛/法线断言 | 通用化同时保留原版全部断言（对拍 8 例） |
| `maskrender` 特征点写死六点 | `feature_points(groups, specs)` 收 `min_tip/max_tip/bbox_center/max_axis` | 项目六点作为 spec 数据；算法可复用 |
| `rigkit` 一个文件 | 拆成 `rigkit`（装配原语）+ `rigcheck`（枢轴证据/行程干涉） | 返工要求；`rigcheck --selftest` 含 4 个反向探针与正确装配对照 |

## 4. 已知边界（不是缺陷，交付时要说明）

| 项 | 现状 | 建议 |
|---|---|---|
| `pivot_report` 的「材质漂移」 | 用节点链接（Object/Normal vs Position/Normal）与物体矩阵判定，不跑着色器采样 | 需要像素级证据时，另渲一张同机位图比采样点 |
| `sweep_interference` 的角度区间 | 按 `steps` 离散采样，区间边界落在采样点上 | 细薄接触要把 `steps` 加大，或对可疑区间二次二分 |
| `bake_mirror_rotation` 的自动中心 | 镜像轴取 `mirror_object` 在该轴的位置，另一轴取 bbox 中点 | 与项目「绕 (X=0, Y=Yc) 转 180°」一致；其它轴组合需显式传 `center` |