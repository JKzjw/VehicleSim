# V06 MPV Unreal Pipeline

## Asset entry points

- Blender: `02_车辆资产/V06_MPV/02_Blender工程/V06_MPV.blend`
- FBX: `02_车辆资产/V06_MPV/04_导出/UnrealParts`
- Unreal root: `/Game/VehicleSim/Art/Vehicles/V06_MPV`
- Preview level: `/Game/VehicleSim/Art/Vehicles/V06_MPV/L_V06_MPVPreview`

## Scripts

- `V06_inspect_structure.py`: inspect the source GLB hierarchy.
- `V06_build.py`: build 12 parts, LOD0/1/2, collision proxies and renders.
- `V06_export_unreal.py`: export 37 Unreal FBX files.
- `V06_verify_fbx_readback.py`: re-import all FBX files and compare geometry.
- `V06_import_ue.py`: import meshes, LODs and collision into UE 5.8.4.
- `V06_build_ue_materials.py`: import textures, create material instances and assign slots.
- `V06_tune_emissive_instances.py`: tighten V06 light brightness and correct the wheel accent source slot.
- `V06_inspect_ue_materials.py`: inspect asset dependencies and assignments.
- `V06_create_ue_preview.py`: create the static preview level and export the screenshot.

## UE 5.8.4 sandbox command baseline

```text
-unattended -nosplash -NoEOS -NoZenAutoLaunch
-DDC-ForceMemoryCache
-ShaderWorkingDir=<project>/Saved/ShaderWorkingDir
```

## Known visual issue

The UE static preview is structurally valid but still shows strongly saturated
orange-red areas on selected trim and wheel parts. The Blender final renders do
not show the same result. This remains an explicit source-slot color audit item
for the integrated scene.
