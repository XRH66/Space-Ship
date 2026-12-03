# 返工单：MF1 · 返工 2（只一项）

> 主控：Claude（2026-12-02）。执行：DeepSeek（沿用本会话）。
> 返工 1 收下的：
> - 运动方向新公式；
> - 四项事实：热变色、气弹簧、线缆降级、积尘分粒径；
> - 坐标空间在「旋转 + 等比缩放 + 父级 + 镜像」下正确。主控复测：镜像圆柱、等比缩放加倾斜的球，误差都是 0。
>
> 只写 `docs/skill_distillation/staging11/rework2/`。主控的探针已放在那里：`lead_scale_probe.py`。用法：`blender -b --factory-startup --python lead_scale_probe.py -- <你的 space_probe.py 路径>`。

## 问题：非等比缩放时，在局部空间投影是错的

你的做法是把 `g` 换算到局部，在局部空间对局部法线做垂直投影，再按 M 换回世界。只有 M 是「旋转 × 等比缩放」时，这样做才保持垂直；非等比缩放时，局部空间里的垂直，换回世界后就不再垂直。你那个非等比用例是圆柱侧面沿自身轴拉长，侧面法线与拉长方向正交，恰好不受影响。

主控实测（存下的面属性按 M 换回世界后，和按世界法线 `normalize(M⁻ᵀ n)` 算出的真值比较）：

| 用例 | 结果 |
|---|---|
| 球，缩放 (1,1,3)，绕 X 转 30° | 512 面中 292 面偏差超过 5°，中位误差约 9°，**60 面方向朝上坡** |
| 球，缩放 (2,1,1)，自身绕 Z 转 45°，父级绕 Y 转 40° | 338 面偏差超过 5° |
| 等比缩放 / 镜像 | 误差 0 |

## 修法

在世界空间里算，再换回局部：
1. 世界法线：`n_w = normalize((M⁻¹)ᵀ · n_l)`。GN 里用 `Transpose Matrix` 或其它你验证过的办法；
2. `t_w = normalize(g − (g·n_w) n_w)`；
3. 存进局部（切向量按 M⁻¹ 变换）：`t_l = normalize(M⁻¹ · t_w)`。如果你认为直接存世界向量更好，说明材质那一侧怎么用，并实测。

同时：
- `flow_fields.md` §0.3 写明为什么要按法线和切向量分别变换，以及「Apply Scale 后两种做法等价」这个适用范围；
- 同类问题检查 §1.3 来流和 §1.4 运动方向：凡是方向和法线做点积或投影的地方，一律按上面的办法改。

## 探针与汇报

- 跑主控的 `lead_scale_probe.py`：四个用例 `max_err` 都 < 1e-4，`uphill = 0`；
- 你自己的 `space_probe.py` 五个用例回归，仍 < 1e-4。

```json
{"brief":"MF1-rework2","lead_probe":{"sphere_ns_tilt":0.0,"sphere_ns_parent":0.0,"cyl_mirror":0.0,"sphere_uniform_tilt":0.0,"uphill":0},"own_probe_regression":"pass","rows_fixed":["1.2","1.3","1.4"],"pycache":0}
```

交付后停下，等主控验收。
