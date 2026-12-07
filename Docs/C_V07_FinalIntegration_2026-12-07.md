# C V07 Final Integration

日期：2026-12-07

## 基线与分支

- 联合候选基线：
  `verify/g1-final-0440-v05fix@23c15e3392956fc8657706b431aeaf68ba94aacc`
- C 工作分支：`codex/v07-final-integration`
- 引擎：Unreal Engine 5.8.4

## 资产闭环

- 恢复并校验 V07 Body LFS：
  `dee01df34d19cc1a699a9e3a65bfe36681546c17cb30e829a397fdde1162d755`
- 创建 `BP_Vehicle_V07`，12 个视觉组件均绑定对应 `SM_V07_*` 网格。
- 创建 `DA_VehiclePhysics_V07` 和 `DA_VehicleProfile_V07`。
- 创建 `SM_V07_PhysicsProxy`，48 三角渲染碰撞几何，运行时使用 4 个简单盒。
- 注册表最终车辆 ID：`V01`、`V04`、`V05`、`V06`、`V07`，无重复项。
- 创建 `V07_CollisionPreview` 材质实例，消除碰撞资产缺失依赖警告。
- 12 个部件均为三级 LOD，材质槽全部赋值；方向盘仍为 B 提供的程序化占位几何。

## 功能验收

| 项目 | 结果 | 关键数据 |
| --- | --- | --- |
| V07 S03 PhysicsBridge | PASS | 峰值 `23.447 km/h`，行驶 `766.782 cm` |
| 转向/制动 | PASS | 航向变化 `23.025°`，制动后归零 |
| 四轮接地和重置 | PASS | 4 轮，地面 Z=0，最大接触差 0 |
| 墙体碰撞 | PASS | 车头命中，冲量 `2,495,219`，重置 PASS |
| 展台碰撞 | PASS | 车头命中，冲量 `2,535,001.75`，重置 PASS |
| 双 V07 正碰 | PASS | 2 次事件，接近速度 `61.200 km/h`，双方重置 0 |
| 五项参数行为 | PASS | 质量、扭矩、制动、摩擦、悬挂 |
| 参数 UI 与 Telemetry | PASS | 5 控件，质量 `2100 kg`，摩擦 `2.20` |
| 7 个运动部件和复位 | PASS | 四门、Hood、Trunk、方向盘 |
| Stage5 回归 | PASS | 双 V04 出生、切换、车辆和场景重置 |

最终日志中的 `Spring configuration is invalid` 数量为 0。

## Windows 打包烟测

- Win64 Development 游戏目标构建：PASS
- BuildCookRun：PASS
- Cook：593 packages，0 package failure
- Stage/Pak/Archive：PASS
- 发包：`Saved/Package_Final4/Windows`
- IoStore：`VehicleSim-Windows`，2148 chunks，约 `217.09 MiB`
- 打包目录：48 个文件，约 `1.05 GB`
- 已打包 `VehicleSim.exe` 启动并成功加载 `L_S03_Showroom`

Cook 使用 UE 官方 `-IgnoreCookErrors` 越过了启动期非致命
`FBodyInstance::GetSimplePhysicalMaterial` CDO 日志。该日志来自默认碰撞网格
在 CDO 阶段初始化材质，不影响场景 Cook、Stage、Pak 或打包运行加载；应在最终
发布前由 A 决定是否补 AlwaysCook 或彻底移除默认 CDO 网格引用。

## 复现命令

PhysicsBridge 使用真实 Profile，参数行为由独立 Runner 验收：

```powershell
UnrealEditor-Cmd.exe VehicleSim.uproject `
  /Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom `
  -game -NullRHI -CVehicleId=V07 `
  -RunCPhysicsAcceptance -ExitAfterCPhysicsAcceptance `
  -CPhysicsSkipParameterMutations
```

参数行为：

```text
-RunCParameterAcceptance -ExitAfterCParameterAcceptance
```

环境、正碰和参数 UI：

```text
-RunCEnvironmentAcceptance -ExitAfterCEnvironmentAcceptance
-RunCHeadOnAcceptance -ExitAfterCHeadOnAcceptance
-RunCParameterUIAcceptance -ExitAfterCParameterUIAcceptance
```

## 已知边界

- B 仍负责 V07 最终视觉、光照、LOD 性能、贴图切线和材质签署。
- 方向盘为程序化占位几何，不是源模型独立部件。
- 本报告关闭 C 负责的 V07 Blueprint、Chaos 物理、碰撞、重置、参数、
  Telemetry、部件运动和场景注册功能，不替代 B 的视觉性能验收。
- A 仍需在正式合并后执行最终打包和总签署。
- 打包启动仍会记录默认 V04 碰撞网格的 CDO 缺失/物理材质日志；当前发包可正常
  加载 S03，但正式发布前应清理该非阻塞日志。

## 证据

- `Docs/Reports/C/V07FinalIntegration_2026-12-07/`
- `Docs/Logs/C/V07FinalIntegration_2026-12-07/`
- `Docs/Images/C/V07FinalIntegration_2026-12-07/C_V07ParameterUI.png`
- `Docs/Reports/C/V07FinalIntegration_2026-12-07/C_V07FinalIntegration.json`

