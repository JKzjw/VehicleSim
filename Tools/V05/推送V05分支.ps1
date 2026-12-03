param(
    [string]$RepoPath = "C:\Users\lhjnc\Documents\Codex\2026-12-01\b-b-b-b-b-github\work\VehicleSim_v07_release",
    [string]$TokenPath = ""
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($TokenPath)) {
    $taskRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
    $tokenFile = Get-ChildItem -LiteralPath $taskRoot -Recurse -File -Filter "GitHub*.txt" |
        Where-Object { $_.Length -gt 40 } |
        Select-Object -First 1
    if (-not $tokenFile) {
        throw "GitHub token file was not found under $taskRoot"
    }
    $TokenPath = $tokenFile.FullName
}
$raw = Get-Content -Raw -LiteralPath $TokenPath
$tokenMatch = [regex]::Match(
    $raw,
    "(?:ghp_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})"
)
if (-not $tokenMatch.Success) {
    throw "GitHub token was not found in $TokenPath"
}

$basic = [Convert]::ToBase64String(
    [Text.Encoding]::ASCII.GetBytes(
        "x-access-token:$($tokenMatch.Value)"
    )
)

Push-Location $RepoPath
try {
    git -c safe.directory="*" status --short --branch
    git -c safe.directory="*" `
        -c "http.extraheader=AUTHORIZATION: basic $basic" `
        push -u origin feat/b-v05-integration
    if ($LASTEXITCODE -ne 0) {
        throw "git push failed"
    }
    git -c safe.directory="*" `
        -c "http.extraheader=AUTHORIZATION: basic $basic" `
        lfs push --all origin feat/b-v05-integration
    if ($LASTEXITCODE -ne 0) {
        throw "git lfs push failed"
    }
    git -c safe.directory="*" log -1 --oneline
} finally {
    Pop-Location
    Remove-Variable raw, tokenMatch, basic -ErrorAction SilentlyContinue
}
