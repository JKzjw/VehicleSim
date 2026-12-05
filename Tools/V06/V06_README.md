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
- `V06_repair_mesh_materials.py`: reapply and verify all 252 static-mesh material slots.
- `V06_inspect_effective_materials.py`: dump effective instance parameters and texture bindings.
- `V06_tune_emissive_instances.py`: tighten V06 light brightness and correct the wheel accent source slot.
- `V06_inspect_ue_materials.py`: inspect asset dependencies and assignments.
- `V06_create_ue_preview.py`: create the static preview level and export the screenshot.

## UE 5.8.4 sandbox command baseline

```text
-unattended -nosplash -NoEOS -NoZenAutoLaunch
-DDC-ForceMemoryCache
-ShaderWorkingDir=<project>/Saved/ShaderWorkingDir
```

## Material correction

The earlier orange-red trim came from matching the substring `RED` inside
material names containing `TEXTURED`. The corrected rule uses a whole-word
match. All 99 material instances were rebuilt, the red-tint count reached zero,
and the final UE preview was recaptured successfully.
