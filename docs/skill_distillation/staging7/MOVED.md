# MOVED（SK3-fix）

范围：只处理冷读报告 §6 那 10 处。通用篇只留规则 + 指针，读数落进案例篇；案例篇里已有同一读数的，只删通用篇这边。

| # | 读数 | 通用篇原位 | 案例篇落点 |
|---|---|---|---|
| 1 | 加密站离已有站 0.6 mm → 倒角自交 | `geometry-math.md` §4 | `case-gauntlet.md` 第 5 行（原有） |
| 2 | 夹紧法把两折点挤到 19.8° / 21.4° → 自交 | `geometry-math.md` §5 | `case-gauntlet.md` 第 6 行（原有） |
| 3 | 尾板没进求解 → 与下层 29 面相交 | `geometry-math.md` §6 | `case-gauntlet.md` 第 8 行（原有） |
| 4 | 铰座折面 18°–62° | `geometry-math.md` §7 | `case-gauntlet.md` 第 9 行（原有） |
| 5 | 离上一层前缘留净距 2.5 mm | `geometry-math.md` §7 | `case-gauntlet.md` 第 10 行（原有） |
| 6 | `[已验证：一座牌楼按 台基 / 柱 / 额枋 / 斗拱 / 屋面 拆]` | `levels.md` §0 标题 | `case-xiuxian.md`（案例本身） |
| 7 | `[实测：科幻护臂]` 与表头「科幻护臂那次能抓到什么」 | `levels.md` §1b | `case-gauntlet.md` |
| 8 | 「对象是一座牌楼工程」「牌楼与两个护臂项目」 | `toolchain.md` 节首、通道节标题 | `case-xiuxian.md` / `case-gauntlet.md` |
| 9 | IoU 0.915 / 0.9147（加宽 10% 的灵敏度测试） | `toolchain.md` 阶段表 | **原本不在任何案例篇** → 新增到 `case-xiuxian.md` 附 A（标「SK3-fix 移入」） |
| 10 | 四角自交 57 处、多剔 1 站、224 件 63 对、63 → 0、批次号 E1/B3/C1/C2 | `sweep.py` §clear、`sweep.py` 回归注释、`audit_instances.py` 头部、`instancing.py` 头部、`roofkit.py` 头部 | `case-bracer.md` 第 3 行、`case-xiuxian.md`（回归行 / 附 A / 方案族表）——均为原有 |

## 没动的、以及为什么

- `toolchain.md` 阶段表里的「正交渲染误差 0.22%，约 0.6 px」与 `geometry-math.md` §5 的「台肩差 0.4 / 倒角 0.25 → 96 个退化面」：**不在报告的 10 处清单里**，按「范围限于 §6 那 10 处」保留。它们的性质和已处理的那些一样，主控若要一并清，属于下一单。
- `roofkit.py` 里的 `e1_items` / `self.E1` / `E1th` 等**标识符**仍带批次号：那是 API 名，改名会破调用方；本次只清理了文件头、两族说明与两条分节注释的文字。主控若要连标识符一起改，需要一次带兼容层的重命名。
- `case-spaceship.md` 里的本机文件名、其余案例篇的项目路径：案例篇本来就记项目，按规则不动。
- `toolchain.md` 的插件端口（`:9876` / `:9877`）与 `materials.md` 的「示例值，按参考取色」：自带「作者本机示例 / 示例值」标注，不算残留。

## 名词自查

通用篇 10 个名词（`xiuxian` / `修仙` / 叠板护臂 / 鳞甲护臂 / 金色护臂 / 星舰 / `kit_tiles` / `make_wadang` / `default-workspace` / 舷）命中 **0**（读数见 `_out/noun_grep.txt`）。