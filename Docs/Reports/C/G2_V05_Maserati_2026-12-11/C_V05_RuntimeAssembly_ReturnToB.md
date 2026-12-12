# V05 Runtime Assembly Return To B

Date: 2026-12-11

Vehicle: V05, 2004 Maserati Quattroporte (M139)

Decision: `FAIL / RETURN TO B`

## Observed Failures

1. Rear wheel visual meshes contain stray geometry.
   - `SM_V05_Wheel_RL` local X bounds: `-167.9323 .. +167.9323 cm`.
   - `SM_V05_Wheel_RR` local X bounds: `-167.9323 .. +167.9323 cm`.
   - Expected wheel-local X/Z radius: approximately `+/-34.896 cm`.
   - During wheel spin this oversized geometry sweeps far outside the vehicle.

2. Rear axle position in the manifest is inconsistent with the vehicle dimensions.
   - `Wheel_FL.unrealActorLocationCm.X = 3.309 cm`.
   - `Wheel_RL.unrealActorLocationCm.X = -169.805 cm`.
   - Resulting wheelbase: `173.114 cm`.
   - Quattroporte M139 reference wheelbase: approximately `306.6 cm`.
   - Runtime test position used for visual diagnosis: rear axle X `-303.291 cm`.

3. Door orientation was rechecked after runtime correction.
   - The user confirmed the door presentation is acceptable.
   - Door orientation is not an active return-to-B blocker in this report.

4. A visual-only wheel workaround is not acceptable as final delivery.
   - Replacing `Wheel_RL/RR` with front-wheel meshes is only a temporary diagnosis.
   - B must correct the rear wheel source objects, pivots, normals, and export transforms.

## Reproduction

1. Launch `Open_V05.cmd`.
2. Wait for `Loaded V05 preview vehicle`.
3. Drive with `W/S` and steer with `A/D`.
4. Observe rear wheel geometry sweeping through the floor and around the vehicle.
5. Orbit with `Left/Right`; observe door inner/outer presentation reversing between sides.
6. Reset with `R`; the vehicle returns to 0 km/h but wheel and door geometry remain incorrect.

## Required B Fix

- Recenter `V05_Wheel_RL` and `V05_Wheel_RR` so each object origin is at the wheel center.
- Remove any stray/disconnected geometry from both rear-wheel source objects.
- Re-export rear wheels at the correct rear axle position; validate wheelbase against the source body/wheel arches.
- Re-import and verify:
  - closed wheel span is approximately `+/-34.896 cm`;
  - rear wheels sit inside the rear arches at rest;
  - wheel spin does not translate the wheel center;
  - front steering does not translate the wheel center;
  - each door outer painted face remains outward through full open/close travel.

## C Status

```text
V05 STATIC PART PRESENCE = PASS
V05 RUNTIME VISUAL ASSEMBLY = FAIL
V05 WHEEL PIVOT/GEOMETRY = FAIL / RETURN TO B
V05 DOOR ORIENTATION = FAIL / RETURN TO B
V05 FINAL PASS = NOT YET
```
