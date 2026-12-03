param(
    [string]$RepoPath = "C:\Users\lhjnc\Documents\Codex\2026-12-01\b-b-b-b-b-github\work\VehicleSim_v07_release",
    [string]$TokenPath = "C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B\99_工具\GitHub令牌填写.txt"
)

$ErrorActionPreference = "Stop"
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
