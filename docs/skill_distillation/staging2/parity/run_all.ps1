# run_all.ps1 -- 跑全部自检与对拍，再汇总 parity/report.json
# 用法（在本目录）： .\run_all.ps1 -Blender "<blender.exe 路径>"
param([Parameter(Mandatory=$true)][string]$Blender)
$ErrorActionPreference = 'Continue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$staging = Split-Path -Parent $here
$scripts = Join-Path $staging 'scripts'
$merge = Join-Path $scripts 'merge'

$pythonSelftests = @('poly2d','polyline','meshbuild','prims','sectionkit','detailgen','refcalib','scanstruct')
$blenderSelftests = @('build_bpy','boolops','meshquery')
$pythonParity = @('test_refcalib','test_scanstruct')
$blenderParity = @('test_poly2d','test_polyline','test_meshbuild','test_prims','test_sectionkit','test_detailgen','test_build_bpy','test_boolops','test_meshquery')

Write-Output '== selftest: pure python =='
foreach($s in $pythonSelftests){
  $out = & python (Join-Path $scripts "$s.py") --selftest 2>&1 | Select-String -Pattern 'self-test'
  Write-Output ("{0,-12} {1}" -f $s, ($out -join ' '))
}
Write-Output '== selftest: blender =='
foreach($s in $blenderSelftests){
  $out = & $Blender -b --factory-startup --python (Join-Path $scripts "$s.py") -- --selftest 2>&1 | Select-String -Pattern 'self-test'
  Write-Output ("{0,-12} {1}" -f $s, ($out -join ' '))
}
Write-Output '== parity: python =='
foreach($t in $pythonParity){
  $out = & python (Join-Path $here "$t.py") 2>&1 | Select-String -Pattern 'PARITY|FAIL'
  Write-Output ($out -join ' ')
}
Write-Output '== parity: blender =='
foreach($t in $blenderParity){
  $out = & $Blender -b --factory-startup --python (Join-Path $here "$t.py") 2>&1 | Select-String -Pattern 'PARITY|FAIL'
  Write-Output ($out -join ' ')
}
Write-Output '== aggregate =='
& python (Join-Path $here '_aggregate.py') $Blender 2>&1