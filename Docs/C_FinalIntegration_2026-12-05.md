# C 最终物理、碰撞与参数 UI 交付说明

## 交付范围

- UE 版本：`5.8.4`
- 验证关卡：`/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom`
- 主车型：`BP_Vehicle_V04`
- 扩展车型：`BP_Vehicle_V05`
- 参数 UI：`UVehiclePhysicsPanelWidget`，运行时创建，无额外 UMG 资产依赖。
- 参数面板入口：`-ShowCPhysicsUI`，自动验收入口：`-RunCParameterUIAcceptance`。

## 验收结果

| 项目 | 结论 | 关键证据 |
| --- | --- | --- |
| V04 参数 UI、五项下发、遥测和正式重置 | PASS | 质量 `2100 kg`、摩擦 `2.20` 从 UI 下发后由 `GetVehicleTelemetry` 回读确认 |
| V05 参数 UI、五项下发、遥测和正式重置 | PASS | `Docs/Images/C/C_V05ParameterUI.png` |
| V04 双车真实 Chaos 正碰 | PASS | 2 次车头事件、双方视觉变形、双方变形恢复和重置 PASS |
| V05 双车真实 Chaos 正碰 | PASS | 连续两轮均 PASS；每轮 2 次车头事件，重置瞬时速度均为 0 |
| V05 撞击 S03 墙体和展台 | PASS | 最终复跑均命中和变形；墙体冲量约 `2.49e6`，展台冲量约 `2.24e6` |
| V04 撞击 S03 墙体 | PASS | 车头命中、视觉变形和重置均通过 |
| V05 参数行为 | PASS | 质量、扭矩、制动力、摩擦、悬挂五项均产生可测行为差异 |
| V04 参数行为 | PASS | 五项均产生可测行为差异 |
| V05 资产与 Blueprint 绑定 | PASS | 900 Nm、1995 kg、12 cm 离地、4 个简单碰撞盒和 48 三角面均校验通过 |

## V04 展台边界

V04 的物理底盘离地约 `60 cm`，S03 展台顶面高度为 `28 cm`。在当前直接物理路径下，V04 会越过这个低矮展台，因此 `C_V04EnvironmentCollision.json` 的展台子项是 `FAIL`。同一报告中的墙体子项为 `PASS`，说明 `EnvironmentStatic` 通道和 V04 车头碰撞正常。

这不是碰撞通道漏检，也不能用代理 Pawn 的结果替代真实 V04。报告按实际车型几何保留该结果；V05 的 `12 cm` 底盘则完整验证了展台阻挡。若 G1 要求 V04 也必须被展台阻挡，需要 B 提供符合车辆离地高度的正式障碍几何，或调整展台设计后重新验收。

## 可接入路径

- 物理 Actor：`Source/VehicleSim/Vehicles/VehicleActor.cpp`
- Chaos 组件：`Source/VehicleSim/Vehicles/VehicleChaosPhysicsComponent.cpp`
- 参数 UI：`Source/VehicleSim/UI/VehiclePhysicsPanelWidget.cpp`
- UI 启动与验收相机：`Source/VehicleSim/VehicleSimGameModeBase.cpp`
- V05 物理配置：`/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05`
- V05 车型配置：`/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05`
- V05 Blueprint：`/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05`
- V05 物理代理：`/Game/VehicleSim/Data/Collision/SM_V05_PhysicsProxy`

## 复现命令

### Editor 编译

```powershell
& 'C:\Program Files\UE_5.8\Engine\Build\BatchFiles\Build.bat' `
  VehicleSimEditor Win64 Development `
  '-Project=C:\Users\mali\VehicleSim_G1_Fix\VehicleSim.uproject' `
  -WaitMutex -FromMsBuild -ForceUnity -DisableAdaptiveUnity `
  '-UBARootDir=C:\Users\mali\AppData\Local\Temp\UBA_VehicleSim'
```

本机 `C:\ProgramData\Epic\UnrealBuildAccelerator` 无写权限，因此显式指定用户可写的 UBA 根目录。

### V05 环境碰撞

```powershell
& 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
  'C:\Users\mali\VehicleSim_G1_Fix\VehicleSim.uproject' `
  '/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom' `
  -game -NullRHI -CVehicleId=V05 `
  -RunCEnvironmentAcceptance -ExitAfterCEnvironmentAcceptance `
  -unattended -nosplash -nop4 -NoSound
```

报告：`Saved/S03/C_V05EnvironmentCollision.json`

### V05 双车正碰

将上一条的 Runner 参数替换为：

```text
-RunCHeadOnAcceptance -ExitAfterCHeadOnAcceptance
```

报告：`Saved/S03/C_V05HeadOnCollision.json`

### 参数 UI 与截图

```powershell
$args = @(
  'C:\Users\mali\VehicleSim_G1_Fix\VehicleSim.uproject',
  '/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom',
  '-game', '-windowed', '-ResX=1280', '-ResY=720',
  '-CVehicleId=V04', '-RunCParameterUIAcceptance',
  '-ExitAfterCParameterUIAcceptance',
  '-ExecCmds=DisableAllScreenMessages',
  '-unattended', '-nosplash', '-nop4', '-NoSound'
)
Start-Process 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' `
  -ArgumentList $args -Wait
```

将 `V04` 替换为 `V05` 可生成 V05 截图。报告位于 `Saved/UI`，截图位于 `Saved/Screenshots/WindowsEditor`。

## 证据索引

- `Docs/Images/C/C_V04ParameterUI.png`
- `Docs/Images/C/C_V05ParameterUI.png`
- `Docs/Reports/C/C_V04ParameterUI.json`
- `Docs/Reports/C/C_V05ParameterUI.json`
- `Docs/Reports/C/C_V04HeadOnCollision.json`
- `Docs/Reports/C/C_V05HeadOnCollision_Run1.json`
- `Docs/Reports/C/C_V05HeadOnCollision_Run2.json`
- `Docs/Reports/C/C_V05EnvironmentCollision_Run1.json`
- `Docs/Reports/C/C_V05EnvironmentCollision_Run2.json`
- `Docs/Reports/C/C_V05EnvironmentCollision_FinalAssets.json`
- `Docs/Reports/C/C_V05HeadOnCollision_FinalAssets.json`
- `Docs/Reports/C/C_V04EnvironmentCollision.json`
- `Docs/Reports/C/C_V04ParameterBehavior.json`
- `Docs/Reports/C/C_V05ParameterBehavior.json`
- `Docs/Reports/C/V05PhysicsIntegration.json`
- `Docs/Reports/C/V05CollisionProxy.json`

## 结论边界

C 负责的正式 Chaos 车辆物理、参数下发、遥测、参数 UI、车辆重置、V04/V05 双车正碰和 V05 环境碰撞子项已完成。视觉变形是运行时的部件位移原型，不是网格顶点塑性、有限元断裂或 Chaos 破碎。

本报告不代替 A 的场景管理总验收，也不代替 B 的最终视觉验收。V04 低矮展台可越过的几何边界仍需由整合负责人决定是否调整展台或验收标准。
