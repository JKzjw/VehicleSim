# V02 Impala UE Integration

This folder imports the completed V02 Sedan asset into the VehicleSim
project and creates the data/Blueprint integration.

Run order:

```powershell
UnrealEditor-Cmd.exe <VehicleSim.uproject> `
  -unattended -nosplash -NullRHI -skipcompile `
  -ExecutePythonScript=<project>/Tools/V02/A_import_v02_ue.py

UnrealEditor-Cmd.exe <VehicleSim.uproject> `
  -unattended -nosplash -NullRHI -skipcompile `
  -ExecutePythonScript=<project>/Tools/V02/A_build_v02_vehicle_assets.py

UnrealEditor-Cmd.exe <VehicleSim.uproject> `
  -unattended -nosplash -NullRHI -skipcompile `
  -ExecutePythonScript=<project>/Tools/V02/A_verify_v02_ue.py
```

The source FBX and textures are read from:

`C:\Users\zhujingwen\Desktop\游戏设计与开发实践任务A\03_车辆资产\V02_Impala\04_加工模型`

The formal 1080p preview is rendered offline from the same PBR Blender
workfile because `UnrealEditor-Cmd` SceneCapture and editor HighResShot return
black frames in this headless desktop environment.
