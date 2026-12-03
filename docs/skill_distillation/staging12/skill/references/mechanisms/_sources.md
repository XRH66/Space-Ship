# 来源汇总（去重）

> 调研时所有引用都在这一张表里。等级口径见 §2；分歧见 §3；没有来源、只有推断的条目见 §4；需要回原文核的见 §5。

## 1. 来源表

| ID | 标题 | URL | 等级 | 提供什么 | 被谁引用 |
|---|---|---|---|---|---|
| S01 | google/filament `Materials.md.html`（引擎材质规范） | https://google.github.io/filament/Materials.md.html | 一手（厂商技术资料） | 导体/电介质底色表、metallic 二值、clearCoat / anisotropy / subsurface 参数定义 | `pbr_table` 铁/铝/钛/铜/黄铜/橡胶/木材/涂装 行；§4 逐位比对；§5 D1–D4 |
| S02 | physicallybased.info API（含 n/k 与来源指向 refractiveindex.info） | https://api.physicallybased.info/materials | 一手（测量数据库） | 20 种材料的底色/金属度/IOR/n,k；F0 由其 n,k 代入公式算得 | `pbr_table` 12 行；F0 公式 |
| S03 | refractiveindex.info（金属光学常数数据集） | https://refractiveindex.info/ | 一手（测量数据库）· **调研时未直读，仅经 S02 引用** | S02 的 n/k 的原始出处 | `pbr_table` 备注（不作为任何一行的独立依据） |
| S04 | BSSA《Heat Tint (Temper) Colours on Stainless Steel Surface Heated in Air》 | https://bssa.org.uk/bssa_articles/heat-tint-temper-colours-on-stainless-steel-surface-heated-in-air/ | 一手（行业协会技术资料） | 304 在空气中加热的色温表（290/340/370/390/420/450/540/600 °C）与影响因素 | `heat-tint.md`、`weld-haz.md`、`../semantics-details.md` 喷口行 |
| S05 | PMC7061111《Atmospheric Corrosion Analysis and Rust Evolution Research of Q235 Carbon Steel … Chengdu》 | https://pmc.ncbi.nlm.nih.gov/articles/PMC7061111/ | 一手（论文） | 锈层产物随时间的演化、15/90/180/365 d 的形貌、正背面差异 | `rust-uniform.md`、`rust-streak.md` |
| S06 | PMC9144796《Effect of HAc on the Metastable Pitting Corrosion of 304 SS in NaCl Solution》 | https://pmc.ncbi.nlm.nih.gov/articles/PMC9144796/ | 一手（论文） | 亚稳坑 2.5–5 µm、稳定坑 >10 µm、Cl⁻ 破膜与形核率 | `pitting.md` |
| S07 | HSCScience《Chemical Properties and Why They Matter》（转载 ISO 9223:2012 表） | https://hscscience.com.au/subjects/science/year9/materials/worksheets/lesson03-worksheet-03 | 三手（教学转载标准表） | 碳钢首年腐蚀速率分档 C2 1.3–25 / C3 25–50 / C4 50–80 / C5 80–200 µm | `rust-uniform.md` |
| S08 | 加拿大 NRC 出版物（ISO 9223 分类与锈层厚度换算） | https://publications-cnrc.canada.ca/eng/view/ft/?id=2280ef67-c478-440d-817e-6ebd1f6f4c99 | 一手（政府研究） | C5 档 [80–200] µm，与 S07 一致 | `rust-uniform.md`（交叉验证 S07） |
| S09 | US EPA《Air Quality Criteria / 颗粒沉积》文档 | https://nepis.epa.gov/Exe/ZyPDF.cgi/2000B511.PDF | 二手（政府技术文件，仅读到摘要段） | 沉积速度是粒径与表面朝向的函数、朝天面最高 | `rust-streak.md`、`dust.md`、`soot.md`、`rain-streak-water-spot.md` |
| S10 | Exeter《Angular Dependencies of Soiling Loss on Photovoltaic Performance in Nigeria》 | https://ore.exeter.ac.uk/repository/bitstream/handle/10871/126783/ | 一手（论文，读摘要与结论段） | 积尘量随倾角变化：水平最多、趋竖直最少 | `dust.md` |
| S11 | NASA-STD-8739.4 Table 9-1（经 scribd / yumpu / fliphtml5 / rcgroups 四处转载；原 LBL 镜像已 404） | https://www.scribd.com/document/743248440/87394-9 | **三手**（多处转载一致，无一手可达） | 束径 6.4→19.1 / 12.7→38.1 / 25.4→50.8 / >25.4→76.2 mm | `../semantics-details.md` 线缆束行（**降级为推断**）；`_pbr_table.md` §5 D5 |
| S12 | ISO 3320:2013 摘要（缸径/杆径/面积比配对） | https://store.accuristech.com/nsf/products/preview/1869783 | 一手（标准，仅摘要） | 「为每一对直径规定标准面积比」——不提供具体数值表 | `../semantics-details.md` 液压缸行；§3 D6 |
| S13 | 液压缸选型科普页（φ≈1.46） | https://www.harsle.com/fr/hydraulic-cylinder-diameter-calculator/ | 三手 | 工业常用面积比 1.46 | `../semantics-details.md` §3 D6（只作线索） |
| S14 | JSTAGE《Interfacial Corrosion of Painted Steels and the Role of Metal Finishing》 | https://www.jstage.jst.go.jp/article/jcorr1991/43/8/43_8_448/_article | 一手（论文） | 涂装钢界面腐蚀从边缘/焊缝起；磷化钢为阴极碱性剥离，镀锌钢为阳极锌溶解加速 creep-back | `paint-chipping.md` |
| S15 | JSTAGE《An Electron Diffraction Investigation on the ASTM Copper Strip Corrosion Test》 | https://www.jstage.jst.go.jp/article/jpi1959/1/0/1_0_33/_article/-char/en | 一手（论文） | 铜变色来自 Cu₂O 薄膜的光干涉（非颜料着色） | `oxidation-darkening.md` |
| S16 | Unreal Engine 文档《双法线 + 清漆》（碳纤维） | https://dev.epicgames.com/documentation/zh-cn/unreal-engine/using-dual-normals-with-clear-coat-in-unreal-engine | 一手（厂商技术资料） | 碳纤维需要「清漆法线」与「织物法线」分离，否则读成塑料 | `pbr_table` 碳纤维行 |
| S17 | Hahn Gasfedern（气弹簧功能原理） | https://www.hahn-gasfedern.de/en/products/gas-springs/gas-springs-with-ballpoint-pen-principle | 一手（厂商技术资料） | 自容式液压气动系统、力作用在活塞杆截面上、免维护、无外接油路 | `../semantics-details.md` 液压缸行（气弹簧判据） |
| S18 | SUSPA《Lockline》气弹簧数据表 | https://suspa.be/wp-content/uploads/2022/06/SUSPA_Lockline_EN.pdf | 二手（检索摘要，PDF 未直读） | 筒径 22/28 mm、杆径 10 mm、行程 10–450 mm | `../semantics-details.md` §2 气弹簧行 |
| S19 | 光伏/地表积尘的风速-粒径研究（PMC10809320 一类） | https://pmc.ncbi.nlm.nih.gov/articles/PMC10809320/ | 二手（检索摘要，正文被拦截） | 小倾角下只有细尘被吹走，粗颗粒因质量大不易被吹走 | `../flow-fields.md` §1.3；`dust.md` |

**计数**：一手 13（S01–S06、S08、S10、S12、S14–S17；其中 S03 未直读）· 二手 3（S09、S18、S19）· 三手 3（S07、S11、S13）· 合计 **19**。（返工 1 后：S11 由二手降为三手，新增 S17–S19。）

## 2. 分级口径

| 等级 | 调研时的定义 | 能拿来做什么 |
|---|---|---|
| **一手** | 标准 / 论文 / 厂商技术资料 / 测量数据库 | 可以单独支撑结论 |
| **二手** | 政府或机构技术文件的摘要、权威教程、对标准的转载 | 可以定位一手；单独用时降级为「线索」 |
| **三手** | 论坛、博客、教学转载、厂商科普页 | **只能做线索，不能单独支撑结论** |

- S07 是三手（转载 ISO 表），所以 `rust-uniform.md` 里同时引了 S08 做交叉验证；两处数值一致才敢用。
- S13 是三手，所以 `../semantics-details.md` 只把它作为「另一种取法」并列，不当结论。

## 3. 分歧索引（两边都列，没有挑）

| 编号 | 分歧 | 位置 | 处理 |
|---|---|---|---|
| D1 | 铁底色：中性灰 vs 偏暖更暗 | `_pbr_table.md` §5 | 两值并列，按用途选 |
| D2 | 铝底色：0.807 vs 0.916 线性 | `_pbr_table.md` §5 | 两值并列 |
| D3 | 阳极氧化铝的金属度：0.8–1.0 vs 「只能 0/1」 | `_pbr_table.md` §5 | 推荐改 0 + 底层金属，改代码留待下一阶段 |
| D4 | 混凝土反照率：0.51 vs 常见 0.2–0.4 | `_pbr_table.md` §5 | 并列，默认取 0.35–0.45 |
| D5 | 线束固定间距：绑扎表 vs 竖井 450 mm | `_pbr_table.md` §5 | 说明是两套标准、对象不同 |
| D6 | 杆/缸径比：0.447–0.707（面积比系列）vs 0.561（φ≈1.46） | `../semantics-details.md` §3 | 两档并列，同件内不跨档 |

## 4. 没有来源、只有推断的条目（30 条，可逐条否）

| # | 条目 | 依据（为什么这么推） |
|---|---|---|
| 1 | 划痕方向 = 相对运动方向 | 摩擦学基本模型 + 翻边形态 |
| 2 | 磨亮机理 = 压平微凸体 + 磨除氧化膜 | 抛光定义 |
| 3 | 漆膜总厚 60–150 µm | 工业涂装常见量级 |
| 4 | 冲击凹坑唇高 = 坑深 20–40% | 塑性流动体积守恒 |
| 5 | 点蚀孔轴 ≈ 局部法线 | 局部电化学电池与宏观流向无关 |
| 6 | 铜失泽色序（粉金→棕→紫→蓝→灰绿） | 薄膜干涉随厚度推进 |
| 7 | 油膜厚 1–50 µm | 浸润膜量级 |
| 8 | 雨痕尺度（宽 2–30 mm、硬边 0.5–3 mm） | 目测经验 |
| 9 | 烟熏热泳项 1 m 量级衰减 | 热泳力 ∝ ∇T |
| 10 | 清漆老化（泛黄/粉化）机理 | 涂料老化常识 |
| 11 | 锈流尺度（宽 2–20 mm、长 0.1–2 m） | 建筑立面经验 |
| 12 | 焊痕 HAZ 宽 1–10 mm | 热输入与板厚量级 |
| 13 | 管路弯曲半径 ≥1.5D | 领域常识（标准原文未取） |
| 14 | 螺栓间距 5–8 倍直径 | 法兰密封经验 |
| 15 | 散热鳍片间距 5–10 mm（自然对流） | 边界层厚度量级 |
| 16 | MLI 层数 10–25、单层 25–50 µm | 常见航天 MLI 量级 |
| 17 | 减震器杆/筒径 0.4–0.6 | 结构常识 |
| 18 | 对接导向锥半角 15–30° | 结构常识 |
| 19 | 天线 f/D 0.3–0.5 | 抛物面常见值 |
| 20 | 走线槽支架间距 300–600 mm | 安装经验 |
| 21 | 随机化表全部振幅 | 按公差/工艺量级推，实施时按 spec 重定 |
| 22 | `pbr_table` 铸铁行 | 按铁降明度 |
| 23 | `pbr_table` 锈行（IOR 1.9–2.3） | 氧化铁光学常数 |
| 24 | `pbr_table` ABS 行（IOR 1.54） | 塑料族 1.49–1.58 取中 |
| 25 | `pbr_table` 碳纤维行 | 深色 + 清漆做法（S16 只给了做法，没给数） |
| 26 | `pbr_table` 木材风化行 | 由清漆木去饱和推 |
| 27 | `pbr_table` MLI 行（数值） | 材质身份成立、光谱未取 |
| 28 | 熔焊 HAZ 色带宽度分档（0.5–3 mm/档） | 温度场梯度 |
| 29 | 「先做满再抠」的减法脏污流程 | 净积累 = 沉降 − 清除 |
| 30 | `../flow-fields.md` 除 §1.2 外的六行节点链 | 按内置节点能力组合，未实测 |

## 5. 需要回原文核的（[待核]，不算推断也不算查证）

- **NASA-STD-8739.4 绑扎间距原表**（S11 已降为三手：四处转载数值一致，但原标准 PDF 取不到；`../semantics-details.md` 与 `_pbr_table.md` 两处都已同步降级）。
- **ISO 3320 的 φ 系列数值表**（S12 只读了摘要；φ=2 / 1.25 是由「标准面积比」这一概念推的，不是我读到的表）。
- **ASME B31.3 弯曲半径条款**（未取到）。
- **Kapton / 镀铝膜的太阳吸收率与发射率**（未取到 ESA 页面，403）。
- **Ra→PBR roughness 的换算**（行业没有唯一约定，调研时没做这个换算，粗糙度直接按表面状态给区间）。

## 6. 没有做的事（来源纪律）

- 没有下载、搬运任何人的贴图；只取规律与数值。
- 没有长段引用：正文引文都改写成自己的话，最长的一处是 8 个字的色名。
- 没有把三手来源单独当结论：S07 有 S08 交叉，S13 只并列。
