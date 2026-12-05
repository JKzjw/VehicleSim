# C 物理与参数 UI 可复现说明

## 前置条件

- 工作目录必须为纯英文路径，本文以 `C:\Users\mali\VehicleSim` 为例。
- UE 版本为 `5.8.4`。
- 先同步项目并完成 `git lfs pull`。
- 以下命令均在 PowerShell 中执行。

## 编译

```powershell
$build = 'C:\Program Files\UE_5.8\Engine\Build\BatchFiles\Build.bat'
$args = @(
  'VehicleSimEditor','Win64','Development',
  '-Project=C:\Users\mali\VehicleSim\VehicleSim.uproject',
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
| `-RunCHeadOnAcceptance` | 双 V04 车头对车头碰撞 | `-ExitAfterCHeadOnAcceptance` |
| `-RunCEnvironmentAcceptance` | 真实 V04 撞击 S03 墙体和展台 | `-ExitAfterCEnvironmentAcceptance` |
| `-RunCParameterAcceptance` | 五组低/高参数行为差异 | `-ExitAfterCParameterAcceptance` |
| `-RunCParameterUIAcceptance` | 参数 UMG、遥测、五项下发和截图 | `-ExitAfterCParameterUIAcceptance` |
| `-ShowCPhysicsUI` | 正常游戏模式显示可鼠标操作的参数面板 | 无 |

可视化参数 `-VisualizeCHeadOnAcceptance` 会切换到碰撞验收相机并在命中时保存截图。

## 双车碰撞

```powershell
$ue = 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$arguments = @(
  'C:\Users\mali\VehicleSim\VehicleSim.uproject',
  '/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom',
  '-game','-windowed','-ResX=1280','-ResY=720',
  '-RunCHeadOnAcceptance','-VisualizeCHeadOnAcceptance',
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
```

报告：`Saved/UI/C_V04ParameterUI.json`
截图：`Saved/Screenshots/WindowsEditor/C_V04ParameterUI.png`

正常运行时追加 `-ShowCPhysicsUI` 即可显示参数面板。面板使用 `GameAndUI` 输入模式并显示鼠标，包含质量、发动机扭矩、制动力、轮胎摩擦、悬挂刚度五项滑块，以及速度、转速、档位、质量、摩擦的实时遥测。

## 验收边界

- 视觉变形是组件位移原型，不修改 V04 网格顶点，也不修改碰撞几何。
- 不得把当前视觉变形描述为真实车体塑性、有限元或 Chaos 破碎。
- S03 碰撞代理缺少保存进资产的简单碰撞；运行时兜底不应替代 B 的正式资产修复。
- 当前结果证明 C 的物理、碰撞、参数和 UI 子项，不宣布 G1 全量通过。
