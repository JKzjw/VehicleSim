# V08 CompactCar 正式资产交接说明

日期：2026-12-08

## 资产

- 编号：`V08`
- 类型：`CompactCar`
- 车型：`2020 Honda Fit Hybrid`
- 来源：Sketchfab
- 作者：`Nieve5677`
- 许可：CC Attribution，需署名并注明修改
- 来源页：
  <https://sketchfab.com/3d-models/2020-honda-fit-hybrid-974385e940e84fd6bf47ca04c2e69313>

## Blender 与源文件

- 工作文件：`02_Blender工程/V08_CompactCar.blend`
- 源 FBX：`01_源模型/Extracted/InnerSource/FinalModel/FINAL_MODEL_1.fbx`
- 源 GLB：`01_源模型/Original/HondaFit_Hybrid_2020.glb`
- 原始 source ZIP：`01_源模型/Original/HondaFit_Hybrid_2020_source.zip`
- 贴图：`03_贴图/`

源模型尺度修正：

```text
旋转 Z 180°，统一放大 40 倍
最终尺寸约 1.9786 × 4.0509 × 1.5607 m
```

## 部件

| PartId | Blender 三角面 | 说明 |
| --- | ---: | --- |
| Body | 50,164 | 主体剩余几何 |
| Door_FL | 5,912 | 前左门 |
| Door_FR | 6,411 | 前右门 |
| Door_RL | 6,151 | 后左门 |
| Door_RR | 6,016 | 后右门 |
| Hood | 9,004 | 引擎盖 |
| Trunk | 15,512 | 尾门 |
| SteeringWheel | 1,276 | 程序化占位件 |
| Wheel_FL | 3,073 | 前左轮总成 |
| Wheel_FR | 3,073 | 前右轮总成 |
| Wheel_RL | 3,073 | 后左轮总成 |
| Wheel_RR | 3,073 | 后右轮总成 |

说明：

- 车门是依据原车侧板拓扑和空间门缝自动拆出的独立部件。
- 四轮直接使用源文件的 Wheel/Hubcap 层级。
- 源模型没有可直接识别的独立方向盘，因此方向盘为程序化占位，PartId 和枢轴可保持不变，
  后续可直接替换源几何。

## LOD 与碰撞

- 12 个部件均有 LOD0/LOD1/LOD2，共 36 个 UE StaticMesh 版本。
- 碰撞代理：`SM_V08_Collision`，48 个三角面，4 个盒体。
- UE 中 12 个部件、3 级 LOD、123 个材质槽全部有效。

## UE 资产

```text
/Game/VehicleSim/Art/Vehicles/V08_CompactCar
/Game/VehicleSim/Art/Vehicles/V08_CompactCar/L_V08_CompactCarPreview
/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V08
/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V08
/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V08
```

Blueprint 包含：

- 12 个可视部件绑定
- V08 四门、Hood、Trunk、SteeringWheel 和四轮枢轴
- V08 碰撞 Root 运行时注入
- V08 Profile 与 PhysicsProfile 引用

## 物理状态

`DA_VehiclePhysics_V08` 是从 V07 复制后的临时物理配置：

- 质量 1200 kg
- 车身宽高 197.8 × 156 cm
- 轮半径 30.775 cm
- 四轮偏移使用 V08 实际枢轴
- 碰撞体指向 V08 48 面代理

该配置仅用于资产预览，尚未完成 C 的悬挂、质心、轮胎力和驾驶验收。
正式 G2 物理参数仍由 C 负责。

## 预览

- Blender Hero：`05_渲染/最终检查/V08_CompactCar_Hero.png`
- UE 预览：`05_渲染/V08_UE_静态预览_2026-12-08.png`

## 当前验收边界

```text
BLENDER ASSET = PASS
12 PARTS = PASS
3 LODS PER PART = PASS
48-FACE COLLISION = PASS
UE IMPORT = PASS
BLUEPRINT MESH BINDING = PASS
UE MATERIAL SLOT COVERAGE = PASS
PREVIEW LEVEL = PASS
CHAOS PHYSICS TUNING = PENDING C
FINAL G2 SCENE/PERFORMANCE = PENDING
```
