<#
screenshot-archive 助手
  -Path                 返回(并创建)当天归档目录,可加 -Project <名>
  -Sweep                把 F:\test 顶层散落图片按修改日期归档进 ui-screenshots
  -IncludePlaywrightMcp 清扫时连各处 .playwright-mcp\ 里的图片一起收(仅 F:\test 下)
#>
param(
  [switch]$Path,
  [switch]$Sweep,
  [string]$Project = "",
  [switch]$IncludePlaywrightMcp
)

$Root = "F:\test\ui-screenshots"
$ImgExt = @(".png", ".jpg", ".jpeg", ".webp", ".gif")

function Get-DayDir([datetime]$when, [string]$proj) {
  $d = Join-Path $Root ($when.ToString("yyyy-MM-dd"))
  if ($proj -and $proj.Trim()) { $d = Join-Path $d $proj.Trim() }
  if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
  return $d
}

if ($Path) {
  $today = [datetime]::Now
  $dir = Get-DayDir $today $Project
  Write-Output $dir
  return
}

if ($Sweep) {
  $moved = 0
  # 1) F:\test 顶层散落图片
  $loose = Get-ChildItem -LiteralPath "F:\test" -File | Where-Object { $ImgExt -contains $_.Extension.ToLower() }
  foreach ($f in $loose) {
    $dir = Get-DayDir $f.LastWriteTime ""
    $dest = Join-Path $dir $f.Name
    if (-not (Test-Path $dest)) { Move-Item -LiteralPath $f.FullName -Destination $dest; $moved++ }
  }
  # 2) 可选:各处 .playwright-mcp 下的图片
  if ($IncludePlaywrightMcp) {
    $mcpDirs = Get-ChildItem -LiteralPath "F:\test" -Directory -Recurse -Filter ".playwright-mcp" -ErrorAction SilentlyContinue
    foreach ($md in $mcpDirs) {
      $imgs = Get-ChildItem -LiteralPath $md.FullName -File -ErrorAction SilentlyContinue | Where-Object { $ImgExt -contains $_.Extension.ToLower() }
      foreach ($f in $imgs) {
        $dir = Get-DayDir $f.LastWriteTime "playwright-mcp"
        $dest = Join-Path $dir $f.Name
        if (-not (Test-Path $dest)) { Move-Item -LiteralPath $f.FullName -Destination $dest; $moved++ }
      }
    }
  }
  Write-Output "已归档 $moved 张图片到 $Root"
  return
}

Write-Output "用法: archive.ps1 -Path [-Project <名>] | -Sweep [-IncludePlaywrightMcp]"
