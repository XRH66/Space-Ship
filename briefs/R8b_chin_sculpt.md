# 派活薄单：R8b · 精修下颌中央大黑板 `FWD_chin_front_01` + `FWD_aux_pod_01` 下倒角

> 依据：老大 GUI 截图实指问题（下颌中央 `|X|≤2.20` 是一整块扁平灰黑大方盒，很丑），对照正视参考 `gate/crops/ldg_fwd_front_crop.png`、`ref/views/front.png` 与 `Design.jpg`。

## 1. 写作用域与冻结

- **只改**：`modules/mod_B1_fwd_wedge.py` 中的 `FWD_chin_front_01`、`FWD_aux_pod_01` 下缘倒角、以及 `FWD_core_floor_01` 最前端（`Y < -16.80` 处收进或切斜，不露出平灰底面）。
- **100% 冻结**：`FWD_bow_wedge_01`、`FWD_deck_fwd/aft`、`FWD_cheek`、`FWD_core_wall`（`X=4.35`）、`FWD_core_deck`、`FWD_ring_frames` 全部不动；`FWD_sensor_01` 生根面（`|X|<=2.20, Z -0.58..1.15, Y=-17.495`）保持实打实承托不悬空。
- **禁止**：改 `spec.py`、`modules/ship_kit.py`、其他模块、读写 `.blend`。

## 2. 具体改法（对照 `gate/crops/ldg_fwd_front_crop.png` 正视）

1. **重构 `FWD_chin_front_01`（彻底消灭平灰大方盒）**：
   - **下颌橙色装甲围裙**（`M_Orange`）：`X 0..2.12, Y -17.65..-17.05, Z -2.85..-1.95`，底部外角 45° 大切角 `0.35 m`，正中做水平凹槽饰条与微倒角，与下方 `LDG_fwd` 保险杠台自然衔接；
   - **中央深凹公用设备舱**（`Z -1.95..-0.55`）：内凹 `0.25 m` 深炭机械背板（`M_Black` / `M_Gunmetal`），中央配独立凸起橙色检修门板（`M_Orange`, `X 0..0.95, Z -1.85..-0.75`，45° 切角 + 沉头锁扣），外侧 `X 1.00..1.58` 装 2 根竖向裸钢微管线 + 传感器盒（`M_LabelGrey` / `M_Gunmetal`）；
   - **双侧橙色竖向护肋**（`M_Orange`）：`X 1.65..2.08, Z -1.95..-0.55`，上下 45° 斜切，与外侧 `FWD_aux_pod_01` 之间留 `0.15 m` 清晰暗缝。
2. **精修 `FWD_core_floor_01` 最前端**：`Y < -16.80` 处底板前缘收平至 `Y = -16.80`（或做 45° 上斜切到 `Z = -2.85`），不再在正视图下颌下方露出一截平板灰砖。
3. **精修 `FWD_aux_pod_01` 轮廓**：保留 11 片横向百叶不变，外下角与前下棱补 `0.28 m` 45° 切角，打破方盒棱角。

## 3. 自测与验收

```powershell
X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 --python tools/run_module.py -- modules/mod_B1_fwd_wedge.py fwd_wedge_v7c --render
```
硬指标：`nonmanifold == 0`，`degenerate == 0`，`bad_slots == []`，闭合体积 `>8 m³` 块数 `== 0`，`tris <= 32000`；正视图 `renders/sample/fwd_wedge_v7c_front.png` 下颌中央清晰呈现橙色立体装甲围裙 + 深凹检修门与管线层，彻底消灭平灰大方盒。
