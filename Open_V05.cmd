@echo off
setlocal

set "UE_EDITOR=C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
set "PROJECT=%~dp0VehicleSim.uproject"
set "V05_LEVEL=/Game/VehicleSim/Art/Vehicles/V05_SportsCar/L_V05_SportsCarPreview"

if not exist "%UE_EDITOR%" (
  echo UnrealEditor.exe not found: %UE_EDITOR%
  pause
  exit /b 1
)

if not exist "%PROJECT%" (
  echo VehicleSim.uproject not found: %PROJECT%
  pause
  exit /b 1
)

start "" "%UE_EDITOR%" "%PROJECT%" "%V05_LEVEL%" -game -windowed -ResX=1280 -ResY=720 -NoSplash
endlocal
