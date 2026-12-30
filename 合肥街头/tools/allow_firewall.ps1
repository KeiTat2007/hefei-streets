<#
  让 Windows 防火墙长期允许《合肥街头》联机，不再每次弹窗。只管本项目 builds 里的 HeFei.exe。
  运行：  powershell -ExecutionPolicy Bypass -File tools\allow_firewall.ps1         会弹出一次 Windows 管理员确认，点“是”
  撤销：  powershell -ExecutionPolicy Bypass -File tools\allow_firewall.ps1 -Undo    只删除“合肥街头”开头的规则
  做的事：给 builds\最新版 和 builds\M* 里的 HeFei.exe 加入站允许规则，专用和公用网络，UDP 29160–29165。
          换了新目录（例如 builds\M4）就再运行一次；一直玩 builds\最新版 则不用。
          同一个 exe 若有阻止规则（点过“取消”），先记进日志再停用，不删除。不关闭防火墙和通知，不动其他程序。
  日志：  reports\firewall.log
#>
param([switch]$Undo)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  $a = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""; if ($Undo) { $a += " -Undo" }
  try { $p = Start-Process powershell.exe -Verb RunAs -ArgumentList $a -WindowStyle Hidden -Wait -PassThru } catch { Write-Host "没有得到管理员确认，什么都没改。"; exit 3 }
  Write-Host "完成，退出码 $($p.ExitCode)，详情见 reports\firewall.log"; exit $p.ExitCode
}
$log = Join-Path $root "reports\firewall.log"
function Log($t) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $t" | Add-Content $log -Encoding UTF8 }
try {
  if ($Undo) {
    Get-NetFirewallRule -DisplayName "合肥街头*" -ErrorAction SilentlyContinue | ForEach-Object { Log "删除规则 $($_.DisplayName)"; $_ | Remove-NetFirewallRule }
    exit 0
  }
  $exes = @(Join-Path $root "builds\最新版\HeFei.exe") + @(Get-ChildItem (Join-Path $root "builds") -Directory -Filter "M*" | ForEach-Object { Join-Path $_.FullName "HeFei.exe" } | Where-Object { Test-Path $_ })
  $blocks = @(Get-NetFirewallRule -Direction Inbound -Action Block -Enabled True -ErrorAction SilentlyContinue)
  foreach ($e in $exes) {
    foreach ($b in $blocks) {
      $app = ($b | Get-NetFirewallApplicationFilter).Program
      if ($app -and [Environment]::ExpandEnvironmentVariables($app) -ieq $e) { Log "停用阻止规则 $($b.Name) | $($b.DisplayName) | $($b.Profile) | $app"; $b | Disable-NetFirewallRule }
    }
    $n = "合肥街头 联机 UDP（$(Split-Path (Split-Path $e) -Leaf)）"
    Get-NetFirewallRule -DisplayName $n -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    New-NetFirewallRule -DisplayName $n -Description "《合肥街头》局域网联机，由 tools\allow_firewall.ps1 添加" -Direction Inbound -Action Allow -Program $e -Protocol UDP -LocalPort "29160-29165" -Profile Private, Public | Out-Null
    Log "允许 $n  $e"
  }
  exit 0
} catch { Log "出错：$_"; exit 1 }
