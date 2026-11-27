# 派活单 B1 · 全船总成级白模 + 剪影对位（G2）

你是执行者。目标：用简单但**位置和外形对的**体块，把全船 10 个总成摆出来，和参考图三视剪影对上。这一步不做细节。

## 必读
- `spec.py`（坐标、L/H/W、`t_of_px` / `z_of_px`、STATIONS）
- `docs/COMPONENT_TREE.md`（10 个总成、48 个节点各是什么）
- `AGENTS.md` 的「证据纪律」——这一单最重要的规矩：**数值必须工具实测，形态判断必须画在图上**
- 参考图 `spaceship_3view.jpg`；三视区域：俯视 x62–895/y55–374，侧视 x64–898/y458–695，正视 x960–1314/y454–698（船头朝左）
- 可复用：`tools/extract_contours_v2.py`、`ref/measured_v2.json`、skill `scripts/` 下的 `silhouette_iou.py`、`ref_trace.py`、`bodies.py`

## 只许写
`tools/measure_assemblies.py`、`modules/mod_B1_blockout.py`、`gate/assemblies.json`、`renders/blockout2/*`、`build/samples/blockout_v1.blend`。不碰其它文件，不碰 `spec.py`（需要改 spec 的数写进 `gate/assemblies.json` 的 `spec_proposals`，我来改）。

## 步骤
1. **量**（`tools/measure_assemblies.py`）：对每个总成，在它能看到的视图里用颜色阈值 / 边界扫描量出像素包围盒，换算成世界坐标（t 区间、Z 区间、半宽 X 区间）。写进 `gate/assemblies.json`：每项 `{id, views:{side:[x0,y0,x1,y1],top:..,front:..}, t:[..], z:[..], x:[..], method:"..", confidence:"实测|目测|推断"}`
2. **画**：把每个总成的框画回三个视图上（每总成一种颜色，框旁写 id 和类别），存 `renders/blockout2/assemblies_overlay_{side,top,front}.png`。看不准的写「待核」，不许猜着画实线
3. **建**（`modules/mod_B1_blockout.py`，`build(ctx)`）：每个总成 1–3 个体块，对象名 `<总成>_blk_<nn>`，只建 +X 侧再加 Mirror 修改器（X 轴，不应用）。体块要用两视剪影放样（`bodies.py` 或折面），不要全是长方体：舰首楔形、驾驶舱斜窗、尾部方箱、外挂舱、护盾翼（**悬挑，与主体之间留空，靠 2–3 根支臂连接，不许连成实心块**）。材质用 `M_Clay` 灰
4. **对**：用 `tools/run_module.py` 跑（它会审计并出图；如果它不支持正交对比，就在你的 measure 脚本里另写对比，不要改 run_module 的已有行为），再出三视正交剪影与参考剪影的叠图 `renders/blockout2/iou_{side,top,front}.png`（参考红、模型青、重合白），算每视 IoU
5. **六个特征点**（G2 判据，误差 ≤ 2% L = 0.92 m）：舰首尖端 / 驾驶舱窗前沿 / 俯视圆形结构圆心 / 尾部主喷口面 / 侧甲最外缘 / 外挂舱前缘。各自在参考和模型上的位置、差值，写进 `gate/assemblies.json` 的 `g2`

## 运行
`X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe -b --factory-startup --python tools/run_module.py -- modules/mod_B1_blockout.py blockout_v1`
不要碰 GUI Blender。同一个错改两次不行就停下汇报。

## 最终只回复（≤ 25 行）
文件路径；三视 IoU；六特征点误差表；哪些总成是「待核」以及原因；需要改 spec 的数；至少 2 条可能有问题的地方。
