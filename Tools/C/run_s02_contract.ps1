param(
    [switch]$Build
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$project = Join-Path $projectRoot "VehicleSim.uproject"
$engineRoot = "C:\Program Files\UE_5.8"
$editor = Join-Path $engineRoot "Engine\Binaries\Win64\UnrealEditor.exe"
$script = Join-Path $PSScriptRoot "verify_s02_collision_contract.py"
$log = Join-Path $projectRoot (
    "Saved\Logs\C_S02_Contract_2026-12-11.log"
)
$report = Join-Path $projectRoot (
    "Docs\Reports\C\G2_S02_CityRoad_2026-12-11\" +
    "s02_collision_contract.json"
)

if ($Build) {
    & (Join-Path $engineRoot "Engine\Build\BatchFiles\Build.bat") `
        VehicleSimEditor Win64 Development `
        "-Project=$project" `
        -WaitMutex -FromMsBuild -ForceUnity -DisableAdaptiveUnity `
        "-UBARootDir=C:\Users\mali\AppData\Local\Temp\UBA_VehicleSim_S02"
    if ($LASTEXITCODE -ne 0) {
        throw "VehicleSimEditor build failed."
    }
}

$args = @(
    $project
    "-NullRHI"
    "-unattended"
    "-nosplash"
    "-nop4"
    "-NoSound"
    "-ExecutePythonScript=$script"
    "-abslog=$log"
)
$process = Start-Process `
    -FilePath $editor `
    -ArgumentList $args `
    -Wait `
    -PassThru `
    -WindowStyle Hidden

if (-not (Test-Path -LiteralPath $report)) {
    throw "S02 contract report was not generated. Log: $log"
}
$result = Get-Content -LiteralPath $report -Raw |
    ConvertFrom-Json
Write-Output (
    "S02_CONTRACT=$($result.status) report=$report log=$log"
)
if ($result.status -ne "PASS") {
    exit 1
}
