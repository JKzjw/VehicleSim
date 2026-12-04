# G1 S03 双车代理碰撞修复记录

## 结论

`feat/g1-v04-s03-integration@14f771f` 合并的是早期代理 Runner
`1c96e7e`，没有包含 C 后续提交的车头碰撞修复和正式 V04 物理/UI：

- `1f09efc fix(s03): validate head-on vehicle collision physics`
- `bc2d8df feat(physics): deliver V04 physics and parameter UI integration`

A 复跑得到的 `initialSpeedKmh=7.2`、对向沿 Y 轴运动、地面摩擦减速和
`collisionObserved=false` 都是旧 Runner 的行为。修复分支基于远端最新整合头
`d78f993`，该提交包含 `14f771f`，并已合入 C 的正式分支。

## 修复内容

1. 合入 C 的 `origin/feat/c-integration-s03`，恢复新版代理 Runner 和正式 V04
   物理、参数 UI、遥测和重置流程。
2. 新版代理 Runner 使用车辆之间的专用碰撞通道，忽略 S03 静态环境，避免 S03
   地面摩擦改变测试速度。
3. 两车改为沿 X 轴正面对向行驶，每车初速 `25.2 km/h`，总接近速度
   `50.4 km/h`，保留 3 秒验收窗口。
4. 为多个 V04 Runner 的同名匿名命名空间辅助函数增加独立命名空间，修复 Unity
   构建中的 C2084 重复定义。
5. 报告写入与 Editor 退出分离。默认写完报告后保持运行；只有传入
   `-ExitAfterS03CollisionAcceptance` 才在 1 秒后的独立计时回调中退出。

## 复跑结果

- 完整 Editor 构建：PASS
- 测试状态：PASS
- `collisionObserved`: true
- `collisionEvents`: 2
- `headToHeadContact`: true
- 两车首次碰撞局部 X：`305.000 cm`，阈值 `228.750 cm`
- 两车前平面间距：`0.000 cm`
- 两车碰撞冲量：`1940795.125`，双方对称
- `verticalDriftCm`: `0.000`
- `verticalMotionContained`: true
- A 车重置前位置：`[-138.809, 0.000, 122.500]`
- B 车重置前位置：`[638.809, 0.000, 122.500]`
- A/B 车重置前速度：`0.998 / 0.998 km/h`
- `resetPositionsValid`: true
- `resetVelocitiesValid`: true
- Editor 退出码：0

生成报告：`Docs/Reports/C/C_S03DualVehicleProxy_G1.json`

## 复现命令

```powershell
$ue = 'C:\Program Files\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$args = @(
  'C:\Users\mali\VehicleSim_G1_Fix\VehicleSim.uproject',
  '/Game/VehicleSim/Art/Scenes/S03_Showroom/L_S03_Showroom',
  '-game',
  '-NullRHI',
  '-RunS03CollisionAcceptance',
  '-ExitAfterS03CollisionAcceptance',
  '-unattended',
  '-nosplash',
  '-nop4',
  '-NoSound',
  '-log'
)
$process = Start-Process -FilePath $ue -ArgumentList $args -Wait -PassThru
$process.ExitCode
```

## 验收边界

该结果验证的是隔离的 V04 包围盒代理之间的双车车头碰撞，不是 S03
`S03_COL_Proxy` 地面上的真实 Chaos Vehicles 自由驾驶验收。真实车辆物理、参数
UI、环境碰撞和双车真实车辆碰撞使用 C 的正式 V04 Runner，见
`Docs/C_FinalIntegration_2026-12-05.md`。

## 真实 V04 S03 冒烟测试

在补齐 S03 场景注册表和场景配置后，真实 V04 已能生成到 S03，物理组件、质量、
摩擦、扭矩、制动力和悬挂遥测均可读取，四轮也有地面接触，但自由驾驶仍失败：

- 状态：FAIL
- `sceneSpawn`: true
- `physicsReady`: true
- `groundContact`: true
- `driveBehavior`: false
- `steerBehavior`: false
- `resetBehavior`: false
- `driveSpeedKmh`: `0.000`
- `startYawDegrees`: `180.000`
- `endYawDegrees`: `-180.000`

证据：`Docs/Reports/C/C_V04PhysicsBridge_S03_AfterG1Fix_FAIL.json`

因此，本修复关闭的是“双车代理碰撞未检测”问题；S03 真实 V04 自由驾驶仍需继续
处理 `S03_COL_Proxy` 地面接触。G1 驾驶项不能据此标记为通过。
