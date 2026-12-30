<#
  性能基准：在看得见的导出游戏里自动走固定路线，记录每一帧的间隔。
  用法：  powershell -ExecutionPolicy Bypass -File tools\benchmark.ps1 -Scene P1          单人：广场、食堂、出北门、开车绕街口
          powershell -ExecutionPolicy Bypass -File tools\benchmark.ps1 -Scene P2          房主画面 + 三个无画面访客，四人同车
          powershell -ExecutionPolicy Bypass -File tools\benchmark.ps1 -Scene P2guest     访客画面 + 无画面房主和两名访客
          -Sec 180 采样秒数（正式验收用 180，平时 60）   -Warm 20 预热秒数   -Cap 60 锁帧（游戏默认 60）   -Quality 0/1/2
  测试期间请插电，并让游戏窗口留在最前面。全程静音（--audio-driver Dummy，只影响测试进程）。使用独立临时存档和设置，不改你的正式设置。
  P2 的三个访客和房主在同一台电脑上，只能算“同机预检”，不能当作四台真机的结果。
#>
param([switch]$Dev, [ValidateSet("P1","P2","P2guest")][string]$Scene = "P1", [int]$Sec = 60, [int]$Warm = 20, [int]$Cap = 0, [int]$Quality = 1, [string]$Exe = "")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not $Exe) { $Exe = Join-Path $root "builds\_测试中\M301_请勿打开\HeFei.exe" }
$lead = ""; if ($Dev) { $Exe = Join-Path $PSScriptRoot "engine\godot\Godot_v4.7.2-stable_win64_console.exe"; $lead = "--path `"$root\game`" " }
if (-not (Test-Path $Exe)) { Write-Host "找不到 $Exe"; exit 2 }
$dir = Join-Path $root "reports\M301\bench"; New-Item -ItemType Directory -Force $dir | Out-Null
$tag = "$Scene$(if ($Cap) { "_cap$Cap" })$(if ($Quality -ne 1) { "_q$Quality" })"
$pre = Join-Path $dir $tag
Remove-Item "$($pre)_summary.csv", "$($pre)_frames.csv", "$($pre)_info.json", "$($pre)_process.csv" -ErrorAction SilentlyContinue
$roles = [ordered]@{}
if ($Scene -eq "P1") {
  $lane = 75; if ($Sec -lt 120) { $lane = 22 }                                                     # 长测一圈约 170 秒，短测约 80 秒
  $roles["main"] = @("call=bot.wipe_save()", "solo", "until=me!=null|10|进入世界", "wait=$Warm",
    "phase=广场", "tp=-35,57", "go=-30,64,run", "go=-44,60", "go=-36,42,run",
    "phase=食堂", "tp=-226,66", "look=0,-8", "wait=2", "go=-228.6,68", "look=180,-5", "wait=2",
    "phase=出北门", "tp=57,-228", "go=57,-256,run", "go=57,-268,run",
    "phase=开车", "call=bot.to_lane(1,0,0.17)", "tp=80,-270.4", "wait=0.6", "car=1", "until=me.car==1|4|上车", "lane=0,$lane,15", "drive=0,0,1.5,1", "exit", "until=me.car==-1|4|下车",
    "again=4", "finish")
} else {
  # 四人反复上车、换司机、转弯、急刹、下车。每轮约 26 秒，只有坐在驾驶座的人会真的开车
  $n = [math]::Ceiling($Sec / 24) + 1
  $h = @("call=bot.wipe_save()", "host", "until=w.players.size()==4|40|四人到齐", "call=bot.to_lane(1,0,0.17)", "tp=80,-270.4", "wait=$Warm")
  $a = @("wait=1", "join=127.0.0.1", "until=me!=null|20|进入房间", "wait=2", "tp=82.4,-270.4"); $b = @("wait=1.5") + $a[1..3] + @("tp=80,-266"); $c = @("wait=2") + $a[1..3] + @("tp=82.4,-266")
  $h += "phase=四人同车"
  $first = $h.Count
  for ($k = 1; $k -le $n; $k++) {
    $h += @("say=上$k", "car=1", "until=not (0 in w.cars[1].seats)|6|第 $k 轮四人上车", "lane=0,9,13", "drive=0,0,1.3,1", "exit", "wait=0.4", "say=换$k", "wait=0.9", "car=1", "until=me.car==1 and me.seat!=0|4|第 $k 轮换了司机", "wait=9", "say=下$k", "wait=0.3", "exit", "wait=1.8")
    foreach ($x in "a", "b", "c") {
      $v = @("until=bot.heard('上$k')|80", "wait=0.4", "car=1", "until=bot.heard('换$k')|40")
      if ($x -eq "a") { $v += @("seat=0", "wait=0.8", "lane=0,7,13", "drive=0,0,1.3,1") }
      $v += @("until=bot.heard('下$k')|40", "exit")
      Set-Variable $x ((Get-Variable $x -ValueOnly) + $v)
    }
  }
  $h += @("finish")
  if ($Scene -eq "P2") { $roles["main"] = $h } else {
    $roles["host"] = $h
    $v = @(); foreach ($s in $a) { $v += $s; if ($s -like "tp=*") { $v += @("wait=$Warm", "phase=四人同车") } }; $roles["main"] = $v + "finish"
  }
  if ($Scene -eq "P2") { $roles["c1"] = $a }
  $roles["c2"] = $b; $roles["c3"] = $c
}
$cj = @{ X = @{ title = $Scene; roles = @{} } }
foreach ($r in $roles.Keys) { $cj.X.roles[$r] = @{ name = $r; steps = @($roles[$r]) } }
$cases = "$($pre)_route.json"
[IO.File]::WriteAllText($cases, ($cj | ConvertTo-Json -Depth 8), (New-Object Text.UTF8Encoding $false))
$procs = @(); $port = 29400
function Start-Role($r) {
  $common = "--bot=X.$r `"--cases=$cases`" --profile=bench_$r --name=$r --port=$port --cheat --local"
  if ($r -eq "main") { $args1 = "--audio-driver Dummy $lead-- $common --bench=$Scene `"--out=$($pre.Replace('\','/'))`" --sec=$Sec --cap=$Cap --quality=$Quality"; $style = "Normal" }
  else { $args1 = "--audio-driver Dummy $lead--headless -- $common"; $style = "Hidden" }
  $p = Start-Process -FilePath $Exe -ArgumentList $args1 -PassThru -WindowStyle $style -RedirectStandardOutput "$($pre)_$r.log" -RedirectStandardError "$($pre)_$r.err"
  $null = $p.Handle; return $p
}
foreach ($r in $roles.Keys) { $p = Start-Role $r; $procs += $p; if ($r -eq "main") { $main = $p }; if ($r -eq "host") { Start-Sleep -Milliseconds 1500 } }
# 进程占用采样，每 5 秒一行
$rows = @("t_s,private_MB,working_MB,cpu_percent_of_one_core"); $sw = [Diagnostics.Stopwatch]::StartNew(); $lc = 0.0; $lt = 0.0
$limit = $Sec + $Warm + 200
while (-not $main.WaitForExit(5000)) {
  $main.Refresh(); $t = $sw.Elapsed.TotalSeconds; $cpu = $main.TotalProcessorTime.TotalSeconds
  $rows += "{0:F0},{1:F0},{2:F0},{3:F0}" -f $t, ($main.PrivateMemorySize64 / 1MB), ($main.WorkingSet64 / 1MB), (100 * ($cpu - $lc) / [math]::Max(0.1, $t - $lt)); $lc = $cpu; $lt = $t
  if ($t -gt $limit) { $main.Kill(); Write-Host "超时，已结束自己启动的游戏"; break }
}
$rows | Set-Content "$($pre)_process.csv" -Encoding UTF8
foreach ($p in $procs) { if (-not $p.WaitForExit(6000)) { $p.Kill() } }
if (-not (Test-Path "$($pre)_summary.csv")) { Write-Host "没有生成结果，看 $($pre)_main.log"; Get-Content "$($pre)_main.log" -Encoding UTF8 -Tail 8; exit 1 }
$fails = @(Select-String -Path "$($pre)_*.log" -Pattern "FAIL " -Encoding UTF8 | ForEach-Object { $_.Line })
Write-Host "[$tag] 采样 $Sec 秒"
Import-Csv "$($pre)_summary.csv" -Encoding UTF8 | Format-Table -AutoSize | Out-String -Width 220 | Write-Host
$all = (Import-Csv "$($pre)_summary.csv" -Encoding UTF8)[0]
$i = Get-Content "$($pre)_info.json" -Raw -Encoding UTF8 | ConvertFrom-Json
Write-Host "$($i.显卡)  $($i.窗口) 渲染比例 $($i.三维渲染比例)  前台帧占比 $($i.前台帧占比)  最大绘制 $($i.绘制调用最大)  显存 $($i.显存MB) MB"
$minFps = 30; $p95 = 33.33; $p99 = 50
if ($Cap -eq 30) { $minFps = 29.5; $p95 = 36 }                        # 指南的标准
if ($Cap -eq 60) { $minFps = 59; $p95 = 19.33; $p99 = 33.33 }         # 指南没写 60。沿用锁 30 时 2.67 毫秒的余量，P99 最多丢一帧
$okv = ([double]$all.平均FPS -ge $minFps) -and ([double]$all.P95毫秒 -le $p95) -and ([double]$all.P99毫秒 -le $p99)
$fails | ForEach-Object { Write-Host "  $_" }
$res = $(if ($okv -and $fails.Count -eq 0) { "通过" } elseif ($okv) { "帧时间达标，但路线有 $($fails.Count) 处没走通" } else { "未通过" })
$line = "$(Get-Date -Format s)  $tag  采样 $($all.秒) 秒  平均 $($all.平均FPS) FPS  P95 $($all.P95毫秒)  P99 $($all.P99毫秒)  最长 $($all.最长毫秒)  >100ms $($all.超过100毫秒次数) 次  前台 $($i.前台帧占比)  $res$(if ($Scene -ne 'P1') { '（同机预检）' })"
Write-Host $line; $line | Add-Content (Join-Path $dir "summary.txt") -Encoding UTF8
if ($res -eq "通过") { exit 0 } else { exit 1 }
