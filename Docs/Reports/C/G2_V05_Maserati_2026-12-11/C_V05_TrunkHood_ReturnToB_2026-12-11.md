# V05 Trunk And Hood Return To B

Date: 2026-12-11

Decision: `FAIL / RETURN TO B`

## Rear Trunk

The rear license plate and rear English badge are not part of the moving
trunk mesh.

- `Body`: 20 material slots, including:
  - slot 15 `V05_LicPlate_white`
  - slot 16 `V05_LicPlate_black`
  - slot 17 `V05_LicPlate_blue`
  - slot 18 `V05_LicPlate_yellow`
- `Trunk`: 3 material slots only:
  - `V05_chrome`
  - `V05_carpaint`
  - `V05_black`

Therefore, opening the trunk originally left the plate and rear badge fixed
to the body instead of moving with the trunk lid.

C implemented a runtime workaround:

- Body plate material slots 15-18 are hidden with `M_V05_HiddenSection`.
- Front and rear plate triangles are copied into separate ProceduralMesh
  components.
- The front plate remains fixed to `VisualRoot`.
- The rear plate and same-material lettering are attached to `Hinge_Trunk`.
- Rear trim is selected by Body local `X < -380 cm`.

## Front Hood And Engine Bay

- `Hood` has 6,480 triangles and only one `V05_carpaint` material slot.
- It is an outer skin only.
- No engine, intake, covers, radiator, hoses, or other engine-bay assembly is
  present in the 12-part V05 delivery.
- No inner wheel-house/fender liner assembly is delivered. Wheels can be seen
  through open body cavities from side/front angles.
- The front-facing Hood surface was transparent due to reversed face culling.
  C temporarily set `Hood.reverse_culling = true`; B must still fix source
  normals/two-sided presentation and add the missing engine-bay content.

## Reproduction

1. Launch `Open_V05.cmd`.
2. Press `F` to open Trunk.
3. Observe that the rear license plate and badge remain on the body.
4. Press `E` to open Hood.
5. Observe the empty engine compartment and the previously transparent hood.

## Required B Fix

- Deliver the rear license plate and all rear badges/lettering as source child
  objects of `Trunk` rather than runtime procedural copies.
- Add a complete engine-bay assembly with a closed lower boundary so the space
  is not visually empty.
- Add inner wheel-house/fender liners so wheels are not visible through the
  body or engine bay.
- Correct Hood normals or use a proper two-sided inner/outer hood construction.
- Re-export and verify that `E` and `F` animations move all attached trim with
  the corresponding lid.

## Status

```text
V05 TRUNK ATTACHED TRIM = PASS (C RUNTIME WORKAROUND)
V05 ENGINE BAY CONTENT = FAIL
V05 INNER WHEEL HOUSES = FAIL
V05 HOOD SURFACE VISIBILITY = PARTIAL C WORKAROUND
V05 FINAL PASS = NOT YET
```
