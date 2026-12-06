# A G1 Joint Final Sign-off

日期：2026-12-06
负责人：A
引擎：Unreal Engine 5.8.4

## 结论

```text
G1 FINAL SIGN-OFF = PASS
```

正式分支：

```text
feat/g1-final-integration
```

输入提交：

```text
A 基线：1fa166793717f72324d9568b4ed617b9b01fc86a
C：a29833ec639edacbd7a7060772ac67b520df1b40
B 正式关卡：4cf8abdc7802c17d89a01de2b75d4025208d165f
B/C 联合验证：6d4178d4c5cdd83e98012b5128774431219a0a39
正式代码合并：d617477c7e6ffcffc7141e106413ec42e084fc67
```

合并保留 A、B、C 已有成果，并带入：

- 正式关卡 `L_S03_Showroom`。
- 正式 S03 出生点、碰撞和视觉碰撞关闭设置。
- V06 Blueprint 的 12 个视觉网格绑定。
- B/C 联合验证中的 Stage5 和 PhysicsBridge 修复。

## 构建

B/C 联合分支报告 UE 5.8.4 Unity Build PASS。

A 在正式合并分支上运行构建：

| 项目 | 结果 | 说明 |
| --- | --- | --- |
| A 默认 UBT 启动 | ENVIRONMENT_BLOCKED | 本机 ACL 禁止创建 `AppData\Local\UnrealBuildTool`，在工程编译前退出 |
| A Unity 编译 | PASS | 复用 UBT 生成的相同 Unity/PCH 参数，`Module.VehicleSim.cpp` 0 错误 |
| A DLL 链接 | PASS | `UnrealEditor-VehicleSim.dll` 链接成功，并用于全部运行验收 |
| DLL SHA-256 | `ab98ba1107ab4fb640b0dd3c2320a0e12f0da9c467eb96275f7b23ececdc98b0` | 888,320 字节 |

默认 UBT 的环境阻塞不是源码编译错误，也不能替代其他成员已经完成的 UBT 验证。

## 正式运行验收

| 项目 | 结果 | 关键数据 |
| --- | --- | --- |
| Stage5 场景加载与双车出生 | PASS | 2 台默认 V04 |
| 出生点与简单地面 | PASS | `spawnMarkers=true`、`simpleFloor=true` |
| 视觉体碰撞关闭 | PASS | `visualCollisionDisabled=true` |
| 车辆、碰撞状态和场景重置 | PASS | 全部 true |
| 场景切换和场景重置 | PASS | 全部 true |
| V04 综合 PhysicsBridge | PASS | 峰值 `13.541 km/h`，Yaw 变化 `18.836°` |
| V04 四轮重置 | PASS | 4 轮接地，地面 Z=0，最大接触高度差 0 |
| V06 综合 PhysicsBridge | PASS | 峰值 `10.507 km/h`，Yaw 变化 `21.006°` |
| V06 四轮重置 | PASS | 4 轮接地，地面 Z=0，最大接触高度差 0 |
| V06 Blueprint 视觉绑定 | PASS | 12/12 组件父子关系和网格均正确 |
| V06 场景注册 | PASS | 注册表包含 V06 Profile |
| Spring configuration warning | 0 | 本轮四份运行日志均为 0 |

## 证据

- `Docs/Reports/A/JointFinal_2026-12-06/A_Stage5SceneReset.json`
- `Docs/Reports/A/JointFinal_2026-12-06/C_V04PhysicsBridge.json`
- `Docs/Reports/A/JointFinal_2026-12-06/C_V06PhysicsBridge.json`
- `Docs/Reports/A/JointFinal_2026-12-06/A_V06BlueprintVerification.json`
- `Docs/Reports/A/JointFinal_2026-12-06/A_UnityCompileLink.txt`
- `Docs/Reports/A/A_G1_JointFinal_2026-12-06.json`
- `Docs/Logs/A/JointFinal_2026-12-06/`

## 结论边界

本签署确认正式 G1 的 S03、V04 和 V06 当前集成内容可加载、可切换、可驾驶、可重置，且 V06 视觉绑定已经恢复。

运行环境需要 `-Multiprocess` 跳过损坏的 AutoSDK 初始化，并使用 `-DDC-ForceMemoryCache` 绕过只读的 Zen/DDC 用户缓存；这两项是当前沙盒环境参数，不是游戏逻辑修改。
