# B0 · 08 模块 v12：按主控给的代码架构重构（同会话，接 v11）

主控（Claude）定代码思路，你按这个架构实现。**不要换思路**；某条做不到就停下写原因，不要绕开。

## 0. 为什么重构（v11 的问题都是同一个病）
老大在 GUI 里看 v11：检修门脱离壳面、门洞露黑；内部肋顶端冒出壳外像钩子；铰座、顶纵梁悬空；正视叠在一起、倾斜交叉；楔形头褶皱；门区一块异色矩形。
**根因**：每个 `build_*` 自己算坐标，大量写死的数（`build_hatch` 里的 `3.345, 6.405, sx_surf(5.0, z)`，`build_hatch_hw` 里的 `1.85, 2.45, 1.30, 2.58`），截面一改，各件不再对齐。另外 D017 把俯视斜收套到整截面（深度随 Y 变），所以正视各站截面错位成斜线——这条主控认错，v12 截面沿 Y 恒定。

## 1. 架构：一个截面对象 + 一个放置 API + 一个全局裁切器
所有几何只能通过下面三样生成，**模块里不许再出现写死的世界坐标**（尺寸常数只能来自 spec 或本节定义的派生量）。

### 1.1 `Section`（XZ 平面，+X 半边，沿 Y 恒定）
```python
class Section:
    def __init__(self, spec):
        # 外廓 8 点：spec.MID08['shell_profile_px'] → x = x_out - front_frac(px)*D, z = front_z(py)
        # D = 恒定壳深 = mid08_depth(618)（俯视后段 1.71 m）
        # 关键：把肩折点、下折点的 z 强制吸附到对应结构缝的 z（肩缝 z、band 缝 z），
        #       让「截面折线 = 缝位」，明暗分界与缝重合
        self.outer = [...]            # 闭合前的开口折线：上唇口 → 上斜面 → 外立面 → 下斜面 → 下唇口
        self.facets = {'lip_up':(i,j), 'slope_up':(i,j), 'face':(i,j), 'slope_lo':(i,j), 'lip_lo':(i,j)}
    def offset(self, d) -> list        # 沿内法向等距（斜接），d>0 向壳内
    def at(self, facet, u, depth=0.0) -> (x, z, nx, nz)   # facet 上参数 u∈[0,1]，再沿内法向偏 depth
    def z_to_u(self, facet, z) -> u
    def band(self, facet, z0, z1, d0, d1) -> polygon      # 该 facet 上 z0..z1 段、厚度 d0..d1 的截面四边形
```
- 壳外表面 = `outer`；壳内表面 = `offset(shell_t)`；内衬 = `offset(shell_t+liner_gap)` 到 `offset(shell_t+liner_gap+liner_t)`；肋 = `offset(shell_t)` 到 `offset(shell_t+0.18)`
- 所有截面件 = `Section` 派生的多边形 × `extrude_y(poly, y0, y1)`

### 1.2 放置 API（面上安装件只用这个定位）
```python
def place_on(facet, y, z, depth=0.0) -> Matrix   # 原点在壳外表面该点，Z 轴 = 外法向，X 轴 = +Y
def surface_patch(facet_list, y0, y1, z0, z1, d0, d1) -> mesh   # 跨折线的面板（门板、叠板）沿截面折弯
```
- 检修门：`hole = surface_patch(['slope_up','face'], hatch_y, hatch_z, -0.01, shell_t+0.01)` 从对应外板布尔减；门板 `= surface_patch(同范围内缩 8 mm, d0=0.02, d1=0.02+0.04)`（下沉 0.02、厚 0.04）；窗、锁、螺栓全部 `place_on` 到门板上。**门洞尺寸 = 门板 + 8 mm 缝，不许有更大的开口或补板**（v11 那块异色矩形就是多出来的补板，删）
- 08、警示纹、铭牌、螺栓、凸台同样 `place_on`

### 1.3 Y 方向布局 `Layout`
```python
Y_FRONT, Y_REAR       # 来自 outline_px 前缘 / 后缘
RIBS = linspace(Y_FRONT + 0.3, Y_REAR - 0.3, n)   # n 取使间距最接近 rib_pitch 的整数
MOUNTS = RIBS[1::2]
Y_HEAD = (y(418), y(505))   # 楔形头
```

### 1.4 全局裁切器 `clip_to_silhouette(obj)`
- 用侧视 `outline_px` 沿 X 拉伸成棱柱，对**每一个**对象做 intersect（或 bmesh bisect 一组平面）。前上长斜切、后上切角都由它统一完成，各 builder 不再自己切
- 楔形头：只有上斜面 + 上唇口被斜切面切掉；截面其余部分沿 Y 不变。内部件同样过裁切器，所以肋 / 纵梁在楔形头段自然变短，不会冒出

## 2. 零件清单与父子关系（每件必须贴住父件）
| 对象 | 由什么生成 | 父件（接触） |
|---|---|---|
| 外板 up / mid / shoulder / band1 / band2 | `Section.band(facet, z0+seam/2, z1-seam/2, 0, shell_t)` × extrude_y | — |
| 凸起叠板 raise | `surface_patch(['slope_up'], Y_HEAD, ..., -stack1_h, 0)`，单一对象；它下面的壳面保留，不许两层面共面 | shoulder |
| 前 / 后端框 | `outer` 与 `offset(0.25)` 之间的开口环 × 厚 shell_t，在 Y_FRONT / Y_REAR | 外板 |
| 内衬 | 见 1.1 | 肋 |
| C 形肋 | 见 1.1，厚 0.08，在 RIBS 每站 | 外板内表面 |
| 上 / 下斜面纵梁 | `Section.at('slope_up'/'slope_lo', 0.5, shell_t+0.18)` 处 0.12×0.12 方管，Y_FRONT..Y_REAR | 肋 |
| 设备舱 | `bay_px` → 用恒定 D 换算的截面多边形 × extrude_y；检修格、百叶 `place_on` 到舱外侧面 | 肋 |
| 竖撑 | 舱内侧竖向方管，在 RIBS 每站 | 舱 + 肋 |
| 加强筋 | `Section.band('face', ..., shell_t, shell_t+0.06)` 分段 | 外板 |
| 铰座 | 轴沿 Y 的圆柱，长 0.4，圆心 = `mount_px` 换算，在 MOUNTS 每站 | 肋 + 舱 |
| 三角撑 | 舱底与 `slope_lo` 内表面之间，在 RIBS 每站 | 舱 + 肋 |
| 唇口护条 | `lip_lo` 端头 0.1×0.1，Y 全长 | 外板 |
| 门 / 窗 / 锁 / 螺栓 | 见 1.2 | 门洞所在外板 |
| 08、警示纹、铭牌、螺栓排 | `place_on` | 外板 |
| 端盖 | 自身截面同比例，`cap_profile_px` 切角 | 连接颈 |

## 3. 冻结
side 机位外观同 v10b / v11：08、警示纹、缝与螺栓排、3e 切角与三角缺口、端盖外观、左下角板、检修门在 side 里的样子。用 `tools/diff_mid08_v11.py` 同口径比对 v10b。

## 4. 自动校验（写进 `tools/checks_mid08_v12.py`，全部打印进 DSH_RESULT，任一不过不许交）
1. **写死坐标扫描**：对模块源码做正则，`build_*` 函数体里出现的带小数点字面量，除 0.5 / 1.0 / 2.0 和 `*_t / *_w` 这类命名常数外，列出来——应为 0
2. **包络**：每个内部件的所有顶点在 `Section.outer` 与 `offset(shell_t)` 围成的壳腔内（XZ 投影），且在侧视剪影内
3. **接触**：按第 2 节父子表，每件与父件最近距离 ≤ 2 mm（BVHTree.overlap 或 find_nearest）
4. **不共面重叠**：任意两件不许有重合面（重叠检查照旧）
5. **正视干净**：正视正交图里，同一截面线不许出现两条以上相距 < 0.05 m 的平行轮廓（检测「叠在一起」）
6. 截面折点 z 与肩缝 / band 缝 z 差 ≤ 5 mm
7. side 像素差（冻结区 < 3/255）、`outline_px` 外像素 = 0
8. 材质 6 种：M_Orange、M_Gunmetal、M_Black（窗玻璃 / 深孔）、M_White、M_LabelGrey（铭牌）、M_RedLamp（端盖与主体之间顶部 2 个小红灯）
9. 审计：非流形 / 退化 / 缺材质 0

## 5. 交付
先存快照 `modules/versions/mid08_v11.py`（若已存则跳过）。输出 `mid08_v12`。出图：`_compare`、`_front`（参考正视并排）、`_inner`（同灯）、`_oblique`、`_close`（检修门近景，斜 30°）、`_diff`。

## 6. 汇报（≤ 15 行）
架构是否按 1.1–1.4 落地（列出类 / 函数名）；校验 1–9 数字；做不到的及原因；图路径。
