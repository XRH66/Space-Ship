# 2026-11-27 通宵自主迭代任务规划（现有 6 大核心总成标准件封版 + 08 标杆级细节与材质）

> 制定时间：2026-11-27 08:49（America/Los_Angeles）　主控：Antigravity　执行：DeepSeek（`dsh-cli`，单次薄单、最多 2 路独立会话并行）
> **硬边界**：今晚**不开新坑**（未动工的 `TRS` 护盾翼与底部着陆雪橇暂缓），只把现有已动工的 **6 大核心总成**逐件打磨至 `08` 标杆级几何细节 → 封存标准件 `.blend` + 更新文档 → 按 `08` `m6_std` 标准服役材质体系上材质并全船合龙送显。

---

## 一、执行铁律（每件强制闭环）

1. **一次只派一小块明确任务**（避免 DeepSeek 注意力分散）：每张派活单 ≤ 4–5 条聚焦目标 + 冻结清单 + 精确坐标。
2. **闭环节奏**：主控看图分析 → 写薄单 → DeepSeek 无头构建与 5 机位出图 → 主控复核审计（`nonmanifold == 0, degenerate == 0, bad_slots == []`）+ 逐图肉眼审查 → 存代码快照 `modules/versions/` → 全船合龙送显 GUI（`tools/gui_open.py`）→ 更新 `ProjectStatus.md` / `TASK_LEDGER.json` → 下一单。
3. **风格与工艺红线**：严守 D033（反百叶窗同质化）、D034（`Design.jpg` 三级缝隙粗细 150–450 mm / 25–45 mm / 6–15 mm + 70–75% 干净绷紧折面）、D035（X 型四斜置尾推进器 + 分体夹心 `A1.A` 舱 + 连续纤长橙肩梁）、D036（全景三面通透驾驶舱）、D037（窗台去大倒角 + 驾驶舱英雄级细节）。

---

## 二、逐件任务清单与迭代路线

### 阶段 A：收尾当前在跑双路基础版（已完成 ✅）
- [x] **A1 · `B2_cockpit` v1**（已完成，6 件 / 17,288 tris / 非流形 0 / 退化 0，快照 `modules/versions/cockpit_v1.py`）：5 层嵌套全景驾驶舱基础（深炭 A/B 柱窗框 + 35 mm 平整前/侧熏黑玻璃 + 舱内壁/控制台/双排驾驶员座椅 + 橙色管状防撞护杠 `FWD_jaw`），已合龙 `ship_assembly_v8`（108 正式件 / 204,784 tris / 0 nm / 0 degen）并重启刷新 GUI。
- [x] **A2 · `B5_pod_duc` v1**（已完成，6 件 / 8,740 tris / 非流形 0 / 退化 0，快照 `modules/versions/pod_duc_v1.py`）：前外挂 `A1.A` 橙舱 + 前置双层竖排 `DUC` 深进气涵道 + 腰部 3 块深炭竖向厚重装甲货舱块，已合龙 `ship_assembly_v7`/`v8`。

### 阶段 B：逐件精细化升级至 `08` 白模标杆精度（一件接一件，每件 1–2 轮薄单）
- [x] **B1 · `B2_cockpit` v2（驾驶舱英雄级细节轮，D037 ✅）**：
  - 10 对象 / 22,276 tris / 非流形 0 / 退化 0（快照 `modules/versions/cockpit_v2.py`）：顶檐双探照灯组 + 低矮管状安全护栏/前唇压条/角部示廓灯 + 肩下外挂机械长杆/齐平传感盒/RCS 簇 + 下颌深凹光电与双管传感舱 `FWD_sensor_01`；
  - 已封存标准件 `build/epochs/std_B2_cockpit_clay.blend`。
- [x] **B2 · `B5_pod_duc` v2（前 `A1.A` + `DUC` + 腰部货舱细节深化 ✅）**：
  - 18,480 tris / 非流形 0 / 退化 0（快照 `modules/versions/pod_duc_v2.py`）；顶部吊耳内收至 `X≤5.85, Z≤3.15`；精修三级细刻槽、角部快拆锁扣、`DUC` 螺栓法兰与货舱块跨接液压管；
  - 已封存标准件 `build/epochs/std_B5_pod_duc_clay.blend`。
- [x] **B3 · `FWD_wedge` v6（舰首悬挑肩梁 L3 细节深化 ✅）**：
  - 12 对象 / 14,274 tris / 非流形 0 / 退化 0（快照 `modules/versions/fwd_wedge_v6.py`）：三级细工艺盖板与窄短排气狭缝、肩梁外颊系留耳座/承力肋条、规整螺栓排，保持 70%+ 橙甲干净绷紧；
  - 已封存标准件 `build/epochs/std_B1_fwd_wedge_clay.blend`。
- [x] **B4 · `ENG_housing` v7（尾部 X 型推进器 + 分体夹心 `A1.A` 舱 L3 细节深化 + 全套科幻喷口与能量内核结构 ✅）**：
  - 19 对象 / 32,722 tris / 非流形 0 / 退化 0（快照 `modules/versions/eng_housing_v7.py`）：上斜置 8 瓣交叠装甲矢量喷口 + 液压作动连杆 + 磁约束环 + 发光等离子芯；下斜置八角钟形喷管 + 能量锥芯；外侧 `A1.A` 1.15m 深矩形 2D TVC 偏转板喷口 + 散热导流鳍片 + 发光等离子栅芯；
  - 已封存标准件 `build/epochs/std_B1_eng_housing_clay.blend`。
- [x] **B5 · `SPD_keel` v3/标准版（中轴脊柱 L3 复检通过 ✅）**：
  - 单侧 20 对象 / 28,412 tris / 非流形 0 / 退化 0，已与 `FWD_wedge` v5b / `ENG_housing` v6 无缝合龙；
  - 已封存标准件 `build/epochs/std_B1_spd_keel_clay.blend`。

### 阶段 C：全船白模标准版封存 & 文档同步（里程碑 #1 ✅）
- [x] **C1 · 全船白模标准件合龙**：已封存 **`build/epochs/ship_core6_epoch1_clay_done.blend`**（116 正式网格 / 252,228 tris / 非流形 0 / 退化 0），无头重开复验通过，4 机位 1600×900 高清图已落盘并送显实时 GUI。
- [x] **C2 · 阶段文档与台账同步**：已更新 `ProjectStatus.md`、`WorkLogs/WorkLog202611270945核心6总成白模标准版封版.md` 并完成里程碑 #1 本地 `git commit`。

### 阶段 D：对标 `08` `m6_std` 标杆推进全船 6 大总成标准服役材质（几何 100% 冻结）
- [ ] **D1 · 抽离/复用 `08` 材质节点体系**（`modules/mat_ship_core.py`）：
  - 在 `ship_core6_epoch1_clay_done.blend` 副本上作业（几何严格冻结、逐件 `nonmanifold=0` 门禁）；
  - 为 `M_Orange`、`M_Gunmetal`、`M_Black`、`M_LabelGrey`、`M_Glass_Canopy`、`M_Emissive_Core`、`M_RedLamp` 统一升级至 `08` `m6_std` 同档重工物理着色器（逐件烤漆色差、AO 缝脏、凸棱冷钢磨损、蒙皮微张力与粗糙度反光差、熏黑多层反光装甲玻璃 + 喷口钛金属热回火蓝紫铜渐变 + 仪表微发光）；
  - **科幻引擎能量喷射尾焰（独立可开关集合 `FX_THRUSTER_PLUMES`）**：采用 Cycles 双层混合方案——内层锐利渐变发光核（白热 → 电光青蓝，高 Emission 25–40 + 噪波扰动）+ 外层 `Principled Volume` 体积等离子尾焰锥（噪波丝缕密度 + 尾端自然消散）+ 合成器 `Glare (Fog Glow)` 镜头辉光，一键可切换「开机喷射 / 停机展示」；
  - 补充核心区结构对齐程序化贴图/标识（前/尾 `A1.A` 标、警示斜纹、关键区 45° 工艺浮雕与螺栓定向油渍，全部 `pack()` 打包）。
- [ ] **D2 · 全船标准服役材质封版（里程碑 #2 + 本地 `git commit`）**：
  - 归档 **`build/epochs/ship_core6_epoch2_textured.blend`**（无头重开复验 + 贴图全 packed）；
  - 渲染 4 机位 + 驾驶舱/尾引擎/腰部特写高清 Cycles OPTIX 成品图，送显实时 GUI。

### 阶段 E：全船 6 大总成战损标杆版（在 `epoch2_textured` 只读副本上无损叠加，零几何改动）
- [ ] **E1 · 按构件作业用途、迎流走势与结构脆弱点定制全船战损**（`modules/mat_ship_core_damaged.py`，对标 `08` `m6_damaged`）：
  - **75% 保持干净服役面，25% 叙事焦点战损**（绝不乱撒脏斑）：
  - 舰首顶甲与驾驶舱顶檐前缘：迎流单向掠射擦伤、微崩漆露底漆与冷钢、防撞护杠刮蹭；
  - 前 `A1.A` 舱与 `DUC` 进气唇口：迎流碎石/动能弹片崩边、进气口下方微烟熏；
  - 中段 `08` C 壳：完整保留已封版 `m6_damaged` 标杆（掠射熔槽、`REP-04` 鱼鳞焊补板、连接颈湿亮黑油渗漏）；
  - 尾部 X 型斜置推进器与分体 `A1.A` 尾舱：喷口/腰槽热回火变色、排热烟熏拖尾、液压管接头微油渍与尾箍擦痕。
- [ ] **E2 · 全船战损版封版与通宵收工总览（里程碑 #3 + 本地 `git commit`，绝不 push）**：
  - 归档 **`build/epochs/ship_core6_epoch2_damaged.blend`**（无头重开复验 + 贴图全 packed）；
  - 渲染 4 机位 + 驾驶舱/尾引擎/腰部 3 张特写高清 Cycles OPTIX 成品图，送显实时 GUI；
  - 写通宵收工总报告 `WorkLogs/WorkLog20261128*通宵收工总报告.md`，更新 `ProjectStatus.md` 与 `Index.md` 后进入待命。
