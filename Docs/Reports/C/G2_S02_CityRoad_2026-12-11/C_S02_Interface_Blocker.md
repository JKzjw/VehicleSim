# C S02 CityRoad Interface Blocker

Date: 2026-12-11

## Baseline

- B branch: `feat/b-s02-accucities-20261211`
- Commit: `dd1ad46`
- Engine: Unreal Engine `5.8.4`
- Level: `/Game/VehicleSim/Art/Scenes/S02_CityRoad/L_S02_CityRoad`

## Conclusion

S02 is not ready for final C physics, collision, or performance evidence.

The visual mesh is correctly `NoCollision`, and the two spawn points plus five
cameras are present. The blocker is the collision interface:

- the scene has one actor, `SM_S02_Collision`;
- it uses one collision mesh with 14,276 triangles and one material slot;
- it is assigned `BlockAll`;
- its collision complexity is `Complex As Simple`;
- there is no separate Ground collision owner;
- buildings, walls, bridge body, and guardrails have no independent collision
  owners.

UE collision profiles and responses apply per component, not per triangle or
material slot. A profile change on the single combined mesh cannot make only
the road/terrain/deck Ground while making buildings/walls/bridge/rails
`EnvironmentStatic`. The scene therefore needs a geometry split.

## Required Interface

The C-side project config now defines:

- trace channel and collision profile `Ground`;
- collision profile `EnvironmentStatic`;
- `QueryAndPhysics` for both profiles with blocking responses.

B still must split the imported collision geometry into the owners below.

### Ground

Actor:

- `SM_S02_COL_Ground`

Mesh:

- `SM_S02_COL_Ground`

Required:

- profile `Ground`;
- `QueryAndPhysics`;
- `Complex As Simple`;
- tag `S02_CollisionRole=Ground`;
- tag `S02_CollisionCategory=RoadTerrainDecks`;
- owns road, terrain, and bridge deck walkable surfaces.

### EnvironmentStatic

Required actors:

- `SM_S02_COL_Buildings`
- `SM_S02_COL_Walls`
- `SM_S02_COL_Bridge`
- `SM_S02_COL_Rails`

Required per actor:

- profile `EnvironmentStatic`;
- `QueryAndPhysics`;
- `Complex As Simple`;
- tag `S02_CollisionRole=EnvironmentStatic`;
- category tags `Buildings`, `Walls`, `BridgeBody`, and `Guardrails`.

The legacy `SM_S02_Collision` actor must be removed after the split so that it
does not produce duplicate contacts or block Ground/Environment traces.

## Visual Contract

- `S02_Visual` must remain `NoCollision`.
- S02 is an outdoor CityRoad scene and must not use SUV or vehicle naming.

## Rejection Evidence

- Interface audit:
  `Docs/Reports/C/G2_S02_CityRoad_2026-12-11/baseline_s02_interfaces.json`
- Contract result:
  `Docs/Reports/C/G2_S02_CityRoad_2026-12-11/s02_collision_contract.json`
- Editor log:
  `Docs/Reports/C/G2_S02_CityRoad_2026-12-11/EvidenceLogs/C_S02_Contract_2026-12-11.log`
- Interface baseline log:
  `Docs/Reports/C/G2_S02_CityRoad_2026-12-11/EvidenceLogs/C_S02_Interface_Baseline_2026-12-11.log`
- Unity build log:
  `Docs/Reports/C/G2_S02_CityRoad_2026-12-11/EvidenceLogs/C_S02_UnityBuild_2026-12-11.log`

Current result: `FAIL`.

## Reproduction

```powershell
pwsh -File Tools/C/run_s02_contract.ps1 -Build
```

## Hold Until Corrected

Do not use the combined B collision mesh for final:

- dual-spawn grounding and reset;
- forward, steering, braking, and reverse;
- building front and side impacts;
- guardrail and bridge collisions;
- dual-vehicle collision events;
- 1920x1080 RTX performance.

Those tests can run only after B publishes the split collision meshes and A
merges the formal S02 SceneProfile/Registry entry. Running them on the combined
mesh would not validate the required Ground/EnvironmentStatic interface.
