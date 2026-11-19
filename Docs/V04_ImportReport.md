# V04 Pickup Unreal 导入验收

日期：2026-11-19

基线：

- 分支：`feat/b-assets`
- 基线提交：`1675abe`
- 引擎：Unreal Engine 5.8.4
- 工程：`C:\Users\lhjnc\Documents\Codex\VehicleSim`

## 完成项

- 本机 C++ 编译通过，生成 `UnrealEditor-VehicleSim.dll`。
- Python 与 Interchange/Editor Scripting 插件可在工程中运行。
- 12 个刚体部件已经导入为独立静态网格。
- 每个部件的 LOD 数量为 3，即 LOD0、LOD1、LOD2。
- 碰撞代理已导入为 `SM_V04_Collision`。
- 79 个材质实例和 90 个贴图资源已归档。
- 12 个网格的全部 139 个材质槽均成功重新绑定到正式材质，没有缺失链接。
- 临时装配验证尺寸为 611.335 × 245.784 × 225.819 cm。
- UE 检查渲染已生成：[V04_UE_检查渲染.png](Images/V04_UE_Check.png)。

## 资产路径

```text
/Game/VehicleSim/Art/Vehicles/V04_Pickup
├─ Meshes
├─ Materials
├─ Textures
└─ Collision
```

## 部件

```text
SM_V04_Body
SM_V04_Door_FL
SM_V04_Door_FR
SM_V04_Door_RL
SM_V04_Door_RR
SM_V04_Hood
SM_V04_Trunk
SM_V04_Wheel_FL
SM_V04_Wheel_FR
SM_V04_Wheel_RL
SM_V04_Wheel_RR
SM_V04_SteeringWheel
SM_V04_Collision
```

## 坐标与枢轴

- 车辆前方：UE `+X`
- 车辆右侧：UE `+Y`
- 上方：UE `+Z`
- 根原点：左右前轮接地点中点
- 每个刚体静态网格的自身原点位于对应组件枢轴。
- `unrealActorLocationCm` 的权威值见 B 资产包中的 `06_交接资料/Unreal部件导出.json`。

## 后续接入

1. A 在 `BP_Vehicle_V04` 中创建 VisualRoot 和部件组件。
2. 使用交接资料中的 `unrealActorLocationCm` 设置各组件相对位置。
3. 四门前铰链、Hood、Trunk 和方向盘的旋转由 A 的组件控制器实现。
4. 将 `SM_V04_Collision` 或交接包中的四个碰撞盒用于物理碰撞。
5. 完成开门、开盖、尾门和四轮运动联调后，把 Manifest 的 `vehicleBlueprintIntegrationPassed` 更新为 true。

## 当前结论

V04 的静态网格、LOD、材质、贴图和碰撞资产已通过 UE 导入检查；车辆控制器联调由 A 完成后验收。
