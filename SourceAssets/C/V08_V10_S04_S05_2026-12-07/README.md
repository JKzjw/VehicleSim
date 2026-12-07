# C Source Assets: V08-V10 and S04-S05

This branch is source-only. It contains original downloadable models, original
source kits, embedded textures extracted without modification, and provenance
records.

It intentionally contains:

- no Unreal Blueprint
- no Physics Profile
- no LOD
- no collision proxy
- no Unreal material
- no final screenshot

B owns the subsequent UE assets, visual integration, LOD, collision, materials,
lighting, performance validation, and final screenshots.

## Asset mapping

| ID | Role | Source model | Creator | License |
| --- | --- | --- | --- | --- |
| V08 | CompactCar | Car Hatchback | Kay Lousberg | CC0 1.0 |
| V09 | OffroadSUV | Range Rover | IvOfficial | CC BY 3.0 |
| V10 | Van | Van | Poly by Google | CC BY 3.0 |
| S04 | City Street source kit | City Kit (Roads) 2.2 | Kenney | CC0 1.0 |
| S05 | Offroad Park source kit | Nature Kit 2.1 | Kenney | CC0 1.0 |

The three vehicle GLBs match the official Poly Pizza downloads byte-for-byte.
Their embedded PNG images are also extracted into each `Textures/` directory.

S04 and S05 are delivered as official modular source archives. They are not
assembled Unreal scenes. B can extract the FBX/GLB/DAE/OBJ source files and
textures from the archives.

See `MANIFEST.json`, `ATTRIBUTION.md`, `MISSING_ITEMS.md`, and `SHA256SUMS.txt`.
