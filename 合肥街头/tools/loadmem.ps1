# 加载时间、内存、几个位置的帧数对照：同一台机器、同样电源状态下新旧包轮流跑，只看相对差别。静音、只走本机
param([string[]]$Exe, [int]$Round = 2, [switch]$West)      # -West：换成西校区三个位置（图书馆西广场、北门口、合作化路口）
$ErrorActionPreference = "Stop"
$f = "print=bot.get_tree().get_frame()"
$steps = "call=bot.wipe_save();solo;until=me!=null|60;print=me!=null;wait=4;tp=0,30;wait=3;$f;wait=5;$f;tp=60,-256;wait=3;$f;wait=5;$f;tp=440,59;wait=3;$f;wait=5;$f;tp=506,-38;wait=3;$f;wait=5;$f;tp=3,-33;wait=3;$f;wait=5;$f"
if ($West) { $steps = $steps.Replace("tp=0,30", "tp=-600,-10").Replace("tp=60,-256", "tp=-627,-250").Replace("tp=440,59", "tp=-1108,-232") }
if (-not $Exe) { exit 2 }
for ($r = 1; $r -le $Round; $r++) {
  foreach ($e in $Exe) {
    $log = Join-Path $env:TEMP "loadmem.log"
    $p = Start-Process $e -ArgumentList "--audio-driver Dummy --resolution 1280x720 -- `"--bot=$steps`" --profile=loadmem --cheat --local --name=t" -RedirectStandardOutput $log -PassThru
    $null = $p.Handle; $peak = 0
    $w = [Diagnostics.Stopwatch]::StartNew()
    while (-not $p.HasExited -and $w.Elapsed.TotalSeconds -lt 60) { $p.Refresh(); try { $peak = [math]::Max($peak, $p.WorkingSet64) } catch {}; Start-Sleep -Milliseconds 300 }
    if (-not $p.HasExited) { $p.Kill() }
    $l = @(Get-Content $log -Encoding UTF8 | Where-Object { $_ -match " = " })
    $t = @($l | ForEach-Object { [double]([regex]::Match($_, "([\d.]+)s\]").Groups[1].Value) }); $v = @($l | ForEach-Object { ($_ -split " = ")[-1] })
    $q = foreach ($k in 1, 3, 5) { ([int]$v[$k + 1] - [int]$v[$k]) / ($t[$k + 1] - $t[$k]) }
    Write-Host ("{0,-4} 进场 {1} 秒  帧数 广场/北门/东区口 {2:F0}/{3:F0}/{4:F0}  内存峰值 {5:F0} MB" -f (Split-Path (Split-Path $e) -Leaf), $t[0], $q[0], $q[1], $q[2], ($peak / 1MB))
  }
}
