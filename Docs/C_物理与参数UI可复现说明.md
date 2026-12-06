# C 物理与参数 UI 可复现说明

## 前置条件

- 工作目录必须为纯英文路径，本文以 `C:\Users\mali\VehicleSim_G1_Fix` 为例。
- UE 版本为 `5.8.4`。
- 先同步项目并完成 `git lfs pull`。
- 以下命令均在 PowerShell 中执行。

## 编译

```powershell
$build = 'C:\Program Files\UE_5.8\Engine\Build\BatchFiles\Build.bat'
$args = @(
  'VehicleSimEditor','Win64','Development',
  '-Project=C:\Users\mali\VehicleSim_G1_Fix\VehicleSim.uproject',
  '-WaitMutex','-FromMsBuild'
)
$p = Start-Process -FilePath $build -ArgumentList $args -Wait -PassThru
$p.ExitCode
```

期望 `ExitCode` 为 `0`。

## 启动参数

| 参数 | 用途 | 退出参数 |
|---|---|---|
| `-RunCPhysicsAcceptance` | 单车地面、驱动、转向、制动、重置和参数接口桥接 | `-ExitAfterCPhysicsAcceptance` |
| `-RunCHeadOnAcceptance` | 指定车型双车车头对车头碰撞，`CVehicleId` 支持 V04/V05 | `-ExitAfterCHeadOnAcceptance` |
| `-RunCEnvironmentAcceptance` | 指定车型执行 S03 墙体和展台碰撞 | `-ExitAfterCEnvironmentAcceptance` |
| `-RunCParameterAcceptance` | 五组低/高参数行为差异 | `-ExitAfterCParameterAcceptance` |
| `-RunCParameterUIAcceptance` | 参数 UMG、遥测、五项下发和截图 | `-ExitAfterCParameterUIAcceptance` |
| `-ShowCPhysicsUI` | 正常游戏模式显示可鼠标操作的参数面板 | 无 |

可视化参数 `-VisualizeCHeadOnAcceptance` 会切换到碰撞验收相机并在命中时保存截图。

## 双车碰撞

```powershell
$ue = 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$arguments = @(
  'C:\Users\mali\VehicleSim_G1_Fix\VehicleSim.uproject',
  '/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom',
  '-game','-windowed','-ResX=1280','-ResY=720',
  '-CVehicleId=V04','-RunCHeadOnAcceptance','-VisualizeCHeadOnAcceptance',
  '-ExitAfterCHeadOnAcceptance','-unattended','-nosplash','-nop4'
)
$p = Start-Process -FilePath $ue -ArgumentList $arguments -Wait -PassThru
$p.ExitCode
```

报告：`Saved/S03/C_V04HeadOnCollision.json`
截图：`Saved/Screenshots/WindowsEditor/C_V04HeadOn_Impact.png`

## 墙体与展台碰撞

将上一节的参数替换为：

```text
-RunCEnvironmentAcceptance -ExitAfterCEnvironmentAcceptance
```

报告：`Saved/S03/C_V04EnvironmentCollision.json`

验收器会从运行时碰撞网格动态探测墙和展台，不写死猜测坐标。报告分别记录命中点、法线、冲量、局部命中 X、前后速度、视觉变形和重置结果。

V05 的底盘离地约 `12 cm`，墙体和展台两项均 PASS。V04 的底盘离地约 `60 cm`，会越过 `28 cm` 高的 S03 展台；其墙体项 PASS。V04 展台子项应按车型几何边界解释，不能据此宣称 `EnvironmentStatic` 通道漏检。

## 参数行为差异

将上一节的参数替换为：

```text
-RunCParameterAcceptance -ExitAfterCParameterAcceptance
```

报告：`Saved/Physics/C_V04ParameterBehavior.json`

该测试使用真实 V04 和临时大测试地面，并在运行时临时关闭 S03 静止障碍。它验证参数造成的惯性、加速、制动、侧向抓地和悬挂高度差异；S03 阻挡由独立环境碰撞测试负责。

## 参数 UI

将上一节的参数替换为：

```text
-RunCParameterUIAcceptance -ExitAfterCParameterUIAcceptance
-ExecCmds=DisableAllScreenMessages
```

报告：`Saved/UI/C_V04ParameterUI.json` 或 `Saved/UI/C_V05ParameterUI.json`
截图：`Saved/Screenshots/WindowsEditor/C_V04ParameterUI.png` 或 `Saved/Screenshots/WindowsEditor/C_V05ParameterUI.png`

该入口必须使用真实渲染窗口，不要添加 `-NullRHI`。自动验收会切换到 C 的 S03 UI 相机，应用五项参数，读取 `GetVehicleTelemetry`，在截图前执行正式车辆重置，然后写入 JSON。追加 `-CVehicleId=V05` 可验证 V05。

正常运行时追加 `-ShowCPhysicsUI` 即可显示参数面板。面板使用 `GameAndUI` 输入模式并显示鼠标，包含质量、发动机扭矩、制动力、轮胎摩擦、悬挂刚度五项滑块，以及速度、转速、档位、质量、摩擦的实时遥测。

## 验收边界

- 视觉变形是组件位移原型，不修改 V04 网格顶点，也不修改碰撞几何。
- 不得把当前视觉变形描述为真实车体塑性、有限元或 Chaos 破碎。
- V04 可越过 S03 的低矮展台，这是当前车型底盘离地高度和展台几何共同决定的边界；V05 已通过展台阻挡验收。
- 当前结果证明 C 的物理、碰撞、参数和 UI 子项，不宣布 G1 全量通过。
