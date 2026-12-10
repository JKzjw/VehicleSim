# G2 车门与引擎盖开合审计

日期：2026-12-10

## 结论

当前正式资产中只有 9 辆车：

V01、V03、V04、V05、V06、V07、V08、V09、V10。

其中 8 辆通过四门和引擎盖的运行时开合检查：

V01、V03、V04、V06、V07、V08、V09、V10。

十车任务尚未闭环，原因不是测试容差，而是正式资产缺失：

1. V02 SUV 没有正式 Blueprint、VehicleProfile、VehiclePhysicsProfile 和车辆资产目录。
2. V05 SportsCar 的源包没有独立的 Door_RL、Door_RR、Hood 网格；当前 Blueprint 中对应组件是隐藏空组件。

因此不能把 9 辆车的截图表述为“十车全部通过”。

## 通过条件

每辆车逐项执行：

1. 通过 `UVehiclePartController::SetPartTarget(..., 1.0, snap=True)` 打开 Door_FL、Door_FR、Door_RL、Door_RR、Hood。
2. 控制器当前值必须等于 1.0。
3. 对应枢轴必须产生实际旋转。
4. 左右门外移方向必须正确。
5. 引擎盖中心必须上升。
6. `ResetAllParts` 后旋转必须回到初始姿态。

## 修复

1. V01、V05、V06、V07、V09、V10 的左右门角度符号统一为左门 `Z +70°`、右门 `Z -70°`。
2. V06 后门由错误的 Slider 改为 Hinge。
3. V06、V07、V09、V10 的引擎盖由错误的 `X +55°` 改为 `Y -55°`。
4. V05 后端门和引擎盖定义不再以隐藏空组件冒充可用部件，审计明确记为 FAIL。
5. V01 后门铰链从门几何中心移到前缘，同时反向补偿门网格局部位置，保持关门姿态不变。

## 证据

- 实车开合审计：
  `Docs/Reports/C/G2_TenVehicleParts_2026-12-10/nine_vehicle_parts_audit.json`
- 部件定义修复：
  `Docs/Reports/C/G2_TenVehicleParts_2026-12-10/door_hood_profile_fix.json`
- V01 后门铰链修复：
  `Docs/Reports/C/G2_TenVehicleParts_2026-12-10/v01_rear_hinge_fix.json`
- 渲染与逐车结果：
  `Docs/Reports/C/G2_TenVehicleParts_2026-12-10/parts_overview_render.json`
- 标注总览截图：
  `Docs/Images/C/G2_TenVehicleParts_2026-12-10/G2_parts_overview_front_left_annotated.png`

## 剩余工作

1. B 制作正式 V02 SUV，包含独立四门、Hood、碰撞代理、Profile 和 PhysicsProfile。
2. B 重新提供 V05 的独立 Door_RL、Door_RR、Hood 源几何，或把 V05 替换为具备完整五部件的正式车型。
3. 新资产接入后重复本审计脚本和总览截图，才可签署“十车车门与引擎盖全部通过”。
