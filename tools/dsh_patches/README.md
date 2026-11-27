# dsh 派单通道补丁（2026-11-26，dsh 0.2.3-alpha.2 + @mochgolf/dsh-mcp-control 0.2.2）

被改的文件都在项目外，这里只存 diff 与说明。**不含任何 token**；token 只在用户环境变量 `DSH_MCP_CONTROL_TOKEN`，由 `tools/restart_dsh_web.ps1` 和 CLI 自行读取。

| # | 文件（项目外） | 改动 | 原因 | 备份 |
|---|---|---|---|---|
| 1 | `X:\Aiapp\dsh-mcp-control\runtime-dual-0.2.2\lib\index.js` | 路由加 `auth: 'anonymous'`；`report` 多打一行 stderr 堆栈 | 0.2.3 新增 host gate 拦掉了插件自己的 /mcp 路由（该路由自带 loopback + bearer 校验） | 同目录 `index.js.bak-20261126-before-anon-auth` |
| 2 | 同目录 `tools.js` 202–203 行 | `deps.ctx.root` → `deps.ctx` | 0.2.3 的 ctx 没有 `.root`，start 槽表取到 undefined | `tools.js.bak-20261126-before-root-fix` |
| 3 | `C:\Users\13179\.dsh\profiles\web\compatibility.json` | 加 `"@mochgolf/dsh-mcp-control@0.2.2": ["0.2.3-alpha.2"]` 豁免 | 版本白名单不认 0.2.2 插件 | 见 `compatibility_excerpt.json` |

diff：`runtime-dual-0.2.2_index.js.diff`、`runtime-dual-0.2.2_tools.js.diff`（`diff -u 备份 现文件`）。

**重打**：dsh 或插件升级后若 `tools/ds.sh status` 失败 → 先看新版是否已修；没修就在新版对应位置照 diff 改，第 3 条把版本号换成新 dsh 版本，然后 `tools/restart_dsh_web.ps1`。
