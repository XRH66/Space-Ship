# 心跳健康检查：Blender 进程 / addon 端口 / 最新存档年龄 / 内存
# 注意：本脚本只做「初筛」。端口 listen 不等于通道可用（2026-11-26 实测过假阳性）。
# 最终判决必须靠 rt_do 轻量往返（超时 10s）。见 AGENTS.md 心跳流程第 2 步。
$ErrorActionPreference = 'SilentlyContinue'
$proc = Get-Process blender -ErrorAction SilentlyContinue
$tcp = $false
try { $c = New-Object System.Net.Sockets.TcpClient; $c.Connect('127.0.0.1', 9876); $c.Close(); $tcp = $true } catch { $tcp = $false }
$blend = Get-ChildItem 'X:\General-Project\Space-Ship\build\autosave\*.blend' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$age = $null; if ($blend) { $age = [math]::Round(((Get-Date) - $blend.LastWriteTime).TotalMinutes, 1) }
$rss = 0; if ($proc) { $rss = [math]::Round((($proc | Measure-Object WorkingSet64 -Sum).Sum / 1MB), 0) }
[pscustomobject]@{
  time              = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
  blender_running   = [bool]$proc
  blender_pids      = ($proc.Id -join ',')
  blender_rss_mb    = $rss
  addon_9876_open   = $tcp
  latest_blend      = if ($blend) { $blend.Name } else { $null }
  latest_blend_age_min = $age
  verdict           = if ($proc -and $tcp) { 'HEALTHY' } elseif ($proc -and -not $tcp) { 'PROC_NO_ADDON' } else { 'DOWN' }
} | ConvertTo-Json -Compress