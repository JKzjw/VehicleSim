# C G2 S04/S05 物理提交与 B 独立复核

日期：2026-12-09

## C 提交

- 分支：`codex/g2-s04-s05-physics`
- 提交：`330a8dd1edfeaca6e3320ec32578d61424576c8c`
- 实际父提交：`4af386d`；B 的 `77e06aa` 已通过该合并祖先纳入。

## B 独立复核结论

1. C 原始提交在 `-ForceUnity -DisableAdaptiveUnity` 下不能直接编译：
   `VehicleSceneObstacleRunner.cpp` 与既有 Runner 的匿名命名空间常量重名，
   `VehiclePhysicsPanelWidget.cpp` 与 HUD 的常量重名。B 仅重命名这些局部
   符号，不改变物理逻辑，随后 Unity Build PASS。
2. C 文档引用的 `Docs/Reports/C/G2_S04_S05_2026-12-09/Logs/` 未包含在
   提交中，只有 JSON 结果。C 应补充或重新提交构建和运行日志。
3. C 源关卡确实各有 5 份重叠碰撞代理。B 已在源关卡清理重复实例：
   - S04：35 → 19 Actor，4 个唯一碰撞代理；
   - S05：24 → 16 Actor，2 个唯一碰撞代理。
   C 的运行时按路径去重可保留为防御性保护。
4. 清理后 B 重新执行 C Runner：
   - S04 V04 障碍碰撞 PASS；
   - S05 V04 障碍碰撞 PASS。
   - S03→S04→S05 数据驱动场景切换 PASS（当前仍为每关 1 辆 V04）。
5. S05 出生点 A 原先落在看台/顶棚对象 `Object_60` 上。B 已将其移到
   可驾驶路面候选 `( -25000, 48000, 400.534 ) cm`。Profile 默认仍使用
   地面上点 B，A 作为已修正的备用出生点。
6. C 的 `VehicleSceneManagerSubsystem` 在普通场景加载时仍设置
   `BlockAll`；`EnvironmentStatic`、Vehicle 和 Pawn 的显式响应只在障碍
   Runner 中设置。C 应把正式碰撞通道配置移入常态运行时路径。
7. C Scene Profile 当前默认只生成 1 辆 V04，C 的场景切换报告也只验证
   1 辆。跨关双 V04 生成与碰撞仍需按总接口再次验收。
8. B 已完成 S04/S05 LOD0/LOD1/LOD2、材质槽、灯光、出生点、唯一碰撞
   代理、重复加载和 Blender 视觉截图验收。

## 文件

- `C证据/`：C 原始说明、Summary 和 Stage JSON。
- `B独立复验/B_S04_S05_SourceLevelCleanup_2026-12-09.json`
- `B独立复验/B_S04_S05_SceneLOD_Restore_2026-12-09.json`
- `B独立复验/B_S04_S05_FinalVisualAcceptance_2026-12-09.json`
- `B独立复验/B_Rerun_S04_ObstacleCollision.json`
- `B独立复验/B_Rerun_S05_ObstacleCollision.json`
- `B独立复验/B_UnityBuild_Log.txt`
