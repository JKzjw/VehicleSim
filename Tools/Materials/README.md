# Vehicle Master Materials

Assets are created under:

```text
/Game/VehicleSim/Art/Materials
```

Required masters:

- `MM_VehiclePaint`
- `MM_VehicleGlass`
- `MM_VehicleMetal`
- `MM_VehicleRubber`
- `MM_VehicleInterior`
- `MM_VehicleLights`

Texture parameter conventions:

- `BaseColorTexture`: sRGB BaseColor.
- `NormalTexture`: DirectX normal.
- `ORMTexture`: R=AO, G=Roughness, B=Metallic, linear data.
- `BaseColorTint`: per-instance color tint.
- `RoughnessScale`, `MetallicScale`: scalar per-instance multipliers.
- `Opacity`: glass opacity.
- `EmissiveColor`, `EmissiveStrength`: light emissive parameters.

Run:

```powershell
E:\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe `
  "<VehicleSim.uproject>" `
  -Run=PythonScript `
  -Script="<VehicleSim>/Tools/Materials/build_master_materials.py" `
  -unattended -nosplash -NoEOS -NoSound -DDC-ForceMemoryCache
```

The generated validation report is written to:

```text
Saved/Materials/MasterMaterials.json
```
