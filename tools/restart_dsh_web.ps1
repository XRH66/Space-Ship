$env:DSH_MCP_CONTROL_TOKEN = [Environment]::GetEnvironmentVariable('DSH_MCP_CONTROL_TOKEN','User')
$old = Get-NetTCPConnection -State Listen -LocalPort 3080 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty OwningProcess
if ($old) { Stop-Process -Id $old -Force; Wait-Process -Id $old -Timeout 20 -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 2
$out = "$env:USERPROFILE\.dsh\dsh-web-3080.out.log"; $err = "$env:USERPROFILE\.dsh\dsh-web-3080.err.log"
$p = Start-Process -FilePath "C:\Program Files\nodejs\node.exe" -ArgumentList '"C:\Users\13179\AppData\Roaming\npm\node_modules\@deepseek-ai\dsh\lib\bin.js" web --no-open --host 127.0.0.1 --port 3080' -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru
"old=$old new=$($p.Id)"
