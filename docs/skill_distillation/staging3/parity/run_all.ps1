# run_all.ps1 -- S2-C: run every selftest and parity test, then aggregate.
# Usage: .\run_all.ps1 -Blender "X:\Blender_Version\blender-4.5.12-windows-x64\blender.exe"
param([Parameter(Mandatory=$true)][string]$Blender)
$ErrorActionPreference = 'Continue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$staging = Split-Path -Parent $here
$scripts = Join-Path $staging 'scripts'
$out = Join-Path $here '_out'
$wrapper = Join-Path $here '_run_script.py'
New-Item -ItemType Directory -Force -Path $out | Out-Null
Get-ChildItem $out -Filter '*.json' -File | Remove-Item -Force

$pythonSelftests = @('detail_tex','detail_decal','decalsafe')
$blenderSelftests = @('anchor_export','rigkit','rigcheck','decalbake','maskrender')
$pythonParity = @('test_detail_tex','test_detail_decal','test_decalsafe')
$blenderParity = @('test_anchor_export','test_rigkit','test_rigcheck','test_decalbake','test_maskrender')

function Get-SelftestRow([string]$name, [string[]]$text) {
  $line = ($text | Select-String -Pattern 'self-test:').Line | Select-Object -Last 1
  $passed = 0; $total = 0
  if ($line -match 'self-test:\s*(\d+)/(\d+)') { $passed = [int]$Matches[1]; $total = [int]$Matches[2] }
  $status = if ($total -gt 0 -and $passed -eq $total) { 'pass' } else { 'fail' }
  return [pscustomobject]@{ script = $name; status = $status; passed = $passed; total = $total; line = $line }
}

$rows = @()
Write-Output '== selftest: pure python =='
foreach ($s in $pythonSelftests) {
  $text = & python $wrapper (Join-Path $scripts "$s.py") --selftest 2>&1
  $row = Get-SelftestRow $s $text
  $rows += $row
  Write-Output ("{0,-14} {1}" -f $s, $row.line)
}
Write-Output '== selftest: blender =='
foreach ($s in $blenderSelftests) {
  $text = & $Blender -b --factory-startup --python $wrapper -- (Join-Path $scripts "$s.py") --selftest 2>&1
  $row = Get-SelftestRow $s $text
  $rows += $row
  Write-Output ("{0,-14} {1}" -f $s, $row.line)
}
$rows | ConvertTo-Json | Set-Content -Encoding utf8 (Join-Path $out '_selftest.json')

Write-Output '== parity: python =='
foreach ($t in $pythonParity) {
  $text = & python (Join-Path $here "$t.py") 2>&1
  $text | Select-String -Pattern 'PARITY|FAIL' | ForEach-Object { Write-Output $_.Line }
}
Write-Output '== parity: blender =='
foreach ($t in $blenderParity) {
  $text = & $Blender -b --factory-startup --python (Join-Path $here "$t.py") 2>&1
  $text | Select-String -Pattern 'PARITY|FAIL' | ForEach-Object { Write-Output $_.Line }
}

Write-Output '== aggregate =='
& python (Join-Path $here '_aggregate.py')
exit $LASTEXITCODE