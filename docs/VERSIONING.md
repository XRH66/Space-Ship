# 版本快照与回退

> 2026-11-26 建立。之前反复出现「回退到第 N 版」但实际回不去的情况，根因是代码没有版本管理。

## 规则

1. **每次大改前先存快照**：`Copy-Item modules/mod_<名>.py modules/versions/<名>_v<N>_<描述>.py`
2. **回退就是复制回来**：`Copy-Item modules/versions/<...>.py modules/mod_<名>.py -Force`
3. 快照名带编号和一句话描述，不要只写 v1/v2
4. 快照只在关键节点存（形态确定、配色确定、结构确定），不是每改一个数字都存

## 全船里程碑与 `v11` Epoch 1–3 封版快照（2026-11-29 07:55 更新）

| 文件（`build/epochs/` 及 `build/export/`） | 状态 | 说明 |
|---|---|---|
| `build/epochs/ship_v11_epoch3_final.blend` | **Epoch 3 终版封存（只读里程碑）** | `34.77 MB` 压缩（SHA-256 `738e811ea3339b09`）；`238` 对象 / `32/32` 贴图全 packed / `0` 外部库 / `10` 条有效运动 Action；集齐 `v11` 8 总成 + 20s 动画 + 左舷法线修复 + 暖金船体灯 + Light Linking 体积光束 + 卡西尼土星 v7 + `AgX - Very High Contrast` |
| `build/export/SpaceShip_v11_Saturn_Packed.blend` | **单文件群友分享成品包** | 与 `ship_v11_epoch3_final.blend` 字节级完全一致，专供外部直接拖拽发送与开箱 F12 渲染（说明见 `build/export/README.md`） |
| `build/epochs/ship_v11_anim20s.blend` | **纯棚拍 20s 动画基线（只读）** | `44.95 MB` / `226` 对象 / 49 船体灯件 / `10` 条有效运动 Action（已清理 162 条恒定冗余 Action 并经方案 B 视口优化，不含太空环境） |
| `build/epochs/ship_v11_epoch2_damaged.blend` | **Epoch 2 战损标杆封版** | 8 总成 / 141 镜像网格 / 292,380 tris / 15 `PIVOT_*` / 5 级深灰 / 5 大区 4K SDF 细节 + 4 处单侧 Logo + 烤漆钢集装箱 + 船体灯全 packed |
| `build/epochs/ship_v11_epoch2_textured.blend` | **Epoch 2 标准服役封版** | 同上（`damaged=False`，干净服役状态） |
| `build/epochs/ship_v11_epoch1_clay_done.blend` | **Epoch 1 白模封版** | `v11` 8 总成白模标准版（0 非流形 / 0 退化 / 0 意外 BVH 穿插） |
| `build/epochs/_archive/ship_v10_*.blend` | 历史可回退 | D040 7 总成结构深化版（不含 R8 着陆滑撬与 R9 下探三货箱） |
| `build/epochs/_archive/ship_core6_*.blend` | 历史可回退 | 早期 6 总成通宵封版 |
| `build/epochs/_archive/mid08_epoch*.blend` | 历史标杆 | `08` 侧甲单件封版 |

> **历史归档路径（2026-11-29 终版整理，零硬删）**：旧 GUI 备份在 `build/gui/_archive/`（95 文件）、旧单件迭代与 R8/R9b QA 杂项在 `build/samples/_archive/`（118 文件）、旧里程碑与 `.blend1` 在 `build/epochs/_archive/`（20 文件）、旧成品与迭代渲染在 `renders/final/_archive/`（32 文件）、早期根部调试日志在 `renders/_archive_logs/`（10 文件）。

---

## 当前快照（2026-11-26 23:31 更新；08 小样走 `mid08_vN.py` 命名，不带描述，描述见 DECISIONS / briefs）

| 文件 | 状态 |
|---|---|
| `mid08_v13f.py` | **当前** ≡ `modules/mod_B0_mid08.py`，老大认可，白模封版 |
| `mid08_v13e.py` | v13f 基线（checks 里 import 它比对 `path_of`） |
| `mid08_v13c.py` | 老大定标准版，可回退点 |
| `mid08_v12.py` | D020 新架构首版，外观定版 |
| `mid08_v1–v4, v6–v11, v9_rewrite, v10b, v13, v13d` | 历史（缺 v5；v8 由 v7+3f 重建） |

快照命令（主控在 Git Bash）：`cp modules/mod_B0_mid08.py modules/versions/mid08_vN.py`。

## 08 材质线快照（2026-11-27 01:52 更新，对应 `docs/MID08_m6_materials.md`）

| 文件 | 状态 |
|---|---|
| `mat_mid08_m6.py` / `gen_mid08_maps_m6.py` | **当前标准服役标杆** ≡ `modules/mat_B0_mid08.py`、`tools/gen_mid08_maps.py`；对应快照 `build/epochs/mid08_epoch2_textured.blend`（6 张 4K 全 packed，sha256 `34c5887a291ac5b6`） |
| `mat_mid08_m6_damaged.py` / `gen_mid08_damage_maps_m6.py` | **当前战损变体标杆** ≡ `modules/mat_B0_mid08_damaged.py`、`tools/gen_mid08_damage_maps.py`；对应快照 `build/epochs/mid08_epoch2_damaged.blend`（8 张 4K 全 packed，sha256 `6f79a6465a9d85ae`） |
| `mat_mid08_m4.py` / `gen_mid08_maps_m4.py` | 含连接颈 4K 管线束与 5 项工艺细节的服役版（未含装甲 45° SDF 立体浮雕），可回退点 |
| `mat_mid08_m3.py` / `gen_mid08_maps_m3.py` | 混合架构首版（4K 几何对齐科幻微标 + 定向油渍） |
| `mat_mid08_m1.py`、`mat_mid08_m2.py` | 纯程序化早期探索（`m1` 噪波区间偏窄；`m2` `Brick` 投射成砖墙，已弃用） |

## 旧 mid_plate 线快照（已被 B0_mid08 取代，仅历史）

| 文件 | 状态描述 |
|---|---|
| `mid_plate_v56_trapezoid.py` | **当前**：梯形叠板（顶面小 18%）+ 沿长边真缝 + 百叶开洞 + 刻线铆钉 + 分层配色 |
| `mid_plate_v53_clean.py` | 矩形叠板（taper 0.992 几乎不收窄）+ 无切缝 |

## 已废弃的中间状态（不入库，仅记录）

| 版本 | 改了什么 | 为什么废弃 |
|---|---|---|
| v42-49 | 切角 / 真缝 / 多刀切 / 斜切 | 越改越碎，偏离参考图「大块为主」的规律 |
| v37 | 折线分块 cells | 引入过多分块，最终回到整块+开洞 |
| v33 | 黄金分割切分 | 缝太密，与参考图不符 |
