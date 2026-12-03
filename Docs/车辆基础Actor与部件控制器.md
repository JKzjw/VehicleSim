# 车辆基础 Actor 与部件控制器

日期：2026-11-26
分支：`feat/a-vehicle-controller`  
适用引擎：Unreal Engine 5.8.4

## 已实现内容

- 新增原生车辆基类 `AVehicleActor`，可直接派生 `BP_Vehicle_VXX`。
- 固定创建 `VehicleRoot`、`VisualRoot`、`PhysicsRoot`、`CameraRoot`、`AudioRoot`。
- 按公共规范创建四门、引擎盖、后备箱、方向盘和四轮的固定枢轴与网格组件。
- 新增 `UVehiclePartController`，统一处理十二个固定 PartId。
- 支持 0～1 目标值、最大角度映射、锁定、立即 Snap、插值运动、车辆重置和部件变化事件。
- 支持从 `UVehicleProfileDataAsset::Parts` 读取资产参数；没有资产配置时使用临时默认角度。
- 启动时校验固定组件是否缺失或父级错误，并将错误写入 Unreal 日志。
- 驾驶输入驱动前轮转向、四轮车速自转和方向盘联动，并在重置时恢复驱动枢轴。
- 碰撞回调转发统一事件，并使用短时间去重避免同一对象连续重复上报。
- 通过可选 `IVehiclePhysicsProviderInterface` 转发物理参数并合并外部物理遥测。
- 视觉驱动 Delta Seconds 设有安全上限，避免编辑器卡顿产生无意义的车轮大幅跳动。

## 固定组件层级

```text
VehicleRoot
├─ VisualRoot
│  ├─ Body
│  ├─ Hinge_Door_FL
│  │  └─ Door_FL
│  ├─ Hinge_Door_FR
│  │  └─ Door_FR
│  ├─ Hinge_Door_RL
│  │  └─ Door_RL
│  ├─ Hinge_Door_RR
│  │  └─ Door_RR
│  ├─ Hinge_Hood
│  │  └─ Hood
│  ├─ Hinge_Trunk
│  │  └─ Trunk
│  ├─ SteeringWheelPivot
│  │  └─ SteeringWheel
│  ├─ WheelFL_Steer
│  │  └─ WheelFL_Spin
│  │     └─ Wheel_FL
│  ├─ WheelFR_Steer
│  │  └─ WheelFR_Spin
│  │     └─ Wheel_FR
│  ├─ WheelRL_Spin
│  │  └─ Wheel_RL
│  └─ WheelRR_Spin
│     └─ Wheel_RR
├─ PhysicsRoot
├─ CameraRoot
└─ AudioRoot
```

## 使用方式

1. 在 Unreal Editor 中创建 `AVehicleActor` 的蓝图子类，例如 `BP_Vehicle_Test`。
2. 将各部件网格赋给同名 `UStaticMeshComponent`。
3. 确保网格原点已经位于真实铰链、轮毂或转向柱枢轴，不能靠组件偏移长期伪装。
4. 正式车辆资产可指定 `VehicleProfile`，由 Data Asset 的 `Parts` 参数覆盖临时默认角度。
5. 通过 `IVehicleControlInterface` 调用 `SetPartTarget`，或直接调用部件控制器。
6. C 的物理组件实现 `IVehiclePhysicsProviderInterface` 后，车辆会自动发现；也可调用 `SetVehiclePhysicsComponent` 显式绑定。

## 当前默认值

没有 Data Asset 时，以下值仅用于占位测试：

- 左门：Z 轴 -75°。
- 右门：Z 轴 +75°。
- 引擎盖：Y 轴 +65°。
- 后备箱：Y 轴 -70°。
- 方向盘：X 轴 180°。
- 占位车轮默认滚动方向为 `-1`；资产若采用反向轮轴可改为 `1`。

正式角度和正负方向必须由车辆 Manifest/Data Asset 提供，不得在 UI 中硬编码。

## 本阶段边界

A 已完成基础 Actor、固定层级、通用部件控制器、驾驶视觉联动、遥测合并、物理参数转发桥和碰撞事件桥。真实车辆物理值、碰撞通道、命中事件启用和 UI 仍由 C 的资产与验收提供。

## 编译验证

2026-11-26 通过完整 UnrealBuildTool Editor 构建，并通过 Unreal Editor 的 `LiveCoding.CompileSync` 完成后续热编译：

- UHT 成功识别车辆 Actor、部件控制器、测试 Runner 和物理提供者接口。
- C++ 编译、链接和 Live Coding 重载成功。
- 完整构建生成 `Binaries/Win64/UnrealEditor-VehicleSim.dll`。

`Tools/validate_vehicle_hierarchy.py` 用于启动后生成临时车辆 Actor，并校验固定组件及父子层级。首次 Live Coding 热加载不会刷新 Python 类型绑定，因此脚本应在完整重启 Unreal Editor 后执行。
