@echo off
setlocal
chcp 65001 >nul

set "ROOT=C:\Users\mali\.codex\worktrees\g2-v03-s01-physics\VehicleSim"
set "EDITOR=C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
set "PROJECT=%ROOT%\VehicleSim.uproject"
set "MAP=/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage"
set "REGISTRY=/Game/VehicleSim/Data/Systems/C_Audit/DA_VehicleSceneRegistry_C_V03S01.DA_VehicleSceneRegistry_C_V03S01"

start "" "%EDITOR%" "%PROJECT%" "%MAP%" -game -windowed -ResX=1600 -ResY=900 -CVehicleId=V03 -CSceneId=S01 -CRegistryPath=%REGISTRY% -nosplash -nop4 -NoSound
exit /b 0
