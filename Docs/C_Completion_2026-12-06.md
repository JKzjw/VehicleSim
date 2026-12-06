# C G1 Physics Completion - 2026-12-06

## Result

C-owned physics, S03 driving, reset, collision, parameter UI, and V06 physics
integration are complete on branch `codex/g1-c-physics-v06-final`.

- Integration baseline: `b17c0e1`
- Engine: Unreal Engine 5.8.4
- Build: `VehicleSimEditor Win64 Development`, Unity Build, PASS
- C result: PASS for the scope below
- Overall G1 still requires A/B scene and visual signoff

## Root Causes Fixed

- Chaos computed sprung masses from body-local wheel positions. The setup path
  now uses COM-relative positions for mass distribution and restores body-local
  positions for wheel traces and suspension simulation.
- The S03 driving test measured the final speed after the vehicle had already
  hit the end wall. It now measures peak free-drive speed before the wall.
- Reset validation compared an unstable initial actor origin Z against the
  physical landing pose. Reset now preserves the physical landing height,
  restores X/Y and yaw, and requires all four wheels to contact the ground.
- Reset left first gear engaged, allowing idle creep. Reset now stays neutral
  until the next throttle input.
- V06 initially retained the V04 wheel radius (`47.686 cm`). Vehicle wheel
  dimensions are now applied from each vehicle profile (`37.277 cm` for V06).
- Environment impact-local X used a fixed 180 cm limit. It now derives the
  limit from the tested vehicle's forward extent.
- Head-on collision counting treated continuous contact frames as new events.
  It now records one first event per vehicle.
- Parameter UI camera now frames the active vehicle instead of a stale scene
  coordinate.

## Acceptance Evidence

### S03 V04 Physics

- Status: PASS
- Peak free-drive speed: `13.863 km/h`
- Drive distance before wall: `498.839 cm`
- Steering: PASS
- Braking: PASS
- Reset: PASS
- Reset grounded wheels: `4`
- Ground Z: `0.000`
- Max wheel-contact Z delta: `0.000`

Evidence:

- `Docs/Reports/C/Final_2026-12-06/C_V04PhysicsBridge.json`
- `Docs/Reports/C/Final_2026-12-06/C_V04S03FreeDrive.json`
- `Docs/Reports/C/Final_2026-12-06/C_V04S03Reset.json`

### S03 V06 Physics

- Status: PASS
- Peak free-drive speed: `4.461 km/h`
- Steering: PASS
- Braking: PASS
- Reset: PASS
- Reset grounded wheels: `4`
- Ground Z: `0.000`
- Max wheel-contact Z delta: `0.000`
- Production wheel radius: `37.277 cm`

Evidence:

- `Docs/Reports/C/Final_2026-12-06/C_V06PhysicsBridge.json`
- `Docs/Reports/C/Final_2026-12-06/C_V06S03FreeDrive.json`
- `Docs/Reports/C/Final_2026-12-06/C_V06S03Reset.json`
- `Docs/Reports/C/V06PhysicsIntegration.json`
- `Docs/Reports/C/V06CollisionInspection.json`

### S03 Environment Collision

V04:

- Overall: PASS
- Wall: PASS
- Podium: PASS
- Wall reset: PASS
- Podium reset: PASS

V06:

- Overall: PASS
- Forward extent: `277.309 cm`
- Dynamic local-X limit: `318.906 cm`
- Wall hit/local X: `277.597 cm`
- Podium hit/local X: `277.317 cm`
- Wall/Podium reset: PASS

Evidence:

- `Docs/Reports/C/Final_2026-12-06/C_V04EnvironmentCollision.json`
- `Docs/Reports/C/Final_2026-12-06/C_V06EnvironmentCollision.json`
- `Docs/Reports/C/Final_2026-12-06/C_V04S03EndWall.json`
- `Docs/Reports/C/Final_2026-12-06/C_V06S03EndWall.json`

### Head-On Collision

- Status: PASS
- Vehicles: 2 x V04
- Collision events: `2`
- Closing speed: `61.200 km/h`
- Symmetric impulse: `1156684.125`
- Head-to-head contact: PASS
- Visual deformation: PASS
- Reset: PASS

Evidence:

- `Docs/Reports/C/Final_2026-12-06/C_V04HeadOnCollision.json`

### Parameter Behavior

- Status: PASS
- Mass: PASS
- Torque: PASS
- Brake: PASS
- Friction: PASS
- Suspension: PASS

Evidence:

- `Docs/Reports/C/Final_2026-12-06/C_V04ParameterBehavior.json`

### Parameter UI

- V04 status: PASS
- V06 controls/telemetry status: PASS
- Controls: 5
- Reset before capture: PASS
- Screenshot size: 1280 x 720
- V04 screenshot contains the vehicle and showroom

Evidence:

- `Docs/Reports/C/Final_2026-12-06/C_V04ParameterUI.json`
- `Docs/Reports/C/Final_2026-12-06/C_V06ParameterUI.json`
- `Docs/Images/C/Final_2026-12-06/C_V04ParameterUI.png`
- `Docs/Images/C/Final_2026-12-06/C_V06ParameterUI_UIOnly.png`

The V06 screenshot is UI/telemetry evidence only. V06 visual review remains B's
scope; the current worktree does not contain all V06 visual-mesh LFS payloads.

## Logs

`Docs/Logs/C/Final_2026-12-06/` contains the saved V04/V06 physics,
environment, head-on, parameter, and final-run logs.

## Scope Boundary

This report closes C's remaining physics/acceptance work. It does not replace:

- A's complete G1 scene-management signoff.
- B's final V06 visual, material, lighting, LOD, and performance signoff.
- A/B acceptance of any final integration merge conflicts or binary assets.
