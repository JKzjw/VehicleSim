# S03 Vehicle Collision Physics

> 2026-12-03 update: Real V04 collision acceptance now supersedes the isolated
> rigid-body result as G1 evidence. See `Docs/C_测试矩阵.md` and
> `Docs/C_物理与参数UI可复现说明.md`. The isolated pawn remains a diagnostic
> tool only. The current cosmetic deformation still must not be described as
> plastic or finite-element vehicle damage.

## Scope

The current S03 dual-vehicle test is an isolated rigid-body collision proxy. It
validates contact direction, impulse exchange, reset behavior, and a visual
damage placeholder. It is not a production vehicle damage system.

The test pawn uses the V04 envelope as a full-vehicle box:

- Forward direction: local `+X`
- Box half extent: `305 x 123 x 112.5 cm`
- Mass: `2700 kg`
- Restitution: `0.05`
- Static/dynamic friction: `0.9 / 0.8`
- CCD: enabled

Both vehicles start on the same world X axis. Vehicle A has yaw `0` and moves
in `+X`; vehicle B has yaw `180` and moves in `-X`. The acceptance test starts
with `25.2 km/h` per vehicle, or `50.4 km/h` closing speed.

The isolated test ignores the showroom collision proxy at the pawn level so the
result measures vehicle-to-vehicle contact. The separate S03 Python check still
validates `S03_COL_Proxy`, `EnvironmentStatic`, walls, floor, and spawn points.

## Physics Settings

Chaos substepping is configured at `240 Hz` with up to `8` substeps:

```ini
[/Script/Engine.PhysicsSettings]
bSubstepping=True
MaxSubstepDeltaTime=0.0041666667
MaxSubsteps=8
```

Gravity is disabled during this isolated contact test. The purpose is to remove
floor penetration and showroom geometry from the car-to-car measurement; it is
not a replacement for a gameplay vehicle controller with suspension and tires.

The report records both the raw rigid-body hit and a geometry-derived front
center point. The head-to-head check requires:

- both hit locations to be in the front 25% of the vehicle box,
- the two front center points to be within `10 cm` on the longitudinal axis,
- no vertical drift above `50 cm`,
- both vehicles to reset position and velocity.

## Deformation Status

The current deformation is a cosmetic component-transform prototype. On a
vehicle-to-vehicle hit it moves and compresses the hood, slightly compresses the
body, and shifts the front wheels. The amount is scaled from the first impact
impulse and is restored by `ResetVehicle`.

This does not change vertices, collision geometry, or the V04 static meshes. It
therefore must not be described as vehicle damage or crumple physics in the
final acceptance report. A real implementation needs one of:

- morph targets authored for the hood/front fascia,
- a dedicated damaged mesh or damage vertex animation,
- a Chaos geometry collection or fractured front assembly,
- a damage component that swaps meshes based on impact energy.

## Open-Source Reference

The KinetiForge vehicle project was inspected as a physics reference:
<https://github.com/myoozy/KinetiForge-Vehicle-System>

It uses Chaotic vehicle assembly, tire friction curves, suspension modeling, and
an async fixed physics schedule. Its checked-in `DefaultEngine.ini` uses a
`1/120 s` fixed step with internal suspension integration targeting `1/480 s`;
the `240 Hz` value in this project is our collision-test setting, not a copied
KinetiForge constant. Its tire configuration also uses a global friction
multiplier (default `1.5`), but that is a tire-force scale, not a rigid-body
restitution or crash-deformation parameter.

KinetiForge does not provide the generic `2700 kg` V04 mass, a frontal crash
deformation model, or a ready-to-use collision-damage mesh. The project
therefore reuses the useful architecture ideas (fixed stepping, explicit
contact validation, clear units), while keeping this S03 test scoped and
reproducible.
