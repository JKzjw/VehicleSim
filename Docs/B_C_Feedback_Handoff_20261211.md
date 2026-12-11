# B 对 C 反馈的车辆资产修复交接

## 基线与范围

- 基线：`feat/a-v05-maserati-integration@175efd12`
- 修复分支：`fix/b-c-feedback-vehicle-pivots-20261211`
- 修复提交：`66be7f9d67eee85b4f043d3beebf43b2807b536c`
- GitHub 仓库：`https://github.com/JKzjw/VehicleSim`
- 责任范围：B 资产、Blueprint 组件变换、车辆 Profile 部件参数、碰撞静态网格材质和可视性。
- 未修改：C 的驾驶、悬挂、轮胎力和 UI 参数；A 的控制代码与 Registry。

## 已修复

### V05 Maserati Quattroporte

- 按正式 FBX 导出记录恢复全部 11 个运动/轮端枢轴：
  - 四门、Hood、Trunk、方向盘；
  - 四个车轮。
- 左右四门开启方向已翻转为向外，不再穿过车身。
- Hood 和 Trunk 改为绕横向 Y 轴开启；Hood 向上开启约 75 cm
  中心位移，Trunk 向上约 51 cm。
- 四门、Hood、Trunk、SteeringWheel 和四个轮胎全部存在并可见。
- 未修改 `DA_VehiclePhysics_V05`，其物理参数仍由 C 调校。

### V04 Ford F-150 Raptor

- 将 `VisualRoot` 相对 Z 上移 `47.18 cm`，抵消当前 C 物理根在
  S03 地面接触时的下沉。
- 显式写入 12 个 Part 定义，避免 Blueprint 回退到旧的隐式默认值。
- Hood 开启方向反转为向上，实测开启后中心 Z 增加约 `65.5 cm`。
- 四门保持向外开启；仓门尾门仍按皮卡结构向下开启。
- 在 S03 复跑 C PhysicsBridge、FreeDrive 和 Reset，结果均为 PASS：
  - 4/4 车轮接地；
  - 驱动峰值 `11.112 km/h`；
  - 转向 Yaw 变化 `3.052°`；
  - 制动后 `0.001 km/h`；
  - Reset 后 Yaw 误差 `0°`。

### V09 Land Rover Defender 110

- 四门 MaxAngle 符号反转：左门正向、右门负向，使四门向外开启。
- Hood、Trunk 从错误的纵向 X 轴改为横向 Y 轴，消除侧翻。
- Hood 开启后中心 Z 增加约 `58.1 cm`，Trunk 增加约 `67.4 cm`，
  横向 Y 位移为 `0`。
- `SM_V09_Collision` 的槽位 0 改为有效的碰撞预览材质
  `MI_V05_CollisionPreview`，消除缺失 `V09_CollisionPreview` 的加载错误。

### V10 Volkswagen T6 Panel Van

- 四门 MaxAngle 符号反转，使四门向外开启。
- Hood、Trunk 从错误的纵向 X 轴改为横向 Y 轴，消除侧翻。
- Hood 开启后中心 Z 增加约 `94.0 cm`，Trunk 增加约 `69.5 cm`，
  横向 Y 位移为 `0`。
- 12 个可视组件全部显式设置为可见，并清除
  `hidden_in_game`、`owner_no_see`、`only_owner_see`。
- Actor 类默认 `hidden_in_game` 设为 false。
- `SM_V10_Collision` 的槽位 0 改为有效的碰撞预览材质，
  消除缺失 `V10_CollisionPreview` 的加载错误。
- 独立 UE 预览渲染确认 V10 整车及 12 个部件可显示。

## 验证证据

- 组件方向与可见性：
  - `Docs/Reports/B/C_Feedback_2026-12-11/B_Vehicle_Parts_After.json`
- 修复参数与碰撞材质：
  - `Docs/Reports/B/C_Feedback_2026-12-11/B_C_Feedback_Fix_Report.json`
- V04 S03 PhysicsBridge：
  - `Saved/Physics/S03/C_V04S03PhysicsBridge.json`
- 独立静态预览图：
  - `Docs/Images/B/C_Feedback_2026-12-11/`

## C 需要复验

1. V05：实际 Chaos 驾驶、四门、Hood、Trunk、SteeringWheel、双车碰撞、环境碰撞、Reset 和参数 UI。
2. V04：在替换后的正式候选基线中确认车辆视觉轮底与 S03 地面一致，确认 Hood 向上开启。
3. V09/V10：确认四门向外开启，Hood/Trunk 仅向上翻，无侧向翻转。
4. V10：从正常场景选择/生成入口进入 S03，确认车辆本体与 12 个部件均可见。
5. 不使用本交接中的静态截图替代 C 的 Chaos PIE、碰撞、Reset 或性能签字。
