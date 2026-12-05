# V07 Wagon A/C 接入说明

## 当前可用资产

- 车辆网格：`/Game/VehicleSim/Art/Vehicles/V07_Wagon/Meshes/SM_V07_*`
- 碰撞网格：`/Game/VehicleSim/Art/Vehicles/V07_Wagon/Collision/SM_V07_Collision`
- 材质实例：`/Game/VehicleSim/Art/Vehicles/V07_Wagon/Materials/MI_V07_*`
- 共享母材质：`/Game/VehicleSim/Art/Materials/MM_Vehicle*`
- 预览关卡：`/Game/VehicleSim/Art/Vehicles/V07_Wagon/L_V07_WagonPreview`

12 个部件都包含 LOD0/1/2。材质槽已全部赋值，碰撞网格为 48 三角面。

## 对 A 的接入要求

1. 每个 `SM_V07_*` 直接使用组件缩放 `1.0`，不要设置 `100`。
2. 部件相对位置使用 `Docs/V07/Unreal部件导出.json` 中的
   `unrealActorLocationCm`。
3. `Body`、四门、Hood、Trunk、四轮均可作为独立组件挂接。
4. 不要启用 StaticMeshComponent 的 `reverse_culling`。当前测试确认开启后
   受光材质会接近全黑。
5. `V07_SteeringWheel` 已生成独立程序化占位几何，LOD0/1/2 为
   `752/464/208` 三角面，可直接接入旋转控制。它不是源模型原始几何，
   交接中必须保留“占位”声明。
6. UE 当前提示部分网格有近零法线和退化切线。静态预览可用，但正式着色前
   应安排一次切线清理。

## 对 C 的接入要求

1. 使用 `SM_V07_Collision` 作为独立碰撞代理，基础三角面数为 48。
2. 记录碰撞体相对车辆根节点的位置与尺度，不要根据视觉网格随时刻画。
3. 完成碰撞回传、HUD/参数 UI 和 G1 端到端测试；B 不能单独宣告 G1 完成。

## 验证入口

- `Docs/Images/V07/V07_UE_StaticPreview_2026-12-01.png`
- `Docs/V07/UE视觉检查.json`
- `Docs/V07/UE视觉对照实验.json`
- `Docs/V07/导出回读验收.json`
