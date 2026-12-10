param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,
    [Parameter(Mandatory = $true)]
    [string]$OutputPath
)

Add-Type -AssemblyName System.Drawing

$source = [System.Drawing.Image]::FromFile($InputPath)
$bitmap = New-Object System.Drawing.Bitmap $source.Width, $source.Height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$graphics.DrawImage($source, 0, 0)

$titleFont = New-Object System.Drawing.Font(
    "Segoe UI",
    38,
    [System.Drawing.FontStyle]::Bold,
    [System.Drawing.GraphicsUnit]::Pixel
)
$bodyFont = New-Object System.Drawing.Font(
    "Segoe UI",
    22,
    [System.Drawing.FontStyle]::Regular,
    [System.Drawing.GraphicsUnit]::Pixel
)
$summaryFont = New-Object System.Drawing.Font(
    "Segoe UI",
    25,
    [System.Drawing.FontStyle]::Bold,
    [System.Drawing.GraphicsUnit]::Pixel
)
$white = New-Object System.Drawing.SolidBrush(
    [System.Drawing.Color]::FromArgb(245, 248, 252)
)
$muted = New-Object System.Drawing.SolidBrush(
    [System.Drawing.Color]::FromArgb(190, 203, 214)
)
$green = New-Object System.Drawing.SolidBrush(
    [System.Drawing.Color]::FromArgb(112, 235, 146)
)
$red = New-Object System.Drawing.SolidBrush(
    [System.Drawing.Color]::FromArgb(255, 112, 92)
)
$headerBrush = New-Object System.Drawing.SolidBrush(
    [System.Drawing.Color]::FromArgb(218, 6, 10, 16)
)
$footerBrush = New-Object System.Drawing.SolidBrush(
    [System.Drawing.Color]::FromArgb(232, 8, 12, 18)
)

$graphics.FillRectangle($headerBrush, 0, 0, $source.Width, 145)
$graphics.DrawString(
    "G2 DOOR + HOOD VISUAL AUDIT",
    $titleFont,
    $white,
    54,
    30
)
$graphics.DrawString(
    "Controller target = 100%. Green labels passed all five checks.",
    $bodyFont,
    $muted,
    56,
    92
)

$footerTop = $source.Height - 112
$graphics.FillRectangle(
    $footerBrush,
    0,
    $footerTop,
    $source.Width,
    112
)
$graphics.DrawString(
    "8 / 9 available vehicles PASS",
    $summaryFont,
    $green,
    56,
    $footerTop + 22
)
$graphics.DrawString(
    "V05 incomplete: source lacks rear-door and hood meshes",
    $summaryFont,
    $red,
    600,
    $footerTop + 22
)
$graphics.DrawString(
    "V02 missing: no formal vehicle asset",
    $summaryFont,
    $red,
    1560,
    $footerTop + 22
)

$outputDirectory = Split-Path -Parent $OutputPath
if (-not (Test-Path -LiteralPath $outputDirectory -PathType Container)) {
    New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
}
$bitmap.Save($OutputPath, [System.Drawing.Imaging.ImageFormat]::Png)

$graphics.Dispose()
$bitmap.Dispose()
$source.Dispose()
$titleFont.Dispose()
$bodyFont.Dispose()
$summaryFont.Dispose()
$white.Dispose()
$muted.Dispose()
$green.Dispose()
$red.Dispose()
$headerBrush.Dispose()
$footerBrush.Dispose()
