# A G1 + C V05 Integration Acceptance

日期：2026-12-06
负责人：A
引擎：Unreal Engine 5.8.4

## 集成分支

```text
feat/g1-c-v05-integration
merge commit: 257eff857acd64660ad1bc1805b72ceb0379b6d8
parent A: b17c0e116e42dc74eadbb85181c676b84b357e9b
parent C: 7892a6c0c8cc51e4da9ed154aa582be5a3dbdbab
```

合并时：

- 三个 V04 acceptance runner 和 C 文档采用 `7892a6c` 版本。
- `DA_VehicleSceneRegistry` 采用 A 版，保留唯一的 V04、V05、V06、S03。
- 不保留 C 注册表中的 `None` 和重复 V05。
- V05 Blueprint、PhysicsProfile、车型 Profile、碰撞代理和参数 UI 使用 C 的新资产。

GitHub LFS 批量端点报告缺少 V05 对象。A 使用 GitHub 官方 Contents API 恢复并逐个校验了 6 个二进制资产，包括 V05 Blueprint、PhysicsProfile、车型 Profile、碰撞代理和两张 UI 截图。

## 编译

```text
VehicleSimEditor Win64 Development
Unity Build: default
Result: Succeeded
```

## V05 A 侧复验

| 验收项 | 结果 | 关键结果 |
| --- | --- | --- |
| S03 环境碰撞 | PASS | 墙体 `2478834.250`、展台 `2589349.500` 冲量；两者均命中、变形和重置 |
| 双 V05 真实车头正碰 | PASS | 2 次事件、对称冲量、双方重置速度 0 |
| 五项参数行为 | PASS | 质量、扭矩、制动、摩擦、悬挂 |
| 参数 UI 与遥测 | PASS | 5 个控件、质量 2100 kg、摩擦 2.20 回读 |

V05 结果符合 C 的交接结论，可以作为 V05 的 A 侧接入验收入口。

## V04 + S03 G1 复验

| G1 项 | 结果 | 说明 |
| --- | --- | --- |
| S03 加载、双 V04 出生 | PASS | Stage5 全部场景检查通过 |
| 场景切换、车辆重置、场景重置 | PASS | 双车、速度和相机恢复 |
| V04 S03 直接轮驱 | FAIL | `driveSpeedKmh=0.007`，四轮持续接地 |
| V04 S03 转向 | FAIL | 航向仅变化 `0.008°` |
| 制动接口 | PASS | 静止状态下制动测试通过，但不能替代自由驾驶 |
| 双 V04 真实车头正碰 | PASS | 2 次事件、对称冲量、视觉变形、双方重置 |
| 墙体和展台碰撞 | PASS | 本轮两项均命中、变形和重置 |
| 隔离双车代理碰撞 | PASS | 2 次事件、前部接触、垂直位移受控、重置通过 |
| 五项参数行为 | PASS | 质量、扭矩、制动、摩擦、悬挂 |
| 参数 UI 与遥测 | PASS | 5 个控件、质量 2100 kg、摩擦 2.20 回读 |

本轮 V04 环境碰撞比上一轮改善：

```text
wall:   PASS
podium: PASS
reset:  PASS
```

直接驾驶仍失败：

```text
sceneSpawn:              true
spawnInsideSceneBounds:  false
physicsReady:            true
groundContact:           true
initialGroundedWheels:   4
minimumGroundedWheels:   4
driveSpeedKmh:           0.007
steerBehavior:           false
resetBehavior:           false
maxBodyPitchDegrees:     6.157
```

日志仍持续出现：

```text
Spring configuration is invalid! Please make sure the center of mass is
located inside the area covered by the springs.
```

因此 V05 已达到 A 侧接入验收条件，但 V04/S03 G1 仍不能签收：

```text
G1 = NOT PASSED
```

## 当前唯一核心阻塞

V04 在 S03 上四轮接地且物理状态稳定，但不产生有效车身速度。直接驾驶和转向均失败；环境碰撞和双车碰撞已经通过。

下一步需要 C 继续处理 V04 的轮驱/悬挂力传递，同时修正 `spawnInsideSceneBounds=false` 和持续存在的弹簧中心点警告。

## 证据

- `Docs/Reports/A/V05IntegrationEvidence_2026-12-06/`
- `Docs/Images/A/C_V04ParameterUI_V05Integration_2026-12-06.png`
- `Docs/Images/A/C_V05ParameterUI_V05Integration_2026-12-06.png`
- `Saved/Logs/A_V05Integration_Build_20261206.log`
- `Saved/Logs/A_V05Environment_20261206_stdout.log`
- `Saved/Logs/A_V05HeadOn_20261206_stdout.log`
- `Saved/Logs/A_V05Parameter_20261206_stdout.log`
- `Saved/Logs/A_V05ParameterUI_20261206_stdout.log`
- `Saved/Logs/A_V04Physics_V05Integration_20261206_stdout.log`
- `Saved/Logs/A_V04Environment_V05Integration_20261206_stdout.log`
- `Saved/Logs/A_V04HeadOn_V05Integration_20261206_stdout.log`
- `Saved/Logs/A_V04Parameter_V05Integration_20261206_stdout.log`
- `Saved/Logs/A_V04ParameterUI_V05Integration_20261206_stdout.log`
