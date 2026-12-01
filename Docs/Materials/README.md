# Shared vehicle master materials

The six materials are stored under:

```text
Content/VehicleSim/Art/Materials
```

- `MM_VehiclePaint`
- `MM_VehicleGlass`
- `MM_VehicleMetal`
- `MM_VehicleRubber`
- `MM_VehicleInterior`
- `MM_VehicleLights`

Conventions:

- BaseColor textures use sRGB.
- Normal textures store DirectX normal data.
- ORM stores AO in R, roughness in G and metallic in B as linear data.
- Vehicle appearances should use Material Instances rather than duplicating the
  master material node graphs.
- The glass master uses a translucent blend mode and an `Opacity` parameter.
- The lights master is unlit and exposes `EmissiveColor` and `EmissiveStrength`.

The reproducible builder is `Tools/Materials/build_master_materials.py`.
