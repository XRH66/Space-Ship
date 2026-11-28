# WorkLog R2 · FWD_shell v7a 交付（D040 保角折面橙甲 + 侧颊）

- 日期：2026-11-27 21:37（America/Los_Angeles）
- 派单：`briefs/R2_fwd_shell_v7a.md`；依据 `DECISIONS.md` D040、`WorkLog202611271940…` §3.4A/B、§4.2(2)、§6 R2
- 只改：`modules/mod_B1_fwd_wedge.py`；新增只读校验 `tools/checks_B1_fwd_wedge_v7a.py`
- 冻结未动：`FWD_bow_wedge_01` 驾驶舱开放口（顶檐/窗台/后隔墙）、`FWD_core_fwd_01`、`FWD_core_mid_01`

## 1 构件与坐标（`spec.FWD_SHELL_V2`）

| 构件 | 范围 | 做法 |
|---|---|---|
| `FWD_deck_fwd_01` | Y -17.55..-10.20 | 冠/边切/平台/外坡四带，D1/D2 分两段软折脊贴合；三带间 25/20 mm 缝 |
| `FWD_deck_fwd_02` | Y -10.20..-6.20 | 内沿 2.68；后端 15° 后倾台阶面；四带 |
| `FWD_deck_aft_01` | Y -6.20..+4.50 | 按凹角拆 3 凸块（-1.02 / 1.46 各 25 mm 缝）；平顶 + 20° 外坡；内沿 2.68/2.33/2.28 台阶 |
| `FWD_deck_aft_02` | Y +4.50..+7.90 | 内沿 2.28；外廓 X=4.74 到 7.26，65° 切到 (7.90, 3.34) |
| `FWD_cheek_01` | Y -17.20..-6.20 | 内倾 11° 落唇口 3.25；`-17.20..-16.30` 唇口抬到 3.95 给工具杆让位；卡箍 C 段局部内收 0.10 |
| `FWD_shell_details_01` | — | 铰链检修盖、传感盒、2 快拆盖、2 组 5 道排气狭缝、1 长条维护盖 |

倒角：`BEVEL` `limit_method='WEIGHT'`（软折脊 35 / 硬折脊 60 / 缝边 20 mm）+ `WEIGHTED_NORMAL`，应用后仅 `dissolve_degenerate(2e-4)`（不做 remove_doubles，避免贴合面被并成非流形）。

## 2 验收数据（无头命令见下）

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v7a --render
```

| 指标 | 要求 | 实测 |
|---|---|---|
| tris（单侧） | ≤ 28,000 | **9,310** |
| nonmanifold | 0 | **0** |
| degenerate | 0 | **0** |
| bad_material_slots | [] | **[]** |
| 俯视保角外廓偏差 | ≤ 0.10 m | **max 0.060**（除 7.26/7.90 两处 0.060 为倒角内缩） |
| Y=-6.20 台阶高差 | 0.47 ± 0.03 | **0.476**（5.2808 / 4.8048） |
| 后端 Y | ≤ 7.95 | **7.90** |
| 与 `std_B2_cockpit_clay.blend` BVH（新构件） | 0 | **0**（甲板/侧颊/细节件；`FWD_bow_wedge_01` 接缝除外） |

`tools/checks_B1_fwd_wedge_v7a.py` 只读打开 B2 样件比对：新构件零相交；`FWD_core_fwd_01`（55 处，与工具杆/下颌/传感舱）与 `FWD_bow_hardware_01`（26 处，与工具杆）为 R0 白名单 `("FWD_wedge","CPK_cockpit")` 登记的既有接口，本轮按派单冻结未动。

## 3 交付

- 样件：`build/samples/fwd_wedge_v7a.blend`
- 四视图 + 近景/截面：`renders/sample/fwd_wedge_v7a_{side,top,front,oblique,close,section}.png`

## 4 说明 / 遗留

1. 块壳 `_block_shell` 顶面在 -17.55 后压到 4.786→4.70（与新甲板底留 20 mm 暗缝），驾驶舱后墙前脸未动。
2. 甲板分带之间为真实缝（冠/边切 25 mm、边切/平台 20 mm）；`aft_01` 块 B（Y -1.0..-0.5）外廓 5.57→4.80 段按平顶收口（无外坡），避免 0.5 m 窄外坡带产生退化。
3. 侧颊让位缺口（-17.20..-16.30 唇口 3.95、卡箍 C 内收 0.10）为派单「侧颊避让」要求的真实清隙，BVH 实测 0。
4. 旧 `FWD_waist_truss_01`/`FWD_bow_hardware_01` 保留未改几何（R2 范围外）。
