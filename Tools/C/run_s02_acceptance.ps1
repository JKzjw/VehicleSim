param(
    [string]$VehicleId = "V04",
    [switch]$Build,
    [switch]$SkipPerformance,
    [switch]$CaptureHeadOn
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$project = Join-Path $projectRoot "VehicleSim.uproject"
$editor = "C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
$logRoot = Join-Path $projectRoot (
    "Docs\Logs\C\G2_S02_CityRoad_2026-12-11"
)
New-Item -ItemType Directory -Path $logRoot -Force | Out-Null

& (Join-Path $PSScriptRoot "run_s02_contract.ps1") -Build:$Build
if ($LASTEXITCODE -ne 0) {
    throw "S02 collision contract failed; acceptance suite was not run."
}

function Invoke-S02Runtime {
    param(
        [string]$Name,
        [string[]]$RunnerArgs,
        [switch]$VisibleRhi
    )

    $log = Join-Path $logRoot "$Name.log"
    $common = @($project, "-game")
    if (-not $VisibleRhi) {
        $common += "-NullRHI"
    }
    $common += @(
        "-unattended"
        "-nosplash"
        "-nop4"
        "-NoSound"
        "-ExecCmds=DisableAllScreenMessages"
        "-abslog=$log"
    )
    $arguments = @($common) + $RunnerArgs
    $windowStyle = if ($VisibleRhi) { "Normal" } else { "Hidden" }
    $process = Start-Process `
        -FilePath $editor `
        -ArgumentList $arguments `
        -Wait `
        -PassThru `
        -WindowStyle $windowStyle
    if ($process.ExitCode -ne 0) {
        throw "$Name failed with exit code $($process.ExitCode). Log: $log"
    }
}

foreach ($spawnTag in @(
    "S02_Spawn_Vehicle_A",
    "S02_Spawn_Vehicle_B"
)) {
    Invoke-S02Runtime `
        -Name "C_S02_${VehicleId}_PhysicsBridge_$spawnTag" `
        -RunnerArgs @(
            "-CVehicleId=$VehicleId"
            "-CSceneId=S02"
            "-CSpawnTag=$spawnTag"
            "-RunCPhysicsAcceptance"
            "-ExitAfterCPhysicsAcceptance"
        )
}

foreach ($obstacleTest in @(
    @{ Name = "BuildingFront"; Actor = "SM_S02_COL_Buildings"; Yaw = "0" },
    @{ Name = "BuildingSide"; Actor = "SM_S02_COL_Buildings"; Yaw = "90" },
    @{ Name = "Guardrail"; Actor = "SM_S02_COL_Rails"; Yaw = "0" },
    @{ Name = "BridgeBody"; Actor = "SM_S02_COL_Bridge"; Yaw = "180" }
)) {
    Invoke-S02Runtime `
        -Name "C_S02_${VehicleId}_$($obstacleTest.Name)" `
        -RunnerArgs @(
            "-CVehicleId=$VehicleId"
            "-CSceneId=S02"
            "-CTargetActorLabel=$($obstacleTest.Actor)"
            "-CProbeYawDegrees=$($obstacleTest.Yaw)"
            "-RunCSceneObstacleAcceptance"
            "-ExitAfterCSceneObstacleAcceptance"
        )
}

Invoke-S02Runtime `
    -Name "C_S02_${VehicleId}_DualCollision" `
    -RunnerArgs @(
        "-CVehicleId=$VehicleId"
        "-CSceneId=S02"
        "-RunCHeadOnAcceptance"
        "-ExitAfterCHeadOnAcceptance"
    )

if ($CaptureHeadOn) {
    Invoke-S02Runtime `
        -Name "C_S02_${VehicleId}_DualCollision_Visual" `
        -VisibleRhi `
        -RunnerArgs @(
            "-CVehicleId=$VehicleId"
            "-CSceneId=S02"
            "-ResX=1920"
            "-ResY=1080"
            "-RunCHeadOnAcceptance"
            "-VisualizeCHeadOnAcceptance"
            "-ExitAfterCHeadOnAcceptance"
        )
}

if (-not $SkipPerformance) {
    Invoke-S02Runtime `
        -Name "C_S02_${VehicleId}_RuntimePerformance_1920x1080" `
        -VisibleRhi `
        -RunnerArgs @(
            "-CVehicleId=$VehicleId"
            "-CSceneId=S02"
            "-ResX=1920"
            "-ResY=1080"
            "-RunCVehiclePerformanceAcceptance"
            "-ExitAfterCVehiclePerformanceAcceptance"
        )
}
