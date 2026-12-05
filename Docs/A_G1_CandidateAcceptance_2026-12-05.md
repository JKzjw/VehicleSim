# A G1 Candidate Acceptance

日期：2026-12-05
负责人：A
引擎：Unreal Engine 5.8.4

## 集成基线

- 工作分支：`feat/g1-v04-s03-integration`
- B 候选集成：`feat/b-g1-c-b-s03-verify@bbd058676695f0fd40393b0c9153822c2c992f6c`
- C 物理与参数 UI：`feat/c-integration-s03@bc2d8df`
- B 简单地面：`feat/b-s03-simple-floor@543746f`
- B V06 静态资产：`feat/b-v06-integration@7218adb`

候选分支已合入。默认 Unity Build 为 PASS，V05、V06、V07 资产目录均保留。

## 本轮实测矩阵

| 验收项 | 结果 | 证据摘要 |
| --- | --- | --- |
| S03 加载、双 V04 出生 | PASS | 两个官方出生点、两台 `BP_Vehicle_V04` |
| 场景切换、车辆重置、场景重置 | PASS | 位置、速度、碰撞状态和相机恢复 |
| 独立地面驱动、转向、制动、重置 | PASS | 35.990 km/h；转向后 Yaw 90.000 → 141.312 |
| S03 轮驱直接起步 | FAIL | 四轮 Contact=1，但 5 秒仅 0.004～0.015 km/h |
| S03 转向 | FAIL | Yaw 仅 90.000 → 90.009 |
| S03 墙体、展台命中 | PASS | 两处均产生前部 Contact、冲量和视觉形变 |
| S03 环境测试重置 | FAIL | 展台重置通过；墙体重置的 Z 偏差 -40.567 cm 超出容差 |
| 双 V04 车头对车头碰撞 | PASS | 2 次事件、对称冲量、视觉形变、双方重置 |
| 参数行为差异 | PASS | 质量、扭矩、制动、摩擦、悬挂 |
| 参数 UI 与遥测 | PASS | 5 个控件、遥测回读、1280×720 截图 |
| V06 Blueprint 接入 | PASS | 12/12 部件、12/12 Mesh、层级和注册表 |

## S03 直接驾驶诊断

C 的 5 秒综合测试在 S03 上仍为 FAIL。两种运行均得到相同结论：

- 启用底盘碰撞：`driveSpeedKmh = 0.004`
- 临时关闭底盘碰撞：`driveSpeedKmh = 0.015`
- 四轮均为 `contact=1`
- 驱动阶段四轮均有非零 `driveTorque`
- 日志持续出现：

```text
Spring configuration is invalid! Please make sure the center of mass is
located inside the area covered by the springs.
```

继续隔离后，车辆能落在 `S03_COL_SimpleFloorActor` 顶面 `Z=0`；即使运行时关闭
`S03_COL_Proxy`，S03 简单地面上的轮驱仍为 0.015 km/h。这说明当前失败不再由
S03 视觉体碰撞或复杂地面直接造成。

作为对照，同一测试命令在独立测试地面达到 35.990 km/h，转向和重置均通过。
S03 上直接对底盘施加测试力时，车辆可以移动到端墙，说明底盘并非全局锁死；
问题集中在 V04 车轮/悬挂力传递到 S03 地面接触的路径。

旧 5 秒综合结果还会在到达端墙后继续判断制动与重置，因此不能单独作为 G1
驾驶结论。自由驾驶和端墙碰撞必须在下一轮拆成两个阶段记录。

## 环境碰撞复跑

本轮墙体和展台均检测到有效碰撞：

```text
wall hit:    true, impulse = 3174450.500, impactLocalX = 80.307
podium hit:  true, impulse = 3409650.000, impactLocalX = 80.177
```

展台重置通过。墙体重置后的纵向位置恢复，但 Z 偏差为 `-40.567 cm`，因此该项
不能标记为通过。该偏差需要和车辆落地稳定过程一起处理，不能在报告中静默放宽。

## 通过项

### 场景管理

```text
status             PASS
sceneSpawn         true
spawnMarkers       true
simpleFloor        true
visualCollision    true
defaultV04Vehicles true
vehicleReset       true
collisionReset     true
sceneSwitch        true
sceneReset         true
```

### 双车碰撞

```text
status             PASS
collisionEvents    2
closingSpeed       61.200 km/h
impulseA/B         1274222.125 / 1274222.125
resetA/B           true / true
```

### 参数响应

```text
mass        PASS
torque      PASS
brake       PASS
friction    PASS
suspension  PASS
```

### 参数 UI

```text
controls            5
telemetryConfirmed  true
screenshot          1280 x 720
SHA-256             C338C71249851C81888C936476B43216D3E72C1ABE34E885DE8EFD71867C3E15
```

## V06 A 接入

已创建并注册：

```text
/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V06
/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V06
/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry
```

验证结果：

```text
12/12 components
12/12 mesh references
hierarchy PASS
rear doors Slider + Y -70 cm
wheel radius 0.372770 m
registry V04 + V05 + V06
```

`DA_VehicleProfile_V06.PhysicsProfile` 仍为空，等待 C 接入正式 V06 物理。

## 结论

```text
G1 = NOT PASSED
```

S03 场景管理、双车出生与重置、环境几何碰撞、双车碰撞、参数行为和 UI 已通过。
S03 轮驱直接起步、转向、墙体重置容差和悬挂中心点警告仍未通过，因此不能签发
G1 全量通过结论。

## 原始证据

- `Docs/Reports/A/G1_CandidateEvidence_2026-12-05/`
- `Saved/G1_A/2026-12-05/physics_runs/`（本机原始日志）
- `Docs/Images/A/C_V04ParameterUI_candidate_2026-12-05.png`
- `Saved/S03/A_Stage5SceneReset.json`
- `Saved/V06/A_V06BlueprintVerification.json`
- `Saved/Logs/A_S03_VisualCollision_Build.log`
