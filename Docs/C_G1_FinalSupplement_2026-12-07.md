# C G1 Final Supplement

日期：2026-12-07

## 基线与分支

- 官方签署基线：`feat/g1-final-integration@0440e27a00afbfd82ea72f9cd476116e43fd9e53`
- C 补齐分支：`codex/g1-c-final-supplement`
- 源码移植来源：`481828256e56dd5cd00b6a38f1f3bc634c12106e`

本分支只覆盖 `Source/VehicleSim`，保留 A 的正式 S03 关卡、注册表以及 B 的
V06 12 部件 Blueprint 修复，不回退正式资产。

## 根因结论

1. LFS 指针未展开会直接污染驾驶结果。初始隔离工作区中 V05 为
   `0.021 km/h`、V06 为 `0.018 km/h`；清除 V01/V07 等损坏包后结果发生
   实质变化，因此不能再把这类结果归因于轮胎或悬挂碰撞。
2. C 后续的 COM-relative 弹簧布局、构造期 Profile 应用和底盘间隙修复是
   V05 闭环所必需的。仅恢复完整资产、保留官方 `0440e27` 源码时，V05 仍为
   `0.019 km/h`。
3. 参数验收会把发动机扭矩临时改成 `420 Nm` 后进入驾驶阶段。该测试夹具值
   没有恢复，覆盖了 V05 的 `900 Nm` 和 V06 的 `700 Nm`，导致真实轮驱能力
   被错误压低。现在驾驶前恢复 Profile 发动机扭矩。
4. `-CPhysicsDisableS03CollisionProxy` 原先在 `TestVehicle` 赋值前检查
   `TestVehicle`，实际是 no-op。该判断已修正，日志现在能真实记录代理被关闭。
   单独关闭 S03 碰撞代理会同时移除车辆当前使用的环境支撑面，因此代理关闭的
   驾驶对照使用 `-CPhysicsUseOnlyDebugFloor -CPhysicsUseDebugFloor`。

## 构建

- Unreal Engine：`5.8.4`
- UnrealBuildTool：直接调用，`-ForceUnity -DisableAdaptiveUnity -NoUBA`
- 编译、链接、Target Receipt：PASS
- DLL：`902144` bytes
- SHA-256：`5F0EDA41C11B0E91EDA328231736A90A50EB8505748F7E798F9749B3B399D343`

## 最终结果

| 项目 | V04 | V05 | V06 |
| --- | --- | --- | --- |
| S03 代理启用自由驾驶 | PASS，11.128 km/h | PASS，27.955 km/h | PASS，20.671 km/h |
| 转向 | PASS | PASS | PASS |
| 制动 | PASS | PASS | PASS |
| 四轮接地 | PASS | PASS | PASS |
| 重置 | PASS | PASS | PASS |
| 墙体/展台碰撞 | PASS | PASS | PASS |
| 双车真实车头碰撞 | PASS，61.200 km/h | PASS，61.200 km/h | 不适用 |
| 五项参数行为 | 官方 G1 已 PASS | PASS | PASS |

代理关闭对照：

| 车型 | 代理启用 | 隔离调试地面 |
| --- | ---: | ---: |
| V05 | 27.955 km/h PASS | 28.016 km/h PASS |
| V06 | 20.671 km/h PASS | 21.293 km/h PASS |

所有最终日志中的 `Spring configuration is invalid` 数量为 0。

## 已解决边界

- V05 不再需要借用 A 侧测试夹具中的 `0.031 km/h FAIL` 结论。
- V06 不再依赖 A 侧旧结果或“关闭代理后才可驾驶”的例外。
- 代理启用/关闭均以独立 PhysicsBridge JSON、完整日志和明确启动参数记录。

## 剩余已知项

- 远端缺少 V07 Body 的 LFS 对象：
  `Content/VehicleSim/Art/Vehicles/V07_Wagon/Meshes/SM_V07_Body.uasset`。
  UE 日志会报告该包 unloadable；它不属于本轮 V04/V05/V06 验收对象，也不影响
  上述 PASS，但 V07 正式联调前必须补齐。
- B 仍负责 V05/V06 最终视觉、LOD、光照和性能签署；本报告只确认 C 的物理、
  碰撞、参数、重置和驾驶链路。

## 证据

- `Docs/Reports/C/G1_FinalSupplement_2026-12-07/`
- `Docs/Logs/C/G1_FinalSupplement_2026-12-07/`
- `Docs/Reports/C/G1_FinalSupplement_2026-12-07/C_G1_FinalSupplement.json`
