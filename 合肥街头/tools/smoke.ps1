<#
  联机冒烟测试：同一台电脑起一个房主和多个无画面客户端，自动加入、抢座、互动、掉线、验收。全程静音（--audio-driver Dummy）。
  用法：  powershell -ExecutionPolicy Bypass -File tools\smoke.ps1            （测已导出的游戏）
          powershell -ExecutionPolicy Bypass -File tools\smoke.ps1 -Dev       （测工程源码）
          加 -Only A,B 只跑某几组；F 组（交通加速浸泡）很吃处理器，会拖慢联机计时，所以要单独用 -Only F 跑
  测试使用独立的临时存档，不会碰正式存档。结果写到 reports\M301\smoke。
#>
param([switch]$Dev, [string[]]$Only = @(), [string]$Exe = "", [int]$Limit = 110, [string]$Extra = "")
$ErrorActionPreference = "Stop"
$Only = @($Only | ForEach-Object { $_ -split "," } | Where-Object { $_ })
$root = Split-Path -Parent $PSScriptRoot
$cases = Join-Path $PSScriptRoot "tests\cases.json"
$out = Join-Path $root "reports\M301\smoke"
New-Item -ItemType Directory -Force $out | Out-Null
if ($Dev) { $bin = Join-Path $PSScriptRoot "engine\godot\Godot_v4.7.2-stable_win64_console.exe"; $pre = "--audio-driver Dummy --headless --path `"$root\game`" --" }
else { $bin = $Exe; if (-not $bin) { $bin = Join-Path $root "builds\_测试中\M301_请勿打开\HeFei.exe" }; $pre = "--audio-driver Dummy --headless --" }
if (-not (Test-Path $bin)) { Write-Host "找不到 $bin"; exit 2 }
$j = Get-Content $cases -Raw -Encoding UTF8 | ConvertFrom-Json
$groups = @($j.PSObject.Properties | Where-Object { ($Only.Count -eq 0 -and $_.Name -ne "F") -or $Only -contains $_.Name })
$all = @(); $port = 29300
foreach ($g in $groups) {
  $port += 1
  foreach ($r in $g.Value.roles.PSObject.Properties) {
    $all += [pscustomobject]@{ G = $g.Name; R = $r.Name; Name = $r.Value.name; At = [double]$r.Value.delay; Port = $port; P = $null; Late = $false; Prof = $(if ($r.Value.profile) { $r.Value.profile } else { "t_$($g.Name)_$($r.Name)" }); Log = Join-Path $out "$($g.Name)_$($r.Name).log" }
  }
}
# 穿模检查：烘焙时已经查过全图，这里核对结果（只在查全部或点名 R 组时）
$clip = 0
if ($groups.Name -contains "R") {
  $o = & python -X utf8 (Join-Path $PSScriptRoot "map\clip.py") --check; $clip = $LASTEXITCODE
  Write-Host $o
  $o = & python -X utf8 (Join-Path $PSScriptRoot "map\footway.py") --check; if ($LASTEXITCODE -ne 0) { $clip += 1 }
  Write-Host ($o -join "`n")
}
# 虚拟墙反查：沿全图路面找“挡得住车却看不见”的碰撞（只在查全部或点名 X 组时，约 80 秒，和各组同时跑）
$sw = $null
if ($groups.Name -contains "X") {
  $sw = Start-Process python -ArgumentList "-X utf8 `"$(Join-Path $PSScriptRoot 'map\sweep.py')`" --check" -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $out "sweep.txt")
  $null = $sw.Handle
}
$t = [Diagnostics.Stopwatch]::StartNew()
foreach ($a in ($all | Sort-Object At)) {
  while ($t.Elapsed.TotalSeconds -lt $a.At) { Start-Sleep -Milliseconds 50 }
  $arg = "$pre --bot=$($a.G).$($a.R) `"--cases=$cases`" --profile=$($a.Prof) `"--name=$($a.Name)`" --port=$($a.Port) --cheat --local $Extra"
  $a.P = Start-Process -FilePath $bin -ArgumentList $arg -RedirectStandardOutput $a.Log -RedirectStandardError "$($a.Log).err" -WindowStyle Hidden -PassThru
  $null = $a.P.Handle
}
foreach ($a in $all) {
  $left = [math]::Max(1, ($Limit - $t.Elapsed.TotalSeconds)) * 1000
  if (-not $a.P.WaitForExit([int]$left)) { $a.P.Kill(); $null = $a.P.WaitForExit(5000); $a.Late = $true }
}
$gf = @{}
if ($sw) {
  $sw.WaitForExit()
  Write-Host ("虚拟墙反查：" + (Get-Content (Join-Path $out "sweep.txt") -Encoding UTF8 | Where-Object { $_ -match "路面采样" }))
  if ($sw.ExitCode -ne 0) { $clip += 1; $gf["X"] = 1; Write-Host "  有看不见的墙，看 $out\sweep.txt" }
}
$fail = $clip; $pass = [int]($groups.Name -contains "R" -and $clip -eq 0)
foreach ($g in $groups) {
  Write-Host ""; Write-Host "[$($g.Name)] $($g.Value.title)"
  foreach ($a in ($all | Where-Object { $_.G -eq $g.Name })) {
    $txt = @(Get-Content $a.Log -Encoding UTF8) + @(Get-Content "$($a.Log).err" -Encoding UTF8 -ErrorAction SilentlyContinue)
    $p = @($txt | Where-Object { $_ -match "PASS " }).Count
    $bad = @($txt | Where-Object { $_ -match "FAIL |SCRIPT ERROR|^ERROR" -and $_ -notmatch "Couldn't create an ENet host" })
    $done = @($txt | Where-Object { $_ -match "DONE " }).Count
    if ($a.Late) { $bad += "超时未结束" } elseif ($done -eq 0) { $bad += "没有跑完" }
    $pass += $p; $fail += $bad.Count; $gf[$g.Name] = [int]$gf[$g.Name] + $bad.Count
    Write-Host ("  {0,-5} 通过 {1,2}  失败 {2}  退出码 {3}" -f $a.R, $p, $bad.Count, $a.P.ExitCode)
    $bad | Select-Object -First 6 | ForEach-Object { Write-Host "        $_" }
  }
}
Write-Host ""
$sum = "合计 通过 $pass  失败 $fail  用时 $([int]$t.Elapsed.TotalSeconds) 秒  对象 $bin（同机多进程预检，不能代替四台真机）"
Write-Host $sum
"$(Get-Date -Format s)  组 $(($groups | ForEach-Object { $_.Name }) -join ',')  $sum" | Add-Content (Join-Path $out "summary.txt") -Encoding UTF8
# 逐组记下“测的是哪个包、结果如何”，export.ps1 打包前靠它核对
if (-not $Dev -and -not $Extra) {
  if ($groups.Name -contains "R") { $gf["R"] = [int]$gf["R"] + $clip }
  $dirb = Split-Path -Parent $bin
  $id = (Get-FileHash $bin -Algorithm SHA256).Hash + (Get-FileHash (Join-Path $dirb "HeFei.pck") -Algorithm SHA256).Hash
  foreach ($g in $groups) { (@{ t = (Get-Date -Format s); g = $g.Name; fail = [int]$gf[$g.Name]; id = $id } | ConvertTo-Json -Compress) | Add-Content (Join-Path $root "reports\M301\results.jsonl") -Encoding UTF8 }
}
if ($fail -gt 0) { exit 1 } else { exit 0 }
