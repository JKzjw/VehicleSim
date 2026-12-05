# C 物理与参数 UI 测试矩阵

更新日期：2026-12-03
负责人：C
引擎：Unreal Engine 5.8.4
分支：`feat/c-integration-s03`

## 结论口径

下表只证明 C 负责的真实 V04 物理、碰撞、参数和 UI 子项。A 的出生点越界问题、B 的碰撞代理简单几何缺失，以及整车最终塑性变形仍未解决，因此不能据此单独宣告 G1 全量通过。

| 编号 | 场景 | 验证内容 | 判定条件 | 最新结果 | 证据 |
|---|---|---|---|---|---|
| C-01 | 编译 | UE 5.8.4 Editor C++ 全量增量编译 | ExitCode 0 | PASS | `Saved/Logs/C_UI_Build2.out.log` |
| C-02 | S03 + 真实 V04 | 地面接触、直行、转向、制动、重置 | 非零速度、Yaw 变化、制动停车、位置和速度恢复 | PASS（测试内移出 B 的越界出生点） | `Saved/Physics/C_V04PhysicsBridge.json` |
| C-03 | S03 + 双 V04 | 车头对车头碰撞 | 双方前部局部 X 为 0～180 cm，冲量非零，车辆未起飞，可重置 | PASS | `Saved/S03/C_V04HeadOnCollision.json` |
| C-04 | S03 + 真实 V04 | 撞后墙 | EnvironmentStatic 命中、冲量、前部命中、未穿透、可重置 | PASS | `Saved/S03/C_V04EnvironmentCollision.json` |
| C-05 | S03 + 真实 V04 | 撞展台 | EnvironmentStatic 命中、冲量、前部命中、可重置 | PASS | `Saved/S03/C_V04EnvironmentCollision.json` |
| C-06 | 隔离测试地面 + 真实 V04 | 质量、扭矩、制动力、轮胎摩擦、悬挂参数行为差异 | 每组低/高参数产生可测行为差异 | PASS | `Saved/Physics/C_V04ParameterBehavior.json` |
| C-07 | S03 + 参数 UMG | 五项滑块、实时遥测、参数下发、鼠标交互 | 控件可见，遥测确认质量和摩擦更新 | PASS | `Saved/UI/C_V04ParameterUI.json` |

## 关键实测值

- 双车对撞闭合速度：`61.2 km/h`。
- 双车前部命中点：A `84.521 cm`，B `84.488 cm`。
- 撞墙命中点：局部 X `86.828 cm`，冲量 `3,040,643.5 N*s`。
- 撞展台命中点：局部 X `82.830 cm`，冲量 `3,437,412.0 N*s`。
- 质量冲量响应：`1400 kg` 为 `2.495 km/h`，`2800 kg` 为 `1.519 km/h`。
- 发动机扭矩响应：`120 Nm` 为 `0.144 km/h`，`900 Nm` 为 `2.682 km/h`。
- 制动力响应：低制动力剩余 `17.774 km/h`，高制动力剩余 `3.747 km/h`。
- 轮胎侧向摩擦：低摩擦剩余侧滑 `16.823 km/h`，高摩擦剩余 `0.192 km/h`。
- 悬挂：低刚度稳态 Z 为 `-9.814 cm`，高刚度稳态 Z 为 `-3.151 cm`。

## 视觉证据

- `Saved/Screenshots/WindowsEditor/C_V04HeadOn_Impact.png`
- `Saved/Screenshots/WindowsEditor/C_V04ParameterUI.png`

## 尚未关闭的问题

- B 的 A 出生点 `(680, 0, 10)` 使车尾超出 S03 地面可用 X 范围；单测移动后物理通过，但原始出生配置仍不合格。
- `SM_S03_Collision` 保存时没有简单碰撞元素；验收器只在运行时临时启用 `Complex as Simple`，没有修改 B 的二进制资产。
- 当前撞车外观是视觉组件位移和引擎盖抬升，不是 Chaos 破坏、网格塑性或有限元车体变形。
- `LogVehicleUtility: Spring configuration is invalid` 仍存在；现有四轮参数化物理和全部验收已可运行，但该警告应继续排查。
