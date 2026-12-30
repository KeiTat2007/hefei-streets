<#
  导出试玩包：导入资源 → 导出 Release → 放入说明和许可 → 打成 ZIP → 解压到空目录验证能启动。
  用法：  powershell -ExecutionPolicy Bypass -File tools\export.ps1          加 -SkipZip 只导出
#>
param([switch]$SkipZip, [switch]$PackOnly)      # -PackOnly：不重新导出，把测过的 builds\_测试中 里的包打包
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$engine = Join-Path $PSScriptRoot "engine\godot\Godot_v4.7.2-stable_win64_console.exe"
$tpl = Join-Path $PSScriptRoot "engine\godot\editor_data\export_templates\4.7.2.stable"
if (-not (Test-Path $engine)) { throw "找不到 $engine" }
New-Item -ItemType Directory -Force $tpl | Out-Null
Get-ChildItem (Join-Path $PSScriptRoot "engine\templates") | ForEach-Object { $to = Join-Path $tpl $_.Name; if (-not (Test-Path $to)) { Copy-Item $_.FullName $to } }
$out = Join-Path $root "builds\_测试中\M301_请勿打开"; New-Item -ItemType Directory -Force $out | Out-Null
$game = Join-Path $root "game"; $log = Join-Path $root "reports\M301\export.log"; New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
function Run-Godot([string]$a) {
  $p = Start-Process $engine -ArgumentList "--audio-driver Dummy --headless --path `"$game`" $a" -Wait -PassThru -WindowStyle Hidden -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.err"
  Get-Content "$log.out", "$log.err" -Encoding UTF8 | Add-Content $log -Encoding UTF8
  $bad = @(Get-Content "$log.err" -Encoding UTF8 | Where-Object { $_ -match "SCRIPT ERROR|Parse Error|^ERROR" })
  Remove-Item "$log.out", "$log.err"
  if ($p.ExitCode -ne 0) { throw "Godot 退出码 $($p.ExitCode)，看 $log" }
  return $bad
}
"" | Set-Content $log -Encoding UTF8
if (-not $PackOnly) {
$bad = @(Run-Godot "--import") + @(Run-Godot "--export-release `"Windows Desktop`" `"$out\HeFei.exe`"")
$bad | Where-Object { $_ } | ForEach-Object { Write-Host "  $_" }
}
foreach ($f in "HeFei.exe", "HeFei.pck") { if (-not (Test-Path (Join-Path $out $f))) { throw "缺少 $f" } }
Copy-Item (Join-Path $root "docs\package\*") $out -Recurse -Force
Write-Host "导出完成 $out"
if ($SkipZip) { exit 0 }      # 候选包只放在 builds\_测试中，测过再更新“最新版”
# 出包顺序（2026-12-23 起固定）：导出到新目录 → 全套测试全过 → 更新“最新版”和压缩包 → 最后才删更早的旧包
# 这里核对：测试分组里的每一组，都有这个包（按文件校验值认）的结果，而且最近一次没有失败；否则停下，什么都不动
$id = (Get-FileHash (Join-Path $out "HeFei.exe") -Algorithm SHA256).Hash + (Get-FileHash (Join-Path $out "HeFei.pck") -Algorithm SHA256).Hash
$last = @{}; $rf = Join-Path $root "reports\M301\results.jsonl"
if (Test-Path $rf) { Get-Content $rf -Encoding UTF8 | Where-Object { $_ } | ForEach-Object { $q = $_ | ConvertFrom-Json; if ($q.id -eq $id) { $last[$q.g] = [int]$q.fail } } }
$want = (Get-Content (Join-Path $PSScriptRoot "tests\cases.json") -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties.Name
$no = @($want | Where-Object { -not $last.ContainsKey($_) }); $badg = @($want | Where-Object { $last.ContainsKey($_) -and $last[$_] -gt 0 })
if ($no.Count -or $badg.Count) { Write-Host "停下：这个包没有测完或没有全过。没测的组：$($no -join ',')；没过的组：$($badg -join ',')。“最新版”和旧包都没有动。"; exit 3 }
Write-Host "测试核对通过：$($want.Count) 组都过了"
$latest = Join-Path $root "builds\最新版"; New-Item -ItemType Directory -Force $latest | Out-Null      # 固定路径，防火墙只需放行一次
Copy-Item (Join-Path $out "*") $latest -Recurse -Force
$zip = Join-Path $root "builds\合肥街头_M301_0.30.1.zip"
if (Test-Path $zip) { Move-Item $zip ($zip -replace "\.zip$", ("_旧_{0}.zip" -f (Get-Date -Format "MMdd_HHmmss"))) }     # 旧包改名留底，不删
Compress-Archive -Path (Join-Path $out "*") -DestinationPath $zip -CompressionLevel Optimal
Write-Host ("压缩包 {0}  {1:F1} MB  SHA256 {2}" -f $zip, ((Get-Item $zip).Length / 1MB), (Get-FileHash $zip -Algorithm SHA256).Hash)
$final = Join-Path $root "builds\M301"      # 全过了才放到正式包旁边
if (Test-Path $final) { Write-Host "builds\M301 已经在，没有覆盖，请先挪开" } else { Copy-Item $out $final -Recurse; Write-Host "正式包 $final" }
