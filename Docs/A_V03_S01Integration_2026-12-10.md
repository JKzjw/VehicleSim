# V03 与 S01 A 侧接入记录

日期：2026-12-10  
分支：`feat/a-v03-s01-integration`  
基线：`feat/b-g2-unstarted-20261210@65dfabb`

## 车型编号确认

用户已确认正式映射：

- V02 = SUV，尚未正式制作。
- V03 = Volkswagen Golf GTI 2025 Compact Hatchback。

原把同一 Golf 模型放在 V02 的工作不再作为正式编号依据。

## V03 接入结果

- 车辆 Profile：`/Game/VehicleSim/Data/Vehicles/DA_VehicleProfile_V03`
- Blueprint：`/Game/VehicleSim/Blueprints/Vehicles/BP_Vehicle_V03`
- Physics Profile：`/Game/VehicleSim/Data/Vehicles/DA_VehiclePhysics_V03`
- 12 个控制部件均绑定正确 StaticMesh。
- 12 个部件均有 3 级 LOD。
- 12 个部件共检查 121 个材质槽，空槽为 0。
- 48 三角面碰撞代理通过 Physics Profile 的
  `ChassisCollisionMesh` 绑定。
- V03 已加入统一车辆注册表。

## S01 接入结果

- 场景 Profile：`/Game/VehicleSim/Data/Scenes/DA_SceneProfile_S01`
- Level：`/Game/VehicleSim/Art/Scenes/S01_Garage/L_S01_Garage`
- 场景类型：Indoor。
- 默认车辆：V01、V03。
- 出生点：
  - `S01_Spawn_Vehicle_A`，`(0, 0, 30) cm`。
  - `S01_Spawn_Vehicle_B`，`(400, 0, 30) cm`。
- B 侧关卡原先只设置 PlayerStart 名称，未写 Actor Tag。A 已补齐两个
  Actor Tag，使 `VehicleSceneManagerSubsystem` 可按 Profile 正常查找。
- 关卡实测 13 Actor、5 CameraActor，SkyLight、DirectionalLight、
  ExponentialHeightFog、PostProcessVolume 均存在。
- S01 已加入统一场景注册表。
- 编辑器关卡加载往返通过：S03 → S01 → S04 → S05 → S01；S01 重载后
  仍为 13 Actor、2 个 PlayerStart、5 个 CameraActor。

## 持久化与加载验证

注册脚本和重启验证脚本分进程运行，避免 Python 持有世界对象触发
Unreal World 泄漏保护。

重启后注册表内容：

- 车辆：V01、V03、V04、V05、V06、V07、V08、V09、V10。
- 场景：S01、S03、S04、S05。

证据：

- `Docs/Reports/A/V03_S01_A_Integration_2026-12-10.json`
- `Docs/Reports/A/V03_S01_A_PersistedVerify_2026-12-10.json`
- `Docs/Reports/A/S01_SpawnTagFix_2026-12-10.json`
- `Docs/Reports/A/SceneLoadSwitchVerify_2026-12-10.json`

## 当前边界

- V03 的正式 Chaos 调校、四轮接地、转向、制动、环境碰撞、双车正碰、
  重置和 PIE 验收仍由 C 完成。
- S01 的车辆生成、墙体/地面/立柱碰撞和双车 PIE 仍由 C 完成。
- V02 SUV 尚未正式制作，S02 CityRoad 待 B 制作。
- V03 源许可仍仅限课程内部使用，不得公开仓库或公开发布。
