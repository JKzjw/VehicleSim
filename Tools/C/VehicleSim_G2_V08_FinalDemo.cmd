@echo off
setlocal
chcp 65001 >nul

set "ROOT=C:\Users\mali\.codex\worktrees\g1-22e-v07-audit\VehicleSim"
set "EXE=%ROOT%\Saved\Package_InteractiveDemo\Windows\VehicleSim\Binaries\Win64\VehicleSim.exe"
set "EDITOR=C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
set "PROJECT=%ROOT%\VehicleSim.uproject"
set "MAP=/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom"
set "REPORTS=%ROOT%\Docs\Reports\C\G2_V08_V10_2026-12-08"

if not exist "%EXE%" (
  echo.
  echo VehicleSim visual package was not found:
  echo %EXE%
  echo.
  pause
  exit /b 1
)

:menu
cls
echo ============================================================
echo  VehicleSim G2 V08 Final Demo
echo ============================================================
echo.
echo  [1] Interactive vehicle demo
echo      S03, V08 main vehicle, HUD, WASD driving and part buttons.
echo.
echo  [2] V08 vs V08 head-on collision - automatic visual demo
echo      Opens the collision camera and saves an impact screenshot.
echo.
echo  [3] V08 parameter UI and Telemetry
echo.
echo  [4] V08 complete PhysicsBridge - automated PASS/FAIL
echo.
echo  [5] V08 wall and podium collision - automated PASS/FAIL
echo.
echo  [6] Open final evidence and reports
echo.
echo  [0] Exit
echo.
set /p "CHOICE=Select an option: "

if "%CHOICE%"=="1" goto interactive
if "%CHOICE%"=="2" goto head_on
if "%CHOICE%"=="3" goto parameter_ui
if "%CHOICE%"=="4" goto physics_bridge
if "%CHOICE%"=="5" goto environment
if "%CHOICE%"=="6" goto reports
if "%CHOICE%"=="0" exit /b 0
goto menu

:interactive
echo.
echo Launching interactive VehicleSim demo...
start "" "%EXE%" "%MAP%" -game -windowed -ResX=1280 -ResY=720 -nosplash -nop4 -NoSound
exit /b 0

:head_on
echo.
echo Launching V08 head-on collision visualization...
start "" "%EXE%" "%MAP%" -game -windowed -ResX=1280 -ResY=720 -CVehicleId=V08 -RunCHeadOnAcceptance -VisualizeCHeadOnAcceptance -nosplash -nop4 -NoSound
exit /b 0

:parameter_ui
echo.
echo Launching V08 parameter UI and Telemetry acceptance...
start "" /wait "%EXE%" "%MAP%" -game -windowed -ResX=1280 -ResY=720 -CVehicleId=V08 -RunCParameterUIAcceptance -ExitAfterCParameterUIAcceptance -ExecCmds=DisableAllScreenMessages -nosplash -nop4 -NoSound
echo.
echo Report: %ROOT%\Saved\Package_G2_V08_Visual\Windows\VehicleSim\Saved\UI\C_V08ParameterUI.json
pause
goto menu

:physics_bridge
echo.
echo Running V08 complete PhysicsBridge acceptance...
start "" /wait "%EXE%" "%MAP%" -game -NullRHI -unattended -nosound -windowed -ResX=640 -ResY=360 -CVehicleId=V08 -RunCPhysicsAcceptance -ExitAfterCPhysicsAcceptance
echo.
echo Report: %ROOT%\Saved\Package_G2_V08_Visual\Windows\VehicleSim\Saved\Physics\C_V08PhysicsBridge.json
pause
goto menu

:environment
echo.
echo Running V08 S03 wall and podium collision acceptance...
start "" /wait "%EDITOR%" "%PROJECT%" "%MAP%" -game -NullRHI -CVehicleId=V08 -RunCEnvironmentAcceptance -ExitAfterCEnvironmentAcceptance -unattended -nosplash -nop4 -NoSound -NoSDKValidation -SkipZenStore -stdout
echo.
echo Report: %ROOT%\Saved\S03\C_V08EnvironmentCollision.json
pause
goto menu

:reports
start "" explorer.exe "%REPORTS%"
exit /b 0
