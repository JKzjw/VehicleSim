# S03 简单地面碰撞修复

日期：2026-12-05  
负责人：B

## 问题

C 的 S03 直接接触报告显示，V04 四轮都有接触，但车速和轮胎角速度接近零。原
`SM_S03_Collision` 把地面、墙、入口柱和展台合并在一个 108 面复杂网格中；
车辆虽然在网格上接地，Chaos 轮胎无法从该复杂地面获得稳定驱动。

## 修复

- 从 S03 碰撞 FBX 中移除 `S03_COL_Floor`，保留：
  - 后墙；
  - 左墙；
  - 右墙；
  - 前墙左右两段；
  - 两个入口柱；
  - 中央展台。
- 复杂障碍网格降为 96 三角面，继续由 `S03_COL_Proxy` 承担。
- 新增独立 `S03_COL_SimpleFloorActor`：
  - 引擎 Cube 简单碰撞；
  - `BlockAll` / `QueryAndPhysics`；
  - X/Y 覆盖 19.0 × 23.15 m；
  - 地面顶面 `Z=0`；
  - 游戏中隐藏。
- 早期诊断产生的子组件 `S03_COL_SimpleFloor` 已关闭碰撞，避免重复地面。
- A/B 出生点移至展台两侧长车道：
  - A：`(-650, -850, 10)`，Yaw `90`；
  - B：`(650, 850, 10)`，Yaw `270`。
- C 的 PhysicsBridge 地面归属检查兼容 `S03_COL_SimpleFloorActor`。
- 修复 C 分支在 Unity Build 下三个匿名命名空间辅助函数重名的问题，不改变测试行为。

## 验证

- 碰撞 FBX 重组：PASS，保留 8 个复杂障碍对象，96 三角面。
- UE 碰撞资产导入：PASS，1 个材质槽，边界 X/Y `±952.5 / ±1167.5 cm`，Z `0..450 cm`。
- 简单地面：PASS，Actor `S03_COL_SimpleFloorActor`，`BlockAll`，`QueryAndPhysics`，顶面 Z=0。
- 地面线探针：命中简单地面 Actor，`groundZ=0`。
- C Environment Runner：
  - 墙碰撞 PASS；
  - 展台碰撞 PASS；
  - 视觉形变占位 PASS；
  - 两种环境碰撞重置 PASS。
- C PhysicsBridge 隔离驾驶：
  - `driveBehavior=true`；
  - `steerBehavior=true`；
  - 记录到约 43 km/h 的车速和 180.36° 航向变化。
- 默认 Unity Build：`VehicleSimEditor Win64 Development` 使用默认构建配置 PASS。

## 仍不能宣称的结果

旧的 5 秒综合 PhysicsBridge 仍返回 FAIL。车辆在 19 m 展厅内会先撞端墙，
随后发生反向速度和航向变化，使同一报告中的 brake/reset 阈值失败。这属于
测试流程把自由驾驶、端墙碰撞、制动和重置混在同一轮的问题。

该修复证明 S03 地面不再阻止车辆驱动，但没有单独宣称 G1 全部 PASS。A/C 应：

1. 使用独立 Environment Runner 验收墙、入口柱和展台。
2. 在无端墙干扰的自由驾驶阶段验收驱动、转向、制动和重置。
3. 运行双车碰撞、参数 UI 和场景切换后，再给出 G1 总结果。

## 复现命令

环境碰撞：

```powershell
UnrealEditor-Cmd.exe VehicleSim.uproject `
  /Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom `
  -game -NullRHI -CVehicleId=V04 `
  -RunCEnvironmentAcceptance -ExitAfterCEnvironmentAcceptance
```

隔离自由驾驶：

```powershell
UnrealEditor-Cmd.exe VehicleSim.uproject `
  /Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom `
  -game -NullRHI -CVehicleId=V04 `
  -RunCPhysicsAcceptance -ExitAfterCPhysicsAcceptance `
  -CPhysicsSkipParameterMutations `
  -CPhysicsDisableChassisCollisionDuringDrive
```

## 复现文件

- `Tools/S03/export_collision_without_floor.py`
- `Tools/S03/import_collision_no_floor.py`
- `Tools/S03/add_simple_floor_collision.py`
- `Docs/S03/SM_S03_Collision_NoFloor.fbx`
- `Docs/S03/S03_CollisionNoFloor_Export.json`
- `Docs/S03/CollisionNoFloorImport.json`
- `Docs/S03/SimpleFloorCollision.json`
- `Docs/S03/C_V04EnvironmentCollision.json`
