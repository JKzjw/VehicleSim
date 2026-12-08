# S04/S05 A 侧场景接入交付

日期：2026-12-08  
结论：`A SCENE DATA PASS / C PHYSICS PENDING / G2 NOT ACCEPTED`

## 1. 来源与分支

- B 视觉分支：`feat/b-s04-s05-visual-assets`
- B 视觉提交：`77e06aac88d09f7ac357d2d9d5fa9f786f75fe2c`
- B 基线：`9de6c32e7184424d5860016f6498ecdb2f030572`
- A 集成基线：`feat/a-v09-v10-integration@003b66d`
- A 集成分支：`feat/a-s04-s05-scene-integration`
- A 数据接入提交：`c00afe5 feat(scene): integrate S04 and S05 scene profiles`
- B 分支是基线的严格后继 `0/1`，已通过独立工作树 `--no-ff` 合并。

## 2. A 侧新增场景资料

### S04

- Profile：
  `/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S04`
- Level：
  `/Game/VehicleSim/Art/Scenes/S04_Bridge/L_S04_Bridge`
- 显示名称：`S04 Bridge`
- 类型：`Outdoor`
- 视觉负责人：`B`
- 默认出生点：`S04_Spawn_Vehicle_A`
- 双出生点：
  - `S04_Spawn_Vehicle_A`
  - `S04_Spawn_Vehicle_B`
- 默认车辆：`V04`、`V04`（A 侧保守假设）
- 灯光配置：`S04_Outdoor`
- 目标碰撞通道：`EnvironmentStatic`
- 状态：`PendingReview`

### S05

- Profile：
  `/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S05`
- Level：
  `/Game/VehicleSim/Art/Scenes/S05_TestTrack/L_S05_TestTrack`
- 显示名称：`S05 Test Track`
- 类型：`Outdoor`
- 视觉负责人：`B`
- 默认出生点：`S05_Spawn_Vehicle_A`
- 双出生点：
  - `S05_Spawn_Vehicle_A`
  - `S05_Spawn_Vehicle_B`
- 默认车辆：`V04`、`V04`（A 侧保守假设）
- 灯光配置：`S05_Outdoor`
- 目标碰撞通道：`EnvironmentStatic`
- 状态：`PendingReview`

## 3. 注册表

统一注册表：

`/Game/VehicleSim/Data/Systems/DA_VehicleSceneRegistry`

当前场景登记：

- `S03`
- `S04`
- `S05`

场景管理器默认配置已指向该注册表，因此 S04/S05 已进入现有数据驱动场景切换路径。

## 4. 验证

### 构建

- Target：`VehicleSimEditor Win64 Development`
- 选项：`-ForceUnity -DisableAdaptiveUnity -NoHotReloadFromIDE`
- 结果：`Succeeded`
- 总耗时：41.03 秒

### LFS

- 物化 LFS 对象：1155 个
- 总量：697 MB
- `git lfs fsck`：OK

### 关卡

| 项目 | S04 | S05 |
|---|---:|---:|
| 关卡加载 | PASS | PASS |
| Actor 数 | 35 | 24 |
| PlayerStart | 2 | 2 |
| 出生标签匹配 | PASS | PASS |
| CameraActor | 5 | 5 |
| 再次加载 | PASS | 创建流程已验证 |

### Profile 持久化

重新启动 Unreal 后再次读取：

- 两个 Profile 均存在。
- 两个 Profile 均登记在注册表。
- Level 软引用正确。
- 双出生点字段正确。
- 状态均为 `PendingReview` 且启用。

验证报告：

- `S04_S05_A_SceneIntegration_20261208.json`
- `S04_S05_A_SceneIntegration_PersistedVerify_20261208.json`
- `S04_S05_A_UnityBuild_20261208.log`

## 5. 交给 C 的未完成项

- 设置 S04/S05 正式碰撞通道，不保留预览用 `BlockAll` 作为最终状态。
- S05 赛道、围栏、高架结构碰撞测试。
- S04 桥面、护栏和建筑碰撞测试。
- S05 碰撞代理竖直范围低于 Blender 源范围：约 `71.999 m` 对
  `122.118 m`，需确认是否缺少高架/结构顶面。
- 使用 GameInstance 场景管理器执行 S03→S04→S05 的完整跨关卡切换、
  双 V04 生成、车辆重置和场景重置 PIE 验收。

## 6. 已知风险

- 两个 Profile 的缩略图暂为空，字段格式与 S03 当前做法一致。
- 默认双车暂用已通过 G1 的 V04；C 可在正式验收时改为其他已注册车型。
- B 报告存在少量近零法线/退化切线提示，正式视觉验收仍由 B 负责。
- S05 源模型平台许可为 CC BY，但标签含 `Ripped`；对外再分发前必须再次
  确认课程使用边界。
- A 侧只声明场景资料、注册和加载通过，不声明碰撞或物理通过。
