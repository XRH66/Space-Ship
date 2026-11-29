# build/export/ 独立分享导出包

> 更新：2026-11-29 07:55（America/Los_Angeles）

本目录存放**可直接单文件发送给外部/群友打开渲染**的独立压缩 `.blend` 成品包（所有贴图全量打包、零外部库依赖、零绝对路径依赖）。

## 现行成品

| 文件 | 体积 | 校验与配置 |
|---|---|---|
| `SpaceShip_v11_Saturn_Packed.blend` | `34.77 MB`（压缩） | 与 `build/epochs/ship_v11_epoch3_final.blend` 字节级一致（SHA-256 前缀 `738e811ea3339b09`）；`238` 对象 / `32/32` 贴图全 packed / `0` 外部库 / `0` 空图 / `10` 条有效运动 Action |

## 接收方打开与渲染说明

1. **推荐版本**：Blender **4.5 LTS** 或更新版本（Cycles + GPU / OptiX 推荐；本文件已内置 `AgX - Very High Contrast` 色彩管理与原生 `Glare` 眩光合成器，无需任何第三方插件）。
2. **开箱即渲**：默认活动机位 `摄像机`（`clip_end = 25000 m`，帧 `24`，`1:1` 像素比）可直接按 `F12` 渲染；输出路径已设为相对路径 `//render_out/`。
3. **Outliner 一键开关层**：
   - `08_HULL_LIGHTS`：暖金重工船体灯（15 灯具 + 34 实光）
   - `08_HULL_LIGHT_BEAMS`：局部体积探照光束域（Blender 4.5 Light Linking）
   - `ENV_01_DEEP_SPACE`：卡西尼级 3D 土星与冰环深空环境 + 统一单太阳主光
   - `01_HULL_CORE` .. `07_LANDING_GEAR`：飞船 8 大总成与 15 组 `PIVOT_*` 动画枢轴（含 20s 动画关键帧）
