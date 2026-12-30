<#
  竞速版导出：导入资源 → 导出 Release → 放入说明和许可 → 打成 ZIP → 解压到空目录核对。
  用法：  powershell -ExecutionPolicy Bypass -File tools\export.ps1 [-Dev] [-SkipZip] [-Name 试玩1]
    -Dev      导出到 builds\dev，只给自动测试用，不打包
    -SkipZip  只导出，不打 ZIP
    -Game     从别的工程文件夹导出（试玩包单独留的那份），不写就是 game\
    -Docs     说明和许可放在哪个文件夹，不写就是 docs\package
    -Name     输出到 builds\<名字>，压缩包叫 合肥街头竞速版_<名字>.zip。这个文件夹已经有东西就停下，不覆盖（可能有人正开着它）
  引擎共用“合肥街头”工程里的那一份，只读，不往里写任何东西。原版的 builds 和“最新版”也不会碰。
#>
param([switch]$Dev, [switch]$SkipZip, [string]$Name = "", [string]$Game = "", [string]$Docs = "")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$engine = Join-Path (Split-Path -Parent $root) "合肥街头\tools\engine\godot\Godot_v4.7.2-stable_win64_console.exe"
if (-not (Test-Path $engine)) { throw "找不到 $engine" }
$out = Join-Path $root $(if ($Dev) { "builds\dev" } elseif ($Name) { "builds\$Name" } else { "builds\HeFeiRace" })
if ($Name -and (Test-Path $out) -and (Get-ChildItem $out)) { throw "$out 里已经有东西，换个名字" }
 New-Item -ItemType Directory -Force $out | Out-Null
$game = $(if ($Game) { (Resolve-Path $Game).Path } else { Join-Path $root "game" }); $log = Join-Path $root "reports\export.log"
"" | Set-Content $log -Encoding UTF8
function Run-Godot([string]$a) {
  $p = Start-Process $engine -ArgumentList "--audio-driver Dummy --headless --path `"$game`" $a" -Wait -PassThru -WindowStyle Hidden -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.err"
  Get-Content "$log.out", "$log.err" -Encoding UTF8 | Add-Content $log -Encoding UTF8
  $bad = @(Get-Content "$log.err" -Encoding UTF8 | Where-Object { $_ -match "SCRIPT ERROR|Parse Error" })
  Remove-Item "$log.out", "$log.err"
  if ($p.ExitCode -ne 0) { throw "Godot 退出码 $($p.ExitCode)，看 $log" }
  return $bad
}
$bad = @(Run-Godot "--import") + @(Run-Godot "--export-release `"Windows Desktop`" `"$out\HeFeiRace.exe`"")
$bad = @($bad | Where-Object { $_ }); $bad | ForEach-Object { Write-Host "  $_" }
if ($bad.Count) { throw "脚本有错，没有继续" }
foreach ($f in "HeFeiRace.exe", "HeFeiRace.pck") { if (-not (Test-Path (Join-Path $out $f))) { throw "缺少 $f" } }
Write-Host ("导出完成 {0}  {1:F0} MB" -f $out, ((Get-ChildItem $out -Recurse | Measure-Object Length -Sum).Sum / 1MB))
if ($Dev) { exit 0 }
$docs = $(if ($Docs) { (Resolve-Path $Docs).Path } else { Join-Path $root "docs\package" })
Copy-Item (Join-Path $docs "*") $out -Recurse -Force
if ($SkipZip) { exit 0 }
$zip = Join-Path $root $(if ($Name) { "builds\合肥街头竞速版_$Name.zip" } else { "builds\合肥街头竞速版_0.21.0-race1.zip" })
if (Test-Path $zip) { Move-Item $zip ($zip -replace "\.zip$", ("_旧_{0}.zip" -f (Get-Date -Format "MMdd_HHmmss"))) }     # 旧包改名留底，不删
Compress-Archive -Path (Join-Path $out "*") -DestinationPath $zip -CompressionLevel Optimal
Write-Host ("压缩包 {0}  {1:F1} MB  SHA256 {2}" -f $zip, ((Get-Item $zip).Length / 1MB), (Get-FileHash $zip -Algorithm SHA256).Hash)
