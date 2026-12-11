param(
    [string[]]$Path = @("Content/VehicleSim/Art/Scenes/S02_CityRoad"),
    [string]$RemoteUrl = "https://github.com/JKzjw/VehicleSim.git"
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$commonGitDir = (git -C $projectRoot rev-parse --git-common-dir).Trim()
if (-not [System.IO.Path]::IsPathRooted($commonGitDir)) {
    $commonGitDir = Join-Path $projectRoot $commonGitDir
}
$objectRoot = Join-Path $commonGitDir "lfs\objects"

$pointerFiles = foreach ($item in $Path) {
    $resolvedPath = Join-Path $projectRoot $item
    if (Test-Path -LiteralPath $resolvedPath -PathType Container) {
        Get-ChildItem -LiteralPath $resolvedPath -Recurse -File
    }
    elseif (Test-Path -LiteralPath $resolvedPath -PathType Leaf) {
        Get-Item -LiteralPath $resolvedPath
    }
}
$objects = foreach ($file in $pointerFiles) {
    $header = Get-Content -LiteralPath $file.FullName -TotalCount 3
    if ($header.Count -lt 3 -or $header[0] -notlike "version https://git-lfs*") {
        continue
    }
    $oid = ($header[1] -replace "^oid sha256:", "").Trim()
    $size = [int64](($header[2] -replace "^size ", "").Trim())
    $cachedObject = Join-Path $objectRoot (
        $oid.Substring(0, 2) + "\" + $oid.Substring(2, 2) + "\" + $oid
    )
    if (
        (Test-Path -LiteralPath $cachedObject -PathType Leaf) -and
        (Get-Item -LiteralPath $cachedObject).Length -eq $size
    ) {
        continue
    }
    [pscustomobject]@{
        oid = $oid
        size = $size
        path = $file.FullName
    }
}

if (-not $objects) {
    git -C $projectRoot lfs checkout -- $Path
    if ($LASTEXITCODE -ne 0) {
        throw "Git LFS checkout failed."
    }
    Write-Output "All objects under $Path are already materialized."
    exit 0
}

$credentialLines = "protocol=https`nhost=github.com`n`n" |
    git credential fill
$username = (($credentialLines | Where-Object { $_ -like "username=*" }) -replace "^username=", "")
$password = (($credentialLines | Where-Object { $_ -like "password=*" }) -replace "^password=", "")
if (-not $username -or -not $password) {
    throw "GitHub credentials are unavailable."
}
$basic = [Convert]::ToBase64String(
    [Text.Encoding]::ASCII.GetBytes("${username}:${password}")
)

$addresses = @(
    "20.6.7.17"
    "57.155.223.240"
    (Resolve-DnsName github.com -Type A -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress } |
        Select-Object -ExpandProperty IPAddress)
) | Select-Object -Unique

$batchUri = $RemoteUrl.TrimEnd("/") + "/info/lfs/objects/batch"
$downloadRows = @()
$batchSize = 4
$preferredAddress = $null
for ($offset = 0; $offset -lt $objects.Count; $offset += $batchSize) {
    $chunk = @(
        $objects |
            Select-Object -Skip $offset -First $batchSize
    )
    $body = @{
        operation = "download"
        transfers = @("basic")
        objects = @($chunk | Select-Object oid, size)
    } | ConvertTo-Json -Depth 6 -Compress

    $batchResponse = $null
    $candidateAddresses = @(
        $preferredAddress
        $addresses
    ) | Where-Object { $_ } | Select-Object -Unique
    foreach ($address in $candidateAddresses) {
        $raw = curl.exe -sS --http1.1 --connect-timeout 10 `
            --retry 2 --retry-delay 2 --retry-all-errors `
            --resolve "github.com:443:${address}" `
            -X POST $batchUri `
            -H "Authorization: Basic $basic" `
            -H "Accept: application/vnd.git-lfs+json" `
            -H "Content-Type: application/vnd.git-lfs+json" `
            --data-binary $body
        if ($LASTEXITCODE -ne 0 -or -not $raw) {
            continue
        }
        try {
            $candidate = $raw | ConvertFrom-Json
        }
        catch {
            continue
        }
        if ($candidate.objects.Count -eq $chunk.Count) {
            $batchResponse = $candidate
            $preferredAddress = $address
            break
        }
    }

    if (-not $batchResponse) {
        throw "Unable to obtain a Git LFS batch response for offset $offset."
    }
    $downloadRows += @($batchResponse.objects)
}

foreach ($item in $downloadRows) {
    if ($item.error) {
        throw "LFS batch error for $($item.oid): $($item.error.message)"
    }
}

$downloadRows | Select-Object oid, @{
    Name = "href"
    Expression = { $_.actions.download.href }
} | ForEach-Object -Parallel {
    $oid = $_.oid
    $targetDirectory = Join-Path $using:objectRoot (
        $oid.Substring(0, 2) + "\" + $oid.Substring(2, 2)
    )
    New-Item -ItemType Directory -Path $targetDirectory -Force |
        Out-Null
    $target = Join-Path $targetDirectory $oid
    $downloaded = $false
    for ($attempt = 1; $attempt -le 6; $attempt++) {
        curl.exe -sS -L --http1.1 --continue-at - `
            --retry 3 --retry-delay 2 --retry-all-errors `
            --connect-timeout 30 `
            --output $target $_.href
        if ($LASTEXITCODE -eq 0) {
            $downloaded = $true
            break
        }
        Start-Sleep -Seconds 2
    }
    if (-not $downloaded) {
        throw "LFS download failed for $oid"
    }
    $actual = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $oid) {
        throw "LFS SHA256 mismatch for $oid"
    }
} -ThrottleLimit 12

git -C $projectRoot lfs checkout -- $Path
if ($LASTEXITCODE -ne 0) {
    throw "Git LFS checkout failed."
}
Write-Output "Materialized $($objects.Count) S02 LFS objects."
