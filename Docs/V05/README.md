# V05 SportsCar 交接说明

车型：2004 Maserati Quattroporte（M139）

日期：2026-12-11

## 当前状态

```text
SOURCE = PASS
BLENDER 12-PART ASSET = PASS
FBX ROUNDTRIP = PASS
UE STATIC ASSET = PASS
UE 3 LOD / MATERIAL / BLUEPRINT = PASS
CHAOS VEHICLE PHYSICS = PENDING C
FINAL PERFORMANCE = PENDING ACTIVE 1080P RUN
FINAL G2 SIGN-OFF = PENDING
```

## 源资产

- 名称：2004 Maserati Quattroporte（M139）
- 作者：Nieve5677
- 平台：Sketchfab
- 许可：CC Attribution
- 来源：
  <https://sketchfab.com/3d-models/none-1f0fb8e1275d4d7eae43fc19ddf5090a>
- 源格式：OBJ + MTL；另保留官方 GLB fallback。
- 原始 OBJ：290,007,836 bytes，3,283,806 三角面、519 分组。

原始模型仅使用 23 个颜色/PBR 参数材质，没有外部位图贴图。

## Blender

- 工作文件：
  `02_Blender工程/V05_SportsCar_2026-12-11.blend`
- 尺寸：`1.998186 × 5.031468 × 1.533799 m`
- 根节点：`V05_Root`
- 根原点：左右前轮接地点中点
- 车头：Blender `-Y`
- 12 个标准部件：
  Body、Door_FL、Door_FR、Door_RL、Door_RR、Hood、Trunk、
  Wheel_FL、Wheel_FR、Wheel_RL、Wheel_RR、SteeringWheel
- LOD0：3,280,450 三角面
- LOD1：1,148,113 三角面，约 35%
- LOD2：262,421 三角面，约 8%
- 碰撞：4 个盒体，48 三角面
- 检查渲染：
  - `V05_Maserati_Hero.png`
  - `V05_Maserati_Front.png`
  - `V05_Maserati_Side.png`
  - `V05_Maserati_RearThreeQuarter.png`
  - `V05_Maserati_AllOpen.png`

## 部件枢轴

| PartId | Blender 枢轴（m） | 运动 |
|---|---|---|
| Body | `(0, 0, 0)` | 静态 |
| Door_FL | `(0.999303, 0.729728, 0.859022)` | Z 轴铰链 |
| Door_FR | `(-0.998883, 0.729728, 0.859022)` | Z 轴铰链 |
| Door_RL | `(0.922258, 1.802168, 0.861687)` | Z 轴铰链 |
| Door_RR | `(-0.921838, 1.802168, 0.861687)` | Z 轴铰链 |
| Hood | `(0.000210, 0.712192, 1.008375)` | X 轴铰链 |
| Trunk | `(0.000211, 3.410254, 1.117183)` | X 轴铰链 |
| SteeringWheel | `(0.395621, 1.090870, 0.905156)` | 转向柱 |
| Wheel_FL | `(0.757138, -0.033089, 0.348962)` | 转向/滚动 |
| Wheel_FR | `(-0.756719, -0.033089, 0.348962)` | 转向/滚动 |
| Wheel_RL | `(0.757138, 1.698049, 0.348962)` | 滚动 |
| Wheel_RR | `(-0.756719, 1.698049, 0.348962)` | 滚动 |

FBX 导出时已将 Blender 车头 `-Y` 旋转为 Unreal 车头 `+X`。

## Unreal Engine 5.8.4

资产根目录：

```text
/Game/VehicleSim/Art/Vehicles/V05_SportsCar
```

- 关卡：
  `/Game/VehicleSim/Art/Vehicles/V05_SportsCar/L_V05_SportsCarPreview`
- Blueprint：
  `/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V05`
- Profile：
  `/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V05`
- PhysicsProfile：
  `/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V05`

最终检查：

- 12/12 网格；
- 每件 3 级 LOD；
- 23 个车辆材质实例 + 1 个碰撞预览材质；
- 所有可视材质槽均已赋值；
- Blueprint 12/12 可视组件绑定；
- 四门、Hood、Trunk 均默认可见；
- 碰撞代理 48 三角面；
- 关卡重载后找到 12 个可视组件和碰撞根节点。

## 已知问题

- LOD0 约 328 万面，直接大量同屏使用时性能成本较高，应优先使用 LOD1/LOD2。
- UE FBX 导入报告近零法线、切线和副法线警告；当前显示正常，但后续可继续清理。
- 源材质没有位图贴图，颜色与金属/粗糙度由 PBR 参数定义。
- `DA_VehiclePhysics_V05` 是临时接入配置，质量、悬挂、轮胎力和驾驶手感仍需 C 调校。
- C 尚未完成真实 Chaos 驾驶、四门/Hood/Trunk 运动、碰撞和重置 PIE。
- 最终 1920×1080 性能尚未在有效前台 RTX 环境测试。

## 给 C 的验收入口

1. 打开路径使用 `BP_Vehicle_V05` 生成车辆；
2. 检查四门、Hood、Trunk 默认可见；
3. 检查每个可视组件有 3 级 LOD；
4. 检查 `VehicleRoot` 使用 `SM_V05_Collision`；
5. 调校 `DA_VehiclePhysics_V05`；
6. 完成驾驶、转向、制动、倒车、碰撞、重置和部件运动测试；
7. 补最终 1920×1080 性能。

## 证据

- `V05_Blender工作文件检查.json`
- `V05_Unreal部件导出.json`
- `V05_FBX回读验收.json`
- `V05_UE导入检查.json`
- `V05_UE材质检查.json`
- `V05_部件可见性修复.json`
- `V05_UE预览检查.json`
- `V05_UE最终资产检查.json`
- `V05_manifest.json`
