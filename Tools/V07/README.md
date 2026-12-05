# V07 Unreal Import and Verification

The checked-in `Content/VehicleSim/Art/Vehicles/V07_Wagon` assets are the
result of the scripts in this directory. Re-running the full import replaces
the V07 asset tree.

## Source input

The scripts currently expect the B task directory at:

```text
C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B
```

The source FBXs are read from:

```text
02_车辆资产\V07_旅行车\04_导出\UnrealParts
```

## Bulk rebuild order

Run each script in the Unreal Editor Python environment:

1. `import_v07.py`
2. `verify_v07_ue.py`
3. `create_v07_preview.py`
4. `capture_v07_preview.py`
5. `verify_v07_ue.py`

`import_v07.py` calls `build_v07_materials.py` after importing meshes.

## Important implementation details

- The Blender export bakes the metre-to-centimetre conversion into mesh
  vertices and exports with node scale 1.
- UE imports with unit conversion disabled and keeps the numeric centimetre
  coordinates.
- V07 components use component scale 1.
- Do not enable `reverse_culling`; doing so causes lit materials to render as
  an almost black or apparently invisible vehicle.
- `capture_v07_preview.py` warms material compilation and captures several
  frames because the local commandlet has no writable shader DDC.

## Expected result

- 12 part meshes
- 3 LODs per part
- 1 collision mesh with 48 triangles
- 21 textures
- 22 material instances
- body bounds approximately `476.111 x 206.625 x 128.781 cm`
- 1600 x 900 visible UE preview
- steering wheel placeholder with `752 / 464 / 208` triangles across LOD0/1/2

The source model has no independent steering-wheel geometry. The checked-in
steering wheel is a clearly marked procedural placeholder and can be replaced
without changing the PartId or pivot.
