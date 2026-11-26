# S03 Showroom Unreal Pipeline

## Source Assets

- Room FBX: `SM_S03_Showroom.fbx`
- Collision proxy: `SM_S03_Collision.fbx`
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
- Four Rect Lights and an unbound post-process volume

## Check Render

```powershell
E:\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe `
  "C:\Users\lhjnc\Documents\Codex\2026-11-24\b-b-b-b-b-github\work\VehicleSim\VehicleSim.uproject" `
  -ExecutePythonScript="C:\Users\lhjnc\Documents\Codex\2026-11-24\b-b-b-b-b-github\work\VehicleSim\Tools\S03\render_s03_check.py" `
  -unattended -nosplash -NoEOS
```

The visual actor has no collision. `S03_COL_Proxy` is invisible in game and
uses the imported collision mesh as a complex-as-simple static collider.
