# S03 正式关卡视觉碰撞与出生点修复

日期：2026-12-05  
负责人：B  
基线：`feat/g1-v04-s03-integration@b17c0e1`

## 已修复并保存到正式关卡

关卡：`/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom`

- `S03_Showroom_Visual`
  - `CollisionEnabled = NoCollision`
  - `CollisionProfile = NoCollision`
- `S03_COL_SimpleFloorActor`
  - `CollisionEnabled = QueryAndPhysics`
  - `CollisionProfile = BlockAll`
- 出生点：
  - A `(-650, -580, 10)`，Yaw `90`
  - B `(650, 580, 10)`，Yaw `270`

重新加载关卡后再次读取，以上属性保持，不是仅运行时修改。

## 出生点包围盒

A 原出生点 `Y=-850` 时，V04 包围盒最小 Y 约为 `-1362 cm`，会越过端墙内侧
`-1167.5 cm`。移动到 `Y=-580` 后，包围盒约 `-1092.1 .. -480.7 cm`，位于
FloorBounds `-1117.5 .. 1117.5 cm` 内，PhysicsBridge 不再需要位置校正。

## 仅简单地面接地的诊断

最终命令：

```powershell
UnrealEditor-Cmd.exe VehicleSim.uproject `
  /Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom `
  -game -NullRHI -CVehicleId=V04 `
  -RunCPhysicsAcceptance -ExitAfterCPhysicsAcceptance `
  -CPhysicsSkipParameterMutations `
  -CPhysicsDisableChassisCollisionDuringDrive
```

Ready 阶段四轮接触：

| Wheel | 接地 Actor | Z | 法线 |
|---:|---|---:|---|
| 0 | `S03_COL_SimpleFloorActor` | 0 | `(0,0,1)` |
| 1 | `S03_COL_SimpleFloorActor` | 0 | `(0,0,1)` |
| 2 | `S03_COL_SimpleFloorActor` | 0 | `(0,0,1)` |
| 3 | `S03_COL_SimpleFloorActor` | 0 | `(0,0,1)` |

简单地面运行时：

```text
actorCollision=1
componentCollision=3 (QueryAndPhysics)
profile=BlockAll
physicsCreated=1
bodyValid=1
simpleElements=1
```

## 最终物理结果

```text
driveBehavior   = true
steerBehavior   = true
driveSpeedKmh   = 42.481
brakeBehavior   = false
resetBehavior   = false
```

驱动阶段四轮全部变为 `contact=0`，车辆离地；后轮弹簧力约
`-10,797,768` 和 `-10,807,610`。日志继续出现：

```text
Spring configuration is invalid! Please make sure the center of mass is
located inside the area covered by the springs.
```

因此：

- B 的正式关卡视觉碰撞、简单地面和出生点修复已完成；
- 四轮在初始状态确实由简单地面唯一接地；
- “驱动时离地”和综合 brake/reset 失败属于 C 的 V04 弹簧/质心/力传递问题；
- 不能把 42 km/h 的单轮值当作稳定驾驶或 G1 通过。

其他结果：

- A Stage5 场景管理 PASS；
- C Environment 墙/展台碰撞和重置 PASS。

## 证据

- `B_OfficialLevelFixVerification.json`
- `B_OfficialLevelCollisionAndSpawns.json`
- `A_Stage5SceneReset.json`
- `C_V04EnvironmentCollision.json`
- `C_V04PhysicsBridge_Isolated.json`
- `C_V04PhysicsBridge_Isolated.log`
- `C_V04Environment.log`
