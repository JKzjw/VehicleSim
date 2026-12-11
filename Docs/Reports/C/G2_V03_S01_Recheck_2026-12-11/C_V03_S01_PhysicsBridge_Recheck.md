# V03/S01 PhysicsBridge Recheck

Date: 2026-12-11

## Baseline

- Test harness: `codex/g2-nine-vehicle-parts-audit@2d877ca`
- Formal S01/V03 assets and Registry source:
  `feat/a-v03-s01-integration@cdc7b11`
- Vehicle: V03 Hatchback, Volkswagen Golf GTI 2025
- Scene: S01 Garage
- Engine: Unreal Engine `5.8.4`

## Result

**V03/S01 remains open. PhysicsBridge result: FAIL.**

The SceneProfile and V03 vehicle assets loaded successfully. Ground contact,
braking, reset, mass, friction, torque, and suspension checks passed.

| Check | Result | Evidence |
| --- | --- | --- |
| Scene spawn | PASS | one V03 spawned in S01 |
| Ground contact | PASS | four wheels, minimum four |
| Drive | FAIL | peak `0.353 km/h`, distance `1.857 cm` |
| Steering | FAIL | yaw delta `0.011 deg` |
| Brake | PASS | `-0.398 -> 0.001 km/h` |
| Reset | PASS | four wheels, position/yaw/speed recovered |
| Pose stability | PASS | pitch `1.938 deg`, roll `0.144 deg` |

The failure is not a missing Profile or Registry entry in this run. The formal
registry loaded and spawned V03, but forward drive and steering did not produce
the required motion.

## Decision

V03/S01 must not be marked closed. The next action is to diagnose the
vehicle-side drivetrain/steering behavior on the formal S01 integration
baseline. UI work remains frozen.

## Evidence

- JSON:
  `Docs/Reports/C/G2_V03_S01_Recheck_2026-12-11/C_V03S01PhysicsBridge_FormalRegistry.json`
- Stage reports:
  `Docs/Reports/C/G2_V03_S01_Recheck_2026-12-11/Stages/C_V03S01FreeDrive.json`
- Stage report:
  `Docs/Reports/C/G2_V03_S01_Recheck_2026-12-11/Stages/C_V03S01Reset.json`
- Log:
  `Docs/Reports/C/G2_V03_S01_Recheck_2026-12-11/EvidenceLogs/C_V03S01_PhysicsBridge_FormalRegistry_2026-12-11.log`

## Reproduction

```powershell
$exe = 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$project = '<VehicleSim.uproject>'
$level = '/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage'
$args = @(
    $project
    $level
    '-game'
    '-NullRHI'
    '-CVehicleId=V03'
    '-CSceneId=S01'
    '-RunCPhysicsAcceptance'
    '-ExitAfterCPhysicsAcceptance'
    '-unattended'
    '-nosplash'
    '-nop4'
    '-NoSound'
    '-ExecCmds=DisableAllScreenMessages'
)
Start-Process -FilePath $exe -ArgumentList $args -Wait -WindowStyle Hidden
```
