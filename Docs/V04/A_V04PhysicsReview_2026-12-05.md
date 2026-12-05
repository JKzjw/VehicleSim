# V04 Physics Geometry Review

Date: 2026-12-05
Owner: A
Engine: Unreal Engine 5.8.4
Blueprint: `/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V04`

## Scope

This review checks the V04 Blueprint CDO, fixed hierarchy, wheel transforms,
wheel radius, collision ownership, and the geometry inputs required by
Chaos Vehicles. It does not claim that C's formal physics Pawn was reproduced;
the current integration branch does not contain that component.

Audit evidence:

- `Saved/V04/A_V04PhysicsAudit.json`
- `Saved/Logs/A_V04PhysicsAudit.log`
- `Tools/V04/inspect_v04_physics.py`
- `Docs/V04/Unreal部件导出.json`
- `Docs/V04/V04_physics_geometry_contract.json`

## Geometry Result

The Blueprint CDO reports:

```text
WheelRadiusMeters = 0.4768599868
```

The four wheel centers relative to the actor root are:

```text
FL (-0.246, -90.609, 47.686) cm
FR (-0.246,  90.609, 47.686) cm
RL (-374.867, -90.633, 47.686) cm
RR (-375.315,  89.711, 47.686) cm
```

Derived values:

```text
wheel radius              47.686 cm
wheelbase                374.845 cm
front track              181.218 cm
rear track               180.344 cm
```

The wheel radius and wheel-center Z exactly agree, so the tire contact plane
is the actor root plane. No wheel position was duplicated or mirrored to the
same side.

## Likely Spring Configuration Failure

Unreal's `FSuspensionUtility::ComputeSprungMasses` rejects a configuration
when any computed corner mass becomes negative. Its exact warning is:

```text
Spring configuration is invalid! Please make sure the center of mass is
located inside the area covered by the springs.
```

The V04 actor root is between the front-wheel contact points, not at the
vehicle center of mass. A COM of `(0, 0, 0)` is therefore on the front axle
boundary. Use an X/Y point strictly inside the four wheel centers.

Recommended initial COM:

```text
CenterOfMass = (-172.7, -0.23, 75.0) cm
```

This is approximately 54/46 front/rear weight distribution. The X/Y values are
geometry-derived; the Z range from 70 to 80 cm is the initial tuning window.

## Mass And Suspension Baseline

Use `2400 kg` initially, matching C's verified proxy vehicle. At 54/46:

```text
front corner sprung mass    648 kg
rear corner sprung mass     552 kg
front static load          6354.7 N
rear static load           5413.3 N
```

For a 1.4 Hz ride frequency and 0.35 damping ratio:

```text
front wheel rate           about 50141 N/m
rear wheel rate            about 42712 N/m
static sag                 about 12.7 cm
recommended max raise      10 cm
recommended max drop       15 cm
```

The physical targets above are authoritative. Chaos wheel properties are
converted by `MToCm` in UE 5.8.4, so do not copy raw default values without
checking the property unit convention.

## Blueprint Collision Result

All 12 V04 visual `StaticMeshComponent` instances are created with
`ECollisionEnabled::NoCollision`. Vehicle collision must therefore remain on
the formal physics chassis/collision component.

The current integration Blueprint has no
`UChaosWheeledVehicleMovementComponent`, no formal physics provider component,
and `DA_VehicleProfile_V04` has an empty `PhysicsProfile`. The runtime physics
parameters can only be accepted after C pushes/merges the formal vehicle Pawn
or component used for the S03 tests.

## Result

```text
A_V04_GEOMETRY_AUDIT: PASS
A_V04_WHEEL_RADIUS: PASS
A_V04_WHEEL_POSITIONS: PASS
A_V04_VISUAL_COLLISION: PASS (all visual meshes NoCollision)
A_V04_COM_ROOT_MISMATCH: CONFIRMED AS LIKELY CAUSE IF COM=(0,0,0)
A_V04_FORMAL_PHYSICS_RUNTIME: BLOCKED_PENDING_C_COMPONENT
```

Required C follow-up:

1. Set COM inside the wheel footprint, starting at `(-172.7, -0.23, 75.0)` cm.
2. Verify the four Chaos wheel positions use the values in this document.
3. Keep radius at `47.686 cm` / `0.47686 m`.
4. Start with mass `2400 kg` and the physical spring targets above.
5. Confirm the invalid-spring warning disappears before evaluating wheel speed.
6. Re-run clean-floor and S03 drive tests and report contact, speed, warning
   count, and the exact branch/commit used.
