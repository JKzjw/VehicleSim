# A S03 Integration Result

> Superseded by `Docs/A_G1_CandidateAcceptance_2026-12-05.md`. The later report
> includes the B/C candidate merge, V06 Blueprint integration, runtime visual
> collision ownership fix, and a full rerun of the C acceptance suite.

Date: 2026-12-05
Owner: A
Engine: Unreal Engine 5.8.4
Branch: `feat/g1-v04-s03-integration`

## Merged Inputs

- C physics and parameter UI:
  `feat/c-integration-s03@bc2d8df5e5bdb6bbb06be6111054318c552c159c`
- B simple floor fix:
  `feat/b-s03-simple-floor@543746f2dc48218cc4f7f74008979d4e08694b53`

Both branches merged without text conflicts.

## Build

`VehicleSimEditor Win64 Development` passed after the physics, UI, simple-floor,
and acceptance-runner integration.

## A Scene Result: PASS

S03 scene management passed on the merged branch:

- Level loads from
  `/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom`.
- Both official spawn markers exist at the new positions.
- The scene profile defaults to two V04 vehicles.
- Two `BP_Vehicle_V04` instances spawn.
- Vehicle reset restores both positions, velocities, collision state and camera
  transforms.
- Scene switch and scene reset both respawn the two defaults.
- `S03_COL_SimpleFloorActor` is `BlockAll` / `QueryAndPhysics`, hidden in game,
  and its top surface traces at `Z=0`.

Report:

```text
Saved/S03/A_Stage5SceneReset.json
```

## C Environment Collision: PASS

Re-running C's environment acceptance produced:

- Wall collision and reset: PASS.
- Podium collision and reset: PASS.
- Front contact, symmetric impulse path and visual deformation: PASS.

Report:

```text
Saved/S03/C_V04EnvironmentCollision.json
```

## Remaining Blockers

### B: visual mesh collision is still enabled

The merged level still has:

```text
S03_Showroom_Visual
collisionEnabled = QueryAndPhysics
collisionProfile = Custom
```

The import script requested NoCollision, but the saved map does not contain that
state. B must set the visual actor to `NoCollision`, save
`L_S03_Showroom`, retain `S03_COL_Proxy` and
`S03_COL_SimpleFloorActor` as the only collision owners, and push a new commit.

### C: S03 direct driving does not reproduce

On the same simple floor and with the documented isolation flags, A's rerun
produced:

```text
groundContact       = true
driveBehavior       = false
steerBehavior       = false
resetBehavior       = false
driveSpeedKmh       = 0.018
startYawDegrees     = 90.000
endYawDegrees       = 90.011
```

This does not reproduce B's stored `43.035 km/h` result. The visual-collision
blocker should be fixed first, then C should rerun and report the exact branch,
commit, command line and JSON.

### C: spring warning persists

The exact warning remains:

```text
Spring configuration is invalid! Please make sure the center of mass is
located inside the area covered by the springs.
```

The merged `DA_VehiclePhysics_V04` contains:

```text
MassKg        = 2700
CenterOfMass  = (-180, 0, 50) cm
WheelRadius   = 47.686 cm
FL            = (-0.246, -90.609, 47.686)
FR            = (-0.246, 90.609, 47.686)
RL            = (-374.867, -90.633, 47.686)
RR            = (-374.867, 90.623, 47.686)
```

The horizontal COM is inside the wheel footprint, so A's earlier boundary-COM
explanation is not sufficient for the current asset. C must inspect how the
static-mesh vehicle's local spring positions are supplied to
`SetupSuspension`, since UE 5.8.4 expects COM-relative spring positions for
mass distribution while the same positions are also used for world wheel
traces.

## Visible Editor Evidence

The normal visible Unreal Editor is open on `L_S03_Showroom`. A high-resolution
editor viewport capture was saved:

```text
Saved/Screenshots/WindowsEditor/HighresScreenshot00000.png
SHA-256:
1E0C70CD7DAA8EF963FA9BFD9596BDE36E6698E56EEBCCE794CA0E2E0CA370B5
```

Actor/layout evidence:

```text
Saved/S03/A_S03G1Layout.json
```

## G1 Result

```text
G1 = NOT PASSED
```

Scene management and environment collisions pass. Final S03 free driving,
steering and reset remain blocked by B's visual collision state and C's
unreproduced direct-drive/spring behavior.
