# S03 Showroom Unreal Pipeline

## Source Assets

- Room FBX: `SM_S03_Showroom.fbx`
- Complex obstacle collision: `Docs/S03/SM_S03_Collision_NoFloor.fbx`
- Legacy all-in-one collision: `SM_S03_Collision.fbx`
- Source production folder: `Desktop/游戏设计与开发实践任务B/03_场景资产/S03_车辆展厅`

## Import

```powershell
E:\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe `
  "C:\Users\lhjnc\Documents\Codex\2026-11-24\b-b-b-b-b-github\work\VehicleSim\VehicleSim.uproject" `
  -ExecutePythonScript="C:\Users\lhjnc\Documents\Codex\2026-11-24\b-b-b-b-b-github\work\VehicleSim\Tools\S03\import_s03.py" `
  -unattended -nosplash -NoEOS
```

The script imports the visual mesh and collision proxy, creates
`/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom`, and places:

- `S03_Spawn_Vehicle_A`
- `S03_Spawn_Vehicle_B`
- `S03_Camera_Preview`
- `S03_Camera_Front`
- `S03_Camera_Side`
- `S03_Camera_Overview`
- `S03_Camera_CollisionTest`
- `S03_Camera_OrbitCenter`
- `S03_COL_Proxy` for walls and podium
- `S03_COL_SimpleFloorActor` for the invisible simple floor collider
- Four Rect Lights and an unbound post-process volume

The current S03 spawns use:

- `S03_Spawn_Vehicle_A`: `(-650, -580, 10)`, yaw `90`
- `S03_Spawn_Vehicle_B`: `(650, 580, 10)`, yaw `270`

`export_collision_without_floor.py` regenerates the 96-triangle obstacle FBX
from the Blender source by removing `S03_COL_Floor`.
`import_collision_no_floor.py` replaces the UE collision asset while preserving
the level and its material dependency. `add_simple_floor_collision.py` creates
the invisible 19.0 x 23.15 m floor actor and disables the obsolete child-floor
component from earlier diagnostics.

## Check Render

```powershell
E:\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe `
  "C:\Users\lhjnc\Documents\Codex\2026-11-24\b-b-b-b-b-github\work\VehicleSim\VehicleSim.uproject" `
  -ExecutePythonScript="C:\Users\lhjnc\Documents\Codex\2026-11-24\b-b-b-b-b-github\work\VehicleSim\Tools\S03\render_s03_check.py" `
  -unattended -nosplash -NoEOS
```

The visual actor has no collision. `S03_COL_Proxy` is invisible in game and
uses the 96-triangle obstacle mesh for walls, entrance columns and podium.
`S03_COL_SimpleFloorActor` supplies the only broad floor collider with
`BlockAll`, `QueryAndPhysics`, and a top surface at `Z=0`.
