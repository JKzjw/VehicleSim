# C Final Physics and UI Integration

## Delivery

- Branch: `feat/c-integration-s03`
- A scene-management commit `b38fe6c` is already an ancestor of this branch.
- Unreal Engine: `5.8.4`
- Vehicle: `BP_Vehicle_V04`
- Physics profile: `DA_VehiclePhysics_V04`
- Scene: `/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom`
- Parameter UI: `UVehiclePhysicsPanelWidget`, created at runtime; no additional UMG asset is required.

## Accepted Results

| Test | Result | Key evidence |
| --- | --- | --- |
| Real V04 drive, steer, brake, reset | PASS | `7.248 km/h` drive speed, yaw change, full stop, reset PASS |
| Mass behavior | PASS | `4.616` vs `2.308 km/h` after equal impulse |
| Engine torque behavior | PASS | `12.586` vs `51.615 km/h` wheel speed |
| Brake torque behavior | PASS | `29.973` vs `0.671 km/h` remaining speed |
| Tire friction behavior | PASS | `12.600` vs `0.008 km/h` lateral remaining speed |
| Suspension behavior | PASS | Final Z `-24.598` vs `5.141 cm` |
| Parameter UI | PASS | Five controls applied and telemetry confirmed |
| S03 wall and podium collision | PASS | Both impact events observed; visual deformation and reset PASS |
| Two-V04 head-on collision | PASS | Two head impacts, symmetric impulses, visual deformation and reset PASS |

The drive, steer, brake and reset test uses C's independent acceptance floor. This isolates C vehicle behavior from the unresolved S03 proxy ground contact and must not be reported as S03 free-driving acceptance.

## Current Blocker

V04 cannot drive from the current S03 spawn when it contacts `S03_COL_Proxy` directly.

- The proxy has `simpleElements=0` and runs as `Complex as Simple`.
- All four V04 wheels report contact, but wheel angular velocity and vehicle speed remain zero.
- Disabling chassis collision does not solve it.
- Raising engine torque to `900 Nm` does not solve it.
- Lowering tire friction to `0.6` does not solve it.
- B must provide a simple floor collider while retaining explicit wall, entrance-column and podium collision.

Failure evidence: `Saved/Physics/C_V04PhysicsBridge_S03_Final.json`.

### 2026-12-05 B resolution

B has replaced the complex floor with `S03_COL_SimpleFloorActor` and retained
the 96-triangle complex proxy for walls, entrance columns, and podium. The
ground probe now reports `onSimpleFloor=1`, four wheels contact the simple
floor, and isolated drive/steer checks pass. The environment collision runner
also passes wall and podium impacts with reset.

The old five-second combined PhysicsBridge still hits the S03 end wall and
returns FAIL after reversed speed and heading. Treat free driving and
environment collision as separate acceptance stages; do not use that combined
status as the only G1 result.

## Commands

### Clean-floor vehicle acceptance

```powershell
$ue = 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$arguments = @(
  'C:\Users\mali\VehicleSim\VehicleSim.uproject',
  '/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom',
  '-game', '-NullRHI', '-CVehicleId=V04',
  '-RunCPhysicsAcceptance', '-ExitAfterCPhysicsAcceptance',
  '-CPhysicsSkipParameterMutations',
  '-CPhysicsUseOnlyDebugFloor', '-CPhysicsUseDebugFloor',
  '-unattended', '-nosplash', '-nop4', '-NoSound'
)
$p = Start-Process -FilePath $ue -ArgumentList $arguments -Wait -PassThru
$p.ExitCode
```

### Parameter behavior

Use `-RunCParameterAcceptance -ExitAfterCParameterAcceptance` with `-NullRHI`.

### Parameter UI and screenshot

Use `-RunCParameterUIAcceptance -ExitAfterCParameterUIAcceptance` without `-NullRHI`.

### S03 environment collision

Use `-RunCEnvironmentAcceptance -ExitAfterCEnvironmentAcceptance`.

### Head-on collision

Use `-RunCHeadOnAcceptance -ExitAfterCHeadOnAcceptance`.
Add `-VisualizeCHeadOnAcceptance` to save the impact screenshot.

## Archived Evidence

- `Docs/Reports/C/C_V04PhysicsBridge_CleanFloor.json`
- `Docs/Reports/C/C_V04ParameterBehavior.json`
- `Docs/Reports/C/C_V04ParameterUI.json`
- `Docs/Reports/C/C_V04EnvironmentCollision.json`
- `Docs/Reports/C/C_V04HeadOnCollision.json`
- `Docs/Reports/C/C_V04PhysicsBridge_S03_ComplexCollision_FAIL.json`
- `Docs/Images/C/C_V04ParameterUI.png`
- `Docs/Images/C/C_V04HeadOn_Impact.png`

## Integration

After B replaces the S03 proxy ground with simple collision, merge this branch into `feat/g1-v04-s03-integration` and rerun:

1. V04 free driving from both S03 spawn points.
2. Wall, entrance-column and podium blocking without bypassing the proxy.
3. Two-V04 head-on collision and reset.
4. Parameter UI while the vehicle is inside S03.

Do not mark G1 free-driving acceptance as passed until the S03 proxy direct-contact test succeeds.
