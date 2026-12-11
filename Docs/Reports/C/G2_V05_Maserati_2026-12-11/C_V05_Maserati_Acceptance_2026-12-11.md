# C V05 Maserati Acceptance

Date: 2026-12-11

## Baseline

- A integration branch: `feat/a-v05-maserati-integration`
- A integration SHA: `175efd1219531200adc3cb56dcc546b79ee76c7a`
- C branch: `codex/g2-v05-final-audit`
- Vehicle: V05 SportsCar, 2004 Maserati Quattroporte (M139)
- Engine: Unreal Engine `5.8.4`

## Final Status

```text
V05 STATIC ASSET = PASS
V05 A INTEGRATION = PASS
V05 RUNTIME VISUAL ASSEMBLY = FAIL
V05 S01 CHAOS PHYSICS = PASS
V05 S02 SPAWN A PHYSICS = PASS
V05 S02 SPAWN B PHYSICS = FAIL
V05 DUAL COLLISION = PASS
V05 PARAMETER BEHAVIOR = PASS
V05 PARAMETER UI = PASS
V05 VALID 1920x1080 PERFORMANCE = BLOCKED
V05 FINAL PASS = NOT YET
```

## Static and Part Integration

The formal asset audit confirms:

- 12/12 visual parts present;
- 3 LODs per part;
- all material slots assigned;
- 48-triangle collision proxy with material;
- 12/12 Blueprint mesh bindings;
- all preview parts visible;
- V05 registered to the correct Profile and Blueprint;
- four doors, Hood, Trunk, and SteeringWheel open and reset correctly.

Measured part motion:

- doors: `68 deg`;
- Hood: `65 deg`, center rise `15.426 cm`;
- Trunk: `80 deg`, center rise `101.750 cm`;
- steering wheel: `180 deg`;
- part reset: all rotation deltas `0`;
- vehicle reset location error: `0 cm`.

The A verifier reports a Registry load warning because unrelated vehicle
profiles were not materialized in the isolated C worktree. V05 itself resolved
correctly, and all V05 static/runtime checks passed.

### Runtime Visual Assembly

The parameter UI screenshot, taken after `ResetVehicle`, shows the Blueprint
visual parts in an exploded state:

- front wheels are visibly detached from the body;
- door and body panels have large relative offsets;
- the closed runtime vehicle is not assembled like the source preview.

The current verifier only checks component presence, material slots, and
rotation/reset deltas. Those checks do not validate closed relative transforms
between the 12 meshes. B must correct the Blueprint component transforms or the
exported pivot-local geometry and provide a new closed-vehicle runtime capture.

Evidence:

`Docs/Reports/C/G2_V05_Maserati_2026-12-11/Images/C_V05ParameterUI.png`

## Physics Tuning

The initial temporary PhysicsProfile used:

`CenterOfMass = (20, 0, 25) cm`

The wheel X range is `+3.309` to `-169.805 cm`, so the center of mass was
outside the spring area. Chaos reported:

`Spring configuration is invalid! center of mass is outside the springs.`

C corrected the horizontal center to the wheelbase midpoint:

`CenterOfMass = (-83.248, 0, 35) cm`

This corrected the previous two-wheel-only contact. No further mass,
suspension, friction, or torque tuning was applied in this pass.

## PhysicsBridge

### S01 Garage

`PASS`

- Peak drive: `19.148 km/h`
- Peak reverse: `10.421 km/h`
- Steering yaw: `5.185 deg`
- Brake: PASS
- Four-wheel contact: PASS
- Reset: PASS
- Pose: PASS, pitch `1.405 deg`, roll `1.292 deg`
- Maximum vertical drift: `8.727 cm`

### S02 CityRoad Spawn A

`PASS`

- Peak drive: `25.688 km/h`
- Peak reverse: `28.381 km/h`
- Steering yaw: `3.016 deg`
- Brake, ground, pose, and reset: PASS
- Four-wheel contact: PASS
- Maximum vertical drift: `15.995 cm`

### S02 CityRoad Spawn B

`FAIL`

- Driving: `26.382 km/h`, PASS
- Steering: `3.000 deg`, PASS
- Braking and four-wheel grounding: PASS
- Reverse: `0.033 km/h`, FAIL
- Reset: PASS

The vehicle brakes to rest at approximately X `-3202 cm`, then moves only
about 1 cm backward in the two-second reverse stage. This may be local geometry
or rearward occlusion, but the formal spawn is not fully accepted as-is.

An isolated debug-floor rerun at the same spawn passed all stages:

- peak drive `28.372 km/h`;
- peak reverse `26.780 km/h`;
- four-wheel contact, steering, braking, pose, and reset: PASS.

This isolates the formal S02-B reverse failure to local scene collision or
rearward geometry rather than the V05 drivetrain.

## Collision

Provisional S02 combined-mesh obstacle probes:

- yaw `0`: PASS, impulse `1,982,847.125`;
- yaw `90`: PASS, impulse `2,021,562.500`;
- both show front contact, deformation, four grounded wheels, and reset.

These are not final category evidence because `SM_S02_Collision` is still one
combined BlockAll mesh. Building, guardrail, and bridge categories remain
pending the required collision split.

### Dual Vehicle

`PASS`

Two V05 vehicles generated two collision events and symmetric impulse
`1,777,825.125`. The closing speed was `61.2 km/h`.

- vertical motion remained contained;
- both vehicles reset within tolerance;
- final speeds were `5.567` and `0.626 km/h`.

The daylight S02 impact screenshot is:

`Docs/Reports/C/G2_V05_Maserati_2026-12-11/Images/C_V05HeadOn_Impact.png`

## Parameter UI

Parameter behavior: `PASS`.

- mass response;
- engine torque response;
- brake torque response;
- tire friction response;
- suspension response.

Parameter UI: `PASS`.

- five controls applied;
- telemetry confirmed;
- reset before capture;
- screenshot:
  `Docs/Reports/C/G2_V05_Maserati_2026-12-11/Images/C_V05ParameterUI.png`

## Performance

The runner used foreground D3D12/SM6 on an NVIDIA RTX 5060 Laptop GPU.

Every 1920x1080 attempt was clamped by the active Windows desktop to a smaller
viewport:

- windowed: `1423 x 889`;
- fullscreen: `1707 x 1067`.

Measured performance remained above the FPS target, but the report is
**invalid for acceptance** because the required `1920 x 1080` viewport was not
actually obtained.

## Evidence

- S01 PhysicsBridge:
  `Stages/C_V05S01PhysicsBridge_Tuned.json`
- S02 spawn A:
  `Stages/C_V05S02PhysicsBridge_SpawnA.json`
- S02 spawn B:
  `Stages/C_V05S02PhysicsBridge_SpawnB.json`
- S02 spawn B isolated debug floor:
  `Stages/C_V05S02PhysicsBridge_SpawnB_DebugFloor.json`
- obstacle yaw 0:
  `Stages/C_V05S02Obstacle_Yaw0.json`
- obstacle yaw 90:
  `Stages/C_V05S02Obstacle_Yaw90.json`
- dual collision:
  `Stages/C_V05S02HeadOnCollision.json`
- parameter behavior:
  `Stages/C_V05ParameterBehavior.json`
- parameter UI:
  `Stages/C_V05ParameterUI.json`
- performance:
  `Stages/C_V05Performance_1920x1080.json`
- PhysicsProfile:
  `Stages/C_V05PhysicsProfile_Final.json`

## Required Follow-up

1. Correct the exploded runtime visual assembly in `BP_Vehicle_V05`.
2. Remove or correct the rearward obstruction near `S02_Spawn_Vehicle_B`.
3. Run performance on a foreground desktop that can expose a true
   `1920 x 1080` viewport.
4. Repeat building/guardrail targets after B splits S02 collision geometry.
