# 车辆基础 Actor 与部件控制器

日期：2026-11-19  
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

## 当前默认值

没有 Data Asset 时，以下值仅用于占位测试：

- 左门：Z 轴 -75°。
- 右门：Z 轴 +75°。
- 引擎盖：Y 轴 +65°。
- 后备箱：Y 轴 -70°。
- 方向盘：X 轴 180°。
- 车轮：只建立 Steer/Spin 层级，等待驾驶层驱动。

正式角度和正负方向必须由车辆 Manifest/Data Asset 提供，不得在 UI 中硬编码。

## 本阶段边界

本次完成基础 Actor、固定层级和通用部件控制器。驾驶输入到车轮转向/自转、方向盘跟随、完整遥测、物理参数转发和碰撞事件将在后续实现。

## 编译验证

2026-11-19 通过 Unreal Editor 的 `LiveCoding.CompileSync` 编译：

- UHT 成功识别 `AVehicleActor` 和 `UVehiclePartController`。
- C++ 编译、链接和 Live Coding 重载成功。
- 生成 `Binaries/Win64/UnrealEditor-VehicleSim.patch_2.exe`。

`Tools/validate_vehicle_hierarchy.py` 用于启动后生成临时车辆 Actor，并校验固定组件及父子层级。首次 Live Coding 热加载不会刷新 Python 类型绑定，因此脚本应在完整重启 Unreal Editor 后执行。
