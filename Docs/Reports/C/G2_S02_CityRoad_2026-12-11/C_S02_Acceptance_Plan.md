# S02 CityRoad Acceptance Plan

Date: 2026-12-11

## Current State

Final acceptance is held because B's `dd1ad46` collision geometry is one
combined `BlockAll` mesh. See `C_S02_Interface_Blocker.md`.

The C runner now supports:

- `CSceneId=S02`;
- `CSpawnTag=S02_Spawn_Vehicle_A` and `S02_Spawn_Vehicle_B`;
- forward, steering, braking, reverse, and reset in PhysicsBridge;
- target-specific obstacle tests with `CTargetActorLabel`;
- directional obstacle probes with `CProbeYawDegrees`;
- scene-specific dual-vehicle collision;
- scene-specific 1920x1080 performance measurement.

## Required Test Matrix

| Stage | Target | Required result |
| --- | --- | --- |
| Contract | five split collision actors | PASS |
| Spawn A | V04 at `S02_Spawn_Vehicle_A` | ground contact, drive, steer, brake, reverse, reset |
| Spawn B | V04 at `S02_Spawn_Vehicle_B` | ground contact, drive, steer, brake, reverse, reset |
| Building front | `SM_S02_COL_Buildings`, yaw `0` | front contact, impulse, no tunneling |
| Building side | `SM_S02_COL_Buildings`, yaw `90` | side contact, impulse, no tunneling |
| Guardrail | `SM_S02_COL_Rails` | contact, impulse, rail thickness recorded |
| Bridge body | `SM_S02_COL_Bridge` | contact, impulse, no tunneling |
| Dual vehicle | two V04 vehicles | two collision events, symmetric impulses |
| Performance | foreground RTX at 1920x1080 | viewport verified, FPS threshold passed |

## Reproduction

After B publishes the split collision meshes and A publishes the formal S02
integration branch:

```powershell
pwsh -File Tools/C/run_s02_acceptance.ps1 -Build -CaptureHeadOn
```

For contract-only verification:

```powershell
pwsh -File Tools/C/run_s02_contract.ps1 -Build
```

For a single spawn:

```powershell
$exe = 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$project = '<formal S02 integration>.uproject'
$args = @(
    $project
    '-game'
    '-NullRHI'
    '-CVehicleId=V04'
    '-CSceneId=S02'
    '-CSpawnTag=S02_Spawn_Vehicle_A'
    '-RunCPhysicsAcceptance'
    '-ExitAfterCPhysicsAcceptance'
    '-unattended'
    '-nosplash'
    '-nop4'
    '-NoSound'
)
Start-Process -FilePath $exe -ArgumentList $args -Wait -WindowStyle Hidden
```

Performance must use a visible foreground process and real RTX RHI:

```powershell
pwsh -File Tools/C/run_s02_acceptance.ps1 -SkipPerformance:$false
```

The runner writes:

- `Saved/Physics/S02/C_V04S02PhysicsBridge.json`
- `Saved/S02/C_V04S02FreeDrive.json`
- `Saved/S02/C_V04S02Reset.json`
- `Saved/S02/C_V04S02ObstacleCollision.json`
- `Saved/S02/C_V04HeadOnCollision.json`
- `Saved/Performance/C_S02_V04_RuntimePerformance.json`
- logs under
  `Docs/Reports/C/G2_S02_CityRoad_2026-12-11/EvidenceLogs/`

## Required Defect Reporting

If a building floats, the vehicle passes through geometry, grounding fails, or
a guardrail is too thin, C must report:

- exact world location in cm;
- target actor and category;
- impact direction and impulse;
- vehicle location and speed;
- screenshot or video;
- command line and log path.
