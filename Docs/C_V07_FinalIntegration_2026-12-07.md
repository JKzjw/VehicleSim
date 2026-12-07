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

- Editor Win64 Development 与 Game Win64 Development 目标构建：PASS
- BuildCookRun：PASS
- Cook 未使用 `-IgnoreCookErrors`：`Success - 0 error(s), 0 warning(s)`
- Cook：1265 total packages，1258 cooked，0 package failure
- Stage/Pak/Archive：PASS
- 发包：`Saved/Package_Final11/Windows`
- IoStore：`VehicleSim-Windows`，3218 chunks
- Pak：`11,271,220` bytes
- 打包目录：66 个文件，约 `1.19 GB`
- 已打包 `VehicleSim.exe` 启动并成功加载 `L_S03_Showroom`

CDO 问题已从源码根因修复：

- 移除 `VehicleActor` 和 `VehicleSimCollisionTestPawn` 构造期的静态网格加载、
  `SetSimulatePhysics` 与质量覆盖，改到物理配置或 `BeginPlay` 执行。
- 将 `p.Vehicle.DisableConstraintSuspension` 从 Blueprint CDO 构造线程移到
  GameMode `BeginPlay`，在游戏线程、Chaos 注册后、车辆生成前设置。
- AlwaysCook 显式包含车辆 Blueprint、Data、Art 目录和 Engine BasicShapes。
- 最终 Cook 与四份包内运行日志中的 `GetSimplePhysicalMaterial` 均为 0。

## 包内 PhysicsBridge 回归

最终包内分别运行 V04、V05、V06、V07，四个车型全部 PASS：

| 车型 | 状态 | 驾驶峰值 | 制动后速度 | 四轮接地 | 重置 |
| --- | --- | --- | --- | --- | --- |
| V04 | PASS | `10.99 km/h` | `0.00 km/h` | 4 | PASS |
| V05 | PASS | `37.34 km/h` | `0.69 km/h` | 4 | PASS |
| V06 | PASS | `24.20 km/h` | `0.00 km/h` | 4 | PASS |
| V07 | PASS | `23.62 km/h` | `0.00 km/h` | 4 | PASS |

另用真实 D3D12/RHI 运行 V07 包内 PhysicsBridge：PASS，峰值
`23.470 km/h`，制动后 `0.00 km/h`，四轮接地和重置 PASS。

PhysicsBridge 已按独立阶段执行：

- 初次自由驾驶前执行复位与稳定窗口。
- 转向达到最小 Yaw 阈值即结束，随后复位到安全车道。
- 制动阶段重新直线加速，再单独测量制动，不沿用转向后的越界位置。
- 重置阶段采用两次复位和稳定窗口，不放宽位置、Yaw、速度或接地容差。

最终四份包内日志均满足：Critical error = 0，Spring configuration warning = 0，
CDO 物理材质错误 = 0。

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

## 证据

- `Docs/Reports/C/V07FinalIntegration_2026-12-07/`
- `Docs/Reports/C/V07FinalIntegration_2026-12-07/PackagedFinal11/`
- `Docs/Logs/C/V07FinalIntegration_2026-12-07/`
- `Docs/Images/C/V07FinalIntegration_2026-12-07/C_V07ParameterUI.png`
- `Docs/Reports/C/V07FinalIntegration_2026-12-07/C_V07FinalIntegration.json`

