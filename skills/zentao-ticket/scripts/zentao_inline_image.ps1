# 禅道「截图直接显示在正文」工具（PowerShell 版，不依赖 python requests）
#
# 背景：本机 python 的 requests 被 DLP 透明加密，
#       import 会报 "source code string cannot contain null bytes"，
#       所以走 PowerShell 直连禅道 REST API。
#
# 用法：
#   . .\zentao_inline_image.ps1
#   ZT-Init                                   # 读 ~/.zentao-config.json 换 token（不回显密码）
#   $fid = ZT-Upload 'D:\shot.jpg'            # 上传图片 -> FILE_ID
#   ZT-AppendImage -Id <BUG_ID> -FileId $fid -Caption '证据图·xxx' -Assignee '<dev_account>'
#
# 关键结论（实测于禅道开源版 22.2，<zentao-host>）：
#   1. steps（重现步骤）字段支持 HTML，PUT /api.php/v1/bugs/{id} 提交的 <img> 会被完整保留并渲染。
#   2. 图片 URL 必须用  /index.php?m=file&f=read&fileID={FILE_ID}
#      （写在 HTML 属性里要转义成 &amp; ）。
#      /file-read-{id}.png 这种伪静态形式在本实例返回登录页 HTML，会显示成破图。
#   3. **不要用 zentao-cli 写 steps**：zentao-cli 会把 HTML 转成 Markdown，<img> 被整个丢弃；
#      data:image/base64 内嵌也会被服务端过滤。zentao-cli 只适合读数据。
#   4. 图片不必关联成附件即可在正文显示（附件区保持干净，正文直接看到大图）。
#   5. 1920x1080 全屏图直塞又大又看不清重点，先用 Crop-Compress 裁关键区域。

Add-Type -AssemblyName System.Net.Http
Add-Type -AssemblyName System.Drawing

$script:ZT = $null

function ZT-Init {
    $cfgPath = Join-Path $env:USERPROFILE '.zentao-config.json'
    if (-not (Test-Path $cfgPath)) { throw "config not found: $cfgPath (先跑 zentao_submit.py --setup)" }
    $cfg = Get-Content $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $base = $cfg.url.TrimEnd('/')
    $body = @{ account = $cfg.account; password = $cfg.password } | ConvertTo-Json -Compress
    $r = Invoke-RestMethod -Method Post -Uri "$base/api.php/v1/tokens" -Body $body -ContentType 'application/json' -TimeoutSec 20
    if (-not $r.token) { throw 'login failed (no token)' }
    $script:ZT = @{ base = $base; token = $r.token; account = $cfg.account }
    Write-Output "TOKEN_OK base=$base account=$($cfg.account)"
}

function ZT-Upload {
    param([Parameter(Mandatory)][string]$Path)
    if (-not $script:ZT) { throw 'call ZT-Init first' }
    $fi = Get-Item $Path
    $client = New-Object System.Net.Http.HttpClient
    $client.DefaultRequestHeaders.Add('Token', $script:ZT.token)
    $content = New-Object System.Net.Http.MultipartFormDataContent
    $bytes = [System.IO.File]::ReadAllBytes($fi.FullName)
    $bc = New-Object System.Net.Http.ByteArrayContent($bytes, 0, $bytes.Length)
    $mime = if ($fi.Extension -match 'jpe?g') { 'image/jpeg' } else { 'image/png' }
    $bc.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::Parse($mime)
    $content.Add($bc, 'imgFile', $fi.Name)
    $resp = $client.PostAsync("$($script:ZT.base)/api.php/v1/files", $content).Result
    $txt = $resp.Content.ReadAsStringAsync().Result
    $client.Dispose(); $content.Dispose()
    if (-not $resp.IsSuccessStatusCode) { throw "upload HTTP $($resp.StatusCode): $txt" }
    $j = $txt | ConvertFrom-Json
    $id = $j.id; if (-not $id -and $j.data) { $id = $j.data.id }; if (-not $id -and $j.files) { $id = $j.files[0].id }
    if (-not $id) { throw "no file id in response: $txt" }
    return [int]$id
}

function ZT-GetBug {
    param([Parameter(Mandatory)][int]$Id)
    Invoke-RestMethod -Method Get -Uri "$($script:ZT.base)/api.php/v1/bugs/$Id" -Headers @{ Token = $script:ZT.token } -TimeoutSec 20
}

function ZT-PutBug {
    param([Parameter(Mandatory)][int]$Id, [Parameter(Mandatory)][hashtable]$Fields)
    $body = ($Fields | ConvertTo-Json -Compress -Depth 5)
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($body)
    Invoke-RestMethod -Method Put -Uri "$($script:ZT.base)/api.php/v1/bugs/$Id" -Headers @{ Token = $script:ZT.token } `
        -Body $bytes -ContentType 'application/json; charset=utf-8' -TimeoutSec 30
}

# 往 bug 正文尾部追加一张图（幂等：会先清掉之前用本函数追加过的图片段）
function ZT-AppendImage {
    param(
        [Parameter(Mandatory)][int]$Id,
        [Parameter(Mandatory)][int]$FileId,
        [string]$Caption = '证据图',
        [string]$Assignee = '',
        [int]$Width = 880
    )
    $b = ZT-GetBug $Id
    $s = ($b.steps -replace '(?s)<br /><br /><b>\[.*$', '').TrimEnd()
    $img = '<br /><br /><b>[' + $Caption + ']</b><br /><img src="/index.php?m=file&amp;f=read&amp;fileID=' + $FileId + '" width="' + $Width + '" />'
    $fields = @{ steps = ($s + $img) }
    if ($Assignee) { $fields['assignedTo'] = $Assignee }
    ZT-PutBug -Id $Id -Fields $fields | Out-Null
    $v = ZT-GetBug $Id
    [PSCustomObject]@{
        Id       = $Id
        ImgOK    = [bool]($v.steps -match ("fileID=$FileId"))
        Assigned = $v.assignedTo.account
        ViewUrl  = "$($script:ZT.base)/index.php?m=bug&f=view&bugID=$Id"
    }
}

# 裁剪 + 压缩截图，突出重点、控制体积
function Crop-Compress {
    param(
        [Parameter(Mandatory)][string]$Src,
        [Parameter(Mandatory)][string]$Out,
        [int]$X = 0, [int]$Y = 0, [int]$W = 0, [int]$H = 0,
        [int]$TargetWidth = 880, [int]$Quality = 55
    )
    $img = [System.Drawing.Image]::FromFile($Src)
    if ($W -le 0) { $W = $img.Width - $X }
    if ($H -le 0) { $H = $img.Height - $Y }
    if ($X + $W -gt $img.Width)  { $W = $img.Width - $X }
    if ($Y + $H -gt $img.Height) { $H = $img.Height - $Y }
    $rect = New-Object System.Drawing.Rectangle $X, $Y, $W, $H
    $crop = New-Object System.Drawing.Bitmap $W, $H
    $g = [System.Drawing.Graphics]::FromImage($crop)
    $g.DrawImage($img, (New-Object System.Drawing.Rectangle 0, 0, $W, $H), $rect, [System.Drawing.GraphicsUnit]::Pixel)
    $g.Dispose()
    $scale = [Math]::Min(1, $TargetWidth / $W)
    $nw = [int]($W * $scale); $nh = [int]($H * $scale)
    $rz = New-Object System.Drawing.Bitmap $nw, $nh
    $g2 = [System.Drawing.Graphics]::FromImage($rz)
    $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g2.DrawImage($crop, 0, 0, $nw, $nh)
    $g2.Dispose()
    $enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
    $p = New-Object System.Drawing.Imaging.EncoderParameters 1
    $p.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality, [long]$Quality)
    $rz.Save($Out, $enc, $p)
    $crop.Dispose(); $rz.Dispose(); $img.Dispose()
    [PSCustomObject]@{ File = $Out; KB = [int]((Get-Item $Out).Length / 1KB) }
}
